"""CIVIME on Streamlit. Deploy with main file: streamlit_app.py  (needs Python 3.12 or newer)."""
import base64, json

import streamlit as st

import theme
from viewer import viewer
import streamlit.components.v1 as components
from app import export, generate

st.set_page_config(page_title="CIVIME - house plans", page_icon="🏠", layout="wide")
st.markdown(theme.CSS, unsafe_allow_html=True)

DEFAULT_PROMPT = "60x72 plot, 4 bedrooms, 3 bathrooms, 2 floors, living room, kitchen, dining"
ss = st.session_state
for key, val in (("data", None), ("seen", []), ("lock", None)):
    ss.setdefault(key, val)

@st.cache_data(show_spinner="Preparing download...")
def build_export(spec_json, variant, lock, kind):
    return export(json.loads(spec_json), variant, lock, kind)[0]

def img(svg):
    """Inline <img> so the SVG scales to the page width on every Streamlit version."""
    return ('<img style="width:100%;border:1px solid #d3dae6;border-radius:8px" src="data:image/svg+xml;base64,'
            + base64.b64encode(svg.encode()).decode() + '">')

def show_result(out, seen):
    ss.data, ss.seen = out, seen

def draw(prompt="", form=None):
    prev = ss.data["spec"] if ss.data else None
    try:
        out = generate(prompt, prev if prompt.strip() else None, False, 0, False, [], {**(form or {}),"layout":layout,"ranked":ranked,"staircase":staircase})
        show_result(out, [out["signature"]])
    except ValueError as e:
        st.error(str(e))

def regenerate():
    d = ss.data
    try:
        out = generate("", d["spec"], False, d["variant"] + 1, True, ss.seen)
        show_result(out, ss.seen + [out["signature"]] if out["signature"] not in ss.seen else ss.seen)
    except ValueError as e:
        st.error(str(e))

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("CIVIME")
    st.caption("Spaces, composed. Describe a house, get plans, an elevation and a section.")
    styles={"Palm Court · U":"poolcourt","Orchard House · L":"gardenwing","Axis House":"axis","Sky Terrace":"sky","Cedar Loft":"cedar","Terra Villa":"terra","Classic":"classic","Private suite":"suite","Twin galleries":"gallery","Gallery villa + suite":"villa"}
    layout=styles[st.selectbox("Layout family",list(styles))]
    from stairways import TYPES
    staircase=st.selectbox("Staircase · 2 or 3 floors",list(TYPES),format_func=TYPES.get)
    ranked=st.checkbox("Rank layouts with ML",value=True)
    st.caption("Try Palm Court or Orchard House on 60 × 72 ft. Pool and landscaping are outside the cost estimate.")
    mode = st.radio("Input", ["Form", "Describe in words"], horizontal=True)
    form, prompt, too_small = None, "", False
    if mode == "Describe in words":
        prompt = st.text_area("Describe the house, or type only a change after the first plan",
                              value="" if ss.data else DEFAULT_PROMPT, height=110,
                              placeholder="30x40 plot, 3 bedrooms, 2 floors  or  9x12 m, add a study")
    else:
        unit = st.selectbox("Units", ["ft", "m"])
        c1, c2 = st.columns(2)
        width = c1.number_input("Plot width (front)", 1.0, 500.0, 60.0)
        length = c2.number_input("Plot length (left side)", 1.0, 500.0, 72.0)
        rear = c1.number_input("Rear width (0 = same)", 0.0, 500.0, 0.0)
        right = c2.number_input("Right side length (0 = same)", 0.0, 500.0, 0.0)
        floors = c1.selectbox("Floors", [1, 2, 3], index=1)
        rate = c2.number_input("Cost per sq ft (optional)", 0.0, 1e6, 0.0)
        beds = c1.number_input("Bedrooms", 0, 8, 4)
        baths = c2.number_input("Bathrooms", 0, 8, 3)
        picks = {k: st.checkbox(lbl, value=(k in ("kitchen","dining","study","balcony"))) for k, lbl in
                 (("kitchen", "Kitchen"), ("dining", "Dining"), ("study", "Study"), ("pooja", "Pooja room"),
                  ("balcony", "Balcony"), ("parking", "Car parking"), ("garden", "Garden"), ("vastu", "Vastu-style placement"))}
        form = dict(unit=unit, width=width, length=length, floors=floors, bedrooms=beds, bathrooms=baths, rate=rate, **picks)
        # live check: tell the user the buildable area before they press Draw plan
        k = 3.28084 if unit == "m" else 1
        front, rear = (17 if picks["parking"] else 2), (8 if picks["garden"] else 2)
        bw, bd = width * k - 2, min(length, right or length) * k - front - rear
        need = 20 + front + rear
        too_small = bw < 16 or bd < 20
        if too_small:
            st.error(f"Buildable area after setbacks is only {bw:.0f} x {bd:.0f} ft; at least 16 x 20 ft is needed. "
                     f"Plot length should be at least {need / k:.0f} {unit} with these options, "
                     "or untick Car parking / Garden.")
        else:
            st.caption(f"Buildable area after setbacks: {bw:.0f} x {bd:.0f} ft "
                       "(Car parking reserves 17 ft at the front, Garden 8 ft at the rear).")
        if rear:
            form["rear_width"] = rear
        if right:
            form["length_right"] = right
    if st.button("Draw plan", type="primary", disabled=too_small):
        draw(prompt, form)
    b1, b2 = st.columns(2)
    if b1.button("Regenerate", disabled=not ss.data):
        regenerate()
    if b2.button("Start over"):
        ss.data, ss.seen = None, []
        st.rerun()

if ss.data is None and not st.session_state.get("_booted"):
    st.session_state["_booted"] = True
    draw(DEFAULT_PROMPT)

# ---------------------------------------------------------------- main area
data = ss.data
if not data:
    st.info("Your floor plan will appear here. Fill in the form and press **Draw plan**.")
    st.stop()

spec, summ = data["spec"], data["summary"]
pages = data["floors"] + data["extras"]
st.subheader(f"Layout option {data['variant'] + 1}")
for note in spec.get("notes", []):
    st.info(note)
if "ml_score" in summ:
    st.caption(f"ML preference score {summ['ml_score']}/100 · trained on simulated layouts · conceptual only")
if data.get("repeat"):
    st.warning("No new distinct layout was found for this request; this one repeats an earlier option.")
for fl in data["floors"]:
    for w in fl["warnings"]:
        st.caption(f"{fl['name']}: {w}")

lock_json = json.dumps(spec, sort_keys=True)
three, *tabs = st.tabs(["3D view"] + [p["name"] for p in pages])
with three:
    html = viewer(data["model"])
    components.html(html, height=610)
    st.download_button("Save interactive 3D view", html, "CIVIME-3D.html", "text/html")
for tab, pg in zip(tabs, pages):
    with tab:
        st.image(pg["svg"])
        stem = pg["name"].replace(" ", "_")
        d1, d2 = st.columns(2)
        d1.download_button(f"Download {pg['name']} SVG", pg["svg"], f"{stem}.svg", "image/svg+xml", key=f"svg{stem}")
        d2.download_button(f"Download {pg['name']} DXF", pg["dxf"], f"{stem}.dxf", "application/dxf", key=f"dxf{stem}")

st.divider()
e1, e2 = st.columns(2)
e1.download_button("Download PDF (all sheets)", build_export(lock_json, data["variant"], data.get("lock"), "pdf"),
                   "civime_plans.pdf", "application/pdf", type="primary")
e2.download_button("Download everything (ZIP)", build_export(lock_json, data["variant"], data.get("lock"), "zip"),
                   "civime_plans.zip", "application/zip")

st.subheader("Areas and estimate")
m = st.columns(4)
m[0].metric("Plot area", f"{summ['plot_area']} sq ft")
m[1].metric("Built-up, all floors", f"{summ['total_built_up']} sq ft")
m[2].metric("Ground floor coverage", f"{summ['coverage']}%")
if summ.get("cost") is not None:
    m[3].metric("Rough construction estimate", f"{summ['cost']:,.0f}")
elif summ.get("vastu"):
    m[3].metric("Vastu-style match", f"{summ['vastu'][0]} / {summ['vastu'][1]}")
for fl in summ["floors"]:
    st.markdown(f"**{fl['name']}** - built-up {fl['built_up']} sq ft")
    st.table([{"Room": r["name"], "Size (ft)": r["size"], "Area sq ft": r["area"], "Carpet sq ft": r["carpet"]} for r in fl["rooms"]])
st.caption("CIVIME draws plans to wall centrelines. Have them checked by a licensed architect or engineer before building.")
