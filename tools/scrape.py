"""Henter alt innhold fra den gamle Webnode-siden til raw/pages.json + raw/img/."""
import json, os, re, time, urllib.request, urllib.error
from html.parser import HTMLParser

BASE = "https://thereses-oppskrifter.webnode.page"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")

# Meny-struktur (kategori -> underkategori -> sider), slik den var på originalsiden
MENU = [
 ("Frokost", "/frokost/", ["/muffins-og-kjeks/","/bananmusli/","/bananpannekaker/","/fylte-grove-horn/","/frokostvafler/","/frokostblanding2/","/kjoleskapsgrot-med-bringebaer2/","/knekkebrod/","/proteinrikt-matpakkebrod/","/musli/","/proteinlapper/"]),
 ("Middag", "/lett-sommerlunsj/", [("Suppe","/suppe/",["/pasta-all-arrabbiata2/","/blomkalsuppe/","/indisk-kyllingsuppe/"]),"/laks-med-rod-currypaste-og-kokosmelk/","/ovnsbakt-laks-i-currysaus/","/gratinert-blomkal/","/guris-lasagne/","/kremet-pasta-og-kyllinggryte/","/kylling-og-chorizogryte/","/kyllingfilet-med-sesamnudler/","/innbakt-pizza/","/innbakt-kylling-i-sursot-saus/","/spagetti-carbonara2/","/kyllingsuppe2/","/pasta-med-scampi/","/pai-med-soltorket-tomat-og-feta/","/kald-pastasalat/","/kinesisk-kylling/","/pai-med-skinke-og-ost/","/kyllingsalat-med-mango-og-avokado/","/kremet-pasta-med-kylling/","/pasta-med-scampi2/","/bali-kyllinggryte/","/fiskegrateng/","/laks-og-brokkoligrateng/","/steinsoppsuppe/"]),
 ("Vegetarmiddag", "/vegetarmiddag/", ["/falafel/","/bulgursalat-med-feta2/","/vegetarlasagne/","/gronnsaksgryte/","/tex-mex-pastasalat/","/pasta-all-arrabbiata/","/ovnsbakt-gronnsaksomelett2/","/kantarellsuppe/","/nudelsalat2/","/pai-med-soltorket-tomat-og-fetaost/","/tomatsuppe/"]),
 ("Dessert", "/dessert/", ["/smuldrepai-med-rips/","/knackig-rabarbrapai/","/sjokoladefondant/"]),
 ("Småretter og tilbehør", "/smaretter-og-tilbehor/", ["/eplemos/","/coleslaw/","/pizza-pa-grillen/","/woksaus/","/rosenkal-dadler-og-mozzarella/","/rodkal-i-tahini/","/refried-beans/","/notter-i-lonnesirup/"]),
 ("Gjærbakst", "/gjaerbakst/", ["/ciabatta2/","/grove-ciabatta2/","/focaccia/","/grove-ciabatta/","/hvitloksboller-med-ost/","/myke-hamburgerbrod/","/pretzels/",("Søt hvetebakst","/om-meg/",["/baer-og-vaniljesnurrer2/","/gulrotkanelsnurrer/","/kardemommeboller/","/kanelboller-i-form2/","/sjokoladeboller2/"])]),
 ("Kaker", "/kaker/", ["/baerterte-med-ostekrem/","/brownie-med-bringerbaermousse/","/eplekake-med-marsipan2/","/gulrotkake-med-marsipan-og-sjokolade3/","/min-beste-brownies/","/kladdkake-med-sjokoladeglasur/","/ostekake-med-blabaer-og-vanilje/","/lefser/","/red-velvet-cake/","/bakt-amerikansk-ostekake-med-eplefyll/","/verdens-saftigste-sjokoladekake/","/rullekake/","/safarikake/","/smuldrepai-med-epler-og-baer/","/sjokolademoussekake-m-browniebunn/","/sjokoladekake-med-daim/","/ostekake-med-gele-i-flere-lag/","/peanottkake/","/pavlova/"]),
 ("Konfekt", "/konfekt/", []),
]

KEEP = {"h1","h2","h3","h4","p","li","ul","ol","strong","b","em","i","br"}

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.main=0; s.depth=[]; s.block=None; s.blocks=[]; s.imgs=[]; s.pic=False; s.picsrc=None
    def handle_starttag(s, t, a):
        a=dict(a); cls=a.get("class") or ""
        if t=="main": s.main=1
        if not s.main: return
        if t=="picture": s.pic=True; s.picsrc=None
        if t=="source" and s.pic and a.get("srcset"):
            s.picsrc=a["srcset"].split(",")[-1].strip().split(" ")[0]
        if t=="img":
            src=s.picsrc if s.pic and s.picsrc else a.get("src")
            if src: s.imgs.append(src)
        if t=="div":
            if s.block is not None: s.depth[-1]+=1
            elif "b-text-c" in cls.split(): s.block=[]; s.depth.append(0)
            return
        if s.block is not None and t in KEEP:
            tt={"b":"strong","i":"em"}.get(t,t)
            s.block.append("<br>" if tt=="br" else f"<{tt}>")
    def handle_endtag(s, t):
        if t=="main": s.main=0
        if t=="picture": s.pic=False
        if s.block is None: return
        if t=="div":
            if s.depth[-1]==0:
                s.depth.pop(); s.blocks.append("".join(s.block)); s.block=None
            else: s.depth[-1]-=1
            return
        if t in KEEP and t!="br":
            s.block.append(f"</{ {'b':'strong','i':'em'}.get(t,t) }>")
    def handle_data(s, d):
        if s.block is not None: s.block.append(re.sub(r"\s+"," ",d).replace("&","&amp;").replace("<","&lt;"))

def get(url, binary=False):
    for n in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"}), timeout=30) as r:
                b=r.read(); return b if binary else b.decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(4*(n+1)); continue
            raise
    raise RuntimeError("gave up "+url)

def all_paths():
    out=[]
    def walk(items):
        for it in items:
            if isinstance(it,tuple): out.append(it[1]); walk(it[2])
            else: out.append(it)
    for c in MENU: out.append(c[1]); walk(c[2])
    return out

if __name__=="__main__":
    os.makedirs(os.path.join(RAW,"img"),exist_ok=True)
    cache=os.path.join(RAW,"pages.json")
    pages=json.load(open(cache)) if os.path.exists(cache) else {}
    for p in all_paths():
        if p in pages: continue
        x=P(); x.feed(get(BASE+p)); pages[p]={"blocks":x.blocks,"imgs":x.imgs}
        json.dump(pages,open(cache,"w"),ensure_ascii=False,indent=1)
        print("ok",p,len(x.blocks),len(x.imgs),flush=True); time.sleep(1.2)
    # bilder
    for p,d in pages.items():
        d["files"]=[]
        for i,u in enumerate(d["imgs"]):
            ext=os.path.splitext(u.split("?")[0])[1].lower() or ".jpg"
            fn=p.strip("/")+(f"-{i}" if i else "")+ext
            fp=os.path.join(RAW,"img",fn)
            if not os.path.exists(fp):
                open(fp,"wb").write(get(u,True)); time.sleep(0.3)
            d["files"].append(fn)
    json.dump({"menu":MENU,"pages":pages},open(os.path.join(RAW,"site.json"),"w"),ensure_ascii=False,indent=1)
    print("DONE")
