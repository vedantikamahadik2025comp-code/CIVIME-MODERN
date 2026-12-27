"""Front elevation and cross-section sheets, drawn from the same plan data (feet).
Assumed heights: plinth 1'-6", floor to floor 10'-0", slab 6", parapet 3'-0". Drawings use the same primitives as plans."""
import datetime
from export import bounds, ftin, print_scale, section_cut

FLOOR_H, SLAB, PLINTH, PARAPET = 10.0, .5, 1.5, 3.0

class Sheet:
    def __init__(self):
        self.P = []
    def L(self, l, a, b, c, d):
        self.P.append(("L", l, a, b, c, d))
    def T(self, l, x, y, s, h=.5, rot=0, al="c"):
        self.P.append(("T", l, x, y, s, h, rot, al))
    def poly(self, l, pts, closed=True):
        self.P.append(("P", l, [tuple(q) for q in pts], closed))
    def rect(self, l, x, y, w, h):
        self.poly(l, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
    def solid(self, x0, y0, x1, y1):
        self.P.append(("S", "HATCH", x0, y0, x1, y1))
    def vdim(self, x, y0, y1, label, tick=.3):
        self.L("DIMENSIONS", x, y0, x, y1)
        for y in (y0, y1):
            self.L("DIMENSIONS", x - tick, y - tick, x + tick, y + tick)
        self.T("DIMENSIONS", x - .6, (y0 + y1) / 2, label, .5, 90)
    def hdim(self, y, x0, x1, label, tick=.3):
        self.L("DIMENSIONS", x0, y, x1, y)
        for x in (x0, x1):
            self.L("DIMENSIONS", x - tick, y - tick, x + tick, y + tick)
        self.T("DIMENSIONS", (x0 + x1) / 2, y + .55, label, .5)
    def level(self, x, y, label):
        self.poly("DIMENSIONS", [(x, y), (x - .4, y + .6), (x + .4, y + .6)])
        self.L("DIMENSIONS", x - 1.2, y, x + 1.2, y)
        self.T("DIMENSIONS", x + 1.6, y + .35, label, .42, 0, "l")

def frame(sh, title, spec, variant, sheet):
    """Title block and border, same look as the plan sheets."""
    P = sh.P
    x0, y0, x1, y1 = bounds(P)
    tw = max(30, x1 - x0)
    n = print_scale(max(tw, x1 - x0) + 2, (y1 - y0) + 8.5)
    cx = (x0 + x1) / 2
    left, ytop, h = cx - tw / 2, y0 - 2, 1.4
    widths = [tw * .17, tw * .33, tw * .17, tw * .33]
    rows = [("PROJECT", "RESIDENTIAL HOUSE", "DRAWING", title),
            ("SCALE", f"1:{n} (A3)", "SHEET", sheet),
            ("LAYOUT", f"OPTION {variant + 1}", "DATE", datetime.date.today().isoformat())]
    xs = [left]
    for w in widths:
        xs.append(xs[-1] + w)
    for i in range(len(rows) + 1):
        sh.L("TITLE", left, ytop - i * h, xs[-1], ytop - i * h)
    for x in xs:
        sh.L("TITLE", x, ytop, x, ytop - len(rows) * h)
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            sh.T("TITLE", xs[j] + .25, ytop - i * h - h / 2, cell, .5, 0, "l")
    sh.T("TITLE", cx, ytop + .8, title, .9)
    x0, y0, x1, y1 = bounds(P)
    sh.poly("TITLE", [(x0 - 1, y0 - 1), (x1 + 1, y0 - 1), (x1 + 1, y1 + 1), (x0 - 1, y1 + 1)])
    sh.poly("TITLE", [(x0 - .6, y0 - .6), (x1 + .6, y0 - .6), (x1 + .6, y1 + .6), (x0 - .6, y1 + .6)])
    return P

def elevation(floors, spec, variant=0, sheet="1/1"):
    f0, n = floors[0], len(floors)
    sh = Sheet()
    ox, W, poly = f0["ox"], f0["W"], f0["poly"]
    PW = max(q[0] for q in poly)
    top = PLINTH + n * FLOOR_H
    sh.L("SITE", -3, 0, PW + 3, 0)
    for x in range(-3, int(PW) + 3, 2):
        sh.L("SITE", x, 0, x - .8, -.8)
    sh.rect("WALLS", ox, 0, W, PLINTH)
    for i in range(n):
        base = PLINTH + i * FLOOR_H
        sh.rect("WALLS", ox, base, W, FLOOR_H)
        sh.solid(ox, base + FLOOR_H - SLAB, ox + W, base + FLOOR_H)
    sh.rect("WALLS", ox, top, W, PARAPET)
    sh.L("WALLS", ox - .3, top + PARAPET, ox + W + .3, top + PARAPET)
    for i, f in enumerate(floors):
        base = PLINTH + i * FLOOR_H
        for w in f["windows"]:
            if not w["v"] and (w["at"] == 0 or w.get("glass")):                      # windows on the road-side wall
                x = ox + w["s"]
                sill, ht = (3, 4) if w["w"] >= 4 else (5, 2)
                if w.get("glass"):sill,ht=1,6
                sh.rect("WINDOWS", x, base + sill, w["w"], ht)
                sh.L("WINDOWS", x + w["w"] / 2, base + sill, x + w["w"] / 2, base + sill + ht)
                sh.L("WINDOWS", x - .2, base + sill - .15, x + w["w"] + .2, base + sill - .15)
                sh.T("WINDOWS", x + w["w"] / 2, base + sill + ht + .5, w["tag"], .4)
        for d in f["doors"]:
            if d.get("entry"):
                x = ox + d["s"]
                sh.rect("DOORS", x, PLINTH, d["w"], 7)
                sh.L("DOORS", x + d["w"] / 2, PLINTH, x + d["w"] / 2, PLINTH + 7)
                sh.rect("DOORS", x + .3, PLINTH + 4.2, d["w"] / 2 - .5, 2.4)
                sh.rect("DOORS", x + d["w"] / 2 + .2, PLINTH + 4.2, d["w"] / 2 - .5, 2.4)
                sh.rect("SITE", x - 1, 0, d["w"] + 2, .5)
                sh.rect("SITE", x - .5, .5, d["w"] + 1, .5)
                sh.rect("SITE", x - .2, 1.0, d["w"] + .4, .5)
                sh.T("DOORS", x + d["w"] / 2, PLINTH + 7.6, d["tag"], .4)
    marks = [("GROUND LEVEL", 0), ("PLINTH", PLINTH)] + [(f"FLOOR {i + 1} SLAB", PLINTH + (i + 1) * FLOOR_H) for i in range(n)] \
            + [("PARAPET TOP", top + PARAPET)]
    for label, z in marks:
        sh.level(ox - 7, z, f"{label} +{ftin(z)}")
    rx = ox + W + 3
    zs = [0, PLINTH] + [PLINTH + (i + 1) * FLOOR_H for i in range(n)] + [top + PARAPET]
    names = ["PLINTH"] + [f"FLOOR {i + 1}" for i in range(n)] + ["PARAPET"]
    for a, b, nm in zip(zs, zs[1:], names):
        sh.vdim(rx, a, b, ftin(b - a))
    sh.vdim(rx + 3.5, 0, top + PARAPET, ftin(top + PARAPET))
    sh.hdim(-3, ox, ox + W, ftin(W))
    sh.hdim(-5.5, 0, PW, ftin(PW))
    return frame(sh, "FRONT ELEVATION (ROAD SIDE)", spec, variant, sheet)

def section(floors, spec, variant=0, sheet="1/1"):
    f0, n = floors[0], len(floors)
    D = f0["D"]
    sh = Sheet()
    cut = section_cut(f0)
    top = PLINTH + n * FLOOR_H
    sh.L("SITE", -3, 0, D + 3, 0)
    for x in range(-3, int(D) + 3, 2):
        sh.L("SITE", x, 0, x - .8, -.8)
    # foundations under every wall crossed on the ground floor
    ys = sorted({round(v, 3) for r in f0["rooms"] if r["x"] < cut < r["x"] + r["w"] for v in (r["y"], r["y"] + r["d"])})
    for y in ys:
        sh.rect("WALLS", y - 1.25, -2.5, 2.5, 2.5)
        sh.L("WALLS", y - 1.25, -2.5, y + 1.25, 0)
    sh.solid(min(ys)-.375, PLINTH - .5, D + .375, PLINTH)                 # ground floor slab
    for i, f in enumerate(floors):
        base = PLINTH + i * FLOOR_H
        start=min(r["y"] for r in f["rooms"] if r["x"]<cut<r["x"]+r["w"])
        sh.solid(start-.375, base + FLOOR_H - SLAB, D + .375, base + FLOOR_H)
        walls = sorted({round(v, 3) for r in f["rooms"] if r["x"] < cut < r["x"] + r["w"] for v in (r["y"], r["y"] + r["d"])})
        for y in walls:
            t = .75 if y < .01 or abs(y - D) < .01 else .375
            gap = any((not d["v"]) and abs(d["at"] - y) < .01 and d["s"] < cut < d["s"] + d["w"] for d in f["doors"])
            lo = base + 7 if gap else (0 if i == 0 else base)
            sh.solid(y - t / 2, lo, y + t / 2, base + FLOOR_H - SLAB)
        for r in f["rooms"]:
            if r["x"] < cut < r["x"] + r["w"] and r["type"] != "open":
                yc, h = r["y"] + r["d"] / 2, min(.5, r["d"] / (max(len(r["name"]), 8) * .62))
                if r['type']=='stairs':
                    from stairways import TYPES
                    sh.T("ROOM_LABELS",yc,base+8.85,TYPES[r.get('staircase','return')].upper(),.42)
                    continue
                sh.T("ROOM_LABELS", yc, base + 5.2, r["name"].upper(), h)
                sh.T("ROOM_LABELS", yc, base + 4.4, f"CLEAR HT {ftin(FLOOR_H - SLAB)}", .4)
        stair = next((r for r in f["rooms"] if r["type"] == "stairs"), None)
        if stair and i < n-1:
            from stairways import section as stairs_section
            stairs_section(sh,stair,base)
    sh.solid(start-.375, top, start+.375, top + PARAPET)
    sh.solid(D - .375, top, D + .375, top + PARAPET)
    marks = [("GROUND LEVEL", 0), ("PLINTH", PLINTH)] + [(f"FLOOR {i + 1} SLAB", PLINTH + (i + 1) * FLOOR_H) for i in range(n)]
    for label, z in marks:
        sh.level(-7, z, f"{label} +{ftin(z)}")
    rx = D + 3
    zs = [0, PLINTH] + [PLINTH + (i + 1) * FLOOR_H for i in range(n)] + [top + PARAPET]
    for a, b in zip(zs, zs[1:]):
        sh.vdim(rx, a, b, ftin(b - a))
    for a, b in zip(ys, ys[1:]):
        sh.hdim(-5.5, a, b, ftin(b - a))
    sh.hdim(-8, 0, D, ftin(D))
    sh.T("SITE", -4, top + PARAPET + 1.5, "FRONT (ROAD SIDE)", .5, 0, "l")
    sh.T("SITE", D - 4, top + PARAPET + 1.5, "REAR", .5, 0, "l")
    return frame(sh, "SECTION A-A (LOOKING WEST)", spec, variant, sheet)
