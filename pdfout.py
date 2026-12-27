"""Drawing primitives -> multi-page PDF 1.4 (A3 portrait, one sheet per page, vector, Helvetica). No dependencies."""
import math
from export import STYLE, bounds

PW, PH, MARGIN = 842, 1191, 28          # A3 portrait in points

def _rgb(h):
    h = h.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return " ".join(f"{int(h[i:i + 2], 16) / 255:.3f}" for i in (0, 2, 4))

def _esc(s):
    s = s.encode("latin-1", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

def _page(P):
    """Content stream for one sheet, scaled to fit the page."""
    x0, y0, x1, y1 = bounds([p for p in P if p[0] not in "HR"])
    k = min((PW - 2 * MARGIN) / (x1 - x0), (PH - 2 * MARGIN) / (y1 - y0))
    ox = (PW - (x1 - x0) * k) / 2
    oy = (PH - (y1 - y0) * k) / 2
    X, Y = (lambda x: (x - x0) * k + ox), (lambda y: (y - y0) * k + oy)
    o = []
    for p in P:
        kind, layer = p[0], p[1]
        if kind in "HR" or layer not in STYLE:
            continue
        color, width = STYLE[layer]
        if kind in "LPCA" and color == "none":
            continue
        if kind == "T" and color == "none":
            continue
        stroke = f"{_rgb(color) if color != 'none' else '0 0 0'} RG {max(width, .4) * .55:.2f} w"
        if kind == "L":
            o.append(f"{stroke} {X(p[2]):.2f} {Y(p[3]):.2f} m {X(p[4]):.2f} {Y(p[5]):.2f} l S")
        elif kind == "P" and p[2]:
            pts = [f"{X(a):.2f} {Y(b):.2f}" for a, b in p[2]]
            o.append(f"{stroke} {pts[0]} m " + " ".join(q + " l" for q in pts[1:]) + (" h S" if p[3] else " S"))
        elif kind == "S":
            o.append(f"{_rgb('#222')} rg {X(p[2]):.2f} {Y(p[3]):.2f} {(p[4] - p[2]) * k:.2f} {(p[5] - p[3]) * k:.2f} re f")
        elif kind == "C":
            cx, cy, r = X(p[2]), Y(p[3]), p[4] * k
            c = .5523 * r
            o.append(f"{stroke} {cx + r:.2f} {cy:.2f} m "
                     f"{cx + r:.2f} {cy + c:.2f} {cx + c:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c "
                     f"{cx - c:.2f} {cy + r:.2f} {cx - r:.2f} {cy + c:.2f} {cx - r:.2f} {cy:.2f} c "
                     f"{cx - r:.2f} {cy - c:.2f} {cx - c:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c "
                     f"{cx + c:.2f} {cy - r:.2f} {cx + r:.2f} {cy - c:.2f} {cx + r:.2f} {cy:.2f} c S")
        elif kind == "A":
            _, _, cx, cy, r, a0, a1 = p
            n = max(4, int(abs(a1 - a0) / 6))
            pts = [(X(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n))),
                    Y(cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))) for i in range(n + 1)]
            o.append(f"{stroke} {pts[0][0]:.2f} {pts[0][1]:.2f} m " + " ".join(f"{a:.2f} {b:.2f} l" for a, b in pts[1:]) + " S")
        elif kind == "T":
            _, _, x, y, label, h, rot, al = p
            fs = max(h * k, 1.5)
            fill = {"FURNITURE": "#666", "DOORS": "#b23b23", "WINDOWS": "#1565c0", "STAIRS": "#444"}.get(layer, color)
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            w = len(label) * fs * .5
            back = 0 if al == "l" else -w / 2                 # shift along the text direction for centring
            down = -.35 * fs                                  # centre the glyphs on y
            tx = X(x) + back * c - down * s
            ty = Y(y) + back * s + down * c
            o.append(f"BT /F1 {fs:.2f} Tf {_rgb(fill)} rg {c:.4f} {s:.4f} {-s:.4f} {c:.4f} {tx:.2f} {ty:.2f} Tm ({_esc(label)}) Tj ET")
    return "\n".join(o)

def pdf(pages):
    """pages: list of primitive lists -> PDF bytes."""
    objs = {}
    n = len(pages)
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(n))
    objs[1] = "<< /Type /Catalog /Pages 2 0 R >>"
    objs[2] = f"<< /Type /Pages /Kids [{kids}] /Count {n} >>"
    objs[3] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    for i, P in enumerate(pages):
        body = _page(P)
        objs[4 + 2 * i] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PW} {PH}] /Resources << /Font << /F1 3 0 R >> >> "
                           f"/Contents {5 + 2 * i} 0 R >>")
        objs[5 + 2 * i] = f"<< /Length {len(body.encode('latin-1', 'replace'))} >>\nstream\n{body}\nendstream"
    out = bytearray(b"%PDF-1.4\n")
    offs = {}
    for num in sorted(objs):
        offs[num] = len(out)
        out += f"{num} 0 obj\n".encode() + objs[num].encode("latin-1", "replace") + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for num in sorted(objs):
        out += f"{offs[num]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)
