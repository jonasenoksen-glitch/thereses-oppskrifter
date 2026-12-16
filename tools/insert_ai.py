"""Legg AI-bilder fra raw/gemini/<id>.jpg inn som hovedbilde for oppskriften <id>.
Bruk: python3 tools/insert_ai.py id1 id2 ...   (bilder for flere oppskrifter: id=oppskrift1,oppskrift2)"""
import json, subprocess, sys
for arg in sys.argv[1:]:
    src, _, targets = arg.partition("=")
    for rid in (targets.split(",") if targets else [src]):
        out = f"site/img/{rid}.jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "84", "-Z", "1400", f"raw/gemini/{src}.jpg", "--out", out], capture_output=True, check=True)
        p = f"oppskrifter/{rid}.json"; j = json.load(open(p))
        j["bilder"] = [f"img/{rid}.jpg"] + [b for b in j.get("bilder", [])[1:] if b != f"img/{rid}.jpg"]
        j.pop("bildekreditt", None); j.pop("bildekilde", None)
        json.dump(j, open(p, "w"), ensure_ascii=False, indent=2); print("ok", rid)
