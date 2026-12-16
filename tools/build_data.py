"""Samler oppskrifter/*.json + kategorier.json til site/data.json (kjøres av GitHub Actions ved hver endring)."""
import json, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cats = json.load(open(os.path.join(ROOT, "kategorier.json")))["kategorier"]
img = lambda p: (p or "").lstrip("/")
out_c = [{"id": c["id"], "name": c["navn"], "intro": [c["intro"]] if c.get("intro") else [], "imgs": [img(c["bilde"])] if c.get("bilde") else [],
          "subs": [{"id": s["id"], "name": s["navn"], "intro": [s["intro"]] if s.get("intro") else [], "imgs": [img(s["bilde"])] if s.get("bilde") else []} for s in c.get("under", [])]}
         for c in cats]
recipes = []
for f in glob.glob(os.path.join(ROOT, "oppskrifter", "*.json")):
    r = json.load(open(f))
    cat, _, sub = (r.get("kategori") or "").partition("/")
    bilder = r.get("bilder") or []
    if isinstance(bilder, str): bilder = [bilder]
    recipes.append({"id": os.path.splitext(os.path.basename(f))[0], "title": r.get("tittel", ""), "cat": cat, "sub": sub or None,
                    "imgs": [img(b) for b in bilder if b], "html": [r.get("innhold") or ""],
                    "added": r.get("dato") or "", "nr": r.get("nr", 9999),
                    "credit": r.get("bildekreditt") or "", "creditUrl": r.get("bildekilde") or ""})
recipes.sort(key=lambda r: (r["nr"] if isinstance(r["nr"], int) else 9999, r["title"]))
json.dump({"categories": out_c, "recipes": recipes}, open(os.path.join(ROOT, "site", "data.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print(len(recipes), "oppskrifter ->", "site/data.json")
