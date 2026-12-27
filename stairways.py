"""Schematic stair footprints shared between plan sheets and 3D views. Units in feet."""
import math,re
TYPES={'spiral':'Round spiral','straight':'Straight','quarter':'L-shaped','return':'U-shaped'}

def selection(text,form,previous):
    selected=form.get('staircase',previous.get('staircase','return'))
    for pattern,key in [(r'\b(spiral|round|circular|helical)\b','spiral'),(r'\bstraight\b','straight'),
                        (r'\b(l[ -]?shaped?|quarter[ -]?turn)\b','quarter'),(r'\b(u[ -]?shaped?|dog[ -]?leg|half[ -]?turn)\b','return')]:
        if re.search(pattern+r'\s*(?:stair|step)',text,re.I):
            selected=key
            break
    if selected not in TYPES:raise ValueError("Choose a listed staircase type.")
    return selected

def geometry(r,key):
    w,d=r['w'],r['d']
    pts=[];rails=[];route=[]
    def rect(a,b,c,e):
        pts.append([[a,b],[c,b],[c,e],[a,e]])
        route.append([(a+c)/2,(b+e)/2])
    def rail(a,b,c,e,i,j):
        rails.append([[a+(c-a)*u/(j-i),b+(e-b)*u/(j-i),(i+u)*10/18] for u in range(j-i+1)])
    l=.38;far=d-.42;end=w-.38;start=1.28
    pole=None
    if key=='spiral':
        x,y=w/2,d/2
        R=min(w/2-.44,d/2-1.32)
        pole=[x,y]
        def point(k,t):
            a=math.pi+math.tau*k/18
            return [x+t*math.cos(a),y+t*math.sin(a)]
        for i in range(18):
            pts.append([point(i,.21)]+[point(i+t/4,R) for t in range(5)]+[point(i+1,.21)])
            route.append(point(i+.5,R*.64))
        rails.append([[*point(i,R-.07),i*10/18] for i in range(19)])
    elif key=='straight':
        l=max(.4,w-3.65)
        dy=(far-start)/18
        for i in range(18):rect(l,start+i*dy,end,start+(i+1)*dy)
        for x in [l+.08,end-.08]:rail(x,start,x,far,0,18)
    elif key=='quarter':
        turn=far-2.82;mid=3.22
        for i in range(13):rect(l,start+(turn-start)*i/13,mid,start+(turn-start)*(i+1)/13)
        rect(l,turn,mid,far)
        for i in range(4):rect(mid+(end-mid)*i/4,turn,mid+(end-mid)*(i+1)/4,far)
        for x in [l+.08,mid-.08]:rail(x,start,x,turn,0,13)
        rail(l+.08,turn,l+.08,far,13,14)
        rail(l+.08,far,mid,far,14,15)
        for y in [turn+.08,far-.08]:rail(mid,y,end,y,14,18)
    else:
        mid=w/2;turn=far-3
        for i in range(8):rect(l,start+(turn-start)*i/8,mid-.1,start+(turn-start)*(i+1)/8)
        rect(l,turn,end,far)
        for i in range(9):rect(mid+.1,turn-(turn-start)*(i+1)/9,end,turn-(turn-start)*i/9)
        for x in [l+.08,mid-.17]:rail(x,start,x,turn,0,8)
        for x in [mid+.17,end-.08]:rail(x,turn,x,start,9,18)
        rails.append([[l+.08,turn,5],[l+.08,far-.08,5],[end-.08,far-.08,5],[end-.08,turn,5]])
        route[8:9]=[[w*.25,turn+1.4],[w*.75,turn+1.4]]
    return dict(label=TYPES[key],treads=pts,rails=rails,pole=pole,route=route)

def draw(r,fl,B,BT):
    x,y=r['x'],r['y']
    g=geometry(r,r.get('staircase','return'))
    def line(a,b): B('STAIRS',x+a[0],y+a[1],x+b[0],y+b[1])
    for p in g['treads']:
        for a,b in zip(p,p[1:]+p[:1]):line(a,b)
    path=g['route']
    if fl['level']==fl['n']-1:path=path[::-1]
    for a,b in zip(path,path[1:]):line(a,b)
    a,b=path[-2:]
    ang=math.atan2(b[1]-a[1],b[0]-a[0])
    for u in [-.55,.55]:line(b,[b[0]-.66*math.cos(ang+u),b[1]-.66*math.sin(ang+u)])
    direction='DN' if fl['level']==fl['n']-1 else ('UP/DN' if fl['level'] else 'UP')
    BT('STAIRS',x+r['w']/2,y+.79,g['label'].upper()+' / '+direction,.36)

def section(sh,r,base):
    g=geometry(r,r.get('staircase','return'))
    for i,poly in enumerate(g['treads']):
        ys=[r['y']+p[1] for p in poly]
        sh.rect('STAIRS',min(ys),base+(i+1)*10/18-.15,max(ys)-min(ys),.15)
    if g['pole']:
        sh.rect('STAIRS',r['y']+g['pole'][1]-.16,base,.32,10)
