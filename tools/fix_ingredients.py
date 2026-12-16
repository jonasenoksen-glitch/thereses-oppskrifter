"""Engangs: gjør ingredienslinjer om til <ul><li>-lister (så de kan krysses av). Kjør med --write for å lagre."""
import json, glob, os, re, sys, html as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QTY = re.compile(r"^(\d|½|¼|¾|ca\.? |litt |en |et |ei |to |tre |fire |fem |seks |\d|salt|pepper|olje|smør)", re.I)

def clean_t(t): return re.sub(r"^[♥•*\-–]\s*", "", re.sub(r"\s+", " ", t)).strip()

def text(s): return H.unescape(re.sub(r"<[^>]+>", "", s)).strip()

def lines_of(h):
    """-> liste av (kind, html, group). kind: line|h"""
    out, g = [], 0
    for blk in re.split(r"(<h[1-4]>.*?</h[1-4]>)", h):
        if re.match(r"<h[1-4]>", blk):
            t = clean_t(text(blk))
            if not t: continue
            # overskrift som egentlig er en ingredienslinje (f.eks. "2 løk, i små terninger")
            if QTY.match(t) and short(t): out.append(("line", t, g, False))
            else: out.append(("h", t, g, True)); g += 1
            continue
        for p in re.split(r"</?p>", blk):
            if not text(p): continue
            g += 1
            for seg in re.split(r"<br\s*/?>", p):
                t = clean_t(text(seg))
                strong = bool(re.fullmatch(r"\s*<strong>[^<]*</strong>\s*:?\s*", seg))
                if t: out.append(("line", t, g, strong))
    return out

def is_header(t, strong):
    return (t.endswith(":") and len(t) <= 35) or (strong and len(t) <= 35)

def short(t): return len(t) <= 60 and not re.search(r"[.!?]\s*$", t)

def convert(h):
    L = lines_of(h)
    n = len(L)
    ing = [False] * n
    for i, x in enumerate(L):
        if x[0] != "line" or is_header(x[1], x[3]): continue
        if short(x[1]) and QTY.match(x[1]): ing[i] = True
    # linjer i samme <p>-gruppe med <br> der minst 3 korte linjer -> liste
    groups = {}
    for i, x in enumerate(L):
        if x[0] == "line": groups.setdefault(x[2], []).append(i)
    hdr = set()
    for g, idx in groups.items():
        f = L[idx[0]][1]
        if len(idx) >= 3 and len(f) <= 30 and not QTY.match(f) and not re.search(r"[.!?]$", f): hdr.add(idx[0])
    for g, idx in groups.items():
        body = [i for i in idx if not is_header(L[i][1], L[i][3]) and i not in hdr]
        if len(body) >= 3 and all(short(L[i][1]) and len(L[i][1]) <= 45 for i in body):
            if idx[0] not in body and len(body) == len(idx) - 1 or idx[0] in body:
                for i in body:
                    if not re.search(r"\bpers\b|porsjon", L[i][1], re.I): ing[i] = True
    # gruppe som starter med en overskrift ("Pynt:") -> resten av korte linjer i gruppa er ingredienser
    for g, idx in groups.items():
        if is_header(L[idx[0]][1], L[idx[0]][3]):
            for i in idx[1:]:
                if not is_header(L[i][1], L[i][3]) and short(L[i][1]): ing[i] = True
    # korte linjer uten tall mellom/rett etter ingredienser (f.eks. "salt", "godt brød")
    for i in hdr: ing[i] = False
    for _ in range(3):
        for i, x in enumerate(L):
            if ing[i] or i in hdr or x[0] != "line" or is_header(x[1], x[3]): continue
            if short(x[1]) and len(x[1]) <= 40 and i > 0 and ing[i - 1] and (i + 1 < n and ing[i + 1]):
                ing[i] = True
    out, open_ul = [], False
    for i, x in enumerate(L):
        if ing[i]:
            if not open_ul: out.append("<ul>"); open_ul = True
            out.append("<li>" + H.escape(x[1], quote=False) + "</li>")
            continue
        if open_ul: out.append("</ul>"); open_ul = False
        t = H.escape(x[1], quote=False)
        if x[0] == "h": out.append("<h3>" + t.capitalize() if t.isupper() else "<h3>" + t); out[-1] += "</h3>"
        elif is_header(x[1], x[3]) or i in hdr: out.append("<h4>" + t.rstrip(":").rstrip() + "</h4>")
        else: out.append("<p>" + t + "</p>")
    if open_ul: out.append("</ul>")
    return "".join(out), sum(ing)

def fix_listed(h):
    # "<p>2 modne bananer <ul><li>" -> første ingrediens inn i lista
    return re.sub(r"<p>([^<]{1,60}?)\s*<ul>", lambda m: "<ul><li>" + m.group(1).strip() + "</li>", h)

if __name__ == "__main__":
    write = "--write" in sys.argv
    show = [a for a in sys.argv[1:] if not a.startswith("--")]
    for f in sorted(glob.glob(os.path.join(ROOT, "oppskrifter", "*.json"))):
        r = json.load(open(f)); h = r["innhold"]; rid = os.path.basename(f)[:-5]
        if not h.strip(): continue
        if "<li>" in h:
            new = fix_listed(h); cnt = new.count("<li>")
        else:
            new, cnt = convert(h)
        if new != h:
            if rid in show or not show and not write:
                print(f"== {rid} ({cnt} ingredienser)")
                if rid in show: print(new, "\n")
            if write:
                r["innhold"] = new; json.dump(r, open(f, "w"), ensure_ascii=False, indent=2)
