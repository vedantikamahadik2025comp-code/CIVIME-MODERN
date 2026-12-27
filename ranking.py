"""Compact gradient boosting inference, no sklearn required to run the app."""
import json, math
from functools import cache
from pathlib import Path

NAMES=['passage_fraction','storage_fraction','mean_aspect','max_aspect',
       'bedroom_depth_ratio','kitchen_dining_distance','missing_windows',
       'living_fraction','min_bed_area','rooms_per_floor','width','depth','floors']
def features(fs):
    W,D=fs[0]['W'],fs[0]['D']
    rooms=[r for f in fs for r in f['rooms']]
    area=lambda r:r['w']*r['d']
    share=lambda *types:sum(area(r) for r in rooms if r['type'] in types)/(W*D*len(fs))
    beds=[r for r in rooms if r['type'] in ('master','bedroom')]
    ratios=[max(r['w']/r['d'],r['d']/r['w']) for r in rooms if r['type'] not in ('corridor','open')]
    front={r['type']:r for r in fs[0]['rooms']}
    a,b=front.get('kitchen'),front.get('dining',front.get('hall'))
    dist=math.hypot(a['x']+a['w']/2-b['x']-b['w']/2,a['y']+a['d']/2-b['y']-b['d']/2) if a and b else 0
    return [share('lobby','corridor'),share('store','utility','open'),sum(ratios)/len(ratios),
            max(ratios),sum((r['y']+r['d']/2)/D for r in beds)/max(1,len(beds)),dist,
            sum('no window' in w for f in fs for w in f['warnings'])/len(fs),share('living'),
            min(map(area,beds),default=0),len(rooms)/len(fs),W,D,len(fs)]

@cache
def model():
    return json.loads(Path(__file__).with_name('ranker.json').read_text())

def predict(x):
    m=model()
    score=m['base']
    for tree in m['trees']:
        i=0
        while tree[i][0]>=0:
            j,t,left,right=tree[i]
            i=left if x[j]<=t else right
        score+=tree[i][1]
    return score

def rating(fs):
    return predict(features(fs))
