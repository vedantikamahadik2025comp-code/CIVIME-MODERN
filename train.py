"""Run from this folder. Split whole design briefs before training."""
import csv, random, json, statistics
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from engine import build, params, DesignError, signature
from parser import understand
from ranking import features,NAMES,predict

def target(fs,x):
    # Synthetic preference rubric, deliberately independent of real human ratings.
    missed=sum('no clear space' in w for f in fs for w in f['warnings'])/len(fs)
    return max(0,100-55*x[0]-65*x[1]-10*max(0,x[2]-1.45)-2*max(0,x[3]-2)
               -9*max(0,.65-x[4])-min(12,x[5]*.38)-2*x[6]-5*missed)

def generate():
    rng=random.Random(582)
    rows=[]
    for i in range(400):
        style=['classic','suite','gallery','villa'][i%4]
        wide=style in ('gallery','villa')
        w=rng.randint(42 if wide else 29,58 if wide else 46)
        d=rng.randint(48 if wide else 39,73)
        n=rng.choice([1,2,2,3])
        s=understand(f'{w}x{d} plot',None,False)
        s.update(floors=n,bedrooms=rng.randint(2,4 if n==1 else 6),bathrooms=rng.randint(1,4),
                 layout=style,dining=rng.randrange(2),study=rng.randrange(2),pooja=rng.randrange(2),balcony=rng.randrange(2))
        seen=set()
        for v in range(8):
            try: fs=build(s,params(v),geometry=False)
            except DesignError:continue
            sig=signature(fs)
            if sig in seen:continue
            seen.add(sig)
            x=features(fs)
            rows.append([i,style,v,*x,target(fs,x)])
    return rows
if __name__=='__main__':
    rows=generate()
    with open('training.csv','w',newline='') as f:
        csv.writer(f).writerows([['brief','layout','variant',*NAMES,'score'],*rows])
    train=[r for r in rows if r[0]<320]
    test=[r for r in rows if r[0]>=320]
    reg=GradientBoostingRegressor(n_estimators=100,max_depth=3,random_state=22)
    reg.fit([r[3:-1] for r in train],[r[-1] for r in train])
    trees=[]
    for est, in reg.estimators_:
        t=est.tree_
        trees.append([[int(j),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])]
                      if j>=0 else [-1,float(t.value[i,0,0])*reg.learning_rate] for i,j in enumerate(t.feature)])
    json.dump(dict(base=float(reg.init_.constant_[0,0]),trees=trees),open('ranker.json','w'))
    groups=[[r for r in test if r[0]==i] for i in range(320,400)]
    groups=[g for g in groups if len(g)>1]
    y=[r[-1] for r in test]
    result=dict(train=len(train),test=len(test),test_briefs_comparable=len(groups),
       mean_baseline_mae=mean_absolute_error(y,[statistics.mean(r[-1] for r in train)]*len(y)),
       model_mae=mean_absolute_error(y,[predict(r[3:-1]) for r in test]),
       first_valid=statistics.mean(g[0][-1] for g in groups),
       model_choice=statistics.mean(max(g,key=lambda r:predict(r[3:-1]))[-1] for g in groups))
    print(result)
    json.dump(result,open('metrics.json','w'),indent=2)
