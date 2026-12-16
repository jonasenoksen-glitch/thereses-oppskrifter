"""Engangs: deler site/data.json opp i én fil per oppskrift (for Pages CMS)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, "site", "data.json")))
os.makedirs(os.path.join(ROOT, "oppskrifter"), exist_ok=True)
for n, r in enumerate(d["recipes"]):
    doc = {"tittel": r["title"],
           "kategori": r["cat"] + ("/" + r["sub"] if r["sub"] else ""),
           "bilder": r["imgs"],
           "innhold": "".join(r["html"]),
           "dato": "",
           "nr": n}
    json.dump(doc, open(os.path.join(ROOT, "oppskrifter", r["id"] + ".json"), "w"), ensure_ascii=False, indent=2)
cats = [{"id": c["id"], "navn": c["name"], "intro": "".join(c["intro"]), "bilde": (c["imgs"] or [""])[0],
         "under": [{"id": s["id"], "navn": s["name"], "intro": "".join(s["intro"]), "bilde": (s["imgs"] or [""])[0]} for s in c["subs"]]}
        for c in d["categories"]]
json.dump({"kategorier": cats}, open(os.path.join(ROOT, "kategorier.json"), "w"), ensure_ascii=False, indent=2)
print(len(d["recipes"]), "oppskrifter skrevet")
