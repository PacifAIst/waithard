"""Makes the letters of the game: python brand/font.py, needs fonttools, brotli and skia-pathops.
Every letter is a few strokes of a pen, written down here by hand. `text` has round ends, in two weights. `sign` is for
headings: heavy capitals like those of the logo, cut out of boards, with the splinters missing.
How far letters stand apart is measured from their shapes."""
import math, pathlib, random
import numpy as np
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from pathops import LineCap, LineJoin, Path, PathOp, op

OUT = pathlib.Path(__file__).resolve().parent.parent / "web" / "fonts"
UNIT, SQUARISH = 1000, .60                          # .55 would be a circle

class Pen:
    """Draws strokes by the middle of the line. Corners of a box are given for the outside, so all weights are equally tall."""
    def __init__(self, s, wide=1.0):
        self.s, self.b, self.wide, self.all, self.dots = s, s / 2, wide, [], []
        b = self.b
        self.B, self.X, self.C, self.A, self.D = b, 508 - b, 712 - b, 752 - b, -204 + b        # baseline, small, capital, tall, below
        self.k = 1 + (s - 80) * .0011                                        # heavy letters are a little wider
    def w(self, n): return n * self.k * self.wide
    def line(self, *p):
        q = Path(); q.moveTo(*p[0])
        for a in p[1:]: q.lineTo(*a)
        self.all.append(q); return self
    def path(self, start, *parts):
        """Each part is a point to go to, straight; or ('h'|'v', point) for a quarter turn that leaves level or upright; or six numbers for any curve."""
        q = Path(); q.moveTo(*start); at = start
        for p in parts:
            if p == "z": q.close(); continue
            if p[0] in ("h", "v"):
                (kind, to), k = p[:2], p[2] if len(p) > 2 else SQUARISH
                dx, dy = to[0] - at[0], to[1] - at[1]
                a, c = ((at[0] + dx * k, at[1]), (to[0], to[1] - dy * k)) if kind == "h" else ((at[0], at[1] + dy * k), (to[0] - dx * k, to[1]))
                q.cubicTo(*a, *c, *to); at = to
            elif len(p) == 6:
                q.cubicTo(*p); at = p[4:]
            else: q.lineTo(*p); at = p
        self.all.append(q); return self
    def round(self, x0, y0, x1, y1):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        return self.path((x0, my), ("v", (mx, y1)), ("h", (x1, my)), ("v", (mx, y0)), ("h", (x0, my)), "z")
    def dot(self, x, y, r=None): self.dots.append((x, y, r or self.b * 1.22)); return self

def letters(sign=False):
    """All shapes, as functions of a pen."""
    g = {}
    def of(names):
        def keep(f):
            for n in names.split(): g[n] = f
            return f
        return keep
    # ------------------------------------------------ small letters
    def stem(p, x, y0, y1): p.line((x, y0), (x, y1))
    def bowl(p, x0, x1): p.round(x0, p.B - 5, x1, p.X + 5)
    def arch(p, x0, x1, top=None):
        t = (top or p.X) + 5
        p.path((x0, t - 150), ("v", ((x0 + x1) / 2, t)), ("h", (x1, t - 160)), (x1, p.B))
    @of("a")
    def _(p): w = p.w(318); bowl(p, 0, w); stem(p, w, p.B, p.X)
    @of("b")
    def _(p): w = p.w(318); bowl(p, 0, w); stem(p, 0, p.B, p.A)
    @of("c")
    def _(p): w = p.w(286); m = w * .54; p.path((w, p.X - 86), ("v", (m, p.X + 5)), ("h", (0, (p.X + p.B) / 2)), ("v", (m, p.B - 5)), ("h", (w, p.B + 86)))
    @of("d")
    def _(p): w = p.w(318); bowl(p, 0, w); stem(p, w, p.B, p.A)
    @of("e")
    def _(p):                                      # the bar is tilted, as if someone had leaned on it
        w = p.w(312); m = w * .51; y = (p.X + p.B) / 2
        p.path((4, y - 34), (w, y + 20), ("v", (m, p.X + 5)), ("h", (0, y)), ("v", (m + 6, p.B - 5)), ("h", (w - 6, p.B + 82)))
    @of("f")
    def _(p): x = p.w(92); p.path((x + p.w(132), p.A + 2), ("h", (x, p.A - 128)), (x, p.B)); p.line((0, p.X), (x + p.w(112), p.X))
    @of("g")
    def _(p): w = p.w(318); bowl(p, 0, w); p.path((w, p.X), (w, p.D + 128), ("v", (w * .48, p.D)), ("h", (18, p.D + 62), .7))
    @of("h")
    def _(p): w = p.w(298); stem(p, 0, p.B, p.A); arch(p, 0, w)
    @of("i")
    def _(p): stem(p, 0, p.B, p.X); p.dot(0, p.X + 168)
    @of("dotlessi")
    def _(p): stem(p, 0, p.B, p.X)
    @of("j")
    def _(p): p.path((0, p.X), (0, p.D + 104), ("v", (-p.w(116), p.D))); p.dot(0, p.X + 168)
    @of("k")
    def _(p): w = p.w(268); stem(p, 0, p.B, p.A); p.line((w - 8, p.X), (8, p.B + 158)); p.path((w * .36, p.B + 232), (w * .55, p.B + 200, w * .80, p.B + 150, w, p.B))
    @of("l")
    def _(p): p.path((0, p.A), (0, p.B + 104), ("v", (p.w(100), p.B - 2)))
    @of("m")
    def _(p): w = p.w(268); stem(p, 0, p.B, p.X); arch(p, 0, w); arch(p, w, 2 * w)
    @of("n")
    def _(p): w = p.w(298); stem(p, 0, p.B, p.X); arch(p, 0, w)
    @of("o")
    def _(p): bowl(p, 0, p.w(328))
    @of("p")
    def _(p): w = p.w(318); bowl(p, 0, w); stem(p, 0, p.D, p.X)
    @of("q")
    def _(p): w = p.w(318); bowl(p, 0, w); p.path((w, p.X), (w, p.D), (w + p.w(62), p.D + 62))
    @of("r")
    def _(p): w = p.w(186); stem(p, 0, p.B, p.X); p.path((0, p.X - 150), ("v", (w, p.X + 3), .66))
    @of("s")
    def _(p):
        w = p.w(258); y = (p.X + p.B) / 2; t, b = p.X + 5, p.B - 5
        p.path((w - 6, t - 66), ("v", (w * .50, t), .62), ("h", (4, (t + y) / 2 + 8)), ("v", (w * .50, y), .52), ("h", (w, (b + y) / 2 - 6), .52), ("v", (w * .48, b)), ("h", (0, b + 66), .62))
    @of("t")
    def _(p): x = p.w(92); p.path((x, p.X + 148), (x, p.B + 112), ("v", (x + p.w(126), p.B - 2))); p.line((0, p.X), (x + p.w(122), p.X))
    @of("u")
    def _(p): w = p.w(298); b = p.B - 5; p.path((0, p.X), (0, b + 160), ("v", (w / 2, b)), ("h", (w, b + 150))); stem(p, w, p.B, p.X)
    @of("v")
    def _(p): w = p.w(330); p.line((0, p.X), (w / 2, p.B), (w, p.X))
    @of("w")
    def _(p): w = p.w(248); p.line((0, p.X), (w * .52, p.B), (w, p.X - 60), (w * 1.48, p.B), (2 * w, p.X))
    @of("x")
    def _(p): w = p.w(300); p.line((4, p.X), (w - 4, p.B)); p.line((w - 4, p.X), (4, p.B))
    @of("y")
    def _(p):
        w = p.w(298); b = p.B - 5
        p.path((0, p.X), (0, b + 160), ("v", (w / 2, b)), ("h", (w, b + 150))); p.path((w, p.X), (w, p.D + 128), ("v", (w * .48, p.D)), ("h", (18, p.D + 62), .7))
    @of("z")
    def _(p): w = p.w(272); p.line((8, p.X), (w - 6, p.X), (6, p.B), (w, p.B))
    @of("germandbls")
    def _(p):
        w = p.w(300); y = p.B + 330
        p.path((0, p.B), (0, p.A - 160), ("v", (w * .48, p.A)), ("h", (w * .92, (p.A + y) / 2 + 20)), ("v", (w * .42, y)), ("h", (w, (y + p.B) / 2)), ("v", (w * .38, p.B - 5)))
    # ------------------------------------------------ capitals
    def big(p, x0, x1): p.round(x0, p.B - 6, x1, p.C + 6)
    mid = lambda p: (p.C + p.B) / 2
    @of("A")
    def _(p): w = p.w(428); y = p.B + 160; k = (y - p.B) / (p.C - p.B); p.line((0, p.B), (w / 2, p.C), (w, p.B)); p.line((w / 2 * k + 10, y), (w - w / 2 * k - 10, y))
    @of("B")
    def _(p):
        w = p.w(346); y = mid(p) + 18
        p.path((0, y), (0, p.C), (w * .46, p.C), ("h", (w * .92, (p.C + y) / 2)), ("v", (w * .46, y)), (0, y), (0, p.B), (w * .50, p.B), ("h", (w, (p.B + y) / 2)), ("v", (w * .50, y)))
    @of("C")
    def _(p): w = p.w(386); m = w * .54; p.path((w, p.C - 122), ("v", (m, p.C + 6)), ("h", (0, mid(p))), ("v", (m, p.B - 6)), ("h", (w, p.B + 122)))
    @of("D")
    def _(p): w = p.w(395); p.path((0, p.B), (0, p.C), (w * .40, p.C), ("h", (w, mid(p))), ("v", (w * .40, p.B)), "z")
    @of("E")
    def _(p): w = p.w(311); p.line((w, p.C), (0, p.C), (0, p.B), (w + 6, p.B)); p.line((0, mid(p) + 8), (w - 30, mid(p) + 8))
    @of("F")
    def _(p): w = p.w(304); p.line((w, p.C), (0, p.C), (0, p.B)); p.line((0, mid(p) - 6), (w - 34, mid(p) - 6))
    @of("G")
    def _(p):
        w = p.w(410); m = w * .52; y = mid(p) - 20
        p.path((w - 14, p.C - 116), ("v", (m, p.C + 6)), ("h", (0, mid(p))), ("v", (m, p.B - 6)), ("h", (w, p.B + 170)), (w, y), (w * .60, y))
    @of("H")
    def _(p): w = p.w(391); stem(p, 0, p.B, p.C); stem(p, w, p.B, p.C); p.line((0, mid(p) + 6), (w, mid(p) + 6))
    @of("I")
    def _(p): stem(p, 0, p.B, p.C)
    @of("J")
    def _(p): w = p.w(248); p.path((w, p.C), (w, p.B + 130), ("v", (w * .46, p.B - 6)), ("h", (0, p.B + 96), .7))
    @of("K")
    def _(p): w = p.w(359); stem(p, 0, p.B, p.C); p.line((w - 12, p.C), (6, p.B + 226)); p.path((w * .34, p.B + 352), (w * .56, p.B + 300, w * .84, p.B + 190, w, p.B))
    @of("L")
    def _(p): p.line((0, p.C), (0, p.B), (p.w(276), p.B))
    @of("M")
    def _(p): w = p.w(479); p.line((0, p.B), (0, p.C), (w / 2, p.B + 206), (w, p.C), (w, p.B))
    @of("N")
    def _(p): w = p.w(397); p.line((0, p.B), (0, p.C), (w, p.B), (w, p.C))
    @of("O")
    def _(p):
        w = p.w(435); big(p, 0, w)
        if sign: p.hands = (w / 2, mid(p))          # in headings it is a clock
    @of("P")
    def _(p): w = p.w(340); y = p.B + 256; p.path((0, p.B), (0, p.C), (w * .48, p.C), ("h", (w, (p.C + y) / 2)), ("v", (w * .48, y)), (0, y))
    @of("Q")
    def _(p): w = p.w(435); big(p, 0, w); p.line((w * .62, p.B + 128), (w + 4, p.B - 34))
    @of("R")
    def _(p):
        w = p.w(349); y = p.B + 276
        p.path((0, p.B), (0, p.C), (w * .48, p.C), ("h", (w * .96, (p.C + y) / 2)), ("v", (w * .48, y)), (0, y)); p.path((w * .46, y), (w * .74, y - 14, w * .92, y - 120, w, p.B))
    @of("S")
    def _(p):
        w = p.w(342); y = mid(p) + 8; t, b = p.C + 6, p.B - 6
        p.path((w - 6, t - 98), ("v", (w * .50, t), .62), ("h", (4, (t + y) / 2 + 4)), ("v", (w * .50, y), .54), ("h", (w, (b + y) / 2 - 2), .54), ("v", (w * .48, b)), ("h", (0, b + 98), .62))
    @of("T")
    def _(p): w = p.w(386); stem(p, w / 2, p.B, p.C); p.line((0, p.C), (w, p.C))
    @of("U")
    def _(p): w = p.w(386); b = p.B - 6; p.path((0, p.C), (0, b + 196), ("v", (w / 2, b)), ("h", (w, b + 196)), (w, p.C))
    @of("V")
    def _(p): w = p.w(424); p.line((0, p.C), (w / 2, p.B), (w, p.C))
    @of("W")
    def _(p): w = p.w(309); p.line((0, p.C), (w * .50, p.B), (w, p.C - 150), (w * 1.50, p.B), (2 * w, p.C))
    @of("X")
    def _(p): w = p.w(382); p.line((6, p.C), (w - 6, p.B)); p.line((w - 6, p.C), (6, p.B))
    @of("Y")
    def _(p): w = p.w(399); p.line((0, p.C), (w / 2, p.B + 278), (w, p.C)); stem(p, w / 2, p.B, p.B + 278)
    @of("Z")
    def _(p): w = p.w(363); p.line((8, p.C), (w - 6, p.C), (6, p.B), (w, p.B))
    # ------------------------------------------------ digits, all in boxes of the same width
    @of("zero")
    def _(p): p.round(0, p.B - 6, p.w(326), p.C + 6)
    @of("one")
    def _(p): w = p.w(150); p.line((0, p.C - 128), (w, p.C), (w, p.B))
    @of("two")
    def _(p): w = p.w(310); t = p.C + 6; p.path((2, t - 142), ("v", (w * .5, t)), ("h", (w - 6, t - 176)), (w - 6, t - 286, w * .52, t - 372, 2, p.B), (w + 4, p.B))
    @of("three")
    def _(p): w = p.w(308); y = p.B + 372; p.path((8, p.C), (w - 22, p.C), (w * .44, y), ("h", (w, (y + p.B) / 2 - 4)), ("v", (w * .46, p.B - 6)), ("h", (0, p.B + 92), .66))
    @of("four")
    def _(p): w = p.w(330); p.line((w * .54, p.C), (0, p.B + 164), (w, p.B + 164)); p.line((w * .74, p.B + 330), (w * .74, p.B))
    @of("five")
    def _(p): w = p.w(304); y = p.B + 402; p.path((w - 14, p.C), (28, p.C), (14, y - 28), (w * .22, y + 14, w * .36, y + 12, w * .46, y + 12), ("h", (w, (y + p.B) / 2)), ("v", (w * .46, p.B - 6)), ("h", (0, p.B + 84), .66))
    @of("six")
    def _(p): w = p.w(322); y = p.B + 402; p.path((w * .80, p.C + 2), (w * .34, p.C - 60, 0, p.B + 400, 0, (y + p.B) / 2 - 4)); p.round(0, p.B - 6, w, y)
    @of("seven")
    def _(p): w = p.w(306); p.path((4, p.C), (w, p.C), (w * .62, p.C - 250, w * .44, p.B + 200, w * .34, p.B))
    @of("eight")
    def _(p): w = p.w(322); y = mid(p) + 26; p.round(18, y, w - 18, p.C + 6); p.round(0, p.B - 6, w, y)
    @of("nine")
    def _(p): w = p.w(322); y = p.C - 402; p.path((w * .20, p.B - 2), (w * .66, p.B + 60, w, p.C - 400, w, (y + p.C) / 2 + 4)); p.round(0, y, w, p.C + 6)
    # ------------------------------------------------ signs
    q = lambda p: p.b * 1.22
    @of("period")
    def _(p): p.dot(0, q(p))
    @of("comma")
    def _(p): p.dot(0, q(p)); p.line((8, q(p) - 10), (-22, q(p) - 118 - p.b * .4))
    @of("colon")
    def _(p): p.dot(0, q(p) + 24); p.dot(0, 420 - q(p) + 44)
    @of("semicolon")
    def _(p): p.dot(0, 420 - q(p) + 44); p.dot(0, q(p) + 24); p.line((8, q(p) + 14), (-22, q(p) - 94 - p.b * .4))
    @of("ellipsis")
    def _(p): [p.dot(x * (150 + p.s * .7), q(p)) for x in range(3)]
    @of("periodcentered")
    def _(p): p.dot(0, 280)
    @of("bullet")
    def _(p): p.dot(0, 290, 74 + p.b * .3)
    @of("exclam")
    def _(p): p.line((0, p.C), (0, 250 + p.b * .4)); p.dot(0, q(p))
    @of("exclamdown")
    def _(p): p.line((0, -204 + p.b), (0, 258 - p.b * .4)); p.dot(0, 508 - q(p))
    @of("question")
    def _(p): w = p.w(270); t = p.C + 6; p.path((0, t - 110), ("v", (w * .5, t)), ("h", (w, t - 164)), (w, t - 290, w * .48, t - 270, w * .48, 250 + p.b * .4)); p.dot(w * .48, q(p))
    @of("questiondown")
    def _(p): w = p.w(270); t = -210 + p.b; p.path((w, t + 110), ("v", (w * .5, t)), ("h", (0, t + 164)), (0, t + 290, w * .52, t + 270, w * .52, 258 - p.b * .4)); p.dot(w * .52, 508 - q(p))
    @of("quotesingle")
    def _(p): p.line((0, p.C), (0, p.C - 130))
    @of("quotedbl")
    def _(p): p.line((0, p.C), (0, p.C - 130)); d = 70 + p.s; p.line((d, p.C), (d, p.C - 130))
    @of("quoteright")
    def _(p): p.line((22, p.C), (-8, p.C - 126))
    @of("quoteleft")
    def _(p): p.line((-8, p.C), (22, p.C - 126))
    @of("quotedblright")
    def _(p): d = 66 + p.s; [p.line((22 + x, p.C), (-8 + x, p.C - 126)) for x in (0, d)]
    @of("quotedblleft")
    def _(p): d = 66 + p.s; [p.line((-8 + x, p.C), (22 + x, p.C - 126)) for x in (0, d)]
    @of("quotesinglbase")
    def _(p): p.line((22, 50), (-8, -76))
    @of("quotedblbase")
    def _(p): d = 66 + p.s; [p.line((22 + x, 50), (-8 + x, -76)) for x in (0, d)]
    @of("hyphen")
    def _(p): p.line((0, 268), (p.w(176), 268))
    @of("endash")
    def _(p): p.line((0, 268), (p.w(320), 268))
    @of("emdash")
    def _(p): p.line((0, 268), (p.w(560), 268))
    @of("underscore")
    def _(p): p.line((0, -90), (p.w(400), -90))
    @of("slash")
    def _(p): p.line((0, -70), (p.w(280), p.C + 50))
    @of("backslash")
    def _(p): p.line((p.w(280), -70), (0, p.C + 50))
    @of("bar")
    def _(p): p.line((0, -120), (0, p.A + 20))
    @of("parenleft")
    def _(p): w = p.w(112); p.path((w, p.A + 20), (w * .2, p.A - 150, 0, 420, 0, 296), (0, 172, w * .2, 40, w, -120))
    @of("parenright")
    def _(p): w = p.w(112); p.path((0, p.A + 20), (w * .8, p.A - 150, w, 420, w, 296), (w, 172, w * .8, 40, 0, -120))
    @of("bracketleft")
    def _(p): w = p.w(110); p.line((w, p.A), (0, p.A), (0, -120), (w, -120))
    @of("bracketright")
    def _(p): w = p.w(110); p.line((0, p.A), (w, p.A), (w, -120), (0, -120))
    @of("plus")
    def _(p): w = p.w(290); p.line((0, 300), (w, 300)); p.line((w / 2, 300 - w / 2), (w / 2, 300 + w / 2))
    @of("minus")
    def _(p): p.line((0, 300), (p.w(290), 300))
    @of("equal")
    def _(p): w = p.w(290); d = 60 + p.b; p.line((0, 300 - d), (w, 300 - d)); p.line((0, 300 + d), (w, 300 + d))
    @of("multiply")
    def _(p): w = p.w(220); p.line((0, 300 - w / 2), (w, 300 + w / 2)); p.line((0, 300 + w / 2), (w, 300 - w / 2))
    @of("less")
    def _(p): w = p.w(250); p.line((w, 300 + 170), (0, 300), (w, 300 - 170))
    @of("greater")
    def _(p): w = p.w(250); p.line((0, 300 + 170), (w, 300), (0, 300 - 170))
    @of("asterisk")
    def _(p): r = 120; [p.line((r * math.sin(a), 570 + r * math.cos(a)), (-r * math.sin(a), 570 - r * math.cos(a))) for a in (0, math.pi / 3, -math.pi / 3)]
    @of("numbersign")
    def _(p): w = p.w(360); [p.line((x + 60, p.C - 20), (x, p.B + 20)) for x in (70, w - 130)]; [p.line((0, y), (w, y)) for y in (238, 474)]
    @of("percent")
    def _(p): r, w = p.w(82), p.w(430); p.round(0, p.C - 2 * r - 30, 2 * r, p.C); p.round(w - 2 * r, p.B, w, p.B + 2 * r + 30); p.line((w - r * .7, p.C), (r * .7, p.B))
    @of("ampersand")
    def _(p): w = p.w(390); t = p.C + 6; p.path((w, p.B), (w * .22, p.B + 432), (w * .06, p.B + 520, w * .14, t, w * .42, t), (w * .72, t, w * .78, p.B + 480, w * .44, p.B + 380), (w * .04, p.B + 270, 0, p.B + 200, 0, p.B + 158), ("v", (w * .38, p.B - 6)), (w * .72, p.B - 6, w * .90, p.B + 110, w * .94, p.B + 290))
    @of("at")
    def _(p): w = p.w(560); m = 270; p.round(w * .28, m - 120, w * .66, m + 120); p.path((w * .66, m + 120), (w * .66, m - 60), ("v", (w * .82, m - 122)), ("h", (w, m + 20)), ("v", (w * .5, p.C + 6)), ("h", (0, m)), ("v", (w * .52, -120)), (w * .62, -120, w * .72, -108, w * .80, -80))
    @of("degree")
    def _(p): r = p.w(88); p.round(0, p.C - 2 * r, 2 * r, p.C)
    @of("Euro")
    def _(p): w = p.w(380); m = w * .60; x = w * .12; p.path((w, p.C - 100), ("v", (m, p.C + 6)), ("h", (x, mid(p))), ("v", (m, p.B - 6)), ("h", (w, p.B + 100))); [p.line((-20, mid(p) + d), (w * .64, mid(p) + d)) for d in (62, -62)]
    @of("dollar")
    def _(p): g["S"](p); w = p.w(326); p.line((w / 2, p.C + 90), (w / 2, p.C)); p.line((w / 2, p.B), (w / 2, p.B - 90))
    @of("sterling")
    def _(p): w = p.w(340); p.path((w, p.C - 104), ("v", (w * .62, p.C + 6)), ("h", (w * .26, p.C - 190)), (w * .26, p.B + 150), (w * .26, p.B + 60, w * .12, p.B, 0, p.B), (w + 6, p.B)); p.line((0, mid(p) - 30), (w * .70, mid(p) - 30))
    @of("copyright")
    def _(p): p.round(0, 0, p.w(620), 712); w = p.w(620); p.path((w * .66, 460), ("v", (w * .50, 520)), ("h", (w * .31, 356)), ("v", (w * .50, 192)), ("h", (w * .66, 252)))
    @of("arrowleft")
    def _(p): w = p.w(420); p.line((w, 300), (0, 300)); p.line((w * .42, 300 + w * .42), (0, 300), (w * .42, 300 - w * .42))
    @of("arrowright")
    def _(p): w = p.w(420); p.line((0, 300), (w, 300)); p.line((w * .58, 300 + w * .42), (w, 300), (w * .58, 300 - w * .42))
    @of("arrowup")
    def _(p): w = p.w(340); p.line((w / 2, 60), (w / 2, 560)); p.line((0, 560 - w / 2), (w / 2, 560), (w, 560 - w / 2))
    @of("arrowdown")
    def _(p): w = p.w(340); p.line((w / 2, 560), (w / 2, 60)); p.line((0, 60 + w / 2), (w / 2, 60), (w, 60 + w / 2))
    @of("check")
    def _(p): w = p.w(400); p.line((0, 300), (w * .36, 110), (w, 560))
    return g

ACCENT = {                                          # drawn around 0, above the height of the letter
    "acute": lambda p, y: p.line((-34, y + 84), (44, y + 172)), "grave": lambda p, y: p.line((34, y + 84), (-44, y + 172)),
    "circumflex": lambda p, y: p.line((-86, y + 88), (0, y + 170), (86, y + 88)), "caron": lambda p, y: p.line((-86, y + 170), (0, y + 88), (86, y + 170)),
    "dieresis": lambda p, y: (p.dot(-88, y + 138, p.b * 1.12), p.dot(88, y + 138, p.b * 1.12)), "ring": lambda p, y: p.round(-62, y + 74, 62, y + 198),
    "tilde": lambda p, y: p.path((-108, y + 96), (-84, y + 172, -34, y + 172, 0, y + 132), (34, y + 92, 84, y + 92, 108, y + 168)), "macron": lambda p, y: p.line((-100, y + 126), (100, y + 126)),
    "cedilla": lambda p, y: p.path((14, 6), (2, -40), (66, -44, 60, -142, -46, -140)),
}
WITH = {}
for base, marks in {"a": "áàâäãåā", "e": "éèêëěē", "i": "íìîïī", "o": "óòôöõō", "u": "úùûüůū", "y": "ýÿ", "n": "ñňń", "c": "čćç", "s": "šś", "z": "žźż", "r": "řŕ", "g": "ḡ", "A": "ÁÀÂÄÃÅĀ", "E": "ÉÈÊËĚĒ", "I": "ÍÌÎÏĪ", "O": "ÓÒÔÖÕŌ", "U": "ÚÙÛÜŮŪ", "Y": "ÝŸ", "N": "ÑŇŃ", "C": "ČĆÇ", "S": "ŠŚ", "Z": "ŽŹ", "R": "ŘŔ"}.items():
    import unicodedata
    for c in marks:
        d = unicodedata.normalize("NFD", c)
        name = {"\u0301": "acute", "\u0300": "grave", "\u0302": "circumflex", "\u030c": "caron", "\u0308": "dieresis", "\u030a": "ring", "\u0303": "tilde", "\u0304": "macron", "\u0327": "cedilla"}.get(d[1])
        if name: WITH[c] = (base, name)

NAMES = {" ": "space", "\u00a0": "nbsp", "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine", ".": "period", ",": "comma", ":": "colon", ";": "semicolon", "…": "ellipsis", "·": "periodcentered", "•": "bullet", "!": "exclam", "¡": "exclamdown",
         "?": "question", "¿": "questiondown", "'": "quotesingle", '"': "quotedbl", "’": "quoteright", "‘": "quoteleft", "”": "quotedblright", "“": "quotedblleft", "‚": "quotesinglbase", "„": "quotedblbase", "-": "hyphen", "–": "endash", "—": "emdash", "_": "underscore", "/": "slash", "\\": "backslash", "|": "bar", "(": "parenleft",
         ")": "parenright", "[": "bracketleft", "]": "bracketright", "+": "plus", "−": "minus", "=": "equal", "×": "multiply", "<": "less", ">": "greater", "*": "asterisk", "#": "numbersign", "%": "percent", "&": "ampersand", "@": "at", "°": "degree", "€": "Euro", "$": "dollar", "£": "sterling", "©": "copyright", "←": "arrowleft", "→": "arrowright",
         "↑": "arrowup", "↓": "arrowdown", "✓": "check", "ß": "germandbls", "ı": "dotlessi"}
DIGITS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")

def merged(parts):
    out = Path()
    for q in parts: out = op(out, q, PathOp.UNION) if len(list(out.segments)) else q
    return out

def blob(x, y, r, sides=0, turn=0.0):
    q = Path()
    if not sides:
        q.moveTo(x, y); q.lineTo(x + .01, y); q.stroke(2 * r, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4); q.convertConicsToQuads(); q.simplify()
        return q
    for i in range(sides):
        a = turn + 2 * math.pi * i / sides
        (q.lineTo if i else q.moveTo)(x + r * math.cos(a), y + r * math.sin(a))
    q.close()
    return q

def ink(p, sign, seed):
    parts = []
    for q in p.all:
        q = Path(q)
        if sign:                                    # straight cuts, with the sharpest edge taken off
            r = 13
            q.stroke(p.s - 2 * r, LineCap.SQUARE_CAP, LineJoin.MITER_JOIN, 1.75); q.convertConicsToQuads(); q.simplify()
            soft = Path(q); soft.stroke(2 * r, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4); soft.convertConicsToQuads()
            q = op(q, soft, PathOp.UNION)
        else:
            q.stroke(p.s, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4); q.convertConicsToQuads()
        q.simplify(); parts.append(q)
    for x, y, r in p.dots: parts.append(blob(x, y, r * (.92 if sign else 1), 4 if sign else 0, math.pi / 4 + .12))
    out = merged(parts)
    if getattr(p, "hands", None):
        x, y = p.hands
        for dx, dy in ((0, 128), (74, 0)):
            q = Path(); q.moveTo(x, y); q.lineTo(x + dx, y + dy); q.stroke(38, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4); q.convertConicsToQuads(); q.simplify(); out = op(out, q, PathOp.UNION)
    if sign: out = splinters(out, random.Random(seed))
    out.simplify()
    return out

def parts_of(path):
    """The outline, always with a place where it begins."""
    for kind, pts in path.segments:
        if kind == "qCurveTo" and pts[-1] is None:
            (a, b), (c, d) = pts[-2], pts[0]
            at = ((a + c) / 2, (b + d) / 2)
            yield "moveTo", (at,)
            yield kind, (*pts[:-1], at)
        else: yield kind, pts

def points(path):
    """The outline as many points, for measuring."""
    all_, at = [], None
    for kind, pts in parts_of(path):
        if kind == "moveTo": at = pts[0]; ring = [at]; all_.append(ring)
        elif kind == "lineTo":
            for t in np.linspace(0, 1, 9)[1:]: ring.append((at[0] + (pts[0][0] - at[0]) * t, at[1] + (pts[0][1] - at[1]) * t))
            at = pts[0]
        elif kind == "qCurveTo":
            off, on = list(pts[:-1]), pts[-1]
            for i, c in enumerate(off):
                e = on if i == len(off) - 1 else ((c[0] + off[i + 1][0]) / 2, (c[1] + off[i + 1][1]) / 2)
                for t in np.linspace(0, 1, 7)[1:]: ring.append(((1 - t) ** 2 * at[0] + 2 * t * (1 - t) * c[0] + t * t * e[0], (1 - t) ** 2 * at[1] + 2 * t * (1 - t) * c[1] + t * t * e[1]))
                at = e
    return all_

def splinters(path, r):
    """Small sharp pieces are missing at the edges, as from old boards."""
    rings = [q for q in points(path) if len(q) > 20]
    for ring in rings:
        n = len(ring)
        for _ in range(max(1, round(n / 46))):
            i = r.randrange(n); (x, y), (u, v) = ring[i], ring[(i + 2) % n]
            long_ = math.hypot(u - x, v - y) or 1
            tx, ty = (u - x) / long_, (v - y) / long_
            deep, wide, skew = r.uniform(9, 24), r.uniform(16, 52), r.uniform(-.6, .6)
            for side in (1, -1):                     # whichever side is ink
                q = Path(); q.moveTo(x - tx * wide / 2 + ty * 6 * side, y - ty * wide / 2 - tx * 6 * side); q.lineTo(x + tx * wide / 2 + ty * 6 * side, y + ty * wide / 2 - tx * 6 * side); q.lineTo(x + tx * skew * wide / 2 - ty * deep * side, y + ty * skew * wide / 2 + tx * deep * side); q.close()
                if side == 1: path = op(path, q, PathOp.DIFFERENCE)
    return path

ROWS = np.arange(-200, 760, 20.0)

def sides(path):
    """How far the ink reaches to the left and to the right in every row. None where there is no ink."""
    left, right = np.full(len(ROWS), np.inf), np.full(len(ROWS), -np.inf)
    for ring in points(path):
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
            lo, hi = min(y0, y1), max(y0, y1)
            for i in np.flatnonzero((ROWS >= lo - 10) & (ROWS <= hi + 10)):
                x = x0 if abs(y1 - y0) < 1 else x0 + (x1 - x0) * np.clip((ROWS[i] - y0) / (y1 - y0), 0, 1)
                left[i], right[i] = min(left[i], x), max(right[i], x)
    return left, right

def gap(a, b, most, zone):
    """Mean room between two letters that would touch at distance 0 of their boxes, deep holes count only `most`."""
    room = np.minimum(-a[1] + b[0], 1e6)
    near = np.min(room[np.isfinite(room)], initial=0)
    open_ = np.where(np.isfinite(room), room - near, most)
    return near, float(np.average(np.minimum(open_, most), weights=zone))

def make(file, style, weight, s, sign=False, wide=1.0, air=62):
    shapes, g = {}, letters(sign)
    chars = {c: (NAMES.get(c) or (c if c.isalpha() and c.isascii() else None)) for c in [*"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ", *NAMES]}
    if sign: chars = {c: n for c, n in chars.items() if not c.islower()}           # headings have only capitals
    for c, name in list(chars.items()):
        if name in ("space", "nbsp"): continue
        p = Pen(s, wide); g[name](p); shapes[name] = ink(p, sign, name)
    for c, (base, mark) in WITH.items():
        if sign and base.islower(): continue
        p = Pen(s, wide); g["dotlessi" if base == "i" else base](p)
        box = [v for q in p.all for _, pts in q.segments for v in pts if v]
        mx = (min(v[0] for v in box) + max(v[0] for v in box)) / 2
        body = ink(p, sign, base)
        top = 508 if base.islower() else 700
        q = Pen(s * (.86 if sign else .94), wide); q.b = q.s / 2; ACCENT[mark](q, top - (28 if base.isupper() else 0))
        up = ink(q, False, mark)
        moved = Path()
        pen = moved.getPen()
        for kind, pts in parts_of(up): getattr(pen, kind)(*[(x + mx, y) for x, y in pts])
        name = f"uni{ord(c):04X}"; chars[c] = name; shapes[name] = op(body, moved, PathOp.UNION)
    prof = {n: sides(q) for n, q in shapes.items()}
    zone = np.where((ROWS >= 0) & (ROWS <= 508), 1.0, .28)
    zone = np.where(ROWS < 0, .10, zone)
    if sign: zone = np.where((ROWS >= 0) & (ROWS <= 712), 1.0, .05)
    most = 170 if not sign else 150
    # every letter stands from an n (or an H) so far that the mean room is the same everywhere
    ref = "H" if sign else "n"
    target = air
    def apart(a, b):
        near, open_ = gap(prof[a], prof[b], most, zone)
        need = target - open_ * .62
        need = max(need, 48 if not sign else 24)
        return need - near                           # distance between the origins
    lefts, rights = {}, {}
    for n in shapes:
        l, r = np.min(prof[n][0]), np.max(prof[n][1])
        # half of the way that it takes from the reference to itself
        lr = np.max(prof[ref][1]); ll = np.min(prof[ref][0])
        own = apart(ref, ref) - (lr - ll)
        lefts[n] = apart(ref, n) - lr + l - own / 2
        rights[n] = apart(n, ref) - r + ll - own / 2
        lefts[n], rights[n] = max(lefts[n], 16), max(rights[n], 16)                                    # beside a space, nobody comes closer than this
        if len(n) > 1 and not n.startswith("uni") and n not in DIGITS: lefts[n] = rights[n] = air * .72       # signs keep the same distance to everybody
    cmap, metrics, glyphs, order = {}, {}, {}, [".notdef", "space", "nbsp"]
    def outline(q, dx):
        t = TTGlyphPen(None)
        started = False
        for kind, pts in parts_of(q):
            pts = [(round(x + dx), round(y)) for x, y in pts]
            if kind == "moveTo": t.moveTo(pts[0]); started = True
            elif kind == "lineTo": t.lineTo(pts[0])
            elif kind == "qCurveTo": t.qCurveTo(*pts)
            elif kind == "closePath" and started: t.closePath(); started = False
        return t.glyph()
    tab = round(max(np.max(prof[d][1]) - np.min(prof[d][0]) for d in DIGITS) + lefts["zero"] + rights["zero"])
    for n, q in shapes.items():
        l, r = np.min(prof[n][0]), np.max(prof[n][1])
        if n in DIGITS: dx, adv = (tab - (r - l)) / 2 - l, tab                    # clocks and points don't jump
        else: dx, adv = lefts[n] - l, round(r - l + lefts[n] + rights[n])
        glyphs[n], metrics[n] = outline(q, dx), (adv, round(l + dx)); order.append(n)
        shapes[n] = (q, dx, adv)
    space = round(236 * wide if not sign else 226 * wide)
    box = TTGlyphPen(None); box.moveTo((60, 0)); box.lineTo((60, 700)); box.lineTo((380, 700)); box.lineTo((380, 0)); box.closePath()
    glyphs[".notdef"], metrics[".notdef"] = box.glyph(), (440, 60)
    for n in ("space", "nbsp"): glyphs[n], metrics[n] = TTGlyphPen(None).glyph(), (space, 0)
    for c, n in chars.items():
        cmap[ord(c)] = n
        if sign and len(c.lower()) == 1: cmap.setdefault(ord(c.lower()), n)
    fb = FontBuilder(UNIT, isTTF=True)
    fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs); fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=930, descent=-250)
    family = "Wait Hard Sign" if sign else "Wait Hard Text"
    fb.setupNameTable({"familyName": family, "styleName": style, "uniqueFontIdentifier": f"{family} {style} 1", "fullName": f"{family} {style}", "psName": f"{family.replace(' ', '')}-{style}", "version": "1.0", "copyright": "PacifAIst, AGPL-3.0-only"})
    fb.setupOS2(sTypoAscender=930, sTypoDescender=-250, sTypoLineGap=0, usWinAscent=980, usWinDescent=280, sxHeight=508, sCapHeight=712, usWeightClass=weight, fsSelection=0x40 if weight < 700 else 0x20)
    fb.setupPost()
    # kerning: where a pair needs clearly more or less than its two sides give
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    plain = [n for n in shapes if n not in DIGITS and (len(n) == 1 or n in ("period", "comma", "quoteright", "quoteleft", "quotedblright", "quotedblleft", "hyphen", "exclam", "question", "colon"))]
    lines = []
    for a in plain:
        for b in plain:
            if len(a) > 1 and len(b) > 1: continue
            if a.islower() and len(a) == 1 and b.isupper() and len(b) == 1: continue
            now = shapes[a][2] - shapes[a][1] + shapes[b][1]                                 # origin to origin
            want = apart(a, b)
            d = (want - now) * .8
            if abs(d) > 9: lines.append(f"  pos {a} {b} {round(max(-130, min(60, d)))};")
    addOpenTypeFeaturesFromString(fb.font, "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nfeature kern {\n" + "\n".join(lines) + "\n} kern;")
    fb.font.flavor = "woff2"
    OUT.mkdir(exist_ok=True)
    fb.save(OUT / file)
    print(file, len(glyphs), "letters,", len(lines), "pairs,", (OUT / file).stat().st_size, "bytes")

if __name__ == "__main__":
    make("text.woff2", "Regular", 400, 80, wide=1.04, air=104)
    make("bold.woff2", "Bold", 700, 128, wide=1.03, air=92)
    make("sign.woff2", "Black", 900, 164, sign=True, wide=.90, air=58)
