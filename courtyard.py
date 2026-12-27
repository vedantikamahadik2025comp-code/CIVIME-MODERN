"""Terraced wings in feet. One shared footprint for plans, model and area."""
# name, (front setback, additional setback per floor) per wing, exterior finish
DESIGNS={
 'poolcourt':('Palm Court',[(0,5),(0,6)],'sand'),
 'gardenwing':('Orchard House',[(0,5)],'sand'),
 'axis':('Axis House',[(0,4),(6,3)],'graphite'),
 'sky':('Sky Terrace',[(0,6),(0,4)],'chalk'),
 'cedar':('Cedar Loft',[(4,4)],'timber'),
 'terra':('Terra Villa',[(5,3),(0,5)],'clay')}
STYLES=tuple(DESIGNS)
def dimensions(spec,W,D,level):
    from engine import DesignError
    if spec.get('layout') not in STYLES:return None
    if W<54 or D<60 or 'living' in spec['sizes']:
        raise DesignError('These wings need 54 × 60 ft after setbacks and a flexible living room. Try 60 × 72 ft without parking or garden, or 60 × 90 ft with both.')
    title,profile,finish=DESIGNS[spec['layout']]
    wings=[]
    for i,(base,step) in enumerate(profile):
        y=base+level*step
        wings.append((W-16 if i else 0,y,16,24-y))
    return dict(wings=wings,front=24,pool=[19,3,10,16],entry=34,
                steps=[v[1] for v in profile],finish=finish,title=title,level=level)

def extend(rooms,doors,W,site,level):
    from engine import box
    front=site['front']
    for r in rooms:r['y']+=front
    for d in doors:
        d['s' if d['v'] else 'at']+=front
        if d.get('entry'):d.update(s=site['entry']-2,w=4)
    glazing=[]
    for i,(x,y,w,d) in enumerate(site['wings']):
        title,k=[ [('Pool lounge','salon'),('Cinema','screen'),('Sky lounge','salon')],
                  [('Art studio','atelier'),('Music room','salon'),('Yoga studio','atelier')] ][i][level]
        rooms.append(box(title,k,x,y,w,d))
        doors.append(dict(v=False,at=front,s=x+(11 if i==0 else 1),w=4,into=-1,swing=False))
        glazing.extend([dict(v=False,at=y,s=x+3,w=10,room=title,glass=True),
                        dict(v=True,at=x+(0 if i else w),s=y+d/2-4,w=8,room=title,glass=True)])
        if level:
            doors.append(dict(v=False,at=y,s=x+.65,w=2.3,into=1,swing=True,terrace=True))
    # Courtyard glazing flanks the entry.
    glazing.append(dict(v=False,at=front,s=18,w=11,room=rooms[0]['name'],glass=True))
    return glazing

def outline(W,D,s):
    x=s['wings'][0][1]
    pts=[(0,x),(16,x),(16,24)]
    if len(s['wings'])==2:
        y=s['wings'][1][1]
        pts += [(W-16,24),(W-16,y),(W,y)]
    else:pts.append((W,24))
    return pts+[(W,D),(0,D)]

def built(f):
    s=f.get('court')
    return round((f['W']+.75)*(f['D']+.75-(s['front'] if s else 0))+
                 (sum((w+.75)*d for x,y,w,d in s['wings']) if s else 0))
