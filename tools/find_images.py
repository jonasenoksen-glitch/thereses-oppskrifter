"""Finner fritt lisensierte bildekandidater (Openverse) for oppskrifter uten bilde -> raw/kandidater/."""
import json, os, time, urllib.request, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "raw", "kandidater"); os.makedirs(OUT, exist_ok=True)
Q = {
 "ciabatta2": "ciabatta bread", "fylte-grove-horn": "wholemeal crescent rolls", "grove-ciabatta": "wholemeal ciabatta",
 "grove-ciabatta2": "rye bread rolls", "kald-pastasalat": "pasta salad", "kyllingsuppe2": "sun-dried tomato feta quiche",
 "laks-og-brokkoligrateng": "salmon broccoli bake", "min-beste-brownies": "chocolate brownies",
 "pai-med-skinke-og-ost": "ham cheese quiche", "pai-med-soltorket-tomat-og-feta": "salmon curry",
 "pasta-all-arrabbiata": "penne arrabbiata", "pasta-all-arrabbiata2": "tomato soup", "pavlova": "pavlova berries",
 "pretzels": "soft pretzels", "sjokoladefondant": "chocolate fondant", "smuldrepai-med-epler-og-baer": "apple berry crumble",
 "tomatsuppe": "lentil pasta sauce",
}
def get(u, binary=False):
    req = urllib.request.Request(u, headers={"User-Agent": "recipe-site-image-finder/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read() if binary else json.loads(r.read())
res = {}
for rid, q in Q.items():
    u = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm,by,by-sa", "page_size": 8, "aspect_ratio": "wide,square", "size": "large,medium", "mature": "false"})
    try: d = get(u)
    except Exception as e: print("feil", rid, e); continue
    res[rid] = []
    for i, it in enumerate(d["results"][:8]):
        fn = f"{rid}__{i}.jpg"
        try:
            open(os.path.join(OUT, fn), "wb").write(get(it["thumbnail"], True))
        except Exception: continue
        res[rid].append({"fn": fn, "url": it["url"], "title": it.get("title"), "creator": it.get("creator"),
                         "license": it.get("license"), "license_version": it.get("license_version"),
                         "landing": it.get("foreign_landing_url"), "source": it.get("source")})
    print(rid, len(res[rid]), flush=True); time.sleep(1)
json.dump(res, open(os.path.join(OUT, "kandidater.json"), "w"), ensure_ascii=False, indent=1)
html = "<html><body style='font:13px sans-serif;margin:8px'>" + "".join(
    f"<h3 style='margin:10px 0 4px'>{rid}</h3><div style='display:flex;gap:4px'>" +
    "".join(f"<div style='width:150px'><img src='{c['fn']}' style='width:150px;height:110px;object-fit:cover'><br>{i}</div>" for i, c in enumerate(cs)) + "</div>"
    for rid, cs in res.items()) + "</body></html>"
open(os.path.join(OUT, "index.html"), "w").write(html)
