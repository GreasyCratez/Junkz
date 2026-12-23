"""Junkz lettering, drawn from our own strokes (no font): a wobbly hand script for the control names, and tall flared
poster letters for the words on the pedal. Everything returns "L" masks at K pixels per flat page pixel.
MIT, (c) 2026 GreasyCratez.
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SS = 2                                    # extra pixels while drawing


def curve(pts, n=14):
    """Catmull-Rom through the points (each a tuple of any length)."""
    p = [np.array(q, float) for q in pts]
    if len(p) < 3:
        return [p[0] + (p[-1] - p[0]) * i / n for i in range(n + 1)]
    q = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-1]]


# ---- the hand script -----------------------------------------------------------------------------------------------
# x to the right, y up; 0 = the line, 1 = x-height. glyph = (advance, [strokes]); a stroke = points joined by a curve.
def arc(cx, cy, rx, ry, a0, a1, n=9):
    """Angles in degrees, 0 = right, 90 = up."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


SCRIPT = {
    "a": (.92, [arc(.40, .46, .34, .46, 60, 400), [(.74, 1.02), (.70, .50), (.76, .08), (.92, .06)]]),
    "b": (.90, [[(.12, 1.62), (.10, .90), (.12, .06)], arc(.45, .46, .34, .46, 160, -160)]),
    "c": (.80, [arc(.44, .48, .36, .50, 48, 312)]),
    "d": (.94, [arc(.40, .46, .34, .46, 50, 380), [(.84, 1.66), (.74, 1.45), (.75, .60), (.80, .02)]]),
    "e": (.84, [[(.12, .50), (.44, .58), (.76, .66)] + arc(.44, .50, .34, .50, 28, 306)]),
    "f": (.70, [[(.74, 1.44), (.56, 1.66), (.36, 1.46), (.33, .80), (.28, .10), (.14, -.18)], [(.06, .90), (.34, .96), (.64, 1.04)]]),
    "g": (.92, [arc(.40, .50, .33, .46, 50, 400), [(.76, 1.02), (.74, .30), (.68, -.40), (.38, -.60), (.10, -.42)]]),
    "h": (.92, [[(.14, 1.66), (.12, .80), (.10, .02)], [(.14, .56), (.36, .94), (.62, .88), (.68, .50), (.72, .10), (.88, .04)]]),
    "i": (.42, [[(.18, .98), (.17, .50), (.22, .06), (.38, .06)], [(.19, 1.36), (.20, 1.40)]]),
    "k": (.86, [[(.14, 1.66), (.12, .80), (.12, .02)], [(.72, 1.02), (.44, .66), (.16, .46)], [(.34, .56), (.54, .24), (.84, .02)]]),
    "l": (.44, [[(.16, 1.66), (.13, .80), (.18, .10), (.40, .06)]]),
    "m": (1.36, [[(.12, 1.00), (.12, .50), (.10, .02)], [(.13, .60), (.32, .96), (.54, .90), (.60, .50), (.60, .04)],
                 [(.61, .60), (.80, .96), (1.04, .90), (1.10, .50), (1.14, .10), (1.32, .06)]]),
    "n": (.94, [[(.12, 1.00), (.12, .50), (.10, .02)], [(.13, .58), (.36, .96), (.62, .90), (.68, .50), (.72, .10), (.90, .06)]]),
    "o": (.88, [arc(.42, .48, .34, .48, 100, 470, 12)]),
    "p": (.90, [[(.08, 1.02), (.14, .50), (.10, -.66)], arc(.45, .48, .34, .47, 165, -160)]),
    "r": (.70, [[(.10, 1.00), (.13, .50), (.11, .02)], [(.14, .54), (.32, .92), (.52, 1.02), (.66, .86)]]),
    "s": (.74, [[(.66, .88), (.46, 1.02), (.18, .90), (.18, .64), (.44, .50), (.64, .32), (.54, .04), (.26, -.02), (.06, .14)]]),
    "t": (.66, [[(.32, 1.46), (.28, .80), (.30, .16), (.44, .00), (.62, .14)], [(.04, .92), (.30, .98), (.62, 1.06)]]),
    "u": (.92, [[(.10, 1.00), (.12, .40), (.26, .04), (.52, .06), (.68, .40)], [(.70, 1.02), (.68, .50), (.72, .10), (.88, .04)]]),
    "v": (.84, [[(.06, 1.02), (.22, .52), (.38, .00)], [(.38, .00), (.52, .50), (.66, .92), (.80, 1.06)]]),
    "w": (1.24, [[(.06, 1.02), (.18, .46), (.34, .02), (.52, .40), (.60, .80)], [(.60, .80), (.72, .30), (.88, .02), (1.04, .50), (1.16, 1.06)]]),
    "x": (.84, [[(.08, .98), (.40, .52), (.76, .02)], [(.74, 1.02), (.42, .52), (.06, .00)]]),
    "y": (.88, [[(.08, 1.00), (.14, .56), (.34, .36), (.58, .50), (.70, .84)], [(.74, 1.04), (.66, .40), (.46, -.40), (.12, -.56)]]),
    "-": (.64, [[(.10, .50), (.32, .56), (.54, .54)]]),
    ">": (1.12, [[(.10, .50), (.56, .52), (.98, .50)], [(.66, .86), (.86, .66), (1.02, .50), (.84, .32), (.64, .14)]]),
    " ": (.52, []),
}


def script_width(s, x, track=.10):
    return (sum(SCRIPT[c][0] for c in s) + track * (len(s) - 1)) * x


def _glyph(c, x, k, pen):
    """One script letter (x-height x flat px) in a square mask, its (advance / 2, half x-height) at the centre."""
    side = int(x * 4.4 * k) * SS
    im = Image.new("L", (side, side), 0)
    d = ImageDraw.Draw(im)
    adv, strokes = SCRIPT[c]
    f = x * k * SS
    for st in strokes:
        pts = curve(st, 24)
        for i, (px, py) in enumerate(pts):
            t = i / max(1, len(pts) - 1)
            r = pen * k * SS / 2 * (1.0 + .24 * math.cos(math.tau * t))         # fuller at the ends, like a loaded brush
            qx, qy = side / 2 + (px - adv / 2) * f, side / 2 - (py - .5) * f
            d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=255)
            if i:
                ox, oy = pts[i - 1]
                d.line([side / 2 + (ox - adv / 2) * f, side / 2 - (oy - .5) * f, qx, qy], fill=255, width=int(2 * r * .94))
    return im


def script(size, s, x, k, pen=None, at=None, arc_=None, track=.10):
    """A mask of `size` (w, h in flat px) with s written in it: at = (cx, cy) straight, or arc_ = (cx, cy, r, mid degrees
    clockwise from 12, inward). x = x-height in flat px. Returns (mask, [letter boxes])."""
    pen = pen or x * .235
    out = Image.new("L", (int(size[0] * k), int(size[1] * k)), 0)
    boxes = []
    w = script_width(s, x, track)
    if arc_:
        cx, cy, r, mid, inward = arc_
        sg = -1 if inward else 1
        a = math.radians(mid) - sg * w / 2 / r
    else:
        px = at[0] - w / 2
    for i, c in enumerate(s):
        adv = SCRIPT[c][0] * x
        wob = (0.0, 2.2, -1.6, 1.2, -2.4, 1.8, -1.0)[i % 7]                       # nobody letters perfectly upright
        if arc_:
            aa = a + sg * adv / 2 / r
            gx, gy, rot = cx + r * math.sin(aa), cy - r * math.cos(aa), -math.degrees(aa) + (180 if inward else 0) + wob
            a += sg * (adv + track * x) / r
        else:
            gx, gy, rot = px + adv / 2, at[1], wob
            px += adv + track * x
        if c == " ":
            continue
        g = _glyph(c, x, k, pen).rotate(rot, Image.BICUBIC)
        g = g.resize((g.width // SS, g.height // SS), Image.LANCZOS)
        box = (int(gx * k - g.width / 2), int(gy * k - g.height / 2))
        out.paste(255, box, g)
        boxes.append((gx - adv / 2, gy - x * .55, gx + adv / 2, gy + x * .55))
    return out, boxes


# ---- the poster letters --------------------------------------------------------------------------------------------
# y down, 0 = top of the letter, 1 = its foot; x and widths in letter units (a narrow letter is about 1 wide).
# rib = a ribbon: points (x, y, width), flat ends, so a stroke can flare like a trumpet. ball = a round terminal.
def rib(*p): return ("rib", p)
def ball(x, y, r): return ("ball", (x, y, r))


POSTER = {
    "W": (1.80, [rib((.08, -.03, .50), (.16, .22, .25), (.32, .62, .19), (.52, 1.00, .26)), rib((.50, 1.00, .24), (.66, .64, .14), (.82, .24, .30)),
                 rib((.80, .22, .34), (.94, .56, .20), (1.14, .98, .26)), rib((1.14, 1.00, .24), (1.32, .52, .16), (1.48, .16, .21), (1.64, .02, .15), (1.79, .08, .09)), ball(1.77, .11, .125)]),
    "A": (1.22, [rib((.62, -.01, .16), (.52, .24, .17), (.32, .62, .20), (.02, 1.02, .40)), rib((.58, -.02, .36), (.72, .30, .23), (.88, .64, .24), (1.12, 1.02, .50)),
                 rib((.20, .60, .07), (.36, .71, .10), (.58, .69, .11), (.84, .56, .11))]),
    "R": (1.14, [rib((.20, -.02, .48), (.21, .30, .25), (.21, .66, .24), (.16, 1.02, .50)), rib((.18, .05, .12), (.50, .00, .14), (.84, .12, .24), (.86, .32, .22), (.60, .48, .14), (.30, .53, .11)),
                 rib((.50, .48, .14), (.70, .66, .22), (.84, .86, .26), (1.08, 1.02, .30))]),
    "M": (1.72, [rib((.30, .00, .30), (.28, .30, .19), (.20, .66, .20), (.04, 1.02, .44)), rib((.26, -.01, .34), (.50, .36, .27), (.78, .80, .16)),
                 rib((.78, .80, .14), (.98, .40, .18), (1.24, .00, .28)), rib((1.22, .00, .36), (1.32, .32, .24), (1.40, .66, .26), (1.60, 1.03, .58))]),
    "P": (1.04, [rib((.20, -.02, .48), (.21, .30, .25), (.21, .66, .24), (.15, 1.03, .54)), rib((.18, .06, .12), (.50, .00, .14), (.88, .14, .26), (.88, .38, .24), (.60, .56, .14), (.38, .55, .10)), ball(.42, .55, .085)]),
    "E": (1.00, [rib((.92, .16, .10), (.78, .03, .18), (.46, .06, .20), (.20, .34, .30), (.18, .64, .32), (.46, .94, .22), (.80, .96, .18), (.98, .80, .08)), ball(.89, .17, .115),
                 rib((.26, .50, .10), (.52, .46, .12), (.76, .50, .22))]),
    "D": (1.10, [rib((.20, -.02, .46), (.21, .30, .25), (.21, .66, .25), (.18, 1.02, .46)), rib((.16, .05, .12), (.52, .02, .15), (.90, .28, .28), (.92, .64, .28), (.58, .95, .16), (.16, .97, .12))]),
    "L": (1.10, [rib((.16, .03, .08), (.34, -.02, .22), (.36, .30, .28), (.33, .66, .28), (.26, .96, .42)), ball(.12, .055, .12),
                 rib((.20, .95, .13), (.52, .985, .15), (.84, .93, .25), (1.10, .80, .44))]),
    "O": (1.18, [rib((.58, .02, .14), (.24, .22, .27), (.15, .54, .33), (.32, .86, .24), (.60, .98, .15), (.92, .80, .26), (1.02, .48, .33), (.86, .14, .24), (.58, .02, .14)),
                 rib((.96, .40, .12), (.74, .36, .10), (.60, .46, .09)), ball(.60, .475, .10)]),
    "F": (1.02, [rib((.30, -.01, .46), (.30, .30, .27), (.28, .66, .26), (.18, 1.03, .58)), rib((.22, .055, .15), (.60, .03, .15), (.92, .00, .26), (1.06, -.05, .46)),
                 rib((.32, .46, .10), (.56, .44, .12), (.80, .42, .25))]),
    "I": (.66, [rib((.30, .15, .40), (.31, .40, .24), (.30, .70, .25), (.34, 1.03, .62)), ball(.33, .035, .15)]),
    # plaque letters: evener, roman
    "J": (.86, [rib((.58, .00, .40), (.58, .30, .22), (.56, .72, .22), (.36, .97, .16), (.10, .86, .08)), ball(.12, .82, .10)]),
    "U": (1.06, [rib((.18, .00, .40), (.20, .30, .22), (.24, .70, .22), (.52, .98, .17), (.82, .72, .13), (.88, .30, .13), (.90, .00, .30))]),
    "N": (1.10, [rib((.18, .00, .34), (.18, .40, .13), (.18, 1.00, .32)), rib((.14, .02, .26), (.50, .50, .24), (.92, 1.00, .24)), rib((.92, .00, .32), (.92, .60, .13), (.92, 1.01, .14))]),
    "K": (1.08, [rib((.20, .00, .40), (.21, .40, .22), (.20, 1.00, .40)), rib((.94, .00, .34), (.66, .30, .13), (.26, .56, .10)), rib((.44, .42, .15), (.66, .68, .23), (1.02, 1.00, .36))]),
    "Z": (1.02, [rib((.10, .17, .10), (.20, .05, .14), (.54, .075, .13), (.90, .04, .12)), rib((.86, .04, .22), (.52, .48, .23), (.16, .95, .24)), rib((.12, .96, .13), (.50, .925, .14), (.80, .95, .15), (.96, .80, .10)), ball(.95, .795, .085), ball(.10, .185, .085)]),
}


def poster(size, word, k, x0, x1, top, bottom, gap=.13, weight=1.0):
    """The word between x0 and x1, every letter stretched between the curves top(x) and bottom(x) (flat px). -> mask"""
    out = Image.new("L", (int(size[0] * k * SS), int(size[1] * k * SS)), 0)
    d = ImageDraw.Draw(out)
    tot = sum(POSTER[c][0] for c in word) + gap * (len(word) - 1)
    u = (x1 - x0) / tot
    x = x0
    to = lambda p: (p[0] * k * SS, p[1] * k * SS)  # noqa: E731

    def place(px, py):
        fx = x + px * u
        t, b = top(fx), bottom(fx)
        return fx, t + (b - t) * py
    for c in word:
        adv, parts = POSTER[c]
        for kind, q in parts:
            if kind == "ball":
                bx, by = place(q[0], q[1])
                r = q[2] * u * 1.05 * weight
                d.ellipse([*to((bx - r, by - r)), *to((bx + r, by + r))], fill=255)
                continue
            pts = curve(q, 18)
            mid = [place(p[0], p[1]) for p in pts]
            left, right = [], []
            for i, p in enumerate(pts):
                a, b = mid[max(0, i - 1)], mid[min(len(mid) - 1, i + 1)]
                dx, dy = b[0] - a[0], b[1] - a[1]
                n = math.hypot(dx, dy) or 1
                h = p[2] * u * weight / 2
                left.append(to((mid[i][0] - dy / n * h, mid[i][1] + dx / n * h)))
                right.append(to((mid[i][0] + dy / n * h, mid[i][1] - dx / n * h)))
            for i in range(len(left) - 1):
                d.polygon([left[i], left[i + 1], right[i + 1], right[i]], fill=255)
                d.line([left[i], right[i]], fill=255, width=2)
        x += (adv + gap) * u
    m = out.filter(ImageFilter.GaussianBlur(k * SS * .34)).point(lambda v: 255 if v > 150 else (0 if v < 104 else int((v - 104) * 255 / 46)))
    return m.resize((int(size[0] * k), int(size[1] * k)), Image.LANCZOS)


def grow(mask, r):
    """The mask r pixels fatter, with smooth edges."""
    if r <= 0:
        return mask
    b = mask.filter(ImageFilter.GaussianBlur(r * .62))
    b = b.point(lambda v: 0 if v < 14 else (255 if v > 46 else int((v - 14) * 255 / 32)))
    return ImageChops.lighter(b, mask)


def shrink(mask, r):
    return ImageChops.invert(grow(ImageChops.invert(mask), r))
