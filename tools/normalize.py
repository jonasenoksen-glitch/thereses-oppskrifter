"""Rydder innholdet i en oppskrift: ingredienser -> <ul>, steg -> <ol>, overskrifter -> <h4>.
Bruk: python3 tools/normalize.py id1 id2 ...   (--dry viser resultatet uten å lagre)"""
import json, re, sys, html as H

HEAD_WORDS = r"(ingredienser|fremgangsmåte|framgangsmåte|slik gjør du( det)?|slik lager du.*|tilberedning\w*|fyll|saus|dressing|glasur|til servering|til pensling|til koking|til panering|grønnsaker|deig|bunn|topping|pynt|marinade)"
UNIT = r"(g|gr|gram|kg|dl|l|liter|ml|cl|ss|ts|tsk|krm|stk|pk|pakke|pose|boks|bokser|neve|klype|klyper|fedd|kopp|kopper|bunt|skiver|blader|terning|plater)"

def lines_of(src):
    s = re.sub(r"(?i)<br\s*/?>", "\n", src)
    s = re.sub(r"(?i)<(h\d)[^>]*>(.*?)</\1>", lambda m: "\n##" + re.sub("<[^>]+>", "", m.group(2)) + "\n", s, flags=re.S)
    s = re.sub(r"(?i)</?(p|li|ul|ol|div)[^>]*>", "\n", s)
    s = re.sub(r"(?i)</?strong>|</?b>|</?em>|</?i>", "", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = H.unescape(s).replace("\xa0", " ")
    out = []
    for ln in s.split("\n"):
        ln = re.sub(r"\s+", " ", ln).strip()
        ln = re.sub(r"^[-*•]\s*", "", ln)
        ln = re.sub(r"\*\*(.*?)\*\*", r"\1", ln)
        if ln: out.append(ln)
    return out

def kind(ln):
    if ln.startswith("##"): return "h"
    t = ln
    if re.fullmatch(r"\d+\.?", t): return "skip"
    if len(t) <= 45 and (t.endswith(":") or re.fullmatch(HEAD_WORDS + r":?", t, re.I)): return "h"
    if t.isupper() and len(t) <= 40: return "h"
    if len(t) <= 30 and not re.search(r"\d", t) and re.search(r"(fyll|glasur|saus|dressing|bunn|deig|krem|topping|pynt|tips|marinade|panering)", t, re.I) and not t.endswith("."): return "h"
    starts_amount = re.match(r"^(ca\.?\s*)?([\d½¼¾⅓]|en |et |litt |masse |1/)", t, re.I)
    has_unit = re.search(r"\b\d+([.,]\d+)?\s*" + UNIT + r"\b", t, re.I)
    sentence = len(re.findall(r"\.\s+[A-ZÆØÅ]", t)) >= 1 or len(t) > 85
    if re.match(r"^\d+\.\s+\S", t) and len(t) > 30: return "s"
    if not sentence and len(t) <= 85 and (starts_amount or has_unit or (len(t) <= 40 and not t.endswith("."))): return "i"
    return "s"

def rebuild(src):
    out, cur, buf, tips = [], None, [], False
    def flush():
        nonlocal buf, cur
        if buf:
            if cur == "s" and tips:
                out.append("".join(f"<p>{H.escape(x, quote=False)}</p>" for x in buf))
            else:
                tag = "ul" if cur == "i" else "ol"
                out.append(f"<{tag}>" + "".join(f"<li>{H.escape(x, quote=False)}</li>" for x in buf) + f"</{tag}>")
        buf = []
    for ln in lines_of(src):
        k = kind(ln)
        if k == "skip": continue
        if k == "h":
            flush(); cur = None
            t = ln.lstrip("#").strip().rstrip(":").strip()
            tips = bool(re.match(r"tips", t, re.I))
            if t and t != "." and not re.fullmatch(r"(ingredienser\s*)?\d+\s*(personer|porsjoner|pers\.?)", t, re.I):
                out.append(f"<h4>{H.escape(t, quote=False)}</h4>")
            continue
        if re.fullmatch(r"(for\s*)?\d+(-\d+)?\s*(personer|porsjoner|pers\.?)\.?", ln, re.I): continue
        if k == "s": ln = re.sub(r"^\d+\.?\s+(?=[A-ZÆØÅ])", "", ln)
        if k != cur: flush(); cur = k
        buf.append(ln)
    flush()
    return "".join(out)

if __name__ == "__main__":
    dry = "--dry" in sys.argv
    for i in [a for a in sys.argv[1:] if not a.startswith("--")]:
        p = f"oppskrifter/{i}.json"; d = json.load(open(p))
        new = rebuild(d["innhold"] if isinstance(d["innhold"], str) else " ".join(d["innhold"]))
        if dry:
            print("=====", i); print(re.sub(r"(</(li|h4)>)", r"\1\n", new)); continue
        d["innhold"] = new; json.dump(d, open(p, "w"), ensure_ascii=False, indent=2); print("ok", i)
