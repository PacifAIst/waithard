"""The numbers of the eight. `from` mixes the plugin's three faces, `face` are its shapes, 0 to 1 (more is a caricature).
Everybody has a head of another form, another nose, other eyes and another jaw: nobody may be somebody else with a new wig."""

def man(**k): return {**dict(man=1.0, muscle=.5, weight=.5, head=1.03), **k}
def woman(**k): return {**dict(man=0.0, muscle=.5, weight=.5, head=1.03, cup=.5, firm=.6), **k}

HUMANS = {
    # a tired face, rather long than round, a straight nose with a soft tip, flat cheeks
    "manolo": man(age=43, muscle=.50, weight=.52, **{"from": {"caucasian": 1.0}}, face={
        "head/head-rectangular": .45, "head/head-scale-vert-incr": .15, "cheek/cheek-volume-decr": .55, "cheek/cheek-inner-decr": .3, "chin/chin-width-incr": .15, "chin/chin-height-incr": .15,
        "nose/nose-scale-depth-incr": .25, "nose/nose-point-width-incr": .35, "nose/nose-width2-incr": .25, "eyes/eye-bag-incr": .8, "eyes/eye-bag-out": .4, "eyes/eye-eyefold-down": .4,
        "eyebrows/eyebrows-trans-down": .3, "mouth/mouth-scale-horiz-incr": .15, "mouth/mouth-upperlip-volume-decr": .4, "mouth/mouth-laugh-lines-in": .4, "ears/ear-wing-incr": .25}),
    # a pear: heavy jowls, small eyes under heavy lids, a broad flat nose, no neck
    "naoto": man(age=66, muscle=.45, weight=1.0, **{"from": {"asian": 1.0}}, face={
        "head/head-triangular": .55, "head/head-fat-incr": .55, "head/head-scale-horiz-incr": .3, "neck/neck-double-incr": .9, "neck/neck-scale-horiz-incr": .4, "cheek/cheek-trans-down": .7, "cheek/cheek-volume-incr": .35,
        "nose/nose-scale-horiz-incr": .55, "nose/nose-volume-incr": .3, "nose/nose-hump-decr": .3, "eyes/eye-height2-decr": .45, "eyes/eye-scale-decr": .35, "eyes/eye-bag-incr": 1.0, "eyes/eye-bag-out": .7, "eyes/eye-eyefold-down": .8,
        "eyebrows/eyebrows-angle-down": .6, "eyebrows/eyebrows-trans-forward": .3, "mouth/mouth-angles-down": .55, "mouth/mouth-laugh-lines-in": .8, "chin/chin-width-incr": .4, "ears/ear-scale-incr": .6, "ears/ear-lobe-incr": .7}),
    # a blade: long and narrow, high cheekbones, a big hooked nose, deep eyes
    "tariq": man(age=36, muscle=.60, weight=.30, **{"from": {"caucasian": .75, "african": .15, "asian": .10}}, face={
        "head/head-oval": .5, "head/head-scale-vert-incr": .4, "head/head-scale-horiz-decr": .55, "head/head-fat-decr": .5, "cheek/cheek-bones-incr": .7, "cheek/cheek-volume-decr": .9, "cheek/cheek-inner-decr": .5,
        "nose/nose-hump-incr": .65, "nose/nose-scale-depth-incr": .35, "nose/nose-scale-vert-incr": .10, "nose/nose-point-down": .3, "nose/nose-width1-incr": .3, "nose/nose-width3-decr": .2,
        "eyes/eye-push1-in": .3, "eyes/eye-trans-in": .3, "eyebrows/eyebrows-trans-down": .6, "eyebrows/eyebrows-trans-forward": .6, "eyebrows/eyebrows-angle-down": .5, "chin/chin-prominent-incr": .4, "chin/chin-height-incr": .35, "forehead/forehead-trans-backward": .4}),
    # a block: square jaw, wide apart eyes, a broad nose, full lips, a thick neck
    "teo": man(age=27, muscle=1.0, weight=.55, ideal=.75, **{"from": {"african": .62, "caucasian": .38}}, face={
        "head/head-square": .45, "head/head-scale-horiz-incr": .2, "head/head-scale-vert-decr": .3, "chin/chin-width-incr": .55, "chin/chin-bones-incr": .7, "chin/chin-cleft-incr": .8, "chin/chin-prominent-incr": .35,
        "nose/nose-scale-horiz-incr": .4, "nose/nose-flaring-incr": .5, "nose/nose-curve-concave": .3, "eyes/eye-trans-out": .45, "eyes/eye-corner2-up": .3, "mouth/mouth-scale-horiz-incr": .4, "mouth/mouth-angles-up": .55, "mouth/mouth-dimples-in": .7,
        "neck/neck-scale-horiz-incr": .5, "neck/neck-scale-depth-incr": .3, "eyebrows/eyebrows-trans-up": .2, "torso/torso-vshape-incr": .4}),
    # round and full, a high round forehead, large calm eyes, very full lips
    "amara": woman(age=30, muscle=.62, weight=.88, cup=.62, **{"from": {"african": 1.0}}, face={
        "head/head-round": .75, "head/head-fat-incr": .3, "forehead/forehead-nubian-incr": .5, "forehead/forehead-scale-vert-incr": .3, "cheek/cheek-volume-incr": .5, "cheek/cheek-trans-up": .4, "chin/chin-height-decr": .35, "neck/neck-double-incr": .25,
        "nose/nose-scale-vert-decr": .35, "nose/nose-scale-horiz-incr": .25, "eyes/eye-scale-incr": .5, "eyes/eye-height2-incr": .3, "eyebrows/eyebrows-trans-up": .3, "mouth/mouth-upperlip-volume-incr": .35, "mouth/mouth-lowerlip-volume-incr": .45}),
    # small and pointed like a cat: very large eyes, a tiny turned-up nose, a thin mouth, ears that stand out
    "elena": woman(age=26, muscle=.62, weight=.42, cup=.30, **{"from": {"caucasian": 1.0}}, face={
        "head/head-invertedtriangular": .85, "head/head-scale-vert-decr": .25, "chin/chin-triangle": .7, "chin/chin-width-decr": .4, "chin/chin-height-decr": .3, "cheek/cheek-bones-incr": .7, "cheek/cheek-volume-decr": .4,
        "nose/nose-scale-vert-decr": .4, "nose/nose-scale-horiz-decr": .5, "nose/nose-point-up": .75, "nose/nose-curve-concave": .6, "nose/nose-base-up": .3, "eyes/eye-scale-incr": .65, "eyes/eye-height2-incr": .35, "eyes/eye-bag-incr": .45,
        "eyebrows/eyebrows-angle-up": .5, "mouth/mouth-scale-horiz-decr": .3, "mouth/mouth-upperlip-volume-incr": .15, "mouth/mouth-lowerlip-volume-incr": .3, "ears/ear-wing-incr": .30}),
    # a soft oval, almond eyes that rise to the outside, a fine straight nose, a full small mouth
    "priya": woman(age=31, muscle=.50, weight=.40, cup=.78, firm=.8, ideal=.8, **{"from": {"caucasian": .72, "asian": .16, "african": .12}}, face={
        "head/head-oval": .8, "head/head-scale-horiz-decr": .15, "chin/chin-width-decr": .35, "cheek/cheek-bones-incr": .35, "cheek/cheek-volume-incr": .15, "nose/nose-scale-horiz-decr": .3, "nose/nose-greek-incr": .25, "nose/nose-scale-depth-decr": .15,
        "nose/nose-point-width-decr": .4, "eyes/eye-scale-incr": .6, "eyes/eye-corner2-up": .65, "eyes/eye-corner1-down": .3, "eyebrows/eyebrows-trans-up": .3, "eyebrows/eyebrows-angle-up": .2, "mouth/mouth-scale-horiz-decr": .15,
        "mouth/mouth-upperlip-volume-incr": .55, "mouth/mouth-lowerlip-volume-incr": .6, "mouth/mouth-cupidsbow-incr": .5, "mouth/mouth-angles-up": .25}),
    # flat and wide cheekbones, narrow eyes without a crease, a low short nose, lines from thirty years of nights
    "ye": woman(age=56, muscle=.48, weight=.45, cup=.42, firm=.4, **{"from": {"asian": 1.0}}, face={
        "head/head-diamond": .7, "cheek/cheek-bones-incr": .9, "cheek/cheek-volume-decr": .3, "chin/chin-width-decr": .2, "nose/nose-scale-depth-decr": .2, "eyes/eye-height2-decr": .25, "eyes/eye-corner2-up": .4, "eyes/eye-epicanthus-in": .5, "eyes/eye-eyefold-down": .6,
        "eyes/eye-bag-incr": .5, "mouth/mouth-laugh-lines-in": .5, "mouth/mouth-angles-down": .2, "mouth/mouth-scale-horiz-incr": .1, "eyebrows/eyebrows-trans-up": .2}),
}
