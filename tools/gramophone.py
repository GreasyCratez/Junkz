"""The Junkz face print: a gramophone in coloured pencil and ink on red enamel, laid out like the pedal that inspired it
and drawn by us from code (fixed seeds, nothing traced). A fluted morning-glory horn swallowing the light round the red
lamp, tall flared words either side of its neck, a carved cabinet with JUNKZ on its plaque, a crank.
Local units: flat page pixels from the face's top left (FW x FH). MIT, (c) 2026 GreasyCratez.
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import lettering as L

FW, FH = 336, 612
K = 4
INK = (24, 13, 12)
KNOBS = {"Vol": (82, 58), "Speed": (256, 58), "Comp": (169, 134), "Tone": (76, 206), "Depth": (262, 206)}
TOGGLE = (299, 128)
LED = (168, 270)
FS = (168, 426)
MARK = (169, 30)
TEAL, TEAL_INK = (98, 208, 176), (8, 34, 38)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def noise(w, h, cell, rng, sx=1.0, sy=1.0):
    cw, ch = max(1, int(cell * sx)), max(1, int(cell * sy))
    small = rng.random((h // ch + 4, w // cw + 4)).astype(np.float32)
    im = Image.fromarray(small, "F").resize((small.shape[1] * cw, small.shape[0] * ch), Image.BICUBIC)
    return np.clip(np.asarray(im)[ch:ch + h, cw:cw + w], 0, 1)


def pencil(w, h, seed, amount=1.0):
    """The grain of coloured pencil on toothy paper: multiply the colour by this."""
    rng = np.random.default_rng(seed)
    g = .55 * noise(w, h, 3, rng) + .45 * noise(w, h, 6, rng) + .5 * noise(w, h, 26, rng)
    return 1.0 + (g - .75) * .42 * amount


def tile(col, a):
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), np.clip(a, 0, 1) * 255]).astype(np.uint8), "RGBA")


def poly_mask(pts, size=(FW, FH), soft=.0):
    im = Image.new("L", (size[0] * K * 2, size[1] * K * 2), 0)
    ImageDraw.Draw(im).polygon([(x * K * 2, y * K * 2) for x, y in pts], fill=255)
    im = im.resize((size[0] * K, size[1] * K), Image.LANCZOS)
    return im.filter(ImageFilter.GaussianBlur(soft * K)) if soft else im


def spline(*pts, n=12):
    return [tuple(p) for p in L.curve(pts, n)]


class Art:
    def __init__(self):
        self.im = Image.new("RGBA", (FW * K, FH * K), (0, 0, 0, 0))

    def fill(self, pts, top, low, seed=1, grain=1.0, wood=0.0, side=0.0, ink=1.6):
        """A pencil-shaded shape: top colour to low colour, grain, wood streaks, darker toward the sides, an ink outline."""
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0, x1, y1 = int(min(xs) * K) - 2, int(min(ys) * K) - 2, int(max(xs) * K) + 3, int(max(ys) * K) + 3
        w, h = x1 - x0, y1 - y0
        v = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        col = np.repeat(np.array(top, np.float32) * (1 - v) + np.array(low, np.float32) * v, w, 1)
        col *= pencil(w, h, seed, grain)[..., None]
        rng = np.random.default_rng(seed + 90)
        if wood:
            col *= (1 + wood * (noise(w, h, 4, rng, sx=26) - .5))[..., None]
        if side:
            u = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
            col *= (1 - side * np.abs(u) ** 3)[..., None]
        m = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(m).polygon([((x * K - x0) * 2, (y * K - y0) * 2) for x, y in pts], fill=255)
        im = tile(col, np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255)
        self.im.alpha_composite(im, (x0, y0))
        if ink:
            self.line(list(pts) + [pts[0]], ink)

    def line(self, pts, w=1.6, col=INK, a=255, taper=False):
        """An ink line with round ends; taper = thin at both ends, like a pen lifting."""
        s = 3
        x0, y0 = int((min(p[0] for p in pts) - w) * K) - 2, int((min(p[1] for p in pts) - w) * K) - 2
        ww, hh = int((max(p[0] for p in pts) + w) * K) + 3 - x0, int((max(p[1] for p in pts) + w) * K) + 3 - y0
        m = Image.new("L", (ww * s, hh * s), 0)
        d = ImageDraw.Draw(m)
        n = len(pts)
        for i in range(n):
            r = w * K * s / 2 * ((.35 + .65 * math.sin(math.pi * i / max(1, n - 1))) if taper else 1)
            x, y = (pts[i][0] * K - x0) * s, (pts[i][1] * K - y0) * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=a)
            if i:
                d.line([(pts[i - 1][0] * K - x0) * s, (pts[i - 1][1] * K - y0) * s, x, y], fill=a, width=max(1, int(2 * r)))
        im = Image.new("RGBA", (ww, hh), tuple(col) + (255,))
        im.putalpha(m.resize((ww, hh), Image.LANCZOS))
        cx, cy = max(0, -x0), max(0, -y0)
        self.im.alpha_composite(im.crop((cx, cy, ww, hh)), (x0 + cx, y0 + cy))

    def ell(self, x, y, rx, ry, fill=None, ink=0, col=INK):
        s = 3
        x0, y0 = int((x - rx) * K) - 8, int((y - ry) * K) - 8
        w, h = int(2 * rx * K) + 16, int(2 * ry * K) + 16
        im = Image.new("RGBA", (w * s, h * s), tuple((fill or col)[:3]) + (0,))
        b = [((x - rx) * K - x0) * s, ((y - ry) * K - y0) * s, ((x + rx) * K - x0) * s, ((y + ry) * K - y0) * s]
        ImageDraw.Draw(im).ellipse(b, fill=tuple(fill[:3]) + (255,) if fill else None, outline=tuple(col) + (255,) if ink else None, width=int(max(1, ink * K * s)))
        self.im.alpha_composite(im.resize((w, h), Image.LANCZOS), (x0, y0))


# ---- the horn ------------------------------------------------------------------------------------------------------
HC, HA, HB = (168.0, 219.0), 147.0, 92.0
# where each seam meets the rim (degrees, 0 = right, 90 = down) - long petals at the back, short ones on the front lip
SEAMS = [6, 38, 71, 109, 143, 176, 207, 235, 259, 281, 305, 333]


def horn(art):
    pad = 8
    x0, y0 = int((HC[0] - HA - pad) * K), int((HC[1] - HB - pad) * K)
    w, h = int(2 * (HA + pad) * K), int(2 * (HB + pad) * K)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fx, fy = (xx + x0 + .5) / K, (yy + y0 + .5) / K
    tx, ty = LED[0], LED[1] - 6
    dx, dy = fx - tx, fy - ty
    ex, ey, qx, qy = dx / HA, dy / HB, (tx - HC[0]) / HA, (ty - HC[1]) / HB
    a, b, c = ex * ex + ey * ey + 1e-9, 2 * (qx * ex + qy * ey), qx * qx + qy * qy - 1
    s = (-b + np.sqrt(np.maximum(b * b - 4 * a * c, 0))) / (2 * a)          # ray from the throat to the rim ellipse
    t = 1 / np.maximum(s, 1e-6)
    hx, hy = qx + s * ex, qy + s * ey
    phi = np.degrees(np.arctan2(hy, hx)) % 360
    seams = np.array(SEAMS + [SEAMS[0] + 360], np.float32)
    ph = np.where(phi < SEAMS[0], phi + 360, phi)
    idx = np.clip(np.searchsorted(seams, ph, side="right") - 1, 0, len(SEAMS) - 1)
    a0, a1 = seams[idx], seams[idx + 1]
    f = (ph - a0) / (a1 - a0)                                              # 0..1 across this petal
    sp = np.sin(math.pi * np.clip(f, 0, 1))
    rim = .925 + .075 * sp ** .55                                          # the scalloped edge
    tt = t / rim
    dist = np.hypot(dx, dy)
    rimpx = dist / np.maximum(tt, .04)                                     # length of this ray, throat to rim
    edge = (1 - tt) * rimpx                                                # px inside the rim
    inner = np.array([.70, .60, .52, .60, .70] + [2.0] * 7, np.float32)[idx]   # where the front petals' pads begin
    front = (inner < 1).astype(np.float32)                                 # 1 on the lip that faces us
    # colour: black throat, burnt umber, tan, cream-tan toward the rim
    stop = np.array([0, .30, .44, .58, .74, .92, 1.0])
    cols = np.array([[7, 5, 6], [11, 8, 8], [44, 27, 20], [112, 74, 48], [178, 132, 90], [222, 180, 132], [206, 160, 112]], np.float32)
    te = tt ** (1 + .25 * smooth(-.25, .1, hy))                                           # the front lip turns over: dark almost to its edge
    rng = np.random.default_rng(17)
    te = te + (noise(w, h, 9, rng) - .5) * .085 * smooth(.2, .5, te) + (noise(w, h, 3, rng) - .5) * .05
    te = te - .10 * (1 - sp) * (1 - front)                                 # each petal is a trough: dark along the seams
    col = np.stack([np.interp(te, stop, cols[:, i]) for i in range(3)], -1)
    # the front lip: separate rounded pads of tan on a brown roll
    pad_in = inner + (.96 - inner) * (1 - sp ** .42)
    lip = smooth(-.5, .5, (tt - pad_in) * rimpx) * smooth(.06, .2, sp)
    pads = np.array([224.0, 182.0, 132.0]) * (.70 + .36 * np.clip((tt - pad_in) / (1 - inner), 0, 1) ** .6)[..., None]
    roll = np.array([52.0, 32.0, 23.0])[None, None, :] * (.22 + 1.5 * smooth(.30, .9, tt / np.minimum(inner + .1, 1) * .8))[..., None]
    lipc = pads * lip[..., None] + roll * (1 - lip[..., None])
    inkpad = np.exp(-((tt - pad_in) * rimpx / 1.1) ** 2) * (sp > .10)
    lipc = lipc * (1 - .85 * inkpad[..., None])
    col = col * (1 - front[..., None]) + lipc * front[..., None]
    light = 1.03 + .10 * np.cos(np.radians(phi - 235))
    streak = 1 + .10 * np.sin(f * 34 + 3 * noise(w, h, 40, rng)) * smooth(.45, .8, tt)
    col *= (light * streak * pencil(w, h, 5, 1.15))[..., None]
    # seams: a brown bead between two ink lines, thinning into the dark
    sd = np.minimum(f * (a1 - a0), (1 - f) * (a1 - a0)) * math.pi / 180 * dist * .93
    half = 1.2 + 2.3 * smooth(.35, 1, tt)
    show = smooth(.24, .46, tt)
    bead = np.clip((half - sd) * 1.6 + .5, 0, 1) * show
    core = np.clip((half - 1.25 - sd) * 1.6 + .5, 0, 1) * show
    brown = np.array([98.0, 63.0, 42.0])[None, None, :] * (.55 + .65 * smooth(.4, .95, tt))[..., None] * pencil(w, h, 8)[..., None]
    col = col * (1 - bead[..., None]) + np.array(INK, np.float32) * bead[..., None]
    col = col * (1 - core[..., None]) + brown * core[..., None]
    # the rolled rim, the same way
    rr = np.clip(6.6 - edge + .5, 0, 1)
    rc = np.clip(5.3 - edge + .5, 0, 1) * np.clip(edge - 1.2 + .5, 0, 1)
    rimc = np.array([112.0, 72.0, 47.0])[None, None, :] * (1.18 - .55 * smooth(1, 6, edge) + .22 * np.cos(np.radians(phi - 250)))[..., None] * pencil(w, h, 9)[..., None]
    col = col * (1 - rr[..., None]) + np.array(INK, np.float32) * rr[..., None]
    col = col * (1 - rc[..., None]) + rimc * rc[..., None]
    art.im.alpha_composite(tile(col, np.clip(edge * K * .7 + .5, 0, 1)), (x0, y0))


def neck(art):
    """The tube from under the lip down to the turntable."""
    y0, y1 = 300, 404
    w, h = 90 * K, (y1 - y0) * K
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v, x = yy / h, xx / K - 45
    cxv = 3.0 + 4 * v
    half = 27 - 13 * smooth(0, .55, v) - 2 * smooth(.5, 1, v)
    u = (x - cxv) / half
    col = np.array([104.0, 68.0, 46.0])[None, None, :] * (.38 + .95 * np.clip(1 - (u + .28) ** 2 * 1.1, 0, 1))[..., None]
    col *= (pencil(w, h, 21, 1.4) * (.55 + .5 * smooth(0, .22, v)))[..., None]
    for rv in (.40, .62):
        col *= (1 - .55 * np.exp(-((v + .03 * u * u - rv) / .010) ** 2))[..., None]
    ed = (1 - np.abs(u)) * half
    col = np.where((ed < 1.7)[..., None], np.array(INK, np.float32), col)
    art.im.alpha_composite(tile(col, np.clip(ed * K * .6 + .5, 0, 1)), (int((LED[0] - 45) * K), y0 * K))


# ---- the cabinet ---------------------------------------------------------------------------------------------------
HI, MID, LO, DK = (138, 92, 72), (104, 64, 52), (76, 45, 38), (46, 27, 25)


def cabinet(art):
    c = LED[0]
    mir = lambda pts: pts + [(2 * c - x, y) for x, y in reversed(pts)]  # noqa: E731
    # plinth: a wide ogee foot, from the bottom up
    art.fill(mir(spline((c - 146, 594), (c - 145, 584), (c - 137, 574), (c - 132, 556), (c - 130, 546))), MID, DK, 31, wood=.35, side=.30)
    art.fill(mir(spline((c - 131, 547), (c - 122, 532), (c - 113, 518), (c - 108, 503))), HI, LO, 32, wood=.35, side=.25)
    art.fill(mir(spline((c - 118, 552), (c - 110, 543), (c - 104, 534))), (150, 102, 80), MID, 33, wood=.3)
    # body, with the plaque and the bead columns
    art.fill(mir([(c - 101, 535), (c - 98, 474)]), MID, LO, 34, wood=.45)
    for sx in (-1, 1):
        x = c + sx * 82
        art.fill([(x - 11, 530), (x - 11, 480), (x + 11, 480), (x + 11, 530)], (92, 66, 60), (66, 45, 42), 35, ink=1.4)
        for i in range(5):
            y = 487 + i * 9.0
            art.ell(x, y, 5.0, 4.4, (104, 54, 40), 1.1)
            art.ell(x - 1.6, y - 1.5, 1.5, 1.1, (222, 158, 122))
    # cove and top slab
    art.fill(mir([(c - 101, 476), (c - 111, 462)]), DK, LO, 36, ink=1.6)
    art.fill(mir(spline((c - 112, 464), (c - 118, 458), (c - 120, 449))), HI, MID, 37, wood=.4, side=.2)
    art.fill(mir([(c - 119, 450), (c - 101, 414)]), (92, 58, 47), (128, 84, 66), 38, wood=.4)
    for y, hw in ((451.5, 117), (547.5, 127), (536.5, 101)):
        art.line([(c - hw, y), (c + hw, y)], .8, (206, 152, 118), 190)
    # turntable: brass-lipped platter, a near-black record with blue light in its grooves
    art.ell(c, 428, 93, 19.5, (30, 18, 16))
    art.ell(c, 425, 93, 19, (176, 126, 82), 1.4)
    art.ell(c, 423.4, 87, 16.4, (112, 74, 50), .9)
    art.ell(c, 422.4, 82, 14.6, (17, 16, 28), 1.2)
    for i, r in enumerate((74, 66, 58)):
        art.ell(c, 422.4, r, 14.6 * r / 82, None, .5, (44, 46, 78))
    for a0, a1, r in ((196, 214, 78), (198, 212, 70), (16, 34, 78), (18, 32, 70)):
        art.line([(c + r * math.cos(math.radians(a)), 422.4 + 14.6 * r / 82 * math.sin(math.radians(a))) for a in range(a0, a1)], .9, (104, 112, 164), 220, True)
    # sound box on the left, brake lever on the right
    art.fill([(c - 72, 424), (c - 71, 404), (c - 60, 402), (c - 58, 422)], (150, 108, 72), (88, 56, 38), 41, ink=1.3)
    art.line(spline((c - 59, 409), (c - 46, 402), (c - 30, 402)), 4.2)
    art.line(spline((c - 59, 409), (c - 46, 402), (c - 30, 402)), 2.0, (170, 122, 82))
    art.line([(c - 99, 436), (c - 84, 444)], 4.4)
    art.line([(c - 99, 436), (c - 84, 444)], 2.4, (214, 170, 116))
    art.line([(c + 86, 438), (c + 100, 444)], 4.2)
    art.line([(c + 86, 438), (c + 100, 444)], 2.2, (190, 142, 92))
    # crank
    pts = spline((c + 114, 461), (c + 126, 462), (c + 129, 474), (c + 132, 485), (c + 142, 487))
    art.line(pts, 6.0)
    art.line(pts, 3.2, (176, 126, 80))
    art.fill(spline((c + 141, 483), (c + 150, 479), (c + 159, 481), (c + 160, 489), (c + 151, 492), (c + 141, 491)), (58, 42, 44), (22, 15, 18), 43, ink=1.4)
    art.line([(c + 148, 483), (c + 155, 483)], 1.1, (164, 140, 138), 220, True)
    # the plaque: tan leather-gold with an ink border
    x0, x1, y0, y1 = c - 67, c + 67, 481, 530
    art.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (222, 178, 118), (186, 134, 78), 44, grain=1.5, ink=1.8)
    art.line([(x0 + 3, y0 + 3), (x1 - 3, y0 + 3), (x1 - 3, y1 - 3), (x0 + 3, y1 - 3), (x0 + 3, y0 + 3)], .8, (110, 66, 40), 220)


def paint_letters(art, mask, ty0, ty1, line=(38, 86, 178), top=(158, 232, 212), low=(24, 132, 110), out=2.6, inner=True):
    """Flared letters: navy-blue line round them, pale aqua falling to deep green, a lighter vein down each stroke."""
    w, h = mask.size
    sh = ImageChops.offset(L.grow(mask, (out + .6) * K), int(1.2 * K), int(1.6 * K)).filter(ImageFilter.GaussianBlur(1.0 * K))
    art.im.paste(Image.new("RGB", (w, h), (70, 4, 8)), (0, 0), ImageChops.multiply(sh.point(lambda v: v * 130 // 255), Image.new("L", (w, h), 255)))
    art.im.putalpha(ImageChops.lighter(art.im.getchannel("A"), sh.point(lambda v: v * 130 // 255)))
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    lay.paste(tuple(line) + (255,), (0, 0), L.grow(mask, out * K))
    yy = np.arange(h, dtype=np.float32)[:, None] / K
    xx = np.arange(w, dtype=np.float32)[None, :] / K
    y0, y1 = ty0(xx), ty1(xx)
    v = np.clip((yy - y0) / np.maximum(y1 - y0, 1), 0, 1)
    v = smooth(.10, .95, v)
    col = np.array(top, np.float32) * (1 - v[..., None]) + np.array(low, np.float32) * v[..., None]
    col *= pencil(w, h, 51, .6)[..., None]
    lay.paste(tile(col, np.ones((h, w), np.float32)), (0, 0), mask)
    if inner:                                                        # shaded inside its left edge, lit inside its right
        m = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.3 * K)), np.float32) / 255
        gx = np.gradient(m, axis=1) * K * 3.2
        a = np.clip(np.abs(gx), 0, .60) * (np.asarray(mask, np.float32) / 255)
        e = np.where(gx[..., None] > 0, np.array([30.0, 104.0, 176.0]), np.array([214.0, 250.0, 238.0]))
        lay.alpha_composite(tile(e, a * np.where(gx > 0, 1.0, .55)))
    art.im.alpha_composite(lay)


def words(art):
    c = LED[0]
    lt = lambda x: 292 + (x - 15) * .30 + 6 * np.sin((x - 15) / 130 * math.pi)  # noqa: E731  tops follow the horn's lip
    lb = lambda x: 462 - (x - 15) * .98 + .0030 * (x - 15) ** 2  # noqa: E731
    m = L.poster((FW, FH), "WARM", K, 18, 140, lt, lb, gap=.16, weight=.95)
    paint_letters(art, m, lt, lb)
    rt = lambda x: 334 - (x - 204) * .50 - 5 * np.sin((x - 204) / 116 * math.pi)  # noqa: E731
    rb = lambda x: 390 + (x - 204) * .32 + .0036 * (x - 204) ** 2  # noqa: E731
    m = L.poster((FW, FH), "LOFI", K, 204, 320, rt, rb, gap=.20, weight=.95)
    paint_letters(art, m, rt, rb)
    f0, f1 = (lambda x: 0 * x + 489), (lambda x: 0 * x + 522)
    m = L.poster((FW, FH), "JUNKZ", K, c - 55, c + 55, f0, f1, gap=.24)
    lay = Image.new("RGBA", art.im.size, (0, 0, 0, 0))
    lay.paste(INK + (255,), (0, 0), L.grow(m, 1.3 * K))
    lay.paste((34, 150, 116, 255), (0, 0), m)
    hi = ImageChops.subtract(m, ImageChops.offset(m, int(.9 * K), int(.6 * K)))
    lay.paste((120, 220, 184, 255), (0, 0), hi)
    art.im.alpha_composite(lay)


def ink_script(im, mask, k=K, fill=TEAL, ink=TEAL_INK, out=1.5):
    lay = Image.new("RGBA", im.size, tuple(ink) + (0,))
    lay.paste(tuple(ink) + (255,), (0, 0), L.grow(mask, out * k))
    lay.paste(tuple(fill) + (255,), (0, 0), mask)
    im.alpha_composite(lay)


def wave_pts(kind, x, y, w, h):
    if kind == 0:
        return [(x - w / 2 + w * i / 24, y - h / 2 * math.sin(math.tau * i / 24)) for i in range(25)]
    if kind == 1:
        return [(x - w / 2, y + h / 2), (x, y - h / 2), (x + w / 2, y + h / 2)]
    return [(x - w / 2, y + h / 2), (x - w / 2, y - h / 2), (x, y - h / 2), (x, y + h / 2), (x + w / 2, y + h / 2), (x + w / 2, y - h / 2)]


def labels(art):
    """The hand script round the knobs. Returns [(word, box)] for the legibility gate."""
    notes = []
    for word, knob, r, mid, inward, x in (("volume", "Vol", 47, 228, True, 12.0), ("speed", "Speed", 47, 84, False, 12.0), ("comp", "Comp", 54, -50, False, 11.0),
                                          ("lo-fi", "Comp", 52, 49, False, 11.0), ("tone", "Tone", 53, -44, False, 12.0), ("depth", "Depth", 49, 50, False, 12.0)):
        cx, cy = KNOBS[knob]
        m, boxes = L.script((FW, FH), word, x, K, arc_=(cx, cy, r, mid, inward))
        ink_script(art.im, m)
        for i, (a, b, c, e) in enumerate(boxes):                            # the letters are turned: note the heart of each one
            u, v = (c - a) * .30, (e - b) * .30
            notes.append((word + ":" + str(i), (a + u, b + v, c - u, e - v)))
    for i, a in enumerate((-46, 0, 46)):                                  # what the wave switch picks
        x, y = TOGGLE[0] + 26 * math.sin(math.radians(a)), TOGGLE[1] + 4 - 28 * math.cos(math.radians(a))
        p = wave_pts(i, x, y, 11, 8)
        art.line(p, 4.2, TEAL_INK)
        art.line(p, 1.9, TEAL)
    cx, cy = KNOBS["Comp"]
    for sg in (-1, 1):                                                    # comp <- the knob -> lo-fi
        pts = [(cx + 45 * math.sin(math.radians(sg * a)), cy - 45 * math.cos(math.radians(sg * a))) for a in range(86, 104)]
        x, y = pts[-1]
        for w, col in ((1.6, TEAL_INK), (0, TEAL)):
            art.line(pts, 2.2 + 2 * w, col)
            art.fill([(x - 5.4 - w, y - 1 - w), (x + 5.4 + w, y - 1 - w), (x - sg * 1.5, y + 8 + 1.6 * w)], col, col, 60, 0, ink=0)
    return notes


def label_notes():
    return labels(Art())


def face(gc_mark):
    art = Art()
    neck(art)
    horn(art)
    cabinet(art)
    words(art)
    # everything drawn throws one soft shadow of darker red
    notes = labels(art)
    m = gc_mark.mask(92 * K)
    im = Image.new("RGBA", m.size, (20, 8, 10, 255))
    im.putalpha(m)
    art.im.alpha_composite(im, (int(MARK[0] * K - m.width / 2), int(MARK[1] * K - m.height / 2)))
    g, _ = L.script((FW, FH), "gc", 8, K, at=(LED[0] + 118, 583), pen=1.4)
    art.im.paste((22, 12, 12, 255), (0, 0), g)
    return art.im, notes


if __name__ == "__main__":
    import gc_mark
    im, _ = face(gc_mark)
    bg = Image.new("RGBA", im.size, (184, 22, 28, 255))
    bg.alpha_composite(im)
    bg.convert("RGB").save("build/face_flat.png")
