"""Deterministic rectangular planner. Feet; origin bottom-left (road side); sizes to wall centrelines.
design(spec, variant) is reproducible: the same spec and variant always give the same plan."""
import courtyard
import hashlib, itertools, json, os, random

# type: (preferred depth, minimum depth, minimum width)
STD = {"master": (13, 10, 10), "bedroom": (12, 9, 9), "bathroom": (7, 5, 5), "kitchen": (10, 7, 7),
       "dining": (10, 8, 8), "study": (9, 8, 7), "pooja": (5, 4, 4), "balcony": (5, 4, 5),
       "store": (6, 5, 5), "utility": (6, 5, 5)}
MAXD = {"master": 17, "bedroom": 16, "bathroom": 8, "kitchen": 14, "dining": 14, "study": 13, "pooja": 7, "balcony": 6, "store": 10, "utility": 8}
ORDER = ["dining", "kitchen", "study", "pooja", "bathroom", "master", "bedroom", "balcony"]
FURN = {"master": [("Bed", 5.5, 6.5), ("Wardrobe", 5, 2), ("Side table", 1.5, 1.5)],
        "bedroom": [("Bed", 5, 6.5), ("Wardrobe", 4, 2), ("Side table", 1.5, 1.5)],
        "living": [("Sofa", 7, 3), ("TV unit", 5, 1.5), ("Coffee table", 3.5, 2)],
        "kitchen": [("Counter + sink", 6, 2), ("Hob", 4, 2), ("Fridge", 2.5, 2.5)],
        "dining": [("Dining table", 6.5, 4.5)], "hall": [("Dining table", 5.5, 4)], "lobby": [("Sofa", 6, 2.5)],
        "bathroom": [("WC", 1.5, 2.3), ("Basin", 2, 1.5), ("Shower", 3, 3)], "study": [("Desk", 4, 2)],
        "pooja": [("Mandir", 2.5, 1.5)]}
OPT = {"living": [("Armchair", 2.5, 2.5), ("Armchair", 2.5, 2.5), ("Side table", 1.5, 1.5), ("Plant", 1, 1)],
       "master": [("Study table", 4, 2), ("Armchair", 2.5, 2.5), ("Dresser", 3.5, 1.5), ("Side table", 1.5, 1.5)],
       "bedroom": [("Dresser", 3.5, 1.5), ("Side table", 1.5, 1.5)], "kitchen": [("Cabinet", 4, 1.5)],
       "dining": [("Sideboard", 4, 1.5)], "hall": [("Console", 3, 1.2), ("Plant", 1, 1)],
       "lobby": [("Console", 3, 1.2), ("Plant", 1, 1)], "study": [("Bookshelf", 4, 1.2)],
       "store": [("Shelf", 4, 1.5)], "utility": [("Washing machine", 2.5, 2.5), ("Sink", 3, 2)]}
CENTER = {"Dining table", "Coffee table"}
CW = 3.5
FLOORS = ["Ground floor", "First floor", "Second floor"]

def _learn():
    """Optional: typical room depths learned from your own DXF plans (see learn_from_dxf.py)."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "learned.json")) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return
    for k, v in data.items():
        if k in STD and isinstance(v, dict) and v.get("n", 0) >= 3 and isinstance(v.get("d"), (int, float)):
            pref, lo, mw = STD[k]
            STD[k] = (round(min(max(v["d"], pref * .75), pref * 1.3), 1), lo, mw)

_learn()

class DesignError(ValueError):
    pass

def box(name, kind, x, y, w, d):
    return dict(name=name, type=kind, x=round(x, 4), y=round(y, 4), w=round(w, 4), d=round(d, 4))

def overlap(a, b):
    return min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]) > .01 and \
           min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"]) > .01

def fillers(L, width, have_study):
    """Rooms that use up leftover depth so no big empty strip remains."""
    out, seq = [], (["store", "utility", "store"] if have_study else ["study", "store", "utility"])
    while L >= 5 and len(out) < 4:
        k = seq[len(out) % len(seq)]
        if k == "study" and (L < 8 or width < 7):
            k = "store"
        d = min(MAXD[k], L)
        if 0 < L - d < 5:
            d = L
        out.append((k, d))
        L -= d
    return out

def columns(kinds, W, depth, sizes, cw, shift=0, jit=None, have_study=False):
    """Every feasible left/right split of the rear rooms, best score first."""
    if len(kinds) > 12:
        raise DesignError("Too many rooms for one floor.")
    jit = jit or {}
    pref = lambda k: STD[k][0] * jit.get(k, 1)
    found, seen = [], set()
    for mask in itertools.product((0, 1), repeat=len(kinds)):
        cols = [[k for k, m in zip(kinds, mask) if m == s] for s in (0, 1)]
        fixed = [{sizes[k][0] for k in c if k in sizes} for c in cols]
        if any(len(f) > 1 for f in fixed):
            continue
        a, b = (next(iter(f), None) for f in fixed)
        if a and b and abs(a + b + cw - W) > .01:
            continue
        a = a or (W - cw - b if b else (W - cw) / 2 + shift)
        b = b or W - cw - a
        key = frozenset((tuple(c), round(w, 2)) for c, w in zip(cols, (a, b)))
        if key in seen:
            continue
        plan, score, ok = [], 0, True
        for side, (col, width) in enumerate(zip(cols, (a, b))):
            flex = [k for k in col if k not in sizes]
            spare = depth - sum(sizes[k][1] for k in col if k in sizes) - sum(STD[k][1] for k in flex)
            if spare < -.01 or width < max([STD[k][2] for k in flex], default=0):
                ok = False
                break
            total = sum(pref(k) for k in flex)
            y = 0
            for k in col:
                d = sizes[k][1] if k in sizes else min(MAXD[k], STD[k][1] + spare * pref(k) / total)
                plan.append((k, side, y, width, d))
                score += abs(d - pref(k)) / pref(k) + max(0, max(width / d, d / width) - 2)
                y += d
            if depth - y >= 5 and width >= 5:
                for fk, fd in fillers(depth - y, width, have_study or side == 1):
                    plan.append((fk, side, y, width, fd))
                    y += fd
                    score += .1
            if 0 < depth - y < 3 and plan and plan[-1][0] not in sizes:
                k, sd, y0, wd, dd = plan[-1]
                plan[-1] = (k, sd, y0, wd, dd + depth - y)
                y = depth
            if depth - y >= 3:
                plan.append(("open", side, y, width, depth - y))
                score += (depth - y) / 4
        if ok:
            score += .5 * (("dining" in cols[0] and "kitchen" in cols[1]) or ("dining" in cols[1] and "kitchen" in cols[0]))
            seen.add(key)
            found.append((score, a, plan))
    found.sort(key=lambda t: t[0])
    return found

STD['suite']=(19,16,11)
MAXD['suite']=23
ORDER.insert(ORDER.index('master'),'suite')
FURN.update(salon=[("Sofa",7,3),("Coffee table",4,2),("Armchair",3,3),("Plant",1,1)],
            atelier=[("Desk",6,2),("Armchair",3,3),("Plant",1,1)],
            screen=[("TV unit",7,1.5),("Sofa",7,3),("Armchair",3,3)],office=[("Desk",4,2)],closet=[('Wardrobe',4,2)],media=[('Sofa',6,3),('TV unit',4,1.5)],
            library=[('Desk',4,2),('Armchair',2.5,2.5)])
from extensions import configure, expand

def floor_plan(kinds, spec, W, D, level, n, P):
    cw, ground, sizes = P["cw"], level == 0, dict(spec["sizes"])
    kinds, cw, gallery = configure(kinds,spec,W,D,P)
    hall = cw >= 5
    merged = hall and not gallery and "dining" in kinds and "dining" not in sizes
    if merged:
        kinds = [k for k in kinds if k != "dining"]
    base = min(15, max(10, round(D * .72) / 2))
    front = sizes["living"][1] if "living" in sizes else max(10, min(base + P["fadj"], 16, D - 12))
    options = ["stairs"] if n > 1 else (["kitchen", None] if "kitchen" in kinds else [None])
    wop = 4 if hall else 3
    cands = []
    for side in options:
        lw = sizes["living"][0] if "living" in sizes else W - {"stairs": 7, "kitchen": 10, None: 0}[side]
        sw = W - lw
        if lw < 10 or lw > W or front > D - 8 or (side and sw < 6.99):
            continue
        if side == "kitchen" and "kitchen" in sizes and (abs(sizes["kitchen"][0] - sw) > .01 or sizes["kitchen"][1] != front):
            continue
        rest = sorted([k for k in kinds if k != side], key=ORDER.index)
        if P["rev"]:
            rest.reverse()
        for score, left, plan in columns(rest, W, D - front, sizes, cw, P["shift"], P["jit"], "study" in kinds):
            if lw >= left + (cw + wop) / 2 + .2:
                cands.append((score + (0 if side else (W - lw) / 4), side, lw, left, plan))
    if not cands:
        raise DesignError(f"No feasible layout in {W:g} x {D:g} ft with these rooms and sizes. "
                          "Use a larger plot, fewer rooms or smaller requested sizes. Nothing was resized.")
    cands.sort(key=lambda c: c[0])
    _, side, lw, left, plan = cands[P["rank"] % min(len(cands), 3)]
    rooms = [box("Living room" if ground else "Family lounge", "living", 0, 0, lw, front)]
    doors = []
    if side:
        rooms.append(box("Staircase" if side == "stairs" else "Kitchen", side, lw, 0, W - lw, front))
        doors.append(dict(v=True, at=lw, s=front / 2 - 1.5, w=3, into=1, swing=side != "stairs"))
    elif W - lw >= 3:
        rooms.append(box("Open area" if ground else "Open terrace", "open", lw, 0, W - lw, front))
        doors.append(dict(v=True, at=lw, s=front / 2 - 1.5, w=3, into=1, swing=False))
    if ground:
        doors.append(dict(v=False, at=0, s=1, w=3.5, into=1, swing=True, entry=True))
    ctype, cname = ("hall", "Dining hall") if merged else ("lobby", "Lobby") if hall else ("corridor", "Corridor")
    rooms.append(box(cname, ctype, left, front, cw, D - front))
    doors.append(dict(v=False, at=front, s=left + (cw - wop) / 2, w=wop, into=1, swing=False))
    count = {}
    for k, s, y, w, d in plan:
        count[k] = count.get(k, 0) + 1
        label = {"master": "Master bedroom", "open": "Open area" if ground else "Open terrace",
                 "pooja": "Pooja room", "store": "Store room", "utility": "Utility room"}.get(k, k.title())
        if kinds.count(k) > 1:
            label += f" {count[k]}"
        rooms.append(box(label, k, 0 if s == 0 else left + cw, front + y, w, d))
        dw = min(2.5 if k in ("bathroom", "pooja", "store", "utility") else 3, d - .8)
        doors.append(dict(v=True, at=left if s == 0 else left + cw, s=front + y + .4, w=dw,
                          into=-1 if s == 0 else 1, swing=True))
    expand(rooms,doors,gallery,P)
    return rooms, doors

def mirror(rooms, doors, W):
    for r in rooms:
        r["x"] = round(W - r["x"] - r["w"], 4)
    for d in doors:
        if d["v"]:
            d["at"], d["into"] = W - d["at"], -d["into"]
        else:
            d["s"] = W - d["s"] - d["w"]

def windows(rooms, doors, W, D):
    out = []
    for r in rooms:
        if r["type"] in ("corridor", "open"):
            continue
        ww = 2 if r["type"] == "bathroom" else 4
        edges = [(True, 0, r["y"], r["d"], r["x"]), (True, W, r["y"], r["d"], r["x"] + r["w"]),
                 (False, D, r["x"], r["w"], r["y"] + r["d"]), (False, 0, r["x"], r["w"], r["y"])]
        if r["y"] < .01:                      # rooms on the road side get their window on the front facade first
            edges.insert(0, edges.pop())
        for v, at, s, length, edge in edges:
            start = s + (length - ww) / 2
            clash = any(d["v"] == v and d["at"] == at and start < d["s"] + d["w"] + .5 and d["s"] < start + ww + .5 for d in doors)
            if abs(edge - at) < .01 and length >= ww + 1 and not clash:
                out.append(dict(v=v, at=at, s=start, w=ww, room=r["name"]))
                break
    return out

def clearances(r, doors):
    """Keep door swings clear on the swing side and a short landing on the other side."""
    zones = []
    for d in doors:
        c = (r["x"] + r["w"] / 2) if d["v"] else (r["y"] + r["d"] / 2)
        plus = c > d["at"]
        deep = 2 if not d["swing"] else (d["w"] if plus == (d["into"] > 0) else 1.5)
        lo, hi = (d["at"], d["at"] + deep) if plus else (d["at"] - deep, d["at"])
        z = box("", "", lo, d["s"], deep, d["w"]) if d["v"] else box("", "", d["s"], lo, d["w"], deep)
        if overlap(z, r):
            zones.append(z)
    return zones

def furnish(rooms, doors, warnings, flip=False):
    items = []
    for r in rooms:
        blocked = clearances(r, doors)
        x0, y0, x1, y1 = r["x"] + .4, r["y"] + .4, r["x"] + r["w"] - .4, r["y"] + r["d"] - .4
        steps = lambda lo, hi, st=.5: [lo + i * st for i in range(int((hi - lo) / st) + 1)] if hi >= lo else []
        for name, a, b, req in [(*f, True) for f in FURN.get(r["type"], [])] + [(*f, False) for f in OPT.get(r["type"], [])]:
            spots = []
            if name in CENTER:
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                spots = [(box(name, "f", cx - a / 2, cy - b / 2, a, b), "S"), (box(name, "f", cx - b / 2, cy - a / 2, b, a), "W")]
                for x in steps(x0, x1 - a, 1):
                    for y in steps(y0, y1 - b, 1):
                        spots.append((box(name, "f", x, y, a, b), "S"))
                for x in steps(x0, x1 - b, 1):
                    for y in steps(y0, y1 - a, 1):
                        spots.append((box(name, "f", x, y, b, a), "W"))
            else:
                for x in steps(x0, x1 - a):
                    spots += [(box(name, "f", x, y1 - b, a, b), "N"), (box(name, "f", x, y0, a, b), "S")]
                for y in steps(y0, y1 - a):
                    spots += [(box(name, "f", x0, y, b, a), "W"), (box(name, "f", x1 - b, y, b, a), "E")]
                if flip:
                    spots.reverse()
            for s, back in spots:
                if s["x"] >= x0 - .01 and s["y"] >= y0 - .01 and s["x"] + s["w"] <= x1 + .01 and s["y"] + s["d"] <= y1 + .01 \
                        and not any(overlap(s, o) for o in blocked):
                    s["back"] = back
                    items.append(s)
                    blocked.append(s)
                    break
            else:
                if req:
                    warnings.append(f"{r['name']}: no clear space for {name.lower()}.")
    return items

def wall_cells(rooms, openings, W, D):
    """Union wall rectangles, cut openings, return filled cells and a clean outline."""
    walls, holes = [], []
    for r in rooms:
        x, y, w, d = r["x"], r["y"], r["w"], r["d"]
        for v, at, s, n in ((True, x, y, d), (True, x + w, y, d), (False, y, x, w), (False, y + d, x, w)):
            t = .75 if abs(at) < .01 or abs(at - (W if v else D)) < .01 else .375
            a = (at - t / 2, s - t / 2, at + t / 2, s + n + t / 2)
            walls.append(a if v else (a[1], a[0], a[3], a[2]))
    for o in openings:
        a = (o["at"] - .4, o["s"], o["at"] + .4, o["s"] + o["w"])
        holes.append(a if o["v"] else (a[1], a[0], a[3], a[2]))
    xs = sorted({round(c, 4) for r in walls + holes for c in (r[0], r[2])})
    ys = sorted({round(c, 4) for r in walls + holes for c in (r[1], r[3])})
    inside = lambda rs, x, y: any(r[0] < x < r[2] and r[1] < y < r[3] for r in rs)
    full = {(i, j) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
            if inside(walls, (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)
            and not inside(holes, (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)}
    cells, lines = [], []
    for i, j in sorted(full):
        x, y, X, Y = xs[i], ys[j], xs[i + 1], ys[j + 1]
        cells.append((x, y, X, Y))
        for nb, seg in (((i - 1, j), (x, y, x, Y)), ((i + 1, j), (X, y, X, Y)),
                        ((i, j - 1), (x, y, X, y)), ((i, j + 1), (x, Y, X, Y))):
            if nb not in full:
                lines.append(seg)
    return cells, lines

def validate(rooms, doors, furniture, spec, W, D):
    errors = []
    for i, a in enumerate(rooms):
        if a["x"] < -.01 or a["y"] < -.01 or a["x"] + a["w"] > W + .01 or a["y"] + a["d"] > D + .01:
            errors.append(f"{a['name']} is outside the building.")
        errors += [f"{a['name']} overlaps {b['name']}." for b in rooms[i + 1:] if overlap(a, b)]
        want = spec["sizes"].get(a["type"])
        if want and (abs(a["w"] - want[0]) > .01 or abs(a["d"] - want[1]) > .01):
            errors.append(f"{a['name']} does not match the requested {want[0]:g} x {want[1]:g} ft.")
    def at(x, y):
        return next((r["name"] for r in rooms if r["x"] < x < r["x"] + r["w"] and r["y"] < y < r["y"] + r["d"]), "outside")
    links = []
    for d in doors:
        m = d["s"] + d["w"] / 2
        if d.get("terrace"):continue
        links.append({at(d["at"] - .2, m), at(d["at"] + .2, m)} if d["v"] else {at(m, d["at"] - .2), at(m, d["at"] + .2)})
    seen = {"outside"} if any(d.get("entry") for d in doors) else {"Staircase"}
    for _ in rooms:
        for link in links:
            if link & seen:
                seen |= link
    errors += [f"{r['name']} cannot be reached." for r in rooms if r["name"] not in seen]
    errors += [f"Furniture collision: {a['name']} and {b['name']}." for a, b in itertools.combinations(furniture, 2) if overlap(a, b)]
    return errors

def split(spec):
    """Which rooms go on which floor."""
    n, beds, baths = spec["floors"], int(spec["bedrooms"]), int(spec["bathrooms"])
    if n == 1:
        c = [beds]
    else:
        g = 1 if beds > 1 else 0
        c = [g] + [(beds - g) // (n - 1) + (i < (beds - g) % (n - 1)) for i in range(n - 1)]
    kinds = [["bedroom"] * c[i] for i in range(n)]
    if kinds[1 if n > 1 else 0]:
        kinds[1 if n > 1 else 0][0] = "master"
    eligible = [i for i in range(n) if c[i] or i == 0]
    for i in range(baths):
        kinds[eligible[i % len(eligible)]].append("bathroom")
    for k in ("kitchen", "dining", "study", "pooja"):
        if spec[k]:
            kinds[0].append(k)
    if spec["balcony"]:
        kinds[n - 1 if n > 1 else 0].append("balcony")
    return kinds

def footprint(spec):
    """Building rectangle inside the plot, and the plot outline. Plots may be rectangles, trapezoids
    (rear_width) or have a slanted rear edge (length_right); the building uses the largest rectangle that fits."""
    sb = spec["setbacks"]
    w, L = spec["width"], spec["length"]
    rw, Lr = spec.get("rear_width") or w, spec.get("length_right") or L
    taper = max(0, (w - rw) / 2)
    oy, top = sb["front"], min(L, Lr) - sb["rear"]
    ox, rx = sb["side"] + taper * top / L, sb["side"] + taper * top / Lr
    poly = [(0, 0), (w, 0), (round(w - taper, 3), Lr), (round(taper, 3), L)]
    area = abs(sum(poly[i][0] * poly[(i + 1) % 4][1] - poly[(i + 1) % 4][0] * poly[i][1] for i in range(4))) / 2
    return dict(ox=round(ox, 3), oy=oy, W=round(w - ox - rx, 3), D=round(top - oy, 3), poly=poly, area=area)

def build(spec, P, geometry=True):
    fp = footprint(spec)
    W, D = fp["W"], fp["D"]
    if W < 16 or D < 20:
        sb = spec["setbacks"]
        hint = []
        if spec.get("parking"):
            hint.append("untick Car parking (reserves 17 ft at the front)")
        if spec.get("garden"):
            hint.append("untick Garden (reserves 8 ft at the rear)")
        hint.append("use a bigger plot")
        raise DesignError(f"Only {W:g} x {D:g} ft is left to build on after setbacks "
                          f"(front {sb['front']:g} ft, rear {sb['rear']:g} ft, sides {sb['side']:g} ft each), "
                          f"but at least 16 x 20 ft is needed. Try to: " + ", or ".join(hint) + ".")
    plans, n = split(spec), spec["floors"]
    if spec.get('layout') in ('suite','villa','poolcourt','gardenwing','axis','sky','cedar','terra'):
        m=next((ks for ks in plans if 'master' in ks),None)
        if not m or not spec['bathrooms']:
            raise DesignError("Choose at least one bedroom and bathroom for the private suite.")
        if 'bathroom' not in m:
            next(ks for ks in plans if 'bathroom' in ks).remove('bathroom')
            m.append('bathroom')
    missing = [k for k in spec["sizes"] if k != "living" and not any(k in p or (k == "master" and "master" in p) for p in plans)]
    if missing:
        raise DesignError("A size was given for a room that is not in the plan: " + ", ".join(missing))
    floors = []
    for level, kinds in enumerate(plans):
        warnings = [f"{w.title()} is not drawn yet." for w in spec.get("unsupported", [])] if level == 0 else []
        court=courtyard.dimensions(spec,W,D,level)
        coreD=D-24 if court else D
        rooms, doors = floor_plan(kinds, spec, W, coreD, level, n, P)
        for room in rooms:
            if room['type']=='stairs':
                room['staircase']=spec.get('staircase','return')
        if P["mirror"]:
            mirror(rooms, doors, W)
        win = windows(rooms, doors, W, coreD)
        if court:
            win=[w for w in win if w['v'] or w['at']!=0]
            for w in win:w['s' if w['v'] else 'at']+=24
            win.extend(courtyard.extend(rooms,doors,W,court,level))
        furniture = furnish(rooms, doors, warnings, P["flip"])
        added = [r["name"] for r in rooms if r["type"] in ("store", "utility") or (r["type"] == "study" and "study" not in kinds)]
        if added:
            warnings.append("Added to use the remaining space: " + ", ".join(added) + ".")
        warnings += [f"{r['name']} has no window (no outside wall)." for r in rooms
                     if r["type"] not in ("corridor", "open") and not any(w["room"] == r["name"] for w in win)]
        errors = validate(rooms, doors, furniture, spec, W, D)
        if errors:
            raise DesignError("Validation failed: " + " ".join(errors))
        dw = sorted({d["w"] for d in doors if d["swing"]}, reverse=True)
        for d in doors:
            d["tag"] = f"D{dw.index(d['w']) + 1}" if d["swing"] else "OP"
        ww = sorted({w["w"] for w in win}, reverse=True)
        for w in win:
            w["tag"] = f"W{ww.index(w['w']) + 1}"
        cells, lines = wall_cells(rooms, doors + win, W, D) if geometry else ([],[])
        floors.append(dict(name=FLOORS[level], level=level, n=n, rooms=rooms, doors=doors, windows=win,
                           court=court, furniture=furniture, cells=cells, walls=lines, warnings=warnings, W=W, D=D,
                           ox=fp["ox"], oy=fp["oy"], poly=fp["poly"], plot_area=fp["area"]))
    return floors

def _params(variant):
    """Variant 0 is the default plan; every other number seeds a different combination of choices."""
    if variant == 0:
        return dict(mirror=0, rev=0, cw=CW, rank=0, fadj=0, shift=0, jit={}, flip=False)
    r = random.Random(variant)
    return dict(mirror=r.randint(0, 1), rev=r.randint(0, 1), cw=r.choice((3.5, 4, 4.5, 5, 6)), rank=r.randint(0, 2),
                fadj=r.choice([x / 2 for x in range(-5, 6)]), shift=r.choice([x / 2 for x in range(-4, 5)]),
                jit={k: round(r.uniform(.8, 1.3), 2) for k in STD}, flip=r.random() < .5)

def params(variant, lock=None):
    """With `lock`, the mirror side, corridor width and front-room depth stay as in that earlier variant."""
    p = _params(variant)
    if lock is not None:
        p.update({k: _params(lock)[k] for k in ("mirror", "cw", "fadj")})
    return p

# Vastu-style preferences: (ideal zones, acceptable zones). North is the top of the drawing, road at the bottom.
PREF = {"kitchen": ({"SE"}, {"E", "S", "NW"}), "pooja": ({"NE"}, {"N", "E"}), "master": ({"SW"}, {"W", "S"}),
        "bathroom": ({"NW", "W"}, {"N", "S"}), "dining": ({"W"}, {"NW", "SW"}), "living": ({"N", "NE", "E"}, {"NW"}),
        "study": ({"W", "N", "E"}, set()), "stairs": ({"SW", "S", "W"}, {"SE"})}

def vastu_score(floors):
    got = best = 0
    for f in floors:
        for r in f["rooms"]:
            if r["type"] in PREF:
                cx, cy = (r["x"] + r["w"] / 2) / f["W"], (r["y"] + r["d"] / 2) / f["D"]
                zone = ("S" if cy < .4 else "N" if cy > .6 else "") + ("W" if cx < .4 else "E" if cx > .6 else "") or "C"
                ideal, ok = PREF[r["type"]]
                best += 2
                got += 2 if zone in ideal else 1 if zone in ok else 0
    return got, best

def signature(floors):
    return hashlib.md5(repr([[(r["name"], r.get("staircase"), r["x"], r["y"], r["w"], r["d"]) for r in f["rooms"]] for f in floors]).encode()).hexdigest()[:10]

def build_one(spec, variant, lock=None):
    return build(spec, params(variant, lock))

def design(spec, variant=0, avoid=(), lock=None):
    """Returns (floors, variant used, signature, repeat). Skips variants that fail or match `avoid`.
    With Vastu on, the best-matching of the next dozen feasible layouts is returned."""
    if spec.get('ranked'):
        from ranking import rating
        pool={}
        first=None
        for v in range(variant,variant+40):
            try:
                f=build(spec,params(v,lock),geometry=False)
            except DesignError as e:
                first=first or e
                continue
            sig=signature(f)
            if sig not in pool:
                pool[sig]=(v, vastu_score(f)[0] if spec.get("vastu") else 0, rating(f))
            if sum(k not in avoid for k in pool)>=8:break
        if not pool:raise first
        winner=max(pool,key=lambda k:(k not in avoid,*pool[k][1:]))
        v=pool[winner][0]
        return build_one(spec,v,lock),v,winner,winner in avoid
    first, found = None, []
    for v in range(variant, variant + 40):
        try:
            floors = build(spec, params(v, lock))
        except DesignError as e:
            first = first or e
            continue
        sig = signature(floors)
        found.append((floors, v, sig, sig in avoid))
        if not spec.get("vastu") and sig not in avoid:
            return found[-1]
        if len(found) >= 12:
            break
    if not found:
        raise first
    fresh = [f for f in found if not f[3]] or found
    if spec.get("vastu"):
        fresh.sort(key=lambda f: -vastu_score(f[0])[0])
    return fresh[0]

def summary(floors, spec):
    t = .75
    out = []
    for f in floors:
        rooms = [dict(name=r["name"], size=f"{r['w']:.1f} x {r['d']:.1f}", area=round(r["w"] * r["d"]),
                      carpet=round((r["w"] - .375) * (r["d"] - .375))) for r in f["rooms"]]
        out.append(dict(name=f["name"], built_up=courtyard.built(f), rooms=rooms))
    total = sum(f["built_up"] for f in out)
    res = dict(floors=out, total_built_up=total, plot_area=round(floors[0]["plot_area"]),
               coverage=round(100 * out[0]["built_up"] / floors[0]["plot_area"]))
    if spec.get("rate"):
        res["cost"] = round(total * spec["rate"])
    if spec.get("vastu"):
        res["vastu"] = list(vastu_score(floors))
    return res
