"""Two plain test skins for each part of Manolo: python blender/skins.py. Only to try whether every head fits every torso
and every pants. They go to build/skins and never into the game."""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build, people
from clothes import *

b, w = BODIES["manolo"], people.PEOPLE["manolo"]
plug = lambda p: np.maximum(np.maximum(join(trunk(p, b) + .4, limb(p, (0, -2.6, 143), (0, -1.6, 151.0), 4.9, 4.4), 3), 134 - p[2]), np.abs(p[0]) - 10.5 + .2 * np.maximum(140 - p[2], 0))
neck_ = lambda: [Piece("torso", plug, ((-13, -16, 131), (13, 17, 161)), .4, 420, bare(w, b))]
heads = {"2": {**w, "style": "curly", "beard": .95, "seed": 21}, "3": {**w, "style": "combed", "grey": .7, "hair": (.10, .095, .09), "beard": .1, "seed": 22}}
torsos = {
    "2": lambda: neck_() + [top_piece(lambda p: top(p, b, 1.3, .62, 90, 7.0, 0, .9, 1.6, cuff=.12, seed=41), cloth((.32, .31, .29), "weave", .15, None, .9, 0, 41))] + arms(w, b, .50),
    "3": lambda: neck_() + [top_piece(lambda p: top(p, b, 1.8, 1.92, 88, 7.2, 0, 1.1, 1.3, cuff=.35, band=.4, seed=43), cloth((.045, .070, .040), "knit", .2, None, .9, .1, 43))] + arms(w, b, 1.84)}
legs = {
    "2": lambda: [pants_piece(lambda p: pants(p, b, 1.1, 101, 9.5, 1.2, .9, 1.0, 45), cloth((.022, .021, .021), "weave", .3, seams(), .9, .1, 45))] + shoes("boot", (.045, .028, .018), (.02, .018, .015), 2700),
    "3": lambda: [pants_piece(lambda p: pants(p, b, 1.2, 101), cloth((.30, .22, .13), "weave", .35, seams(), .9, .1, 47))] + shoes("sneaker", (.030, .030, .032), (.6, .58, .52))}

if __name__ == "__main__":
    out = build.WORK / "skins"
    out.mkdir(parents=True, exist_ok=True)
    for n in ("2", "3"):
        for part, pieces, look_ in (("head", build.head_pieces("manolo", heads[n]), heads[n]), ("torso", torsos[n](), w), ("legs", legs[n](), w)):
            build.person("manolo", pieces, (part,), n, look_)
            build.export(out / f"manolo_{part}_{n}.glb")
