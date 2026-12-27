"""Floor -> list of drawing primitives (plot coordinates, feet) -> SVG and ASCII DXF (R12, feet).
Primitives: L line, T text, C circle, A arc, S solid rectangle, P polyline, R room fill (SVG only),
H clickable room box (SVG only)."""
import datetime, math

LAYERS = {"LANDSCAPE": 3, "PARKING": 6, "ROOM_BOUNDARIES": 9, "CORRIDOR": 8, "HATCH": 7, "WALLS": 7, "FURNITURE": 8,
          "STAIRS": 6, "DOORS": 1, "WINDOWS": 5, "OPENINGS": 1, "PLOT_BOUNDARY": 3, "BUILDING_BOUNDARY": 8, "SITE": 3,
          "DIMENSIONS": 4, "ROOM_LABELS": 2, "TITLE": 7}
STYLE = {"LANDSCAPE": ("#388e3c", .8), "PARKING": ("#7b1fa2", .8), "ROOM_BOUNDARIES": ("none", 0),
         "CORRIDOR": ("none", 0), "HATCH": ("#222", 0), "WALLS": ("#111", 1), "FURNITURE": ("#7a7a7a", .8),
         "STAIRS": ("#444", 1), "DOORS": ("#b23b23", 1), "WINDOWS": ("#1565c0", 1), "OPENINGS": ("#b23b23", 1),
         "PLOT_BOUNDARY": ("#2e7d32", 2), "BUILDING_BOUNDARY": ("#bbb", .5), "SITE": ("#2e7d32", 1),
         "DIMENSIONS": ("#00796b", .8), "ROOM_LABELS": ("#111", 1), "TITLE": ("#222", .8)}
SCALES = (50, 75, 100, 125, 150, 200, 250, 300)

def ftin(v):
    f, i = divmod(round(v * 12), 12)
    return f"{f}'-{i}\""

def print_scale(w, h, pw=277, ph=400):
    """Smallest standard scale 1:N at which a w x h ft drawing fits an A3 portrait sheet."""
    need = 304.8 / min(pw / w, ph / h)
    return next((s for s in SCALES if s >= need), SCALES[-1])

def bounds(P):
    xs, ys = [], []
    for p in P:
        k = p[0]
        if k in "LS":
            xs += [p[2], p[4]]; ys += [p[3], p[5]]
        elif k == "T":
            w = len(p[4]) * p[5] * .3
            if p[6] % 180 == 90:
                xs += [p[2] - p[5], p[2] + p[5]]; ys += [p[3] - w, p[3] + w]
            else:
                xs += [p[2], p[2] + 2 * w] if p[7] == "l" else [p[2] - w, p[2] + w]
                ys += [p[3] - p[5], p[3] + p[5]]
        elif k in "CA":
            xs += [p[2] - p[4], p[2] + p[4]]; ys += [p[3] - p[4], p[3] + p[4]]
        elif k == "P":
            xs += [q[0] for q in p[2]]; ys += [q[1] for q in p[2]]
    return min(xs), min(ys), max(xs), max(ys)

def section_cut(fl):
    """x (building coordinates) of the vertical plane used for section A-A: through the stair flight, else the corridor."""
    stair = next((r for r in fl["rooms"] if r["type"] == "stairs"), None)
    if stair:
        return stair["x"] + stair["w"] / 4
    c = next(r for r in fl["rooms"] if r["type"] in ("corridor", "hall", "lobby"))
    return c["x"] + c["w"] / 2

def primitives(fl, spec, variant=0, info=None):
    info = info or {}
    P = []
    ox, oy, poly = fl["ox"], fl["oy"], fl["poly"]
    W, D = fl["W"], fl["D"]
    PW, PL = max(q[0] for q in poly), max(q[1] for q in poly)
    rect = len({q[0] for q in poly}) == 2 and len({q[1] for q in poly}) == 2
    L = lambda l, a, b, c, d: P.append(("L", l, a, b, c, d))
    T = lambda l, x, y, s, h=.6, rot=0, al="c": P.append(("T", l, x, y, s, h, rot, al))
    C = lambda l, x, y, r: P.append(("C", l, x, y, r))
    PY = lambda l, pts, closed=True: P.append(("P", l, [tuple(q) for q in pts], closed))
    B = lambda l, a, b, c, d: L(l, a + ox, b + oy, c + ox, d + oy)       # building coordinates
    BT = lambda l, x, y, s, h=.6, rot=0: T(l, x + ox, y + oy, s, h, rot)
    def prect(l, x, y, w, d, bld=False):
        a, b = (ox, oy) if bld else (0, 0)
        PY(l, [(x + a, y + b), (x + w + a, y + b), (x + w + a, y + d + b), (x + a, y + d + b)])
    def ell(put, cx, cy, rx, ry, n=20):
        pts = [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        for p, q in zip(pts, pts[1:]):
            put(*p, *q)

    PY("PLOT_BOUNDARY", poly)
    court=fl.get("court")
    if court:
        from courtyard import outline
        PY("BUILDING_BOUNDARY",[(x+ox,y+oy) for x,y in outline(W,D,court)])
        px,py,pw,pd=court["pool"]
        if not fl["level"]:
            prect("LANDSCAPE",px,py,pw,pd,True)
            prect("LANDSCAPE",px-.5,py-.5,pw+1,pd+1,True)
            BT("LANDSCAPE",px+pw/2,py+pd/2,"POOL  10 x 16 ft",.68,90)
            for i in range(7):prect("SITE",31.5,i*3,5,2.6,True)
            if len(court["wings"])==1:
                BT("LANDSCAPE",W-9,12,"ORCHARD",.65)
                for x in (W-5,W-13):
                    for y in (4,19):C("LANDSCAPE",x+ox,y+oy,2.5)
        else:
            BT("SITE",24,12,"OPEN BELOW",.68)
            for x,y,w,d in court["wings"]:
                step=court.get("steps",[y/fl["level"]]*2)[int(x>0)]
                prect("SITE",x,y-step,w,step,True)
                BT("SITE",x+8,y-step/2,"TERRACE",.55)
    else:prect("BUILDING_BOUNDARY", ox, oy, W, D)
    for c in fl["cells"]:
        P.append(("S", "HATCH", c[0] + ox, c[1] + oy, c[2] + ox, c[3] + oy))
    for s in fl["walls"]:
        B("WALLS", *s)

    # rooms, labels, stairs
    for r in fl["rooms"]:
        P.append(("R", "ROOM_BOUNDARIES", r["x"] + ox, r["y"] + oy, r["w"], r["d"], r["type"]))
        cx, cy = r["x"] + r["w"] / 2, r["y"] + r["d"] / 2
        if r["type"] == "corridor":
            prect("CORRIDOR", r["x"], r["y"], r["w"], r["d"], True)
            BT("CORRIDOR", cx, cy, "PASSAGE", .5, 90)
            continue
        prect("ROOM_BOUNDARIES", r["x"], r["y"], r["w"], r["d"], True)
        if r["type"] != "open":
            P.append(("H", "UI", r["x"] + ox, r["y"] + oy, r["w"], r["d"], r["type"], r["name"]))
        size = f"{ftin(r['w'])} X {ftin(r['d'])}"
        h = min(.6, r["w"] / max(9, len(r["name"]) * .85))
        if r["type"]=="stairs":
            from stairways import draw
            draw(r,fl,B,BT)
        elif r["type"] in ("dining", "hall") and r["d"] < 10:
            BT("ROOM_LABELS", cx, r["y"] + r["d"] - .55, f"{r['name'].upper()}  {size}", min(.45, h))
        else:
            ly = cy + (r["d"] * .3 if r["type"] in ("living", "dining", "hall") else 0)
            BT("ROOM_LABELS", cx, ly + .35, r["name"].upper(), h)
            BT("ROOM_LABELS", cx, ly - .45, size, .45)
    # doors (leaf with thickness and swing arc), openings, windows
    for d in fl["doors"]:
        a, s, w, k = d["at"], d["s"], d["w"], d["into"]
        if not d["swing"]:
            B("OPENINGS", *((a, s, a, s + w) if d["v"] else (s, a, s + w, a)))
            continue
        t = .12
        leaf = [(a, s), (a + k * w, s), (a + k * w, s + t), (a, s + t)] if d["v"] else \
               [(s, a), (s, a + k * w), (s + t, a + k * w), (s + t, a)]
        PY("DOORS", [(x + ox, y + oy) for x, y in leaf])
        hinge = (a, s) if d["v"] else (s, a)
        start = (0 if k > 0 else 90) if d["v"] else (0 if k > 0 else 270)
        P.append(("A", "DOORS", hinge[0] + ox, hinge[1] + oy, w, start, start + 90))
        BT("DOORS", *((a + k * w * .55, s + w * .6) if d["v"] else (s + w * .6, a + k * w * .55)), d["tag"], .4)
    for n in fl["windows"]:
        for off in (-.375, 0, .375):
            a = n["at"] + off
            B("WINDOWS", *((a, n["s"], a, n["s"] + n["w"]) if n["v"] else (n["s"], a, n["s"] + n["w"], a)))
        inner = 1.1 if (n["at"] < (W if n["v"] else D) / 2) else -1.1
        BT("WINDOWS", *((n["at"] + inner, n["s"] + n["w"] / 2) if n["v"] else (n["s"] + n["w"] / 2, n["at"] + inner)), n["tag"], .35)

    # furniture symbols drawn in a local frame: u along the back wall, v away from it
    for f in fl["furniture"]:
        x, y, w, d, back = f["x"], f["y"], f["w"], f["d"], f["back"]
        if back == "N":
            Lu, Dv, m = w, d, lambda u, v: (x + u, y + d - v)
        elif back == "S":
            Lu, Dv, m = w, d, lambda u, v: (x + u, y + v)
        elif back == "W":
            Lu, Dv, m = d, w, lambda u, v: (x + v, y + u)
        else:
            Lu, Dv, m = d, w, lambda u, v: (x + w - v, y + u)
        ll = lambda u1, v1, u2, v2: B("FURNITURE", *m(u1, v1), *m(u2, v2))
        lr = lambda u, v, a, b: PY("FURNITURE", [(m(p, q)[0] + ox, m(p, q)[1] + oy) for p, q in ((u, v), (u + a, v), (u + a, v + b), (u, v + b))])
        lc = lambda u, v, r: C("FURNITURE", m(u, v)[0] + ox, m(u, v)[1] + oy, r)
        le = lambda u, v, rx, ry: ell(lambda p, q, r2, t: ll(p, q, r2, t), u, v, rx, ry)
        n = f["name"]
        lr(0, 0, Lu, Dv)
        if n == "Bed":
            for u in (.3, Lu / 2 + .15):
                lr(u, .2, Lu / 2 - .45, 1)
            ll(0, 2.8, Lu, 2.8)
        elif n == "Wardrobe":
            ll(0, 0, Lu, Dv), ll(Lu, 0, 0, Dv)
        elif n == "Sofa":
            lr(0, 0, Lu, .8), lr(0, 0, .7, Dv), lr(Lu - .7, 0, .7, Dv)
            for i in (1, 2):
                ll(.7 + i * (Lu - 1.4) / 3, .8, .7 + i * (Lu - 1.4) / 3, Dv)
        elif n == "Side table":
            lc(Lu / 2, Dv / 2, .35)
        elif n == "TV unit":
            lr(.3, .3, Lu - .6, .4)
        elif n == "Coffee table":
            lr(.25, .25, Lu - .5, Dv - .5)
        elif n == "Dining table":
            lr(1, 1, Lu - 2, Dv - 2)
            for i in (0, 1):
                for v in (.1, Dv - .9):
                    lr(1.2 + i * 2.1, v, 1.2, .8)
            lr(.1, Dv / 2 - .6, .8, 1.2), lr(Lu - .9, Dv / 2 - .6, .8, 1.2)
        elif n == "WC":
            lr(.1, 0, Lu - .2, .7)
            le(Lu / 2, 1.5, .55, .75)
        elif n == "Basin":
            le(Lu / 2, Dv / 2 + .1, Lu * .3, Dv * .3)
            lc(Lu / 2, .25, .1)
        elif n == "Shower":
            ll(0, 0, Lu, Dv), ll(Lu, 0, 0, Dv)
            lc(Lu / 2, Dv / 2, .25)
        elif n == "Counter + sink":
            lr(Lu / 2 - 1, .3, 2, Dv - .6)
            lc(Lu / 2, Dv / 2, .15)
        elif n == "Hob":
            for u in (Lu * .27, Lu * .73):
                for v in (Dv * .3, Dv * .7):
                    lc(u, v, .28)
        elif n == "Fridge":
            ll(0, .5, Lu, .5)
        elif n == "Armchair":
            lr(0, 0, Lu, .6), lr(0, 0, .5, Dv), lr(Lu - .5, 0, .5, Dv)
        elif n == "Dresser":
            ll(Lu / 3, 0, Lu / 3, Dv), ll(2 * Lu / 3, 0, 2 * Lu / 3, Dv)
        elif n in ("Bookshelf", "Shelf"):
            for i in range(1, int(Lu)):
                ll(i, 0, i, Dv)
        elif n in ("Cabinet", "Sideboard", "Console"):
            ll(Lu / 2, 0, Lu / 2, Dv)
        elif n == "Plant":
            lc(Lu / 2, Dv / 2, .45), lc(Lu / 2, Dv / 2, .2)
        elif n == "Washing machine":
            lc(Lu / 2, Dv / 2, .8)
        elif n == "Sink":
            le(Lu / 2, Dv / 2, Lu * .3, Dv * .3)
        elif n in ("Desk", "Study table"):
            lr(Lu / 2 - .6, Dv * .55, 1.2, .8)
        elif n == "Mandir":
            lr(.3, .3, Lu - .6, Dv - .6)

    # site: porch, compound wall and gate, path, parking, garden (ground floor only)
    if fl["level"] == 0:
        e = next((d for d in fl["doors"] if d.get("entry")), None)
        ex0, ex1 = ox + e["s"] - .5, ox + e["s"] + e["w"] + .5
        exm = (ex0 + ex1) / 2
        top, bot = oy + e["at"] - .3, max(.3, oy + e["at"] - 3.5)
        prect("SITE", ex0, bot, ex1 - ex0, top - bot)
        for i in (1, 2, 3):
            L("SITE", ex0, bot + (top - bot) * i / 4, ex1, bot + (top - bot) * i / 4)
        T("SITE", exm, bot - .9 if oy > 6 or court else -.6, "PORCH", .4)
        g0, g1 = max(1.5, exm - 4.5), min(PW - 1.5, exm + 4.5)
        for seg in (((.4, .4, g0, .4), (g1, .4, PW - .4, .4), (PW - .4, .4, PW - .4, PL - .4),
                    (PW - .4, PL - .4, .4, PL - .4), (.4, PL - .4, .4, .4), (g0, .4, g0, 1.4), (g1, .4, g1, 1.4)) if rect else ()):
            L("SITE", *seg)
        T("SITE", (g0 + g1) / 2, -1.6, "MAIN GATE", .4)
        if oy > 6:
            L("SITE", ex0, 1.6, ex0, bot), L("SITE", ex1, 1.6, ex1, bot)
        if spec.get("parking") and oy >= 12:
            cxp = PW - 12 if exm < PW / 2 else 3
            prect("PARKING", cxp, 1.8, 9, 15)
            prect("PARKING", cxp + 1.4, 2.6, 6.2, 13)
            for yy in (10.8, 12.2):
                L("PARKING", cxp + 2, yy, cxp + 6.4, yy)
            L("PARKING", cxp + 2, 4.2, cxp + 6.4, 4.2)
            for wx in (cxp + 1.1, cxp + 7.1):
                for wy in (4.2, 11.6):
                    prect("PARKING", wx, wy, .8, 2)
            T("PARKING", cxp + 4.5, 7.5, "CAR PARKING 9'-0\" X 15'-0\"", .45, 90)
        if spec.get("garden") and PL - (oy + D) >= 4:
            gy0, gy1 = oy + D + .8, PL - .8
            for i in range(max(1, int((PW - 4) // 4))):
                cyg = (gy0 + gy1) / 2 + (.5 if i % 2 else -.5)
                C("LANDSCAPE", 3.5 + i * 4, cyg, 1.0 + (i % 3) * .25)
                C("LANDSCAPE", 3.5 + i * 4, cyg, .2)
            T("LANDSCAPE", PW / 2, gy1 - .2, "GARDEN", .5)

    # dimension chains on all four sides, plus overall plot dimensions
    def dim(x1, y1, x2, y2, label):
        L("DIMENSIONS", x1, y1, x2, y2)
        for x, y in ((x1, y1), (x2, y2)):
            L("DIMENSIONS", x - .3, y - .3, x + .3, y + .3)
        vert = abs(x1 - x2) < .01
        T("DIMENSIONS", (x1 + x2) / 2 - .5 * vert, (y1 + y2) / 2 + .4 * (not vert), label, .5, 90 if vert else 0)
    def pts(sel, lo, hi):
        return sorted({round(v, 3) for r in fl["rooms"] if sel(r) for v in (r[lo], r[lo] + r[hi])})
    for sel, lo, hi, vert, pos, edge in ((lambda r: r["y"] < .01, "x", "w", False, -3, oy - .3),
                                         (lambda r: r["y"] + r["d"] > D - .01, "x", "w", False, PL + 3, oy + D + .3),
                                         (lambda r: r["x"] < .01, "y", "d", True, -3, ox - .3),
                                         (lambda r: r["x"] + r["w"] > W - .01, "y", "d", True, PW + 3, ox + W + .3)):
        p = pts(sel, lo, hi)
        for a, b in zip(p, p[1:]):
            dim(*((pos, a + oy, pos, b + oy) if vert else (a + ox, pos, b + ox, pos)), ftin(b - a))
        near = abs(edge - pos) <= 6          # long extension lines across a front yard are replaced by short stubs
        for v in p:
            start = pos + (-.3 if pos < 0 else .3)
            a1, a2 = (edge, start) if near else (start, start + (1.2 if pos < 0 else -1.2))
            L("DIMENSIONS", *((a1, v + oy, a2, v + oy) if vert else (v + ox, a1, v + ox, a2)))
    if rect:
        dim(0, -6, PW, -6, ftin(PW))
        dim(-6, 0, -6, PL, ftin(PL))
        for a, b, c, e2 in ((0, 0, 0, -6.3), (PW, 0, PW, -6.3), (0, 0, -6.3, 0), (0, PL, -6.3, PL)):
            L("DIMENSIONS", a, b, c, e2)
    else:                                   # irregular plot: label every boundary edge along its own direction
        gx, gy = sum(q[0] for q in poly) / 4, sum(q[1] for q in poly) / 4
        for p, q in zip(poly, poly[1:] + poly[:1]):
            ln = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx_, ny_ = -(q[1] - p[1]) / ln, (q[0] - p[0]) / ln
            if (mx - gx) * nx_ + (my - gy) * ny_ < 0:
                nx_, ny_ = -nx_, -ny_
            T("DIMENSIONS", mx + nx_ * 1.4, my + ny_ * 1.4, ftin(ln), .5, ang if -90 < ang <= 90 else ang + 180)

    if fl["level"] == 0:
        cx_ = ox + section_cut(fl)
        L("SITE", cx_, oy - 1.6, cx_, oy + D + 1.6)
        for yy in (oy - 2.4, oy + D + 2.4):
            C("SITE", cx_, yy, .55)
            T("SITE", cx_, yy, "A", .6)

    # north arrow
    nx, ny = PW + 5.5, PL + 3.5
    C("SITE", nx, ny, 1.3)
    L("SITE", nx, ny - 1.3, nx, ny + 1.8), L("SITE", nx, ny + 1.8, nx - .5, ny + .8), L("SITE", nx, ny + 1.8, nx + .5, ny + .8)
    T("SITE", nx, ny + 2.8, "N", .8)

    # tables
    def table(x, ytop, widths, rows, h, size):
        xs = [x]
        for w in widths:
            xs.append(xs[-1] + w)
        for i in range(len(rows) + 1):
            L("TITLE", x, ytop - i * h, xs[-1], ytop - i * h)
        for xx in xs:
            L("TITLE", xx, ytop, xx, ytop - len(rows) * h)
        for i, row in enumerate(rows):
            for j, cell in enumerate(row):
                T("TITLE", xs[j] + .25, ytop - i * h - h / 2, str(cell), size, 0, "l")
    rooms = [r for r in fl["rooms"] if r["type"] != "corridor"]
    rrows = [("NO", "ROOM", "SIZE", "AREA SQ FT")] + [(i + 1, r["name"].upper(), f"{ftin(r['w'])} X {ftin(r['d'])}", round(r["w"] * r["d"]))
                                                      for i, r in enumerate(rooms)]
    count = {}
    for d in fl["doors"]:
        key = (d["tag"], "MAIN DOOR" if d.get("entry") else "OPENING" if not d["swing"] else "DOOR", ftin(d["w"]))
        count[key] = count.get(key, 0) + 1
    for n in fl["windows"]:
        key = (n["tag"], "WINDOW" if n["w"] >= 4 else "VENT WINDOW", ftin(n["w"]))
        count[key] = count.get(key, 0) + 1
    drows = [("TAG", "TYPE", "SIZE", "QTY")] + [(k[0], k[1], k[2], c) for k, c in sorted(count.items())]
    tw = PW * .62
    table(0, -16.5, [tw * .1, tw * .42, tw * .28, tw * .2], rrows, 1.1, .4)
    table(PW * .66, -16.5, [PW * .06, PW * .14, PW * .08, PW * .06], drows, 1.1, .34)
    x0, y0, x1, y1 = bounds(P)
    n = print_scale(x1 - x0 + 2, y1 - y0 + 2)
    table(0, -8, [PW * .17, PW * .33, PW * .17, PW * .33],
          [("PROJECT", "RESIDENTIAL HOUSE", "DRAWING", f"{fl['name'].upper()} PLAN"),
           ("PLOT", f"{ftin(PW)} X {ftin(PL)}" + ("" if rect else " (IRREGULAR)"), "SCALE", f"1:{n} (A3)"),
           ("LAYOUT", f"OPTION {variant + 1}", "SHEET", info.get("sheet", "1/1")),
           ("BUILT-UP", f"{info.get('built', '-')} SQ FT", "COVERAGE", f"{info.get('coverage', '-')} %"),
           ("ROAD SIDE", "SOUTH (ASSUMED)", "DATE", datetime.date.today().isoformat())], 1.4, .5)
    T("TITLE", PW / 2, -7.2, "SIZES ARE TO WALL CENTRELINES. DRAWN TO SCALE IN FEET.", .38)
    x0, y0, x1, y1 = bounds(P)
    prect("TITLE", x0 - 1, y0 - 1, x1 - x0 + 2, y1 - y0 + 2)
    prect("TITLE", x0 - .6, y0 - .6, x1 - x0 + 1.2, y1 - y0 + 1.2)
    return P

def svg(P, s=16, clean=False):
    """clean=True: only walls, openings and furniture on a transparent background (used for the page hero)."""
    if clean:
        P = [p for p in P if p[1] in ("HATCH", "FURNITURE", "STAIRS", "DOORS", "WINDOWS", "OPENINGS") and p[0] != "T"]
    style = dict(STYLE)
    if clean:
        style.update(FURNITURE=("#b4c0d6", .9), WINDOWS=("#0aa5c2", 1.4), DOORS=("#e8710a", 1.2), STAIRS=("#9aaccb", 1))
    x0, y0, x1, y1 = bounds(P)
    x0, y0, x1, y1 = x0 - .5, y0 - .5, x1 + .5, y1 + .5
    X, Y = (lambda x: round((x - x0) * s, 2)), (lambda y: round((y1 - y) * s, 2))
    g = {k: [] for k in LAYERS}
    hits = []
    for p in P:
        kind, layer = p[0], p[1]
        if kind == "H":
            _, _, x, y, w, d, typ, name = p
            hits.append(f'<rect class="hit" x="{X(x)}" y="{Y(y + d)}" width="{w*s:.2f}" height="{d*s:.2f}" fill="transparent" '
                        f'data-type="{typ}" data-name="{name}" data-w="{w:g}" data-d="{d:g}"/>')
            continue
        color, width = style[layer]
        if kind == "L" and color != "none":
            g[layer].append(f'<line x1="{X(p[2])}" y1="{Y(p[3])}" x2="{X(p[4])}" y2="{Y(p[5])}" stroke="{color}" stroke-width="{width}"/>')
        elif kind == "P" and color != "none":
            pts = " ".join(f"{X(a)},{Y(b)}" for a, b in p[2])
            g[layer].append(f'<{"polygon" if p[3] else "polyline"} points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"/>')
        elif kind == "S":
            g[layer].append(f'<rect x="{X(p[2])}" y="{Y(p[5])}" width="{(p[4]-p[2])*s:.2f}" height="{(p[5]-p[3])*s:.2f}" fill="{"#a9bbd8" if clean else "#222"}" shape-rendering="crispEdges"/>')
        elif kind == "R" and p[6] in ("bathroom", "kitchen", "balcony", "pooja", "utility"):
            g[layer].append(f'<rect x="{X(p[2])}" y="{Y(p[3]+p[5])}" width="{p[4]*s:.2f}" height="{p[5]*s:.2f}" fill="url(#tile)"/>')
        elif kind == "C":
            g[layer].append(f'<circle cx="{X(p[2])}" cy="{Y(p[3])}" r="{p[4]*s:.2f}" fill="none" stroke="{color}" stroke-width="{width}"/>')
        elif kind == "A":
            _, _, cx, cy, r, a0, a1 = p
            pt = lambda a: f"{X(cx + r * math.cos(math.radians(a)))} {Y(cy + r * math.sin(math.radians(a)))}"
            g[layer].append(f'<path d="M {pt(a0)} A {r*s} {r*s} 0 0 0 {pt(a1)}" fill="none" stroke="{color}" stroke-width=".8"/>')
        elif kind == "T":
            _, _, x, y, label, h, rot, al = p
            label = label.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
            fill = {"FURNITURE": "#666", "DOORS": "#b23b23", "WINDOWS": "#1565c0", "STAIRS": "#444"}.get(layer, color)
            g[layer].append(f'<text transform="translate({X(x)} {Y(y)}) rotate({-rot})" font-size="{h*s:.1f}" fill="{fill}" '
                            f'text-anchor="{"start" if al == "l" else "middle"}" dominant-baseline="central">{label}</text>')
    tile = ('<defs><pattern id="tile" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 0H8V8" fill="none" '
            'stroke="#b9c7d3" stroke-width=".6"/></pattern></defs>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {(x1-x0)*s:.0f} {(y1-y0)*s:.0f}" font-family="Arial" '
            f'role="img" aria-label="Floor plan">{tile}{"" if clean else '<rect width="100%" height="100%" fill="#fff"/>'}'
            + "".join(f'<g id="{k}">{"".join(v)}</g>' for k, v in g.items()) + ("" if clean else f'<g id="UI">{"".join(hits)}</g>') + "</svg>")

def dxf(P):
    o = []
    add = lambda *pairs: o.extend(f"{pairs[i]}\n{pairs[i+1]}" for i in range(0, len(pairs), 2))
    add(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009", 9, "$INSUNITS", 70, 2, 9, "$LUNITS", 70, 4, 0, "ENDSEC")
    add(0, "SECTION", 2, "TABLES", 0, "TABLE", 2, "LAYER", 70, len(LAYERS))
    for name, color in LAYERS.items():
        add(0, "LAYER", 2, name, 70, 0, 62, color, 6, "CONTINUOUS")
    add(0, "ENDTAB", 0, "ENDSEC", 0, "SECTION", 2, "ENTITIES")
    for p in P:
        if p[0] == "L":
            add(0, "LINE", 8, p[1], 10, p[2], 20, p[3], 11, p[4], 21, p[5])
        elif p[0] == "P":
            add(0, "POLYLINE", 8, p[1], 66, 1, 10, 0, 20, 0, 30, 0, 70, 1 if p[3] else 0)
            for x, y in p[2]:
                add(0, "VERTEX", 8, p[1], 10, x, 20, y, 30, 0)
            add(0, "SEQEND", 8, p[1])
        elif p[0] == "A":
            add(0, "ARC", 8, p[1], 10, p[2], 20, p[3], 40, p[4], 50, p[5] % 360, 51, p[6] % 360)
        elif p[0] == "C":
            add(0, "CIRCLE", 8, p[1], 10, p[2], 20, p[3], 40, p[4])
        elif p[0] == "S":
            add(0, "SOLID", 8, p[1], 10, p[2], 20, p[3], 11, p[4], 21, p[3], 12, p[2], 22, p[5], 13, p[4], 23, p[5])
        elif p[0] == "T":
            add(0, "TEXT", 8, p[1], 10, p[2], 20, p[3], 40, p[5], 1, p[4], 50, p[6], 72, 1 if p[7] == "c" else 0, 73, 2, 11, p[2], 21, p[3])
    add(0, "ENDSEC", 0, "EOF")
    return "\n".join(o) + "\n"
