"""Samler oppskrifter/*.json + kategorier.json til site/data.json (kjøres av GitHub Actions ved hver endring)."""
import json, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cats = json.load(open(os.path.join(ROOT, "kategorier.json")))["kategorier"]
img = lambda p: (p or "").lstrip("/")
out_c = [{"id": c["id"], "name": c["navn"], "intro": [c["intro"]] if c.get("intro") else [], "imgs": [img(c["bilde"])] if c.get("bilde") else [],
          "subs": [{"id": s["id"], "name": s["navn"], "intro": [s["intro"]] if s.get("intro") else [], "imgs": [img(s["bilde"])] if s.get("bilde") else []} for s in c.get("under", [])]}
         for c in cats]
import re as _re, html as _H
_UNIT = r"(g|gr|gram|kg|dl|l|ml|cl|ss|ts|stk|pk|pakke|boks|neve|klype|fedd|kopp|cup)"
def to_html(t):
    """Ren tekst / enkel markdown fra admin -> HTML. Ingredienslinjer blir punktliste (avkryssing)."""
    if not t or _re.search(r"<(p|ul|ol|li|h\d|br|strong|em)\b", t): return t or ""
    out, items = [], []
    def flush():
        if items: out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"); items.clear()
    for raw in t.splitlines():
        s = raw.strip()
        if not s: continue
        e = _re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _H.escape(s, quote=False))
        m = _re.match(r"^#{1,4}\s*(.+)", s)
        if m: flush(); out.append(f"<h4>{_H.escape(m.group(1), quote=False)}</h4>"); continue
        if _re.match(r"^[-*•]\s+", s): items.append(_re.sub(r"^[-*•]\s+", "", e)); continue
        if len(s) <= 60 and s.endswith(":"): flush(); out.append(f"<h4>{e[:-1]}</h4>"); continue
        if len(s) <= 90 and (_re.match(r"^(\d|½|¼|¾|ca\.? \d|en |et |ei |litt |salt|pepper)", s, _re.I) or _re.search(rf"\b\d+[,./]?\d*\s*{_UNIT}\b", s, _re.I)) and not s.endswith("."):
            items.append(e); continue
        flush(); out.append(f"<p>{e}</p>")
    flush(); return "".join(out)

def imgw(rel):
    p = os.path.join(ROOT, "site", rel)
    if not rel or not os.path.isfile(p): return 0
    try:
        from PIL import Image
        return Image.open(p).size[0]
    except ImportError:
        import subprocess
        o = subprocess.run(["sips", "-g", "pixelWidth", p], capture_output=True, text=True).stdout.split()
        return int(o[-1]) if o and o[-1].isdigit() else 0

recipes = []
for f in glob.glob(os.path.join(ROOT, "oppskrifter", "*.json")):
    r = json.load(open(f))
    cat, _, sub = (r.get("kategori") or "").partition("/")
    bilder = r.get("bilder") or []
    if isinstance(bilder, str): bilder = [bilder]
    recipes.append({"id": os.path.splitext(os.path.basename(f))[0], "title": r.get("tittel", ""), "cat": cat, "sub": sub or None,
                    "imgs": [img(b) for b in bilder if b], "html": [to_html(r.get("innhold") or "")],
                    "yield": ({"n": float(str(r.get("porsjoner")).replace(",", ".")), "unit": (r.get("porsjonstype") or "personer").strip()} if str(r.get("porsjoner") or "").replace(",", ".").replace(".", "", 1).isdigit() and float(str(r.get("porsjoner")).replace(",", ".")) > 0 else None), "also": [x.split("/")[0] for x in (r.get("ogsa_i") or []) if x], "added": r.get("dato") or "", "nr": r.get("nr", 9999),
                    "w": imgw(img(bilder[0])) if bilder and bilder[0] else 0, "credit": r.get("bildekreditt") or "", "creditUrl": r.get("bildekilde") or ""})
recipes.sort(key=lambda r: (r["nr"] if isinstance(r["nr"], int) else 9999, r["title"]))
json.dump({"categories": out_c, "recipes": recipes}, open(os.path.join(ROOT, "site", "data.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print(len(recipes), "oppskrifter ->", "site/data.json")

# ---------- små bilder, egne oppskriftssider, sitemap ----------
import re, html as H, shutil, subprocess
SITE_URL = os.environ.get("SITE_URL") or open(os.path.join(ROOT, "nettadresse.txt")).read().strip().rstrip("/") + "/"
S = os.path.join(ROOT, "site")

def make_thumbs():
    src, dst = os.path.join(S, "img"), os.path.join(S, "img", "sm")
    os.makedirs(dst, exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    for f in os.listdir(src):
        p = os.path.join(src, f)
        if not os.path.isfile(p) or not re.search(r"\.(jpe?g|png|webp)$", f, re.I): continue
        if Image and os.environ.get("CI"):  # kun på GitHub: store mobilbilder krympes i det som publiseres
            try:
                im0 = Image.open(p)
                if max(im0.size) > 1400 or os.path.getsize(p) > 350_000:
                    from PIL import ImageOps
                    im0 = ImageOps.exif_transpose(im0); im0.thumbnail((1400, 1400)); im0.convert("RGB").save(p, "JPEG", quality=78, optimize=True, progressive=True)
            except Exception as e: print("bilde", f, e)
        o = os.path.join(dst, f)
        if os.path.exists(o) and os.path.getmtime(o) >= os.path.getmtime(p): continue
        if Image:
            from PIL import ImageOps
            im = ImageOps.exif_transpose(Image.open(p)); im.thumbnail((800, 800)); im.convert("RGB").save(o, "JPEG", quality=80, optimize=True)
        elif shutil.which("sips"):
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "80", "-Z", "800", p, "--out", o], capture_output=True)
        else:
            shutil.copy(p, o)

def plain(h): return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def pages():
    tpl = open(os.path.join(S, "index.html")).read()
    shutil.rmtree(os.path.join(S, "oppskrift"), ignore_errors=True)
    urls = [SITE_URL]
    for r in recipes:
        if not r["title"]: continue
        body = "".join(r["html"]); txt = plain(body)
        desc = (txt[:155] + "…") if len(txt) > 156 else txt or r["title"]
        url = SITE_URL + "oppskrift/" + r["id"] + "/"; urls.append(url)
        img = SITE_URL + r["imgs"][0] if r["imgs"] else SITE_URL + "img/bananpannekaker.jpg"
        e = lambda s: H.escape(s, quote=True)
        ld = {"@context": "https://schema.org", "@type": "Recipe", "name": r["title"], "image": [img],
              "author": {"@type": "Person", "name": "Therese"}, "description": desc,
              "recipeIngredient": [plain(x) for u in re.findall(r"<ul>(.*?)</ul>", body, re.S) for x in re.findall(r"<li>(.*?)</li>", u, re.S)],
              "recipeInstructions": [{"@type": "HowToStep", "text": plain(x)} for x in re.findall(r"<ol>(.*?)</ol>", body, re.S) for x in re.findall(r"<li>(.*?)</li>", x, re.S)] + [{"@type": "HowToStep", "text": plain(x)} for x in re.findall(r"<p>(.*?)</p>", body) if len(plain(x)) > 25]}
        if r.get("yield"):
            n = r["yield"]["n"]; ld["recipeYield"] = f'{int(n) if n == int(n) else n} {r["yield"]["unit"]}'
        ld["recipeCategory"] = r["cat"]
        head = (f'<base href="../../"><meta name="route" content="r-{e(r["id"])}"><link rel="canonical" href="{e(url)}">'
                f'<meta property="og:title" content="{e(r["title"])}"><meta property="og:description" content="{e(desc)}">'
                f'<meta property="og:type" content="article"><meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(img)}">'
                f'<meta name="twitter:card" content="summary_large_image">'
                f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>')
        p = tpl.replace('<meta charset="utf-8">', '<meta charset="utf-8">' + head, 1)
        p = re.sub(r"<!--OG-->.*?<!--/OG-->", "", p, flags=re.S)
        p = p.replace("<title>Thereses oppskrifter</title>", f"<title>{e(r['title'])} – Thereses oppskrifter</title>", 1)
        p = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc)}">', p, 1)
        pre = (f'<div class="wrap" style="padding:40px 20px"><h1>{e(r["title"])}</h1>'
               + (f'<img src="{e(r["imgs"][0])}" alt="{e(r["title"])}" style="max-width:600px;width:100%">' if r["imgs"] else "")
               + f'<div class="body">{body}</div></div>')
        p = p.replace('<main id="app"><div class="wrap" style="padding:60px 20px">Laster oppskrifter …</div></main>', f'<main id="app">{pre}</main>', 1)
        d = os.path.join(S, "oppskrift", r["id"]); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w").write(p)
    open(os.path.join(S, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{H.escape(u)}</loc></url>" for u in urls) + "</urlset>\n")
    open(os.path.join(S, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    # forsiden: absolutt og:image
    idx = open(os.path.join(S, "index.html")).read()
    print(len(urls) - 1, "oppskriftssider")

make_thumbs(); pages()
