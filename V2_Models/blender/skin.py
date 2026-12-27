"""Skin of the new people: colour, shine and fine relief. Everything is painted by formula, no photo of anybody is in it.
`c` are places on the plugin's plain head (from the point between the eyes, centimetres), so a mouth is a mouth on every face.
`p` are places on this very person, for everything that comes by chance."""
import numpy as np
from clay import *
import body, people

HEAD = body.HEAD

def mix(a, to, k): return a * (1 - k[:, None]) + np.asarray(to) * k[:, None]

def folds(c, w):
    """What age and moods have pressed into a face. Above zero goes into the skin."""
    side, y, z = c
    x = np.abs(side)
    front = step(3.5, 6.5, y)
    f, o = w["folds"], 0
    o = o + .030 * f * bell(cord([x, y, z], [(1.75, 9.4, -4.2), (2.75, 8.8, -5.6), (3.35, 7.9, -7.2), (3.45, 7.2, -8.8)], 0.0), .22)
    for i, h in enumerate((4.0, 5.1, 6.2, 7.2)):
        o = o + .020 * f * bell(z - h - .30 * np.cos(x * .5) - .12 * np.sin(side * 1.1 + i * 2) - .1 * cloud(side * .7, 0 * z + i, 0 * z, 4), .11) * step(5.4, 2.4, x) * front
    o = o + .034 * f * bell(x - .62 - .06 * z, .13) * step(1.0, 1.7, z) * step(3.8, 2.8, z) * front
    for a in (-.62, -.25, .15, .55): o = o + .016 * f * bell(z + .1 - a * (x - 4.5) - .06 * np.sin(x * 5), .07) * step(4.75, 5.1, x) * step(6.8, 5.9, x)
    for a in (0, .45, .85): o = o + .012 * f * bell(z + 1.75 + a - .10 * (x - 3.2) ** 2, .07) * step(1.3, 2.0, x) * step(5.0, 4.4, x) * step(6, 7, y)
    for a in (0, 2.6, 5.0): o = o + .030 * f * bell(z + 13.8 + a + .10 * np.sin(side) + .03 * x * x, .16) * step(1.5, 3.0, y + .25 * x)
    return o

def brow(c, w):
    side, y, z = c
    x = np.abs(side)
    return cord([x, 0 * y, z - w["brow_line"] - w["lift"] * step(-.5, -3, side)], people.brow_path(w), [.34, .40, .34, .08]) + .12 * (1 - w["brows"])

def stubble(c, w):
    """Where a beard grows."""
    side, y, z = c
    x = np.abs(side)
    line_ = -5.6 + np.clip(7.8 - y, 0, 7) * .55
    g = step(.8, -.8, z - line_) * step(-16.5, -12.5, z) * step(-3.0, -1.0, y + .25 * (z + 6))
    return g * (1 - .7 * bell(cord([x, y, z], [(1.5, 9.4, -9.4), (2.4, 8.8, -8.8)], 0.0), .45))

def paint(c, p, a, w):
    """`a` has the masks: lips, inner (mouth), lids (the edge of the lids), ear, nail, knuckle, back (of a hand), face. Returns colour, roughness, height."""
    side, y, z = c
    x = np.abs(side)
    q = [x, y, z]
    P = [p[i] - HEAD[i] for i in range(3)]
    n = lambda k, o, s: clouds(P[0] * k, P[1] * k, P[2] * k, o, s)
    tone = np.array(w["tone"], float)
    dark = np.clip(1.25 - tone.mean() * 3.2, 0, 1)                                # the darker, the less one sees of the blood
    face, head_ = a["face"], step(-24, -20, z)
    big, mid, small, tiny = n(.22, 3, 1), n(.9, 3, 5), n(3.2, 3, 9), n(9, 2, 13)
    col = tone * (1 + .10 * big + .09 * mid + .07 * small)[:, None]
    # three belts, as painters know them: yellowish brow, red middle, bluish jaw
    col = mix(col, tone * [1.10, 1.06, .92], .35 * step(1.5, 4, z) * face)
    nose, cheek = bell(ball(q, (0, 10.6, -4.4), 0), 1.9), bell(ball(q, (4.6, 7.4, -3.6), 0), 2.3)
    red = w["red"] * (.62 * nose + .42 * cheek + .20 * bell(ball(q, (0, 9.4, -10.2), 0), 1.6) + .55 * a["ear"] + .55 * a["knuckle"] + .30 * bell(ball(q, (3.1, 8.2, .8), 0), 1.2)) * (1 + .55 * mid)
    col = mix(col, tone * ([1.05, .58, .54] if dark < .6 else [1.05, .74, .70]), np.clip(red, 0, .85))
    vein = step(.93, .995, 1 - np.abs(n(1.5, 2, 21))) * (nose + .7 * cheek) * (1 - dark)
    col = mix(col, tone * [.95, .35, .36], .45 * w["folds"] * vein)
    col = mix(col, tone * [.62, .52, .58], np.clip(.26 + .42 * w["bags"], 0, .8) * bell(cord(q, [(1.7, 8.0, -1.25), (3.1, 8.1, -1.75), (4.5, 7.2, -1.35)], 0.0), .62) * face)
    col = mix(col, tone * [.72, .55, .55], .45 * bell(cord(q, [(1.7, 8, .9), (3.1, 8.3, 1.25), (4.7, 7.3, .7)], 0.0), .55) * face)
    deep = np.clip(folds(c, w), 0, .1)
    col = col * (1 - 5.0 * deep)[:, None]
    # freckles, moles, spots of age
    if w["freckles"]:
        f = step(.34, .60, n(4.4, 1, 40)) * np.clip(1.25 * bell(ball(q, (2.4, 9.0, -2.4), 0), 4.0) + .25, 0, 1)
        g = step(.40, .62, n(8.5, 1, 41)) * np.clip(1.2 * bell(ball(q, (2.4, 9.0, -2.4), 0), 3.6) + .1, 0, 1)
        col = mix(col, tone * [.66, .44, .34], np.clip(.62 * f + .45 * g, 0, .8) * w["freckles"])
    mole = step(.80, .86, n(1.15, 1, 44))
    col = mix(col, tone * .30, .85 * mole * face)
    if w["folds"] > .8: col = mix(col, tone * [.62, .48, .40], .45 * step(.38, .62, n(1.5, 2, 46)) * step(0, 4, z + .8 * (x - 4)))
    # hair that was shaved, or grows
    grows = stubble(c, w) * step(.5, .15, a["lips"])
    dots = step(.05, .55, cloud(P[0] * 13, P[1] * 13, P[2] * 13, 9))
    hair = np.array(w["hair"], float)
    white = step(.15, .6, cloud(P[0] * 11, P[1] * 11, P[2] * 11, 12)) * w["grey"] * 1.6
    col = mix(col, tone * [.55, .56, .62], .55 * w["beard"] * grows)
    col = mix(col, hair * 1.4 + np.array([.22, .21, .20]) * np.clip(white, 0, 1)[:, None], np.clip(w["beard"] * grows * dots, 0, 1) * .9)
    if w["whiskers"] == "full":
        thick = step(.0, .3, people.full_beard(x, y, z, w))
        col = mix(col, hair * (.8 + .8 * step(-.5, .7, clouds(P[0] * 5, P[1] * 5, P[2] * 1.2, 3, 78)))[:, None], thick * .95)
    b = brow(c, w)
    strands = cloud(P[0] * 6 + P[2] * 2, P[1] * 3, P[2] * 10 - np.abs(P[0]) * 4, 15)
    col = mix(col, np.array(hair if w["brow_hair"] is None else w["brow_hair"]) * 1.1 + tone * .15, .72 * step(.20, -.22, b + .16 * strands) * step(5, 6.5, y))
    g = people.scalp(c, w) + .35 * clouds(P[0] * 1.3, P[1] * 1.3, P[2] * 1.3, 3, 20)
    col = mix(col, hair * (.8 + .5 * clouds(P[0] * 6, P[1] * 6, P[2] * 2, 3, 30))[:, None], .93 * step(-.25, .85, g + .3 * small) * head_ * (1 - a["ear"]))
    # lips and lids
    lips = step(.25, .75, a["lips"] + .10 * small)
    crease = np.abs(np.sin(side * 7.5 + 1.1 * cloud(side * 1.5, z * 1.5, 0 * z, 33)))
    col = mix(col, tone * np.array(w["lipstick"]) * (.86 + .16 * crease)[:, None], .82 * lips)
    col = mix(col, tone * np.array(w["lipstick"]) * .30, .85 * bell(z + 7.50 + .05 * np.cos(x * 3), .075) * step(2.55, 2.35, x) * step(7.5, 8.2, y))
    col = mix(col, [.13, .030, .026], step(.45, .75, a["inner"]))
    col = mix(col, tone * [1.0, .50, .46], .75 * step(.35, .8, a["lids"]))
    col = mix(col, [.02, .010, .008], .80 * w["lashes"] ** .5 * bell(a["lids"] - .42, .20) * step(-.5, .2, z))
    # hands
    col = mix(col, np.minimum(tone * [1.18, 1.02, 1.0] + .05, 1), .75 * step(.4, .7, a["nail"]))
    col = mix(col, [.05, .035, .025], .65 * bell(a["nail"] - .45, .16) * step(-20, -30, z))
    col = mix(col, np.minimum(tone * [1.35, 1.10, 1.02] + .03 * dark, 1), .55 * a["palm"])
    # weeks in a shack
    dirt = step(.02, .55, n(.22, 4, 60) + .30 * n(1.5, 3, 61)) * step(.6, -.3, g * head_ - (1 - head_))
    col = mix(col, [.052, .036, .023], np.clip(w["grime"] * (.36 * dirt + .30 * step(.0, .5, n(.35, 4, 62)) * (1 - head_)), 0, .8))
    rough = .50 - .13 * nose - .07 * step(2, 5, z) * face - .06 * red + .10 * grows * w["beard"] + .05 * small + .14 * dirt * w["grime"]
    rough = np.where(lips > .5, .36, rough) - .15 * step(.4, .7, a["nail"])
    for i, (points, wide) in enumerate(w["cuts"]):
        d = cord(c, points, 0.0)
        e = clouds(P[0] * 2.5, P[1] * 2.5, P[2] * 2.5, 2, 62 + i)
        col = mix(col, tone * [1.0, .45, .42], .6 * bell(d, wide * 3.2))
        col = mix(col, [.080, .005, .004], .95 * step(wide, wide * .35, d + wide * .6 * e))
        low = points[-1]
        run = step(.13 + .07 * e, .03, np.abs(side - low[0] - .10 * np.sin(z * 1.3))) * step(low[2] + .1, low[2] - .2, z) * step(low[2] - 3.0, low[2] - 2.2, z + .8 * e) * step(4, 6, y)
        col = mix(col, [.095, .005, .004], .8 * run)
        rough = rough - .2 * run
    # relief, in centimetres: pores, creases, and what lies under the skin
    pore = np.maximum(cloud(P[0] * 11, P[1] * 11, P[2] * 11, 70), 0) ** 2
    h = -.0085 * pore * (.35 + .9 * nose + .9 * cheek + .35 * face) * w["pores"] + .0040 * tiny + .0060 * small * (.5 + .5 * w["folds"])
    h = h - folds(c, w) * (1 + .3 * mid) - .012 * lips * crease ** 6 - .016 * a["crease"]
    h = h + .010 * grows * dots * w["beard"] + .012 * step(.1, -.2, b) * strands * step(5, 6.5, y) + .02 * mole
    h = h - .03 * bell(z + 7.50 + .05 * np.cos(x * 3), .06) * step(2.55, 2.35, x) * step(7.5, 8.2, y)
    return np.clip(col, 0, 1), np.clip(rough, .24, .9), h
