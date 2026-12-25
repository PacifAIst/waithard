"""Puts the page to look at the people together, in build/look: python blender/page.py"""
import json, pathlib, re, shutil, tomllib
TOP = pathlib.Path(__file__).resolve().parent.parent
THREE = "0.187.0"
config, people = (tomllib.loads((TOP / f).read_text()) for f in ("config.toml", "people.toml"))

def find(d, name):
    for k, v in d.items():
        if k == name and not isinstance(v, dict): return v
        if isinstance(v, dict) and (r := find(v, name)) is not None: return r

def does(p):
    own = config["skills"].get(p["id"], {})
    others = {"missed_by_others": find(config.get("grab", {}), "missed") or find(config, "after_miss")}
    return re.sub(r"\{(\w+)\}", lambda m: f"{own.get(m[1], others.get(m[1]))}", p["does"])

rows = [dict(id=p["id"], name=p["name"], short=p["id"].capitalize().replace("Teo", "Téo"), age=p["age"], skill=p["skill"], does=does(p), **{"from": p["from"]}) for p in people["person"]]
out = TOP / "build" / "look"
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(TOP / "web" / "models", out / "models")
extra = TOP / "build" / "skins"
if extra.exists():
    for f in extra.glob("*.glb"): shutil.copy(f, out / "models")
skins = 1 + len(list(extra.glob("manolo_head_*.glb"))) if extra.exists() else 1
page = (TOP / "web" / "look.html").read_text()
page = page.replace("/*PEOPLE*/[]", json.dumps(rows, ensure_ascii=False)).replace("SKIN_COUNT", str(skins)).replace("@THREE/", f"@{THREE}/")
source = (TOP / "blender" / "body.py").read_text()
heavy = [m[1] for m in re.finditer(r'"(\w+)": \{\*\*\w+, \*\*dict\((.*)\)\}', source) if (f := re.search(r"fat=([\d.]+)", m[2])) and float(f[1]) > .4]
page = page.replace("/*HEAVY*/[]", json.dumps(heavy))
page = page.replace("WALK_SPEED", str(find(config, "walk"))).replace("RUN_SPEED", str(find(config, "run")))
(out / "index.html").write_text(page)
for r in rows: print(r["name"], "-", r["does"])
