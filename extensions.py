"""Additional layouts, in plan coordinates before mirroring."""
def configure(kinds, spec, W, D, P):
    from engine import DesignError
    style = spec.get('layout','classic')
    gallery = style in ('gallery','villa','poolcourt','sky','cedar')
    suite = style in ('suite','villa','poolcourt','gardenwing','axis','sky','cedar','terra') and 'master' in kinds
    kinds = list(kinds)
    if gallery and (W < 38 or D < 36):
        raise DesignError("Twin galleries need at least 38 × 36 ft after setbacks. Try 48 × 65 ft.")
    if suite:
        if any(k in spec['sizes'] for k in ('master','bathroom')):
            raise DesignError("Clear fixed master and bathroom sizes before using a suite.")
        if 'bathroom' not in kinds:
            raise DesignError("A suite needs a bathroom on the main bedroom floor.")
        kinds.remove('bathroom')
        kinds[kinds.index('master')] = 'suite'
    return kinds, (16 if gallery else P['cw']), gallery

def expand(rooms, doors, gallery, P):
    from engine import box, DesignError
    for r in rooms[:]:
        if r['type']!='suite': continue
        x,y,w,d=[r[k] for k in ('x','y','w','d')]
        r.update(name='Master bedroom',type='master',d=d-6)
        y+=d-6
        rooms.extend([box('En suite','bathroom',x,y,w*.56,6),
                      box('Walk-in closet','closet',x+w*.56,y,w*.44,6)])
        for mid in (.28,.78):
            doors.append(dict(v=False,at=y,s=x+w*mid-1.25,w=2.5,into=1,swing=True))
    seen={}
    for r in rooms:
        k=r['type']
        if k not in ('store','utility','open'):continue
        seen[k]=seen.get(k,0)+1
        if seen[k]>1:
            if k=='store' and gallery and seen[k] in (2,3) and r['d']>=7:
                r.update(name='Home office' if seen[k]==2 else 'Hobby room',type='office')
                continue
            r['name']+=' '+str(seen[k])
    if not gallery:return
    hall=next(r for r in rooms if r['type']=='lobby')
    rooms.remove(hall)
    x,y,d=hall['x'],hall['y'],hall['d']
    if d<20:raise DesignError("Allow more depth for the gallery. Try 48 × 65 ft.")
    # Continuous side aisles keep every existing wing door accessible.
    for i,offset in enumerate((0,12)):
        rooms.append(box('Gallery '+str(i+1),'corridor',x+offset,y,4,d))
    for i,offset in enumerate((0,d-4)):
        rooms.append(box('Link '+str(i+1),'corridor',x+4,y+offset,8,4))
        for b in (4,12):
            doors.append(dict(v=True,at=x+b,s=y+offset+.4,w=3.2,into=1,swing=False))
    depth=d-8
    cut=depth*(.43 if P['rev'] else .57)
    parts=[('Reading room','library',0,cut),('Media room','media',cut,depth-cut)]
    if depth<18:parts=[('Media room','media',0,depth)]
    for name,k,start,length in parts:
        rooms.append(box(name,k,x+4,y+4+start,8,length))
        side=4 if k=='library' else 12
        doors.append(dict(v=True,at=x+side,s=y+4+start+.5,w=3,into=1 if side==4 else -1,swing=True))
