"""Run from your repo root:  python3 card-images/add_card_images.py
Adds full-bleed photos to the moon, sky and rainbow cards on the home screen."""
import os, shutil, sys, glob
here = os.path.dirname(os.path.abspath(__file__))
hits = glob.glob("**/src/components/Picker.jsx", recursive=True)
hits = [h for h in hits if "node_modules" not in h]
if not hits: sys.exit("Picker.jsx not found. Run this from the repo root.")
web = hits[0].split("/src/")[0]
MAP = {"sky-blue": "blue_sky.jpeg", "moon-animal": "moon.jpeg", "rainbow": "rainbow.jpeg"}

os.makedirs(f"{web}/public/cards", exist_ok=True)
for f in MAP.values(): shutil.copy(os.path.join(here, f), f"{web}/public/cards/{f}")

p = f"{web}/src/components/Picker.jsx"; s = open(p).read()
if "has-img" in s: print("Picker already patched")
else:
    for tid, f in MAP.items():
        old = f"id: '{tid}',"
        if old not in s: sys.exit(f"Could not find card {tid} in Picker.jsx")
        s = s.replace(old, f"{old} img: '/cards/{f}',", 1)
    a = "className={`fcard ${c.size} ${c.soon ? 'soon' : ''}`}"
    b = "background: c.g }}"
    if a not in s or b not in s: sys.exit("Picker.jsx differs from expected. Send it to Claude.")
    s = s.replace(a, "className={`fcard ${c.size} ${c.soon ? 'soon' : ''} ${c.img ? 'has-img' : ''}`}")
    s = s.replace(b, "background: c.img ? `url(${c.img}) center/cover no-repeat, ${c.g}` : c.g }}")
    open(p, "w").write(s)

c = f"{web}/src/styles.css"; css = open(c).read()
if ".has-img" not in css:
    open(c, "a").write("\n/* full-bleed photo cards */\n.fcard.has-img{justify-content:flex-end;background-size:cover!important}\n.fcard.has-img .ficon{display:none}\n.fcard.has-img .flabel{text-shadow:0 1px 6px rgba(0,0,0,.6)}\n.fcard.sm.has-img .flabel{display:block;font-size:.7rem}\n")
print("done. Restart npm run dev (or redeploy).")
