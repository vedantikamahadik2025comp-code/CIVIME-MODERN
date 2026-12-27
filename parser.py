"""Prompt (and optional form values) -> design spec. Only values mentioned override the previous spec."""
import json, math, os, re, urllib.request

ROOMS = {"master bedroom": "master", "bedroom": "bedroom", "bathroom": "bathroom", "living room": "living",
         "dining room": "dining", "dining": "dining", "kitchen": "kitchen", "study room": "study", "study": "study",
         "pooja room": "pooja", "pooja": "pooja", "balcony": "balcony", "hall": "living", "toilet": "bathroom"}
NUM = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
N = r"(\d+(?:\.\d+)?)"
UNIT = r"\s*(?:ft|feet|')?\s*"
SIZE = N + UNIT + r"(?:x|×|by)\s*" + N + r"(?:\s*(?:ft|feet|'))?"
ROOM = "(" + "|".join(sorted(ROOMS, key=len, reverse=True)) + ")"
M2FT, SQM2SQFT = 3.28084, 10.7639
FLAGS = (("parking", ("parking", "car park", "garage")), ("garden", ("garden", "lawn", "landscap")), ("vastu", ("vastu",)))
DEFAULT = {"floors": 1, "bedrooms": 2, "bathrooms": 1, "kitchen": 1, "living": 1, "dining": 0, "study": 0, "pooja": 0,
           "balcony": 0, "parking": 0, "garden": 0, "vastu": 0, "rate": 0, "notes": [], "sizes": {},
           "setbacks": {"front": 2, "rear": 2, "side": 1}}
FORM_FIELDS = ("floors", "bedrooms", "bathrooms", "kitchen", "dining", "study", "pooja", "balcony", "parking",
               "garden", "vastu", "rate")

def to_feet(t):
    """Rewrite metres and square metres as feet so one set of patterns handles everything."""
    t = re.sub(N + r"\s*(?:sq\.?\s*m(?:eters?|etres?)?|sqm|square\s+met(?:er|re)s?)\b",
               lambda m: f"{float(m[1]) * SQM2SQFT:.0f} sqft", t)
    t = re.sub(N + r"\s*(?:sq\.?\s*ft|sqft|sft|square\s+feet)\b", lambda m: f"{float(m[1]):.0f} sqft", t)
    t = re.sub(N + r"\s*(?:x|×|by)\s*" + N + r"\s*(?:m|meters?|metres?)\b",
               lambda m: f"{float(m[1]) * M2FT:.2f} x {float(m[2]) * M2FT:.2f} ft", t)
    return re.sub(N + r"\s*(?:m|meters?|metres?)\b", lambda m: f"{float(m[1]) * M2FT:.2f} ft", t)

def rules(text, prev):
    t = to_feet(text.lower().replace("-", " "))
    out, sizes = {}, {}
    for pat, si, ri in ((SIZE + r"\s+" + ROOM, (1, 2), 3), (ROOM + r"\s*(?:of|is|:|to)?\s*" + SIZE, (2, 3), 1)):
        for m in list(re.finditer(pat, t)):
            sizes[ROOMS[m[ri]]] = [round(float(m[si[0]]), 2), round(float(m[si[1]]), 2)]
            t = t.replace(m[0], " " + m[ri] + " ")
    m = re.search(SIZE, t) or re.search(N + UNIT + r"wide\D{0,12}?" + N + UNIT + "long", t) \
        or re.search(r"width\D{0,6}" + N + r"\D{0,16}?length\D{0,6}" + N, t)
    out["notes"] = []
    if m:
        out["width"], out["length"] = round(float(m[1]), 1), round(float(m[2]), 1)
    elif a := re.search(N + r"\s*sqft", t):
        area = float(a[1])
        w = max(10, round(math.sqrt(area * .75) * 2) / 2)
        out["width"], out["length"] = w, round(area / w * 2) / 2
        out["notes"].append(f"Plot size {w:g} x {out['length']:g} ft was assumed from {area:g} sq ft (3:4 shape). "
                            "Give the real width and length to change it.")
    word = r"(\d+|" + "|".join(NUM) + ")"
    if m := re.search(r"(\d+)\s*bhk", t):
        out.update(bedrooms=int(m[1]), living=1, kitchen=1)
    if m := re.search(word + r"\s*(?:floors?|storey|story)\b", t):
        out["floors"] = NUM.get(m[1]) or int(m[1])
    elif re.search(r"g\s*\+\s*2|second floor|2nd floor|second and third", t):
        out["floors"] = 3
    elif re.search(r"g\s*\+\s*1|ground and first|first floor|1st floor|duplex", t):
        out["floors"] = 2
    for name, key in ROOMS.items():
        field = {"bedroom": "bedrooms", "master": "bedrooms", "bathroom": "bathrooms"}.get(key, key)
        if re.search(rf"\b(no|remove|without)\s+(the\s+|a\s+)?{name}", t):
            out[field] = max(0, prev.get(field, 1) - 1) if field.endswith("s") else 0
        elif re.search(rf"\b(add|extra)\s+(a\s+|one\s+|another\s+)?{name}|\banother {name}", t):
            out[field] = prev.get(field, 0) + 1
        elif m := re.search(rf"\b{word}\s+{name}", t):
            count = NUM.get(m[1]) or int(m[1])
            if key != "master":
                out[field] = count
        elif name in t and not field.endswith("s"):
            out[field] = 1
    for field, words in FLAGS:
        if any(w in t for w in words):
            neg = re.search(r"\b(?:no|without|remove)\s+(?:a\s+|the\s+)?(?:" + "|".join(words) + ")", t)
            out[field] = 0 if neg else 1
    if m := re.search(r"rear(?:\s+width)?\D{0,6}" + N + r"(?!\s*(?:bed|bath|room))", t):
        out["rear_width"] = float(m[1])
    if m := re.search(r"right(?:\s+side)?(?:\s+length)?\D{0,6}" + N, t):
        out["length_right"] = float(m[1])
    if m := re.search(r"(?:rate|cost|price)\D{0,15}?(\d[\d,]*)\s*(?:per|/|a)\s*(?:sq|sft)", t):
        out["rate"] = float(m[1].replace(",", ""))
    if sizes:
        out["sizes"] = sizes
    out["unsupported"] = [w for w in ("utility",) if w in t]
    return out

def ollama(text):
    prompt = ("Return JSON with ONLY the values the user states. Keys: width, length (plot, feet), floors, "
              "bedrooms, bathrooms, kitchen, living, dining, study, pooja, balcony (counts).\nUser: " + text)
    body = json.dumps({"model": os.getenv("OLLAMA_MODEL", "qwen2.5:7b"), "prompt": prompt,
                       "stream": False, "format": "json", "options": {"temperature": 0}}).encode()
    url = os.getenv("OLLAMA_HOST", "http://localhost:11434") + "/api/generate"
    with urllib.request.urlopen(urllib.request.Request(url, body, {"Content-Type": "application/json"}),
                                timeout=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))) as r:
        data = json.loads(json.load(r)["response"])
    return {k: v for k, v in data.items() if k in (*FORM_FIELDS, "width", "length") and isinstance(v, (int, float))
            and not isinstance(v, bool) and 0 <= v <= 1000}

def from_form(form):
    """Form values the person actually changed; they win over the typed text."""
    out = {}
    try:
        k = M2FT if form.get("unit") == "m" else 1
        for f in ("width", "length"):
            if form.get(f) not in (None, ""):
                out[f] = round(float(form[f]) * k, 1)
        for f in ("rear_width", "length_right"):
            if form.get(f) not in (None, ""):
                out[f] = round(float(form[f]) * k, 1)
        for f in FORM_FIELDS:
            if form.get(f) not in (None, ""):
                out[f] = float(form[f]) if f == "rate" else int(float(form[f]))
    except (TypeError, ValueError):
        raise ValueError("A form field has a value that is not a number.")
    return out

def understand(text, previous=None, use_ai=True, form=None):
    spec = {**DEFAULT, **(previous or {})}
    text = text or ""
    found = rules(text, spec) if text.strip() else {"notes": [], "unsupported": []}
    source = "rules only" if text.strip() else "form"
    if use_ai and text.strip():
        try:
            found = {**ollama(text), **found}  # explicit text matches win over the model
            source = "Qwen + rules"
        except Exception:
            source = "rules only (Ollama unavailable)"
    found.update(from_form(form or {}))
    layout=(form or {}).get("layout",spec.get("layout","classic"))
    if layout not in ("classic","suite","gallery","villa","poolcourt","gardenwing","axis","sky","cedar","terra"):
        raise ValueError("Choose a listed layout.")
    from stairways import selection
    found["staircase"]=selection(text,form or {},spec)
    found.update(layout=layout, ranked=bool((form or {}).get("ranked",spec.get("ranked",False))))
    spec["sizes"] = {**spec["sizes"], **found.pop("sizes", {})}
    spec.update(found, source=source)
    if not spec.get("width") or not spec.get("length") or spec["width"] <= 0 or spec["length"] <= 0:
        raise ValueError("Give a plot size greater than zero, for example 30x40, or fill in width and length.")
    for f in ("rear_width", "length_right"):
        if spec.get(f) is not None and not 5 <= spec[f] <= 3 * max(spec["width"], spec["length"]):
            raise ValueError("The rear width or right-side length looks wrong. Check the numbers (feet unless you chose metres).")
    if spec["floors"] not in (1, 2, 3):
        raise ValueError("Only 1, 2 or 3 floors are supported.")
    spec["setbacks"] = {"front": 17 if spec["parking"] else 2, "rear": 8 if spec["garden"] else 2, "side": 1}
    return spec
