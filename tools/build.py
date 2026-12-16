"""Bygger site/data.json og site/img/ fra raw/site.json."""
import json, os, re, subprocess, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw"); SITE = os.path.join(ROOT, "site")
src = json.load(open(os.path.join(RAW, "site.json")))
pages = src["pages"]
os.makedirs(os.path.join(SITE, "img"), exist_ok=True)

def slug(p): return re.sub(r"[^a-z0-9-]", "", p.strip("/").replace("/", "-"))

def img_for(p):
    out = []
    for fn in pages[p].get("files", []):
        if "webnode" in fn or fn.endswith(".svg"): continue
        dst = os.path.splitext(fn)[0] + ".jpg"
        dp = os.path.join(SITE, "img", dst)
        if not os.path.exists(dp):
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "72", "-Z", "1100",
                            os.path.join(RAW, "img", fn), "--out", dp], capture_output=True)
        if os.path.exists(dp): out.append("img/" + dst)
    return out

def split(p):
    """Tittel fra <h1>, resten som renset HTML."""
    title = None; body = []
    for b in pages[p]["blocks"]:
        m = re.search(r"<h1>(.*?)</h1>", b)
        if m and title is None:
            title = re.sub(r"<[^>]+>", "", m.group(1)).strip()
            b = b.replace(m.group(0), "")
        b = re.sub(r"<(h[1-4]|p|li|strong|em)>\s*(<br>\s*)*</\1>", "", b)
        b = re.sub(r"^(\s*<br>\s*)+|(\s*<br>\s*)+$", "", b.strip())
        # løse <li> uten liste -> pakk inn i <ul>
        b = re.sub(r"((?:<li>.*?</li>\s*)+)", lambda m: "<ul>" + m.group(1) + "</ul>", b)
        b = b.replace("<ul><ul>", "<ul>").replace("</ul></ul>", "</ul>")
        if re.sub(r"<[^>]+>|\s", "", b): body.append(b)
    return title, body

cats, recipes = [], []
def add_recipe(p, cat, sub, label):
    title, body = split(p)
    recipes.append({"id": slug(p), "title": title or label, "cat": cat, "sub": sub,
                    "imgs": img_for(p), "html": body})

for name, path, items in src["menu"]:
    cid = slug(path) if name != "Middag" else "middag"
    _, intro = split(path)
    c = {"id": cid, "name": name, "intro": intro, "imgs": img_for(path), "subs": []}
    cats.append(c)
    if not items:  # kategori som selv er en side (Konfekt)
        add_recipe(path, cid, None, name)
    for it in items:
        if isinstance(it, list):
            sname, spath, sitems = it
            sid = slug(spath) if sname != "Søt hvetebakst" else "sot-hvetebakst"
            _, sintro = split(spath)
            c["subs"].append({"id": sid, "name": sname, "intro": sintro, "imgs": img_for(spath)})
            for s in sitems: add_recipe(s, cid, sid, "")
        else:
            add_recipe(it, cid, None, "")

json.dump({"categories": cats, "recipes": recipes}, open(os.path.join(SITE, "data.json"), "w"),
          ensure_ascii=False, separators=(",", ":"))
print(len(cats), "kategorier,", len(recipes), "oppskrifter,",
      sum(1 for r in recipes if r["imgs"]), "med bilde")
