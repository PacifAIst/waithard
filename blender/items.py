"""What one can find: snowball, basketball, sweep, hatch point and the broken salt shotgun. Centimetres, z up, the middle at zero."""
import numpy as np
from clay import *
from clothes import Piece, blend, DIRT
from iron import RUST, least, rusty, slab

def turned_(x, y, a): return x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)

# ---------------------------------------------------------------- pressed by cold hands, with some of the yard in it

def snowball(p):
    x, y, z = p
    d = ball(p, (0, 0, 0), 5.7) + .34 * clouds(x * .30, y * .30, z * .30, 3, 201) + .10 * clouds(x * 1.1, y * 1.1, z * 1.1, 3, 202)
    for c in ((5.6, 1.5, 1.2), (4.6, -2.6, 3.2), (-3.9, 4.0, 2.6)): d = cut(d, ball(p, np.multiply(c, 1.18), 1.75), 1.1)      # dents of fingers
    return d

def snow_look(p):
    x, y, z = p
    n, fine = clouds(x * .5, y * .5, z * .5, 4, 203), clouds(x * 2.6, y * 2.6, z * 2.6, 3, 204)
    c = np.array([.66, .74, .83]) * (1 + .10 * n + .07 * fine)[:, None]
    c = blend(c, np.array([.36, .46, .62]), .55 * step(.0, -.55, n))
    bits = step(.56, .66, clouds(x * 1.5, y * 1.5, z * 1.5, 2, 205))
    return blend(c, DIRT * .8, bits), np.where(bits > .5, .8, .42 + .2 * fine)

# ---------------------------------------------------------------- somebody's last game, long ago

def seams(p, r):
    """How far it is to one of the lines of a basketball, along the surface."""
    n = [a / 12 for a in p]
    big = least(np.abs(n[0]), np.abs(n[2]))
    curve = np.abs(np.abs(n[0]) - .60 - .30 * n[2] ** 2 + .10 * n[1] ** 2)
    return np.minimum(big, curve * .80) * r

def basketball(p):
    x, y, z = p
    flat = .55 * np.exp(-((np.hypot(x - 3, y + 2) / 7) ** 2)) * (z > 0)                 # not quite enough air
    r = length(x, y, z)
    return r - 12.1 + flat + .28 * step(.62, .18, seams(p, 12.1)) + .05 * clouds(x * .2, y * .2, z * .2, 3, 211)

def leather(p):
    x, y, z = p
    k = seams(p, 12.1)
    big, mid, fine = clouds(x * .11, y * .11, z * .11, 4, 212), clouds(x * .42, y * .42, z * .42, 4, 213), clouds(x * 2.2, y * 2.2, z * 2.2, 3, 214)
    c = np.array([.42, .125, .030]) * (1 + .22 * mid + .12 * fine)[:, None]
    c = blend(c, np.array([.20, .085, .040]), .75 * step(.05, .55, big + .4 * mid))                                       # worn smooth
    c = blend(c, np.array([.52, .30, .16]), .6 * step(.50, .72, mid + .5 * fine))                                         # scuffed
    c = blend(c, np.array([.014, .012, .011]), step(.70, .30, k))
    return blend(c, DIRT, .5 * step(.1, .6, clouds(x * .16, y * .16, z * .16, 4, 215))), np.clip(.62 + .15 * fine + .15 * big, .3, .95)

def pebbles(p): return .035 * np.sin(p[0] * 9.5) * np.sin(p[1] * 9.5) * np.sin(p[2] * 9.5) * step(.4, .9, seams(p, 12.1)) + .02 * clouds(p[0] * 1.3, p[1] * 1.3, p[2] * 1.3, 3, 216)

# ---------------------------------------------------------------- a mine as in the old game with the little squares, built from a stove lid

HORNS = [(np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)) for b, n, o in ((np.radians(14), 6, 0), (np.radians(50), 4, .4)) for a in o + np.arange(n) * 2 * np.pi / n]

def sweep(p):
    x, y, z = p
    r = np.hypot(x, y)
    body = both(egg([x, y, z], (0, 0, 1.2), (11.0, 11.0, 9.2)), -(z - .2), 1.0)
    foot = np.maximum(r - 13.4 - .35 * np.cos(np.arctan2(y, x) * 10), np.abs(z - .9) - .9)
    band = np.sqrt((r - 10.9) ** 2 + ((z - 2.7) * 1.0) ** 2) - .75
    d = least(join(body, foot, 1.2), band)
    for n in HORNS:
        a = [n[0] * 9.2, n[1] * 9.2, 1.2 + n[2] * 7.6]; b = [n[0] * 13.0, n[1] * 13.0, 1.2 + n[2] * 10.8]
        d = least(join(d, limb(p, a, b, 1.35, 1.0), .7), ball(p, b, 1.45))
    lamp = least(np.maximum(r - 2.6, np.abs(z - 10.2) - .8), egg(p, (0, 0, 11.0), (1.9, 1.9, 2.1)))
    for i in range(6):
        a = i * np.pi / 3 + .5
        d = least(d, egg(p, (12.0 * np.cos(a), 12.0 * np.sin(a), 1.8), (.8, .8, .55)))
    return least(d, lamp)

def sweep_marks(p, c, r):
    x, y, z = p
    far = np.hypot(x, y)
    glass = step(.25, .05, egg(p, (0, 0, 11.0), (1.9, 1.9, 2.1)))
    old = clouds(x * .5, y * .5, z * .5, 4, 223)
    # a hazard band, painted by hand
    around = np.arctan2(y, x) * 3.2
    stripe = step(-.12, .12, np.sin(around * 2.5 + z * .8)) * step(7.0, 6.7, z) * step(4.1, 4.4, z) * (far > 6)
    band = step(7.0, 6.7, z) * step(4.1, 4.4, z) * (far > 6)
    k = band * step(.40, .18, old)
    c = blend(c, np.array([.030, .026, .022]), .9 * k)
    c = blend(c, np.array([.60, .31, .035]) * (1 + .2 * old)[:, None], k * stripe)
    return blend(c, np.array([.75, .28, .05]), glass), np.where(glass > .5, .12, r)

# ---------------------------------------------------------------- a medal that looks like the lid of the hatch

def hatch_point(p):
    """Stands on its edge and looks towards -y."""
    x, y, z = p[0], p[1], p[2]
    r = np.hypot(x, z)
    d = np.maximum(r - 8.2, np.abs(y) - .75)
    rim = np.sqrt((r - 7.7) ** 2 + (y * .9) ** 2) - 1.05
    d = join(d, rim, .5)
    for side in (-1, 1):
        f = y * side
        for h in range(12):
            a = np.radians(h * 30)
            u, v = x * np.sin(a) + z * np.cos(a), x * np.cos(a) - z * np.sin(a)
            mark = np.maximum(np.maximum(np.abs(u - 5.6) - (.95 if h % 3 == 0 else .4), np.abs(v) - (.36 if h % 3 == 0 else .3)), np.abs(f - .85) - .28)
            d = np.minimum(d, mark - .08)
        long_ = np.maximum(np.maximum(np.abs(x) - .42, np.abs(z - 2.2) - 2.6), np.abs(f - .95) - .30)
        short = np.maximum(np.maximum(np.abs(z) - .46, np.abs(x * side - 1.5) - 1.9), np.abs(f - .95) - .30)
        d = least(d, long_ - .1, short - .1, np.maximum(np.hypot(x, z) - .95, np.abs(f - 1.0) - .45))
    loop = np.sqrt((np.hypot(x, z - 10.0) - 1.5) ** 2 + y ** 2) - .5
    return least(d, loop)

def brass(p):
    x, y, z = p
    n, fine = clouds(x * .30, y * .30, z * .30, 4, 231), clouds(x * 1.8, y * 1.8, z * 1.8, 3, 232)
    deep = step(1.0, .7, np.abs(y)) * step(7.0, 6.6, np.hypot(x, z))
    c = np.array([.62, .36, .085]) * (1 + .18 * n + .10 * fine)[:, None]
    c = blend(c, np.array([.10, .055, .020]), .72 * deep)
    c = blend(c, np.array([.16, .22, .13]), .45 * step(.25, .65, n))
    return c, np.clip(.34 + .22 * n + .25 * deep, .2, .9)

# ---------------------------------------------------------------- two barrels, sawn off, and held together by tape and wire. It is loaded with salt

def shotgun(p):
    """Lies along x, the muzzles towards +x."""
    x, y, z = p
    d = None
    for s in (-1, 1):
        b = np.maximum(np.hypot(y - 1.55 * s, z - 1.0) - 1.42 + .15 * np.exp(-((x - 29.4) / .9) ** 2) * -1, np.abs(x - 11) - 19.0 - .5 * s)
        b = np.maximum(b, -np.maximum(np.hypot(y - 1.55 * s, z - 1.0) - 1.02, 22 - x))
        d = b if d is None else np.minimum(d, b)
    rib = block(p, (11, 0, 2.3), (18.5, .55, .35), .15)
    fore = both(egg(p, (6, 0, -1.2), (10.5, 2.7, 2.5)), z - .6, .4)
    lock = block(p, (-10.5, 0, .1), (4.6, 2.15, 2.7), .8)
    grip = cord(p, [(-13, 0, .2), (-17.5, 0, -1.2), (-22, 0, -4.4), (-26, 0, -7.4)], [2.35, 1.9, 2.0, 2.5])
    guard = np.maximum(np.sqrt((np.hypot((x + 11.2) / 1.25, z + 4.0) - 2.4) ** 2 + y ** 2) - .38, z + 2.2)
    trigger = cord(p, [(-10.6, 0, -2.0), (-11.4, 0, -3.6), (-10.9, 0, -4.8)], .38)
    cocks = least(*[cord(p, [(-9.4, 1.35 * s, 2.4), (-11.0, 1.35 * s, 4.2), (-12.9, 1.35 * s, 4.0)], [.75, .62, .5]) for s in (-1, 1)])
    out = least(d, rib, join(join(fore, lock, .8), grip, 1.0), guard, trigger, cocks)
    for at, w in ((14.0, 2.4), (-17.0, 2.6)):                                                                              # the tape
        t = np.sqrt((y / 3.25) ** 2 + ((z - (.7 if at > 0 else -1.0)) / (2.15 if at > 0 else 2.35)) ** 2) - 1
        out = least(out, np.maximum(t * 2.1, np.abs(x - at) - w + .22 * np.sin(y * 2.1 + z)))
    for i in range(5):                                                                                                     # the wire
        out = least(out, np.sqrt((np.sqrt((y / 1.5) ** 2 + ((z - .9) / .78) ** 2) - 2.15) ** 2 * 1.0 + (x - 20.6 - i * .75 - .3 * np.sin(np.arctan2(z, y))) ** 2) - .26)
    return out

def gun_look(p):
    x, y, z = p
    iron_, relief = rusty((.030, .032, .034), 241, .60)
    c, r = iron_(p)
    grain = clouds(x * .16, y * .9, z * .9, 4, 242)
    wood = step(-14.4, -15.2, x) + step(.75, .45, z) * step(-4.9, -4.3, x) * step(16.8, 16.2, x) * step(-.25, .25, 2.6 - np.abs(y) + .0 * x) * (z < .7)
    wood = np.clip(wood, 0, 1)
    w = np.array([.135, .058, .022]) * (1 + .55 * grain)[:, None]
    w = blend(w, np.array([.035, .018, .010]), .6 * step(.1, .6, clouds(x * .2, y * .2, z * .2, 4, 243)))
    c, r = blend(c, w, wood), np.where(wood > .5, .62 + .1 * grain, r)
    tape = np.maximum(step(2.55, 2.35, np.abs(x - 14.0)), step(2.75, 2.55, np.abs(x + 17.0)))
    near = np.abs(np.where(x > 0, np.sqrt((y / 3.25) ** 2 + ((z - .7) / 2.15) ** 2), np.sqrt((y / 3.25) ** 2 + ((z + 1.0) / 2.35) ** 2)) - 1) < .14
    k = tape * near
    t = np.array([.30, .28, .24]) * (1 + .22 * clouds(x * .7, y * .7, z * .7, 3, 244))[:, None]
    c, r = blend(c, t, k), np.where(k > .5, .55, r)
    salt = step(28.2, 30.0, x) * step(.1, .4, clouds(x * 1.4, y * 1.4, z * 1.4, 3, 245) + .25)
    return blend(c, np.array([.62, .62, .60]), .7 * salt), r

def gun_relief(p): return .04 * clouds(p[0] * .9, p[1] * .9, p[2] * .9, 4, 246)

def items():
    return [
        Piece("snowball", snowball, ((-7, -7, -7), (7, 7, 7)), .16, 1100, (snow_look, lambda p: .05 * clouds(p[0] * 2.2, p[1] * 2.2, p[2] * 2.2, 3, 206))),
        Piece("basketball", basketball, ((-13, -13, -13), (13, 13, 13)), .25, 1800, (leather, pebbles)),
        Piece("sweep", sweep, ((-16, -16, -1), (16, 16, 15)), .22, 1500, rusty((.048, .056, .050), 221, .45, sweep_marks)),
        Piece("hatch_point", hatch_point, ((-9.6, -2, -9.6), (9.6, 2, 12.4)), .13, 1200, (brass, lambda p: .02 * clouds(p[0] * 1.2, p[1] * 1.2, p[2] * 1.2, 3, 233))),
        Piece("shotgun", shotgun, ((-30, -5, -11), (32, 5, 6)), .19, 2000, (gun_look, gun_relief)),
    ]
