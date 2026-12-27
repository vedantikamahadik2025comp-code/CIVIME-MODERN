"""Run: python app.py   then open http://127.0.0.1:8000"""
import io, json, re, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from elevation import elevation, section
from viewer import model, viewer
from engine import build_one, design, summary
from export import dxf, primitives, svg
from parser import understand
from pdfout import pdf

def friendly(w):
    """Plain-language version of an engine warning, with what to do about it."""
    if m := re.match(r"(.+): no clear space for (.+)\.", w):
        return f"{m[1]} is too small or too crowded for a {m[2]}. Make the room bigger, or regenerate for another arrangement."
    if w.startswith(("Reading room has no window", "Media room has no window")):
        return w.split(" has")[0] + " is in the interior core without an exterior window. Review daylight and ventilation." 
    if m := re.match(r"(.+) has no window \(no outside wall\)\.", w):
        return f"{m[1]} has no outside wall, so no window. Regenerate to try a position on an outer wall."
    if m := re.match(r"Added to use the remaining space: (.+)\.", w):
        return f"To avoid empty space the planner added: {m[1]}. Click the room to change it."
    if m := re.match(r"(.+) is not drawn yet\.", w):
        return f"{m[1]} is not supported yet, so it was left out."
    return w

def drawings(floors, spec, used, summ):
    """(name, primitives) for every floor plan, then the front elevation and the section."""
    total = len(floors) + 2
    out = [(f["name"], primitives(f, spec, used, dict(built=summ["floors"][i]["built_up"], coverage=summ["coverage"],
                                                      sheet=f"{i + 1}/{total}"))) for i, f in enumerate(floors)]
    out.append(("Front elevation", elevation(floors, spec, used, f"{len(floors) + 1}/{total}")))
    out.append(("Section A-A", section(floors, spec, used, f"{total}/{total}")))
    return out

def preview(spec, used, sig, avoid, lock_next):
    """Clean thumbnail of the layout Regenerate will show next (same avoid list and lock choice)."""
    try:
        nf, nv, _, _ = design(spec, used + 1, set(avoid) | {sig}, used if lock_next else None)
        return svg(primitives(nf[0], spec, nv), clean=True)
    except ValueError:
        return None

def generate(prompt, previous=None, use_ai=True, variant=0, regenerate=False, avoid=(), form=None, lock=None, lock_next=False, restore=False):
    spec = previous if (regenerate and previous) else understand(prompt, previous, use_ai, form)
    if restore:
        from engine import signature
        floors=build_one(spec,variant,lock)
        used,sig,repeat=variant,signature(floors),False
    else:
        floors, used, sig, repeat = design(spec, variant, set(avoid), lock)
    summ = summary(floors, spec)
    if spec.get("ranked"):
        from ranking import rating
        summ["ml_score"]=round(rating(floors),1)
    pages = drawings(floors, spec, used, summ)
    pack = lambda name, p, warn=(): dict(name=name, svg=svg(p), dxf=dxf(p), warnings=[friendly(w) for w in warn])
    n = len(floors)
    return dict(model=model(floors), spec=spec, floors=[pack(nm, p, f["warnings"]) for (nm, p), f in zip(pages[:n], floors)],
                extras=[pack(nm, p) for nm, p in pages[n:]], hero=svg(pages[0][1], clean=True),
                preview=preview(spec, used, sig, avoid, lock_next), variant=used, signature=sig, repeat=repeat,
                summary=summ, lock=lock)

def export(spec, variant, lock, kind):
    """Rebuild the exact plan and return (bytes, mime, filename)."""
    floors = build_one(spec, variant, lock)
    summ = summary(floors, spec)
    named = drawings(floors, spec, variant, summ)
    pages = [p for _, p in named]
    if kind == "pdf":
        return pdf(pages), "application/pdf", "civime_plans.pdf"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nm, p in named:
            name = nm.replace(" ", "_")
            z.writestr(name + ".svg", svg(p))
            z.writestr(name + ".dxf", dxf(p))
        z.writestr("CIVIME-3D.html", viewer(model(floors)))
        z.writestr("civime_plans.pdf", pdf(pages))
        lines = [f"Plot {spec['width']:g} x {spec['length']:g} ft, layout option {variant + 1}",
                 f"Total built-up area: {summ['total_built_up']} sq ft, plot coverage {summ['coverage']}%"]
        for f in summ["floors"]:
            lines += ["", f"{f['name']} - built-up {f['built_up']} sq ft"] + [f"  {r['name']}: {r['size']} ft, {r['area']} sq ft" for r in f["rooms"]]
        z.writestr("summary.txt", "\n".join(lines) + "\n")
    return buf.getvalue(), "application/zip", "civime_plans.zip"

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json", name=None):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + ("" if isinstance(body, bytes) else "; charset=utf-8"))
        if name:
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/viewer":
            return self.reply(200, viewer([]), "text/html")
        self.reply(200, Path(__file__).with_name("index.html").read_text("utf-8"), "text/html")

    def do_POST(self):
        if self.path not in ("/api/design", "/api/export") or "application/json" not in self.headers.get("Content-Type", ""):
            return self.reply(404, '{"error": "Not found"}')
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 40000:
                raise ValueError("Request is too long.")
            d = json.loads(self.rfile.read(n))
            lock = d.get("lock")
            lock = int(lock) if lock is not None else None
            if self.path == "/api/export":
                data, mime, name = export(d["spec"], int(d["variant"]), lock, d.get("kind", "zip"))
                return self.reply(200, data, mime, name)
            self.reply(200, json.dumps(generate(d.get("prompt", ""), d.get("previous"), True, int(d.get("variant", 0)),
                                                bool(d.get("regenerate")), d.get("avoid", []), d.get("form"), lock,
                                                bool(d.get("lock_next")), bool(d.get("restore")))))
        except (ValueError, KeyError) as e:
            self.reply(422, json.dumps({"error": str(e) if isinstance(e, ValueError) else "Missing field: " + str(e)}))
        except Exception as e:
            print("error:", repr(e))
            self.reply(500, '{"error": "Generation failed. See the server window."}')

if __name__ == "__main__":
    print("CIVIME running at http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
