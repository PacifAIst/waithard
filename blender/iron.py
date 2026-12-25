"""The things in the cabin that are not made of boards: hatch, locker, stove, lamps and what lies around. Centimetres, z up."""
import numpy as np
from clay import *
from clothes import Piece, blend, DIRT

RUST = np.array([[.010, .0055, .004], [.040, .014, .007], [.115, .036, .011], [.24, .075, .018], [.36, .135, .034]])

def turned(p, profile, squash=1.0):
    """Something from the lathe. `profile(r, z)` is a distance in the half plane."""
    return profile(np.sqrt(p[0] ** 2 + (p[1] / squash) ** 2), p[2])

def slab(a, b, ra, rb, k=0.0):
    x, y = np.abs(a) - ra + k, np.abs(b) - rb + k
    return np.sqrt(np.maximum(x, 0) ** 2 + np.maximum(y, 0) ** 2) + np.minimum(np.maximum(x, y), 0) - k

def least(*d):
    out = d[0]
    for e in d[1:]: out = np.minimum(out, e)
    return out

def rusty(paint=None, seed=0, much=.5, extra=None, rough=.74, clean=0.0):
    """Iron that somebody painted once. `much` is how much of it is rust now."""
    def look(p):
        x, y, z = p
        big, mid, fine = clouds(x * .045, y * .045, z * .045, 4, seed), clouds(x * .19, y * .19, z * .19, 4, seed + 1), clouds(x * 1.3, y * 1.3, z * 1.3, 3, seed + 2)
        t = np.clip(.46 + .55 * big + .42 * mid + .30 * fine - clean, 0, 1) * (len(RUST) - 1)
        c = np.stack([np.interp(t, np.arange(len(RUST)), RUST[:, i]) for i in range(3)], 1)
        r = np.full(len(x), rough) + .12 * fine
        if paint is not None:
            chip = big * .9 + .75 * mid + .28 * fine + (much - .5) * 1.5
            on = step(.06, -.02, chip)
            tone = np.array(paint) * (1 + .20 * mid + .10 * fine)[:, None]
            tone = blend(tone, RUST[2] * .8, .55 * step(.25, .75, clouds(x * .25, y * .25, z * .035, 3, seed + 6)))        # runs down from the chips
            c, r = blend(c, tone, on), np.where(on > .5, .52 + .15 * fine, r)
            c = c * (1 - .45 * bell(chip - .03, .035))[:, None]
        if extra: c, r = extra(p, c, r)
        dirt = step(0, .6, clouds(x * .08, y * .08, z * .08, 4, seed + 9))
        c = blend(c, DIRT * .55, .5 * dirt)
        return c, np.clip(r + .1 * dirt, .25, .95)
    def relief(p):
        x, y, z = p
        k = clouds(x * .045, y * .045, z * .045, 4, seed) * .9 + .75 * clouds(x * .19, y * .19, z * .19, 4, seed + 1) + .28 * clouds(x * 1.3, y * 1.3, z * 1.3, 3, seed + 2) + (much - .5) * 1.5
        return .035 * clouds(x * .9, y * .9, z * .9, 4, seed + 3) + (.05 * step(.06, -.02, k) if paint is not None else 0)
    return look, relief

# ---------------------------------------------------------------- the hatch, as in the logo

HINGE = np.array([0, -39.5, 3.4])
GREY = (.060, .078, .080)
WHITE = np.array([.50, .47, .40])

def rivets(p, places, r=1.15):
    d = None
    for x, y, z in places:
        e = egg(p, (x, y, z), (r, r, r * .62))
        d = e if d is None else np.minimum(d, e)
    return d

def frame(p):
    x, y, z = p
    d = np.maximum(slab(x, y, 48, 48, 5), np.abs(z - .4) - 2.5)
    d = cut(d, slab(x, y, 36.2, 36.2, 3), .6)
    lip = np.maximum(np.maximum(slab(x, y, 40, 40, 3), -slab(x, y, 33.4, 33.4, 3)), np.abs(z + 1.5) - .6)
    at = [(sx * 42.6, sy * t, 2.9) for sx in (-1, 1) for sy in (-1, 1) for t in (12, 40)] + [(sx * t, sy * 42.6, 2.9) for sx in (-1, 1) for sy in (-1, 1) for t in (30,)]
    knuckle = least(*[np.maximum(np.sqrt((y - HINGE[1]) ** 2 + (z - HINGE[2]) ** 2) - 1.9, np.abs(np.abs(x) - 18) - w) for w in (6.0,)])
    return least(join(d, knuckle, 1.0), lip, rivets(p, at))

CLOCK = (0, 1.5)

def lid(p):
    x, y, z = p
    d = np.maximum(slab(x, y, 35.6, 35.6, 3), np.abs(z - 1.7) - 1.3)
    rim = np.maximum(np.maximum(slab(x, y, 35.6, 35.6, 3), -slab(x, y, 30.2, 30.2, 2.5)), np.abs(z - 2.6) - 1.4)
    d = join(d, rim, .5)
    cx, cy = x - CLOCK[0], y - CLOCK[1]
    r = np.sqrt(cx * cx + cy * cy)
    ring = np.sqrt((r - 21.5) ** 2 + ((z - 4.0) * 1.15) ** 2) - 2.1
    d = join(d, ring, 1.0)
    d = least(d, np.maximum(r - 19.5, np.abs(z - 2.6) - .8))                                        # the face
    strap = None
    for s in (-1, 1):
        w = 3.6 - .9 * step(-20, -8, y)
        a = np.maximum(np.maximum(np.abs(x - 18 * s) - w, np.abs(y + 24.5) - 16), np.abs(z - 4.1) - .75)
        a = least(a, np.maximum(np.sqrt((x - 18 * s) ** 2 + (y + 9.5) ** 2) - 4.0, np.abs(z - 4.1) - .75))
        a = least(a, np.maximum(np.sqrt((y - HINGE[1]) ** 2 + (z - HINGE[2]) ** 2) - 2.3, np.abs(x - 18 * s) - 3.4))
        strap = a if strap is None else np.minimum(strap, a)
    strap = np.where(r < 23.8, np.maximum(strap, 23.8 - r), strap)
    d = least(d, strap - .15)
    grip = np.sqrt((np.sqrt((x / 1.9) ** 2 + ((y - 31.5) * 1.0) ** 2) - 3.4) ** 2 + (z - 4.6) ** 2) - .85
    d = least(d, np.maximum(grip, 31.0 - y - .8))
    at = [(s * 32.9, t, 3.9) for s in (-1, 1) for t in (-20, 0, 20, 33)] + [(s * t, 32.9, 3.9) for s in (-1, 1) for t in (20,)] + [(18 * s, t, 4.9) for s in (-1, 1) for t in (-33, -26)]
    return least(d, rivets(p, at), hands(p))

def hands(p):
    x, y, z = p[0] - CLOCK[0], p[1] - CLOCK[1], p[2]
    long_ = np.maximum(np.maximum(np.abs(x) - (1.25 - .25 * step(0, -16, y)), np.abs(y + 7.2) - 8.8), np.abs(z - 4.35) - .35)
    short = np.maximum(np.maximum(np.abs(y) - 1.35, np.abs(x - 5.2) - 6.6), np.abs(z - 4.0) - .35)
    hub = np.maximum(np.sqrt(x * x + y * y) - 2.3, np.abs(z - 4.2) - 1.1)
    return least(long_, short, hub) - .12

def lid_marks(p, c, r):
    x, y, z = p[0] - CLOCK[0], p[1] - CLOCK[1], p[2]
    old = clouds(p[0] * .30, p[1] * .30, p[2] * .3, 4, 77)
    far = np.sqrt(x * x + y * y)
    white = 0 * x
    for h in range(12):
        a = np.radians(h * 30)
        u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)                          # u goes out along the hour
        k = np.maximum(np.abs(u - 15.6) - 1.9, np.abs(v) - .8) if h % 3 == 0 else np.hypot(u - 16.2, v) - .85
        white = np.maximum(white, step(.18, -.12, k))
    white = white * (z > 3.1) * (far < 19)
    white = np.maximum(white, step(.25, .05, hands(p)) * (far > 2.4))
    dark = step(19.4, 18.8, far) * (z > 2.8) * step(.1, .3, hands(p))
    c = blend(c, np.array([.020, .021, .020]), .62 * dark)
    k = white * step(.42, .20, old)
    return blend(c, WHITE * (1 + .12 * old)[:, None], k), np.where(k > .5, .6, r)

def hatch():
    a = Piece("frame", frame, ((-50, -50, -4), (50, 50, 7)), .5, 1500, rusty(GREY, 3, .72))
    b = Piece("lid", lid, ((-38, -44, -1), (38, 38, 8)), .42, 3400, rusty(GREY, 11, .58, lid_marks))
    return [a, b]

# ---------------------------------------------------------------- the locker in the short walls

SAGE = (.105, .135, .098)

def locker_box(p):
    """The opening looks towards +y. y = 0 is the wall."""
    x, y, z = p
    out = block(p, (0, -17, 101), (43, 19, 101), .8)
    d = np.maximum(out, -block(p, (0, -15.0, 101), (40.6, 19, 97.5), .5))
    flange = np.maximum(np.maximum(slab(x, z - 101, 48, 106, 1.5), -slab(x, z - 101, 40.6, 97.5, .5)), np.abs(y - .8) - 1.0)
    shelf = block(p, (0, -18, 158), (41, 16, .7), .2)
    rod = np.maximum(np.sqrt((y + 17) ** 2 + (z - 150) ** 2) - .9, np.abs(x) - 41)
    hook = least(*[np.abs(np.sqrt((x - s) ** 2 + (z - 145.6) ** 2) - 2.6) - .35 + 9 * (np.abs(y + 17) > .5) + 0 * x for s in (-14, 9)])
    at = [(s * 44.6, 2.0, h) for s in (-1, 1) for h in (12, 70, 132, 192)]
    d = least(d, flange, shelf, rod, np.maximum(hook, np.abs(y + 17) - .6))
    for a in at: d = np.minimum(d, egg(p, a, (1.1, .8, 1.1)))
    return d

DOOR = np.array([-39.6, 1.2, 0])                                                   # the hinge

def locker_door(p):
    x, y, z = p
    bent = .7 * np.exp(-(((x - 6) / 17) ** 2 + ((z - 72) / 22) ** 2)) + .35 * np.exp(-(((x + 14) / 11) ** 2 + ((z - 128) / 15) ** 2))      # someone has kicked it
    y = y + bent
    d = block([x, y, z], (0, 1.2, 101), (39.4, .9, 96.4), .4)
    fold = np.maximum(slab(x, z - 101, 39.4, 96.4, 1), -slab(x, z - 101, 36.4, 93.4, 1))
    d = least(d, np.maximum(fold, np.abs(y - 1.9) - .9))
    for mid in (166, 34):
        for i in range(5):
            h = mid + (i - 2) * 6.2
            slit = block([x, y, z], (0, 1.6, h), (21, 3.2, .75), .3)
            hood = block([x, y - .55 * (h + 1.6 - z), z], (0, 1.9, h + 1.7), (22.5, .55, 2.0), .3)
            d = least(cut(d, slit, .2), hood)
    plate = np.maximum(slab(x - 31, z - 101, 3.4, 11, .8), np.abs(y - 2.8) - .5)
    lever = least(limb([x, y, z], (31, 4.4, 104), (31, 5.6, 88), 1.25, 1.0), limb([x, y, z], (31, 2, 104), (31, 5.0, 104), 1.7, 1.5))
    knuckle = np.maximum(np.sqrt((x - DOOR[0]) ** 2 + (p[1] - DOOR[1] - .6) ** 2) - 1.25, np.minimum(np.abs(z - 30), np.abs(z - 172)) - 7)
    return least(d, plate, lever, knuckle)

def scratches(p, c, r):
    """Somebody counted the hours here."""
    x, y, z = p
    k = 0 * x
    for row in range(3):
        for five in range(3 - (row == 2)):
            for i in range(5):
                u, v = x - (-24 + five * 13), z - (129 - row * 9)
                d = np.hypot(np.abs(u - i * 1.9 - .06 * v) * 1.0, np.maximum(np.abs(v) - 2.8, 0)) if i < 4 else np.abs(v - (u - 3) * .62) + 9 * (np.abs(u - 3) > 4.6)
                k = np.maximum(k, step(.34, .12, d + .10 * cloud(x * .9, z * .9, 0 * x, 3)))
    k = k * (y > 1.4)
    return blend(c, np.array([.34, .31, .26]), .8 * k), np.where(k > .5, .45, r)

def locker():
    a = Piece("box", locker_box, ((-50, -38, -2), (50, 5, 210)), .62, 2600, rusty(SAGE, 21, .55))
    b = Piece("door", locker_door, ((-43, -2, 1), (42, 9, 200)), .5, 3600, rusty(SAGE, 27, .42, scratches))
    return [a, b]

# ---------------------------------------------------------------- what stands and lies around

def shade(p):
    """A lamp of enamelled iron. The middle of the bulb is the origin."""
    r, z = np.hypot(p[0], p[1]), p[2]
    edge = np.interp(z, [-3.5, -2, 1, 4, 7, 9.5, 13], [18.5, 17.2, 13.5, 8.8, 4.6, 3.1, 2.7])
    d = np.maximum(np.abs(r - edge) * .62 - .52, np.abs(z - 4.6) - 8.2)
    curl = np.hypot(r - 18.4, z + 3.4) - .6
    cap = np.maximum(r - 3.0, np.abs(z - 11.5) - 2.6)
    ring = np.sqrt((np.hypot(p[0], z - 16.0) - 1.9) ** 2 + p[1] ** 2) - .35
    socket = np.maximum(r - 1.9, np.abs(z - 6.4) - 3.0)
    return least(d, curl, join(cap, d, .5), ring, socket)

def shade_look(p, c, r):
    inside = step(.0, .25, np.interp(p[2], [-3.5, -2, 1, 4, 7, 9.5, 13], [18.5, 17.2, 13.5, 8.8, 4.6, 3.1, 2.7]) - np.hypot(p[0], p[1])) * (p[2] < 8)
    return blend(c, np.array([.42, .38, .29]) * (1 + .2 * clouds(p[0] * .3, p[1] * .3, p[2] * .3, 3, 6))[:, None], inside * step(.45, .1, clouds(p[0] * .25, p[1] * .25, p[2] * .25, 4, 5))), r

def bulb(p): return least(egg(p, (0, 0, 0), (2.9, 2.9, 3.3)), np.maximum(np.hypot(p[0], p[1]) - 1.4, np.abs(p[2] - 3.4) - 1.6))

def barrel(p):
    a = np.arctan2(p[1], p[0])
    r, z = np.hypot(p[0], p[1]), p[2]
    wide = 30.5 - 5.6 * ((z - 43) / 43) ** 2
    stave = np.abs(((a / (2 * np.pi) * 18) % 1) - .5)
    d = np.maximum((r - wide + .5 * step(.44, .5, stave)) * .97, np.abs(z - 43) - 43)
    d = np.maximum(d, -np.maximum(r - (wide - 2.4), 82.5 - z))
    for h, w in ((7, 2.2), (24, 2.0), (62, 2.0), (79, 2.2)): d = least(d, np.maximum(np.abs(r - (30.5 - 5.6 * ((z - 43) / 43) ** 2) - .5) - 1.0, np.abs(z - h) - w))
    return d

def barrel_look(p):
    a, r, z = np.arctan2(p[1], p[0]), np.hypot(p[0], p[1]), p[2]
    n = np.floor(a / (2 * np.pi) * 18)
    grain = clouds(a * 26 + n * 5, z * .035, n * 3.3, 4, 31)
    c = np.array([.030, .017, .009]) + np.array([.085, .048, .024]) * np.clip(.5 + .7 * grain + .25 * cloud(n * 1.7, 0 * a, 0 * a, 4), 0, 1.2)[:, None]
    hoop = np.minimum.reduce([np.abs(z - h) - w for h, w in ((7, 2.2), (24, 2.0), (62, 2.0), (79, 2.2))])
    k = step(.15, -.05, hoop) * (r > 22)
    i, _ = rusty(None, 33)[0](p)
    dirt = step(-.1, .6, clouds(p[0] * .06, p[1] * .06, z * .06, 4, 35) + .5 * bell(z, 14))
    return blend(blend(c, i, k), DIRT * .6, .55 * dirt), np.where(k > .5, .7, .85)

def stove(p):
    """A round iron stove on three legs, with a pipe that leaves through the roof."""
    x, y, z = p
    r = np.hypot(x, y)
    wide = np.interp(z, [12, 16, 30, 48, 60, 66, 70, 76, 79], [21, 23, 25.5, 25.5, 22, 20, 21, 24.5, 24.5])
    d = np.maximum((r - wide) * .9, np.abs(z - 45.5) - 33.5)
    for h, w in ((16, 25.0), (67, 22.6), (78, 26.5)): d = join(d, np.hypot(np.maximum(r - w, 0) + 0 * r, z - h) - 1.4 + 0 * np.maximum(r - w, 0), .8)
    for a in (90, 210, 330):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        d = join(d, cord(p, [(16 * c, 16 * s, 16), (24 * c, 24 * s, 8), (23 * c, 23 * s, 1), (27 * c, 27 * s, 0.6)], [3.0, 2.3, 2.0, 2.2]), 2.0)
    door = np.maximum(slab(x, z - 36, 11, 9, 2.5), np.abs(r - 26.6) - 1.2) + 90 * (y < 0)
    slits = least(*[np.maximum(slab(x - s, z - 36, 1.1, 5.5, 1), np.abs(r - 27) - 2.4) + 90 * (y < 0) for s in (-6, -2, 2, 6)])
    d = least(d, np.maximum(door, -slits))
    knob = ball(p, (13.5, 26.5, 36), 1.9)
    pipe = np.maximum(np.hypot(x, y + 9) - 6.6, np.abs(z - 165) - 88)
    for h in (100, 160, 215): pipe = least(pipe, np.maximum(np.hypot(x, y + 9) - 7.3, np.abs(z - h) - 1.3))
    return least(d, knob, pipe)

def stove_look(p, c, r):
    soot = step(-.2, .5, clouds(p[0] * .05, p[1] * .05, p[2] * .05, 3, 44) + .3)
    glow = np.maximum(slab(p[0], p[2] - 36, 9.5, 7, 1), 24.0 - np.hypot(p[0], p[1])) + 90 * (p[1] < 0)
    return blend(c * .55, np.array([.012, .011, .011]), .7 * soot), r

def bucket(p):
    r, z = np.hypot(p[0], p[1]), p[2]
    wide = 10.5 + z * .16
    d = np.maximum(np.abs(r - wide) - .35, np.abs(z - 13) - 13)
    d = least(d, np.maximum(r - wide, np.abs(z - .8) - .5), np.hypot(r - 14.7, z - 26) - .7, np.maximum(np.abs(r - wide) - .7, np.abs(z - 9) - .5))
    q = p[1] * .80 - (z - 24) * .60, p[1] * .60 + (z - 24) * .80                                                  # the handle has fallen over
    return least(d, np.maximum(np.hypot(np.hypot(p[0], q[1]) - 14.9, q[0]) - .38, -q[1]))

def bottle(p):
    r, z = np.hypot(p[0], p[1]), p[2]
    wide = np.interp(z, [0, 1, 17, 21, 24, 28.5], [3.3, 3.7, 3.7, 2.6, 1.35, 1.3])
    return least(np.maximum((r - wide) * .85, np.abs(z - 14.3) - 14.3), np.hypot(np.maximum(r - .9, 0), z - 27.6) - .8)

def bottle_look(p):
    label = step(.2, -.2, np.abs(p[2] - 9) - 4.2) * step(.55, .2, clouds(p[0] * .5, p[1] * .5, p[2] * .5, 3, 52))
    c = np.tile([.012, .028, .012], (len(p[0]), 1)) * (1 + .3 * clouds(p[0] * .4, p[1] * .4, p[2] * .4, 3, 51))[:, None]
    dust = step(0, .6, clouds(p[0] * .3, p[1] * .3, p[2] * .3, 3, 53))
    return blend(blend(c, np.array([.26, .21, .13]), label), np.array([.11, .09, .065]), .45 * dust), np.clip(.14 + .6 * label + .4 * dust, 0, 1)

def can(p):
    r, z = np.hypot(p[0], p[1]), p[2]
    d = np.maximum(r - 4.0 - .10 * np.cos(z * 3.2) * (np.abs(z - 5.5) < 3.4), np.abs(z - 5.5) - 5.5)
    return least(np.maximum(d, -np.maximum(r - 3.3, 7 - z)), np.hypot(r - 3.8, z - 10.8) - .4, np.hypot(r - 4.0, z - .3) - .3)

def rope(p):
    """A coil on a nail. y looks out of the wall."""
    d = None
    for i, (a, b, o) in enumerate([(11, 15, 0), (10.2, 14.4, 2.0), (11.6, 14.0, 3.6), (9.6, 13.4, 1.2)]):
        x, z = p[0] - (i - 1.5) * .8, p[2] + 15 + i * .4
        r = np.hypot(x / a, z / b)
        e = np.hypot((r - 1) * (a + b) / 2, p[1] - 1.6 - o * .8) - 1.0
        d = e if d is None else np.minimum(d, e)
    tie = least(*[np.hypot(np.hypot(p[0], (p[1] - 3.0) * .9) - 4.6, p[2] + 2.4 + i * 1.7) - .9 for i in range(3)])
    nail = np.maximum(np.hypot(p[0], p[2] + .2) - .5, np.abs(p[1] - 3) - 4)
    return least(d, tie, nail)

def rope_look(p):
    a = np.arctan2(p[2] + 15, p[0]) * 13
    twist = np.sin((a + p[1] * 1.5) * 2.6)
    c = np.array([.155, .108, .058]) * (1 + .28 * twist + .25 * clouds(p[0] * .3, p[1] * .3, p[2] * .3, 3, 61))[:, None]
    return c, np.full(len(p[0]), .92)

def clock(p):
    """It hangs on the wall and has stopped at three, like everything here."""
    x, y, z = p
    r = np.hypot(x, z)
    d = least(np.maximum(r - 14, np.abs(y - 1.5) - 1.5), np.hypot(r - 14.2, y - 3.0) - 1.4)
    long_ = np.maximum(np.maximum(np.abs(x) - .45, np.abs(z - 4.4) - 5.6), np.abs(y - 3.6) - .2)
    short = np.maximum(np.maximum(np.abs(z) - .6, np.abs(x - 3.0) - 4.0), np.abs(y - 3.4) - .2)
    return least(d, long_, short, np.maximum(r - 1.1, np.abs(y - 3.6) - .5))

def clock_look(p):
    x, y, z = p
    r = np.hypot(x, z)
    c, s = rusty((.05, .032, .02), 71, .35)[0](p)
    face = step(12.9, 12.5, r) * (y > 2.4) * (y < 3.15)
    old = clouds(x * .16, y * .16, z * .16, 4, 72)
    paper = np.array([.40, .33, .21]) * (1 - .45 * step(-.1, .6, old))[:, None]
    c = blend(c, paper, face)
    k = 0 * x
    for h in range(12):
        a = np.radians(h * 30)
        u, v = x * np.sin(a) + z * np.cos(a), x * np.cos(a) - z * np.sin(a)
        k = np.maximum(k, step(.12, -.08, np.maximum(np.abs(u - 10.6) - (1.4 if h % 3 == 0 else .8), np.abs(v) - (.42 if h % 3 == 0 else .25))))
    c = blend(c, np.array([.02, .016, .012]), k * face)
    c = blend(c, np.array([.012, .011, .010]), step(3.15, 3.25, y) * step(12, 11.5, r))
    return c, np.where(face > .5, .7, s)

def log(p):
    x, y, z = p                                                                      # lies along x
    a = np.arctan2(z, y)
    d = np.hypot(y, z) - 6.4 - .45 * clouds(np.cos(a) * 2.2, np.sin(a) * 2.2, x * .06, 3, 81)
    return np.maximum(d, np.abs(x) - 19)

def log_look(p):
    x, y, z = p
    r, a = np.hypot(y, z), np.arctan2(z, y)
    bark = clouds(np.cos(a) * 5, np.sin(a) * 5, x * .11, 4, 82)
    c = np.array([.055, .037, .024]) * (1 + .75 * bark)[:, None]
    ring = np.sin(r * 5.5 + 1.6 * clouds(y * .25, z * .25, 0 * x, 3, 83))
    split = step(.93, .99, 1 - np.abs(np.sin(a * 2.5 + .7)) * r * .10) * step(0, 2, r)
    wood = np.array([.23, .145, .072]) * (1 + .16 * ring + .25 * clouds(y * .3, z * .3, 0 * x, 3, 84))[:, None] * (1 - .7 * split)[:, None]
    return blend(c, wood, step(18.6, 18.85, np.abs(x)) * step(6.2, 5.8, r)), np.full(len(x), .9)

def hammer(p):
    x, y, z = p                                                                      # lies on its side, along x
    grip = limb(p, (-15, 0, 1.5), (13, 0, 1.8), 1.35, 1.1)
    head = least(block(p, (14, 0, 1.9), (1.7, 5.6, 1.5), .5), np.maximum(np.hypot(x - 14, z - 1.9) - 1.95, np.abs(y - 5.4) - 1.4))
    return least(grip, head)

def hammer_look(p):
    i, r = rusty(None, 91, clean=.25)[0](p)
    k = step(11.7, 12.2, p[0])
    return blend(np.array([.15, .085, .042]) * (1 + .3 * clouds(p[0] * .1, p[1] * 1.5, p[2] * 1.5, 3, 92))[:, None], i * .7, k), np.where(k > .5, .5, .7)

def kettle(p):
    x, y, z = p
    r = np.hypot(x, y)
    d = np.maximum(egg(p, (0, 0, 6), (10.5, 10.5, 9.5)), -z)
    d = join(d, np.maximum(r - 5, np.abs(z - 14.6) - 1.0), .8)
    d = join(d, ball(p, (0, 0, 16.6), 1.3), .4)
    d = join(d, limb(p, (8, 0, 6), (16.5, 0, 14), 2.6, 1.3), 1.6)
    return least(d, np.maximum(np.hypot(np.hypot(x, z - 13) - 9.5, y) - .6, 13 - z))

# ---------------------------------------------------------------- a hidden one: the enamel sign of PacifAIst.com

def plate_(p):
    """Hangs on the wall like the clock. Its corners are bent, and one nail is gone."""
    x, y, z = p
    y = y - .9 * step(9, 15, x) * step(8, 16, z) - .5 * step(-10, -15, x) * step(-9, -16, z)
    d = np.maximum(slab(x, z, 14.5, 16.5, 1.6), np.abs(y - .9) - .35)
    d = np.maximum(d, -np.minimum(np.hypot(x - 11.8, z - 13.8), np.hypot(x + 11.8, z - 13.8)) + .55)
    return least(d, egg(p, (-11.8, 1.4, 13.8), (.95, .6, .95)), egg(p, (11.6, 1.4, -13.8), (.95, .6, .95)))

def sign_look():
    import pathlib
    from PIL import Image
    logo = Image.open(pathlib.Path(__file__).resolve().parent.parent / "brand" / "pacifaist.png").convert("RGBA")
    a = np.asarray(logo, float) / 255
    ink = np.where(a[..., :3] < .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
    high, wide = a.shape[:2]
    def marks(p, c, r):
        x, y, z = p
        u, v = (x / 26 + .5) * wide, (.5 - z / (26 * high / wide)) * high
        i, j = np.clip(v.astype(int), 0, high - 1), np.clip(u.astype(int), 0, wide - 1)
        on = a[i, j, 3] * (u > 0) * (u < wide - 1) * (v > 0) * (v < high - 1) * (y > .9)
        old = clouds(x * .07, y * .07, z * .07, 4, 101) * .9 + .75 * clouds(x * .24, y * .24, z * .24, 4, 102) + .28 * clouds(x * 1.3, y * 1.3, z * 1.3, 3, 103)
        k = on * step(.27, .19, old + .02) * (.80 + .15 * cloud(x * .8, y, z * .8, 104))
        return blend(c, ink[i, j] * .8 + .012, k), r
    look, relief = rusty(None, 101, 1)
    def paint(p):
        x, y, z = p
        old = clouds(x * .07, y * .07, z * .07, 4, 101) * .9 + .75 * clouds(x * .24, y * .24, z * .24, 4, 102) + .28 * clouds(x * 1.3, y * 1.3, z * 1.3, 3, 103)
        edge = np.maximum(np.abs(x) - 12.5, np.abs(z) - 14.5)
        old = old + .55 * step(-1.5, 2, edge)                                    # rust eats in from the edges
        c, r = look(p)
        on = step(.27, .19, old) * (y > .9)
        c = blend(c, np.array([.40, .36, .27]) * (1 + .15 * clouds(x * .3, y * .3, z * .3, 3, 105))[:, None], on)
        run = step(.2, .7, clouds(x * .45, 0 * x, z * .05, 3, 106)) * step(12, -10, z)
        c, r = marks(p, c, np.where(on > .5, .34, r))
        return blend(c, RUST[3] * .8, .60 * run * on), r
    return paint, relief

def sign(): return [Piece("sign", plate_, ((-16, -.5, -18), (16, 4, 18)), .28, 420, sign_look())]

NONE = lambda p: .02 * clouds(p[0] * 1.1, p[1] * 1.1, p[2] * 1.1, 3, 9)

def things():
    P = lambda name, f, box, h, n, look: Piece(name, f, box, h, n, look)
    return [
        P("shade", shade, ((-20, -20, -6), (20, 20, 19)), .30, 900, rusty((.035, .075, .062), 5, .33, shade_look, .5)),
        P("barrel", barrel, ((-33, -33, -1), (33, 33, 87)), .7, 1700, (barrel_look, lambda p: .06 * clouds(np.arctan2(p[1], p[0]) * 26, p[2] * .06, 0 * p[0], 3, 32))),
        P("stove", stove, ((-32, -32, -2), (32, 32, 254)), .75, 1900, rusty((.02, .02, .021), 41, .30, stove_look, .62)),
        P("bucket", bucket, ((-17, -26, -1), (17, 17, 28)), .3, 700, rusty((.16, .17, .17), 47, .35, None, .5)),
        P("bottle", bottle, ((-4.5, -4.5, -.5), (4.5, 4.5, 29.5)), .2, 220, (bottle_look, lambda p: 0 * p[0])),
        P("can", can, ((-5, -5, -.5), (5, 5, 12)), .17, 260, rusty((.30, .29, .27), 57, .45, None, .42)),
        P("rope", rope, ((-14, -2, -33), (14, 8, 5)), .27, 800, (rope_look, lambda p: .09 * np.sin((np.arctan2(p[2] + 15, p[0]) * 13 + p[1] * 1.5) * 2.6))),
        P("clock", clock, ((-17, -.5, -17), (17, 6, 17)), .25, 500, (clock_look, lambda p: 0 * p[0])),
        P("log", log, ((-20, -8, -8), (20, 8, 8)), .35, 160, (log_look, lambda p: .22 * clouds(np.cos(np.arctan2(p[2], p[1])) * 5, np.sin(np.arctan2(p[2], p[1])) * 5, p[0] * .11, 4, 82) * (np.abs(p[0]) < 18.5))),
        P("hammer", hammer, ((-18, -8, -.5), (18, 8, 5)), .22, 260, (hammer_look, NONE)),
        P("kettle", kettle, ((-12, -12, -1), (19, 12, 25)), .28, 560, rusty((.05, .075, .095), 97, .30, None, .42)),
    ]
