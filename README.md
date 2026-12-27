See START-HERE.md for the MEP tour and its limitations.

# CIVIME - Spaces, composed.

Describe a house (plot size, rooms, floors) and get floor plans, a front elevation and a section as SVG, DXF and PDF, with areas and a rough cost.

## Deploy on Streamlit
1. Push this repo to GitHub.
2. On share.streamlit.io choose **Create app**, pick this repo and branch `main`.
3. Main file path: `streamlit_app.py`
4. Under **Advanced settings** pick **Python 3.12 or newer** (the code uses Python 3.12 syntax).
5. Deploy.

## Run locally
- Streamlit version: `pip install -r requirements.txt` then `streamlit run streamlit_app.py`
- Plain web version (no install needed): `python app.py` then open http://127.0.0.1:8000

Text understanding uses built-in rules. An optional local Ollama model (`app.py` web version only) can help read free text.

Plans are drawn to wall centrelines. Have them checked by a licensed architect or engineer before building.

## Interactive 3D view
From the extracted CIVIME-Whole-Floor folder run `python app.py` with Python 3.12+.
Open http://127.0.0.1:8000 and select Plans. Alternatively run the Streamlit version above.
Both use the same local Three.js r160 viewer (see THREE-LICENSE.txt).
Choose a floor or Full exterior. Drag to orbit, scroll or use +/- to zoom.
Click the room floor for dimensions. Reset restores the opening angle.
Switch to a 2D sheet for editing in the plain web version.
Download all as ZIP and extract CIVIME-3D.html to reopen your design offline in a WebGL browser.
Furniture, stairs, materials, heights and the facade are illustrative. The view focuses
on the building and omits plot landscaping and parking. PDF, DXF and SVG remain 2D.
