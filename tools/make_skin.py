#!/usr/bin/env python3
"""Junkz skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

0.2.0: the PEDAL page shows the pedal as a 3D object. tools/chassis/pedal.png is a path-traced colour plate of our own
model (tools/render_pedal.py, Blender; the painted face is tools/face_paint.py): a red enamel die-cast box, five tall
black scalloped knobs, a chrome footswitch and wave toggle, the gramophone artwork under a clear coat. The plate and
its anchors.json are checked in, so this script needs only Pillow and numpy. Live on the pedal: the five knob pointers
(film strips drawn on each cap's plane from the anchors), the wave toggle (three rendered positions), the jewel LED in
the horn's throat and the footswitch.

The CONTROL DECK to the right holds the same controls as four Q-Link columns (the pedal's three strips, then OURS:
Input, Width, Mix), each with its name and live value, and a printed card of five settings. No maker name, logo,
product name or copied artwork anywhere.

Two tabs: PEDAL (fnKeyIndex 0) and BENT (fnKeyIndex 1, tools/bent_board.py + tools/bent_spec.py, untouched).

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--marker-font ...]
"""
import argparse
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    button_data, knob_overlay_data, menu_overlay_data, overlay_component)
import bent_board  # noqa: E402  the BENT page, shared look across the GreasyCratez family
import bent_spec   # noqa: E402

FONT_NAME = "Titillium Web"
FONT_COMIC = os.path.join(HERE, "fonts", "Bangers-Regular.ttf")                 # OFL (Bangers): the comic labels
FONT_LABEL = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")      # OFL (Barlow)
FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")     # OFL (Barlow): the arched name
FONT_SCRIPT = os.path.join(HERE, "fonts", "SedgwickAve-Regular.ttf")            # OFL (Sedgwick Ave): the "gc" script

# ------------------------------------------------------------------------------------------------------------------
# Parameters: a mirror of src/squealz_params.h (checked against build/params.json)
# ------------------------------------------------------------------------------------------------------------------
PARAMS = ["Vol", "Tone", "Comp", "Speed", "Depth", "Wave", "On", "Input", "Width", "Mix",
          "Clock", "Wow", "Hiss", "Sag", "Flutter", "Expand", "Filter", "Bend"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Wave": ["Sine", "Triangle", "Square"]}
BOOLS = ["On", "Bend"]


def H(name):
    return "Parameter %d" % P[name]


# ------------------------------------------------------------------------------------------------------------------
# Palette (sampled from the photo)
# ------------------------------------------------------------------------------------------------------------------
# The upright red enamel, sampled from the bright gramophone face. Satin, not glitter.
TEAL_TOP = (214, 36, 42)
TEAL_LOW = (168, 22, 32)
PANEL_TOP, PANEL_LOW = (92, 28, 36), (62, 18, 26)
YEL = (86, 214, 196)
RED = (214, 40, 38)
RED_EDGE = (40, 120, 150)
RED_DARK = (18, 60, 80)
VALUE = (255, 236, 210)
DESK_HI, DESK_LO = (36, 22, 24), (12, 8, 10)
INK = (48, 24, 22)
PRINT = (255, 244, 236)
PRINT_SOFT = (232, 180, 176)
W, HT = 1280, 628
SS = 4
PS = 3
ART = 3
CHROME_TINT = np.array([1.0, 0.94, 0.88], np.float32)

CHASSIS = os.path.join(HERE, "chassis")
with open(os.path.join(CHASSIS, "anchors.json"), encoding="utf-8") as _f:
    ANCH = json.load(_f)
FACE_S = 80                               # a face knob's film strip cell (pointer only)
FACE_UP = 34                              # the cap's centre sits this far from the cell's top
LED = 24
LABEL = (98, 206, 190)                    # the script labels: teal, navy outline (the pedal's hand lettering)
LABEL_EDGE = (14, 34, 56)
PX, PY, PW, PH = 398, 8, 874, 612         # the deck
COL_X0, COL_PITCH = 416, 162              # Q-Link frames 146 wide, 16 apart
ROW_TOPS = (98, 252, 406)
CELL_W, CELL_H = 134, 140
CAP_O = 72
WAVE = 46
VAL_W, VAL_H = 104, 24
NAME_Y, VAL_Y = 98, 114
CARD = (1060, 24, 202, 580)
QPAD = 6


def font(path, size):
    return ImageFont.truetype(path, int(round(size)))


def rgba(rgb, a=255):
    return tuple(int(v) for v in rgb) + (int(a),)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def tracked(d, xy, text, fnt, fill, track=1.5, anchor="mm"):
    """Text with letter spacing. anchor 'mm' = centred on xy, 'lm' = left, 'rm' = right."""
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    asc, desc = fnt.getmetrics()
    y = xy[1] - (asc + desc) / 2 + desc * 0.35
    for ch, w_ in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill)
        x += w_ + track
    return total


def down(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return xx + 0.5, yy + 0.5


def to_img(rgb, alpha=None):
    """float arrays (h, w, 3) [+ alpha 0..1] -> PIL image."""
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    if alpha is None:
        return Image.fromarray(a, "RGB")
    return Image.fromarray(np.dstack([a, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)]), "RGBA")


def soft_blob(size, cx, cy, rx, ry, alpha, blur, colour=(0, 0, 0)):
    """A blurred ellipse on a transparent square: contact shadows and glows."""
    im = Image.new("RGBA", (size, size), rgba(colour, 0))
    ImageDraw.Draw(im).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=rgba(colour, alpha))
    return im.filter(ImageFilter.GaussianBlur(blur))


# ------------------------------------------------------------------------------------------------------------------
# Light: one studio set-up for every piece of hardware (key light top left)
# ------------------------------------------------------------------------------------------------------------------
def normals(hm):
    gy, gx = np.gradient(hm.astype(np.float32))
    inv = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    return -gx * inv, -gy * inv, inv


_ENV_X = [-1.0, -0.72, -0.45, -0.2, 0.0, 0.16, 0.30, 0.42, 0.52, 0.66, 0.82, 1.0]
_ENV_Y = [44.0, 70.0, 52.0, 118.0, 176.0, 232.0, 250.0, 120.0, 58.0, 226.0, 255.0, 150.0]
ENV_FLAT = 176.0


def env(hm):
    """What a mirror with height map hm shows of the studio: a big soft light overhead, a dark gap, a strip light
    low at the top left, a dim floor at the bottom right. Returns luminance 0..255 (a flat mirror gives ENV_FLAT)."""
    nx, ny, nz = normals(hm)
    rx, ry = 2.0 * nz * nx, 2.0 * nz * ny          # the reflected view ray, sideways part
    d = -(0.47 * rx + 0.88 * ry)
    return np.interp(d, _ENV_X, _ENV_Y).astype(np.float32)


def diffuse(hm, amb=0.5):
    nx, ny, nz = normals(hm)
    lx, ly, lz = -0.42, -0.60, 0.68
    dif = np.clip(nx * lx + ny * ly + nz * lz, 0.0, None)
    return (amb + (1.0 - amb) * dif) / (amb + (1.0 - amb) * lz)


def sdf_round_box(xx, yy, x0, y0, x1, y1, r):
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
    qx, qy = np.abs(xx - cx) - hx, np.abs(yy - cy) - hy
    return np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)) + np.minimum(np.maximum(qx, qy), 0) - r


def sdf_hex(dx, dy, apothem, rot_deg):
    d = None
    for k in range(3):
        a = math.radians(rot_deg + 60 * k)
        v = np.abs(dx * math.cos(a) + dy * math.sin(a)) - apothem
        d = v if d is None else np.maximum(d, v)
    return d


def blur_f(a, sigma):
    """Gaussian blur of a float array (Pillow's filters do not take float images)."""
    rad = max(1, int(math.ceil(sigma * 3)))
    ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sigma) ** 2).astype(np.float32)
    ker /= ker.sum()
    out = a.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (rad, rad)
        src = np.pad(out, pad, mode="edge")
        acc = np.zeros_like(out)
        n = out.shape[axis]
        for i, kv in enumerate(ker):
            acc += kv * (src[i:i + n, :] if axis == 0 else src[:, i:i + n])
        out = acc
    return out


def value_noise(w, h, cell, rng):
    """Smooth noise 0..1 (bilinear blow-up of a small random grid, then blurred)."""
    small = rng.random((h // cell + 3, w // cell + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC)
    return np.asarray(im.crop((cell, cell, cell + w, cell + h)), np.float32) / 255.0



def place_box(im, box, x, y, shadow=(5, 9, 9, 170)):
    dx, dy, blur, a = shadow
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, a), (x + dx, y + dy), box.getchannel("A"))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    tight = Image.new("RGBA", im.size, (0, 0, 0, 0))
    tight.paste((0, 0, 0, 150), (x + 1, y + 2), box.getchannel("A"))
    im.alpha_composite(tight.filter(ImageFilter.GaussianBlur(2)))
    im.alpha_composite(box, (x, y))


def chrome_rgb(lum):
    """Chrome: cool in the lights, a little warm and blue-black in the darks."""
    t = np.clip(lum / 255.0, 0, 1)[..., None]
    lo = np.array([16.0, 17.0, 24.0], np.float32)
    hi = np.array([255.0, 255.0, 255.0], np.float32)
    return lo + (hi - lo) * t ** 0.9


def stomp(size, pressed=False):
    """Footswitch from above: a chrome hex nut with chamfered corners, the round chrome collar standing out of it,
    a dark gap and the domed satin button. The nut's faces are very slightly crowned, so the mirror shows the studio
    (light, dark gap, light) instead of one flat grey."""
    big = size * SS
    c = big / 2.0
    k = big / 100.0                                   # the drawing is laid out on a 100-unit square
    xx, yy = grid(big, big)
    dx, dy = xx - c, yy - c + 1.5 * k
    r = np.hypot(dx, dy)
    apo = 38.5 * k
    dh = sdf_hex(dx, dy, apo, 21.0)
    # nut: a hex prism whose corners are cut by a cone, as on every machined nut
    nut_h = 16.0 * k
    side = np.clip(-dh * 3.4, 0.0, nut_h)
    cone = nut_h - np.clip(r - apo * 0.93, 0.0, None) * 0.55
    crown = -0.115 * (r * r) / apo
    hm = np.minimum(side, cone) + crown
    hm = np.where(dh < 0, hm, 0.0)
    # collar: a turned ring with a rounded lip
    r_col, lip = 32.0 * k, 4.6 * k
    col_h = nut_h + 13.0 * k
    tcol = np.clip((r_col - r) / lip, 0.0, 1.0)
    collar = nut_h + (col_h - nut_h) * np.sqrt(1.0 - (1.0 - tcol) ** 2) - 0.05 * (r * r) / r_col
    hm = np.where(r < r_col, np.maximum(hm, collar), hm)
    # the well round the button, then the button with a rounded edge and a low dome
    r_btn = (25.6 if not pressed else 25.1) * k
    gap_w = 1.3 * k
    well = col_h - 0.05 * r_col - np.clip((r_btn + gap_w + 2.6 * k - r), 0.0, None) * 1.5
    hm = np.where(r < r_btn + gap_w + 2.6 * k, np.minimum(hm, well), hm)
    in_gap = (r < r_btn + gap_w) & (r >= r_btn - 0.3 * k)
    btn_edge = 3.6 * k
    tb = np.clip((r_btn - r) / btn_edge, 0.0, 1.0)
    btn_top = col_h + (5.0 if not pressed else 2.5) * k
    btn = btn_top - btn_edge * (1.0 - np.sqrt(1.0 - (1.0 - tb) ** 2)) + 2.4 * k * (1.0 - (r / r_btn) ** 2)
    hm = np.where(r < r_btn, btn, hm)
    hm = blur_f(hm, SS * 0.4)
    lum = env(hm)
    col = chrome_rgb(lum)
    # the button is satin: its own light grey, softly shaded, with fine scratches and a breath of the chrome's reflection
    rng = np.random.default_rng(11)
    scr = blur_f(rng.random((big, big)).astype(np.float32) - 0.5, 1.1) * 3.0
    scr += np.repeat(blur_f(rng.random((big, 1)).astype(np.float32) - 0.5, 1.5), big, 1) * 0.5
    sh = diffuse(hm * 1.2, 0.60) * (1.0 if not pressed else 0.90)
    satin = np.array([232.0, 231.0, 226.0], np.float32)[None, None, :] * sh[..., None] * (1.0 + 0.09 * scr[..., None])
    satin = satin + 0.10 * (col - ENV_FLAT)
    wb = np.clip((r_btn - r) / (1.0 * k), 0.0, 1.0)[..., None]
    col = col * (1.0 - wb) + satin * wb
    col = np.where(in_gap[..., None], col * 0.10, col)
    # occlusion: where the collar stands on the nut, and the nut's own outline
    col *= (1.0 - 0.60 * smooth(r_col + 3.0 * k, r_col, r) * (r >= r_col))[..., None]
    col *= (1.0 - 0.45 * smooth(-1.6 * k, 0.0, dh) * (r >= r_col))[..., None]
    alpha = np.clip(0.5 - np.where(r < r_col, -1.0, dh), 0.0, 1.0)
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh_im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    rv = apo / math.cos(math.radians(30))
    hexpts = [(c + rv * math.cos(math.radians(21 + 30 + 60 * j)) + 2.2 * k,
               c - 1.5 * k + rv * math.sin(math.radians(21 + 30 + 60 * j)) + 4.0 * k) for j in range(6)]
    ImageDraw.Draw(sh_im).polygon(hexpts, fill=(0, 0, 0, 225))
    im.alpha_composite(sh_im.filter(ImageFilter.GaussianBlur(2.4 * k)))
    im.alpha_composite(to_img(col, alpha))
    return down(im, size, size)


def value_slot(w, h):
    """The window a live value sits in: a small recessed display let into the paint."""
    s = SS
    bw, bh = w * s, h * s
    xx, yy = grid(bw, bh)
    d = sdf_round_box(xx, yy, 0, 0, bw, bh, 5 * s)
    inside = np.clip(0.5 - d, 0, 1)
    depth = np.clip(-d / (3.0 * s), 0, 1)
    col = np.zeros((bh, bw, 3), np.float32)
    col += np.array([3.0, 11.0, 10.0], np.float32)
    v = yy / bh
    col += (10.0 * smooth(0.55, 1.0, v) * depth)[..., None] * np.array([1.0, 0.8, 0.55], np.float32)   # a faint amber floor glow
    # the cut edge: dark on the top and left (in shadow), a thin light line on the bottom and right
    hm = -3.0 * s * np.sqrt(1.0 - (1.0 - np.clip(-d / (1.6 * s), 0, 1)) ** 2)
    e = env(hm) - ENV_FLAT
    col += np.clip(e, 0, None)[..., None] * 0.36 * (depth < 0.6)[..., None]
    return down(to_img(col, inside), w, h)


# ------------------------------------------------------------------------------------------------------------------
# Print: everything silk-screened on the paint, drawn at 3x and reduced
# ------------------------------------------------------------------------------------------------------------------
class Print:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * PS, h * PS), (255, 255, 255, 0))
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, size, fill=PRINT, track=1.0, anchor="mm", path=FONT_LABEL):
        return tracked(self.d, (xy[0] * PS, xy[1] * PS), s, font(path, size * PS), rgba(fill), track * PS, anchor) / PS

    def line(self, pts, width=2.0, fill=PRINT):
        self.d.line([(x * PS, y * PS) for x, y in pts], fill=rgba(fill), width=max(1, int(round(width * PS))))

    def poly(self, pts, fill=PRINT):
        self.d.polygon([(x * PS, y * PS) for x, y in pts], fill=rgba(fill))

    def rect(self, box, fill=PRINT, radius=0.0):
        b = [v * PS for v in box]
        if radius:
            self.d.rounded_rectangle(b, radius=radius * PS, fill=rgba(fill))
        else:
            self.d.rectangle(b, fill=rgba(fill))

    def ring(self, box, width=2.0, fill=PRINT):
        self.d.ellipse([v * PS for v in box], outline=rgba(fill), width=max(1, int(round(width * PS))))

    def arc(self, box, a0, a1, width=2.0, fill=PRINT):
        self.d.arc([v * PS for v in box], a0, a1, fill=rgba(fill), width=max(1, int(round(width * PS))))

    def paste_mask(self, mask, xy, fill=PRINT):
        """mask: an 'L' image already at print scale."""
        self.im.paste(rgba(fill), (int(round(xy[0] * PS)), int(round(xy[1] * PS))), mask)

    def flat(self):
        return down(self.im, self.w, self.h)



# ------------------------------------------------------------------------------------------------------------------
# The teal die-cast box
# ------------------------------------------------------------------------------------------------------------------
def teal_box(w, h, radius, seed, top=TEAL_TOP, low=TEAL_LOW, bevel=5.0, flake=0.004):
    """Satin metallic enamel over a die-cast box: lighter toward the top, soft clouding, a fine metal flake, a
    rounded edge that catches the key light at the top left. Returns RGBA with the box's own alpha."""
    s = 2
    bw, bh = w * s, h * s
    rng = np.random.default_rng(seed)
    xx, yy = grid(bw, bh)
    d = sdf_round_box(xx, yy, 0, 0, bw, bh, radius * s)
    v = yy / bh
    cloud = value_noise(bw, bh, 70 * s, rng)
    fine = value_noise(bw, bh, 5 * s, rng)
    t = smooth(0.0, 0.85, v)
    col = np.empty((bh, bw, 3), np.float32)
    for i in range(3):
        col[..., i] = top[i] + (low[i] - top[i]) * t
    col += ((cloud - 0.5) * 11.0)[..., None] * np.array([0.7, 1.0, 0.9], np.float32)
    col += ((fine - 0.5) * 6.0)[..., None]
    n = int(bw * bh * flake)
    px_, py_ = rng.integers(0, bw, n), rng.integers(0, bh, n)
    col[py_, px_] += rng.uniform(10, 44, n)[:, None] * np.array([0.85, 1.0, 1.0], np.float32)
    col = np.asarray(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.5)),
                     np.float32)
    tt = np.clip(-d / (bevel * s), 0.0, 1.0)
    hm = bevel * s * 0.85 * np.sqrt(1.0 - (1.0 - tt) ** 2)
    e = env(hm) - ENV_FLAT
    col += np.clip(e, -70, None)[..., None] * np.array([0.40, 0.46, 0.44], np.float32) * (tt < 1.0)[..., None]
    alpha = np.clip(0.5 - d, 0.0, 1.0)
    return down(to_img(col, alpha), w, h)


# ------------------------------------------------------------------------------------------------------------------
# The knob: glossy black, about twelve soft scallops, a domed top, a white line pointer
# ------------------------------------------------------------------------------------------------------------------
SCAL = 12


def knob_body(cap_d, seed=3):
    """The knob without its pointer, with its shadow on the paint. Returns (RGBA, side); the centre is the image centre."""
    side = int(cap_d * 1.5) // 2 * 2
    big = side * SS
    c = big / 2.0
    rc = cap_d * SS / 2.0
    xx, yy = grid(big, big)
    dx, dy = xx - c, yy - c
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx) + 0.12
    redge = rc * (0.90 + 0.10 * np.cos(SCAL * th) * (1.0 - 0.22 * np.cos(SCAL * th)))
    t = np.clip((redge - r) / (0.17 * rc), 0.0, 1.0)
    dome = np.sqrt(np.clip(1.0 - (r / redge) ** 2, 0.0, 1.0))
    hm = 0.17 * rc * np.sqrt(1.0 - (1.0 - t) ** 2) + 0.16 * rc * dome
    hm = blur_f(hm, SS * 0.55)
    e = env(hm)
    gloss = np.clip(e - 140.0, 0, None) * 0.62 * (t < 1.0)
    dif = diffuse(hm * 2.2, 0.35)
    body = np.empty((big, big, 3), np.float32)
    for i, k in enumerate((1.0, 1.03, 1.12)):
        body[..., i] = (7.0 + 13.0 * dif) * k + gloss * k
    # soft gloss highlight on the dome, top left, and a hint of rim light bottom right
    hx, hy = c - 0.30 * rc, c - 0.36 * rc
    spot = np.exp(-(((xx - hx) / (0.42 * rc)) ** 2 + ((yy - hy) / (0.26 * rc)) ** 2) * 1.6) * (t >= 0.5)
    body += (spot * 62.0)[..., None]
    rim = smooth(0.80, 0.97, r / redge) * np.clip((dx + dy) / rc, 0, 1) * (r < redge)
    body += (rim * 26.0)[..., None] * np.array([0.8, 1.0, 1.0], np.float32)
    a_body = np.clip((redge - r) + 0.5, 0.0, 1.0)
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    im.alpha_composite(soft_blob(big, c + 0.12 * rc, c + 0.24 * rc, rc * 1.0, rc * 1.0, 170, 0.14 * rc))
    im.alpha_composite(soft_blob(big, c + 0.03 * rc, c + 0.07 * rc, rc * 1.02, rc * 1.02, 160, 0.045 * rc))
    im.alpha_composite(to_img(body, a_body))
    # warm chrome collar the scallop sits in (the photo's knobs have one)
    ring_o, ring_i = rc * 1.22, rc * 1.015
    band = np.clip(np.minimum((ring_o - r) / (1.15 * SS), (r - ring_i) / (1.15 * SS)), 0.0, 1.0)
    ang = np.arctan2(dy, dx)
    lum = 112.0 + 82.0 * np.cos(ang - 0.85) + 16.0 * np.cos(8.0 * ang)
    im.alpha_composite(to_img(chrome_rgb(np.clip(lum, 28, 248)) * CHROME_TINT, band * 255.0))
    return down(im, side, side), side


def pointer_strip(cap_d, frames=127, sweep=300.0):
    """The film strip: only the white line pointer (the knob itself is in the page)."""
    size = cap_d
    big = size * SS
    c = big / 2.0
    rc = big / 2.0
    strip = Image.new("RGBA", (size, size * frames), (255, 255, 255, 0))
    wd = max(2.6, cap_d * 0.048) * SS
    for fi in range(frames):
        a = math.radians(-90 - sweep / 2 + sweep * fi / (frames - 1))
        ux, uy = math.cos(a), math.sin(a)
        p0 = (c + ux * rc * 0.14, c + uy * rc * 0.14)
        p1 = (c + ux * rc * 0.80, c + uy * rc * 0.80)
        sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        ImageDraw.Draw(sh).line([(p0[0] + SS * 0.5, p0[1] + SS * 0.9), (p1[0] + SS * 0.5, p1[1] + SS * 0.9)], fill=(0, 0, 0, 120),
                                width=int(wd + SS))
        im = sh.filter(ImageFilter.GaussianBlur(SS * 0.7))
        d = ImageDraw.Draw(im)
        d.line([p0, p1], fill=(248, 248, 244, 255), width=int(wd))
        for p_ in (p0, p1):
            d.ellipse([p_[0] - wd / 2, p_[1] - wd / 2, p_[0] + wd / 2, p_[1] + wd / 2], fill=(248, 248, 244, 255))
        strip.paste(down(im, size, size), (0, fi * size))
    return strip


def toggle_nut(size):
    """The mini toggle's hex nut and bushing, seen from above (baked into the page; the bat is the film strip)."""
    big = size * SS
    c = big / 2.0
    xx, yy = grid(big, big)
    dx, dy = xx - c, yy - c
    r = np.hypot(dx, dy)
    apo = 0.36 * big
    dh = sdf_hex(dx, dy, apo, 0.0)
    hm = np.where(dh < 0, np.clip(-dh * 2.6, 0, 0.10 * big) - 0.05 * r * r / apo, 0.0)
    bush = 0.20 * big
    hm = np.where(r < bush, 0.12 * big + np.sqrt(np.clip(bush * bush - r * r, 0, None)) * 0.35, hm)
    hm = np.where(r < 0.09 * big, 0.10 * big, hm)
    hm = blur_f(hm, SS * 0.4)
    col = chrome_rgb(env(hm)) * CHROME_TINT
    col = np.where((r < 0.09 * big)[..., None], col * 0.25, col)
    alpha = np.clip(0.5 - np.where(r < bush, -1.0, dh), 0.0, 1.0)
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    im.alpha_composite(soft_blob(big, c + 0.06 * big, c + 0.10 * big, apo * 1.05, apo * 1.05, 170, 0.05 * big))
    im.alpha_composite(to_img(col, alpha))
    return down(im, size, size)


def lever_strip(size, frames=127):
    """The toggle's chrome bat: left (Sine), up (Triangle), right (Square). One position per third of the range."""
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    cache = {}
    for fi in range(frames):
        pos = 0 if fi < 42 else (1 if fi < 85 else 2)
        if pos not in cache:
            big = size * SS
            c = big / 2.0
            ang = (-48.0, 0.0, 48.0)[pos]
            ln = (0.44, 0.30, 0.44)[pos] * big
            t = math.radians(ang)
            tip = (c + math.sin(t) * ln, c - math.cos(t) * ln)
            im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
            sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sh)
            sd.line([(c + 2 * SS, c + 3 * SS), (tip[0] + 3 * SS, tip[1] + 4 * SS)], fill=(0, 0, 0, 150), width=int(0.16 * big))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(1.6 * SS)))
            d = ImageDraw.Draw(im)
            # a tapered bat: dark edge, chrome body, one bright streak on the lit side
            for wdt, col in ((0.20, (40, 40, 46, 255)), (0.15, (176, 176, 184, 255))):
                d.line([(c, c), tip], fill=col, width=int(wdt * big))
            rb = 0.12 * big
            d.ellipse([tip[0] - rb, tip[1] - rb, tip[0] + rb, tip[1] + rb], fill=(40, 40, 46, 255))
            rb2 = 0.095 * big
            d.ellipse([tip[0] - rb2, tip[1] - rb2, tip[0] + rb2, tip[1] + rb2], fill=(214, 214, 222, 255))
            d.ellipse([tip[0] - rb2 * 0.6 - rb2 * 0.25, tip[1] - rb2 * 0.6 - rb2 * 0.25, tip[0] - rb2 * 0.25 + rb2 * 0.25,
                       tip[1] - rb2 * 0.25 + rb2 * 0.25], fill=(255, 255, 255, 255))
            d.line([(c - 0.03 * big, c - 0.02 * big), (tip[0] - 0.03 * big, tip[1])], fill=(250, 250, 255, 230), width=int(0.035 * big))
            cache[pos] = down(im, size, size)
        strip.paste(cache[pos], (0, fi * size))
    return strip


def wave_glyph(p, cx, cy, kind, w=13.0, h=8.0):
    """The little waveform legends printed over the toggle: sine, triangle, square."""
    if kind == 0:
        pts = [(cx - w / 2 + w * i / 16.0, cy - h / 2 * math.sin(2 * math.pi * i / 16.0)) for i in range(17)]
    elif kind == 1:
        pts = [(cx - w / 2, cy + h / 2), (cx - w / 4, cy - h / 2), (cx, cy + h / 2), (cx + w / 4, cy - h / 2), (cx + w / 2, cy + h / 2)]
    else:
        pts = [(cx - w / 2, cy + h / 2), (cx - w / 2, cy - h / 2), (cx, cy - h / 2), (cx, cy + h / 2), (cx + w / 2, cy + h / 2),
               (cx + w / 2, cy - h / 2)]
    p.line(pts, width=4.2, fill=LABEL_EDGE)
    p.line(pts, width=2.0, fill=LABEL)


# ------------------------------------------------------------------------------------------------------------------
# Footswitch (chrome over a hex nut, a dark recessed button), LED, jack nuts
# ------------------------------------------------------------------------------------------------------------------
def stomp_dark(size, pressed=False):
    """The photo's footswitch: warm chrome collar over a hex nut and a dark recessed button."""
    im = stomp(size, pressed)
    a = np.asarray(im, np.float32).copy()
    a[..., :3] = a[..., :3] * CHROME_TINT
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    # the button: darken its face (it was satin grey) to the photo's near-black brown, keep the rim and the sheen
    big = size * SS
    k = size / 100.0
    c = size / 2.0
    xx, yy = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.hypot(xx + 0.5 - c, yy + 0.5 - c + 1.5 * k)
    rb = (25.6 if not pressed else 25.1) * k
    inner = np.clip((rb - 2.6 * k - r) / (1.4 * k), 0, 1)
    arr = np.asarray(out, np.float32).copy()
    dark = np.array([34.0, 28.0, 24.0], np.float32)
    lum = arr[..., :3].mean(-1, keepdims=True) / 232.0
    tgt = dark * (0.55 + 0.9 * lum)
    arr[..., :3] = arr[..., :3] * (1 - inner[..., None]) + tgt * inner[..., None]
    # a soft sheen top left on the dark button
    sx, sy = c - 7.5 * k, c - 8.5 * k
    sheen = np.exp(-(((xx + 0.5 - sx) / (9 * k)) ** 2 + ((yy + 0.5 - sy) / (5 * k)) ** 2)) * inner
    arr[..., :3] += (sheen * 52.0)[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def led_img(size, on):
    """The red LED: a dome in a dark bezel. Lit: bright, a red halo on the paint. Dark: deep red."""
    big = size * SS
    c = big / 2.0
    xx, yy = grid(big, big)
    r = np.hypot(xx - c, yy - c)
    rl = 7.2 * SS
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    if on:
        halo = np.clip(1.0 - (r - rl) / (big / 2.0 - rl - SS), 0.0, 1.0) ** 2.4 * (r > rl * 0.7)
        hc = np.zeros((big, big, 3), np.float32) + np.array([255.0, 52.0, 40.0], np.float32)
        im.alpha_composite(to_img(hc, halo * 0.55))
    rim = np.clip((rl + 2.6 * SS - r) + 0.5, 0, 1)
    rc_ = np.zeros((big, big, 3), np.float32) + np.array([28.0, 14.0, 14.0], np.float32)
    im.alpha_composite(to_img(rc_, rim))
    t = np.clip(r / rl, 0.0, 1.0)
    if on:
        core = np.array([255.0, 214.0, 196.0], np.float32)
        mid = np.array([255.0, 70.0, 56.0], np.float32)
        edge = np.array([196.0, 18.0, 22.0], np.float32)
        w1 = smooth(0.0, 0.7, t)[..., None]
        w2 = smooth(0.7, 1.0, t)[..., None]
        col = (core * (1 - w1) + mid * w1) * (1 - w2) + edge * w2
    else:
        domeh = np.sqrt(np.clip(1.0 - t * t, 0.0, 1.0)) * rl * 0.55
        sh = diffuse(domeh, 0.45)[..., None]
        col = np.array([118.0, 16.0, 18.0], np.float32) * sh * (1.0 - 0.35 * t[..., None] ** 2)
        spot = np.clip(1.0 - np.hypot(xx - (c - rl * 0.32), yy - (c - rl * 0.38)) / (rl * 0.30), 0.0, 1.0)[..., None] ** 1.5
        col = col + spot * np.array([150.0, 80.0, 80.0], np.float32)
    im.alpha_composite(to_img(col, np.clip((rl - r) + 0.5, 0, 1)))
    return down(im, size, size)


# ------------------------------------------------------------------------------------------------------------------
# Print helpers
# ------------------------------------------------------------------------------------------------------------------
def polar(cx, cy, r, a):
    """a: degrees clockwise from 12 o'clock."""
    t = math.radians(a)
    return cx + math.sin(t) * r, cy - math.cos(t) * r


class Ink(Print):
    def comic(self, xy, text, size, fill=YEL, edge=RED_EDGE, track=0.8, sw=2.0, anchor="mm", shadow=True, path=None):
        """Outlined lettering (a stroke built round the fill); Bangers unless path names another font."""
        fnt = font(path or FONT_COMIC, size * PS)
        widths = [self.d.textlength(ch, font=fnt) for ch in text]
        tr = track * PS
        total = sum(widths) + tr * (len(text) - 1)
        x0 = xy[0] * PS - total / 2 if anchor[0] == "m" else (xy[0] * PS - total if anchor[0] == "r" else xy[0] * PS)
        asc, desc = fnt.getmetrics()
        y = xy[1] * PS - (asc + desc) / 2 + desc * 0.30
        swp = int(round(sw * PS))
        if shadow:
            x = x0
            for ch, w_ in zip(text, widths):
                self.d.text((x + 1.2 * PS, y + 1.6 * PS), ch, font=fnt, fill=(20, 40, 40, 110), stroke_width=swp, stroke_fill=(20, 40, 40, 110))
                x += w_ + tr
        x = x0
        for ch, w_ in zip(text, widths):
            self.d.text((x, y), ch, font=fnt, fill=rgba(edge), stroke_width=swp, stroke_fill=rgba(edge))
            x += w_ + tr
        x = x0
        for ch, w_ in zip(text, widths):
            self.d.text((x, y), ch, font=fnt, fill=rgba(fill))
            x += w_ + tr
        return total / PS


    def arc_text(self, cx, cy, r, text, centre_deg, size, fill=LABEL, edge=LABEL_EDGE, sw=2.2, path=None, track=0.5):
        """Hand lettering along the top of a circle (r = baseline radius, angles clockwise from 12 o'clock), with an
        outline and a soft shadow: the photo's script round the knobs."""
        fnt = font(path or FONT_SCRIPT, size * PS)
        widths = [self.d.textlength(ch, font=fnt) / PS for ch in text]
        total = sum(widths) + track * (len(text) - 1)
        a = centre_deg - math.degrees(total / r) / 2.0
        swp = int(round(sw * PS))
        for ch, w_ in zip(text, widths):
            mid = a + math.degrees((w_ / 2.0) / r)
            if ch != " ":
                gs = int(size * PS * 2.2)
                for col, off, blur in ((rgba((20, 4, 6), 120), (1.0, 1.6), 1.2), (rgba(edge), (0, 0), 0), (rgba(fill), (0, 0), -1)):
                    t = Image.new("RGBA", (gs, gs), (0, 0, 0, 0))
                    td = ImageDraw.Draw(t)
                    if blur == -1:
                        td.text((gs / 2, gs / 2), ch, font=fnt, fill=col, anchor="ms")
                    else:
                        td.text((gs / 2, gs / 2), ch, font=fnt, fill=col, anchor="ms", stroke_width=swp, stroke_fill=col)
                    if blur > 0:
                        t = t.filter(ImageFilter.GaussianBlur(blur * PS))
                    t = t.rotate(-mid, Image.BICUBIC)
                    px_, py_ = polar(cx, cy, r, mid)
                    self.im.alpha_composite(t, (int(round((px_ + off[0]) * PS - gs / 2)), int(round((py_ + off[1]) * PS - gs / 2))))
            a += math.degrees((w_ + track) / r)

    def arrow_arc(self, cx, cy, r, a0, a1, fill=LABEL, edge=LABEL_EDGE):
        """A short curved arrow from a0 to a1 (degrees clockwise from 12), head at a1."""
        pts = [polar(cx, cy, r, a0 + (a1 - a0) * i / 12.0) for i in range(13)]
        for col, wd in ((edge, 4.4), (fill, 2.0)):
            self.line(pts, width=wd, fill=col)
        tip = pts[-1]
        back = polar(cx, cy, r, a1 - math.copysign(9, a1 - a0))
        ux, uy = tip[0] - back[0], tip[1] - back[1]
        n = math.hypot(ux, uy) or 1
        ux, uy = ux / n, uy / n
        head = [(tip[0] + ux * 4, tip[1] + uy * 4), (tip[0] - ux * 4 - uy * 4.5, tip[1] - uy * 4 + ux * 4.5),
                (tip[0] - ux * 4 + uy * 4.5, tip[1] - uy * 4 - ux * 4.5)]
        grown = [(x + (x - tip[0]) * 0.35, y + (y - tip[1]) * 0.35) for x, y in head]
        self.poly(grown, fill=edge)
        self.poly(head, fill=fill)


def label(kind, colour, height, just="horizontallyCentred verticallyCentred", style="SemiBold", text=None, handle="Data"):
    pairs = [("version", 1),
             ("textStyle", obj(("version", 1),
                               ("font", obj(("version", 1), ("name", FONT_NAME), ("style", style), ("height", float(height)))),
                               ("colour", colour), ("justification", just), ("case", "Original"))),
             ("type", kind), ("handleName", handle)]
    if text is not None:
        pairs.append(("text", text))
    return Obj(pairs)


def focus_child(w, h, accent=(255, 255, 255)):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "18ffffff"), ("outlineColour", argb(accent)),
                                       ("backgroundInset", 2.0), ("outlineThickness", 1.0)),
                 "0 0 %d %d" % (w, h), "No", "Show", "WhenFocussed")


def acts(overlay, qlink=True, double_click=True):
    a = []
    if qlink:
        a.append(action("Mouse Down", "Q-Link", "Data", ""))
    if double_click:
        a.append(action("Double Click", "Show Overlay", "Data", overlay))
    a.append(action("Enter Pressed", "Show Overlay", "Data", overlay))
    return a



# ------------------------------------------------------------------------------------------------------------------
# The pedal: live parts drawn onto the rendered plate (positions from tools/chassis/anchors.json)
# ------------------------------------------------------------------------------------------------------------------
def face_origin(name):
    """Top left of a face knob's film strip cell on the screen."""
    c = ANCH["knobs"][name]["c"]
    return int(round(c[0] - FACE_S / 2.0)), int(round(c[1] - FACE_UP))


def face_pointer_strip(name, frames=127, sweep=300.0):
    """The white line on a rendered knob: along the cap's top, then down its side when that side faces the camera.
    The cap's plane comes from three projected points, so the line turns in the plate's own perspective."""
    a_ = ANCH["knobs"][name]
    c = np.array(a_["c"])
    ex, ey, ez = np.array(a_["ex"]) - c, np.array(a_["ey"]) - c, np.array(a_["ez"]) - c
    ox, oy = face_origin(name)
    strip = Image.new("RGBA", (FACE_S, FACE_S * frames), (0, 0, 0, 0))
    white = (250, 250, 246, 255)

    def px(rho, ang, drop=0.0):
        v = c + ex * (rho * math.sin(ang)) + ey * (rho * math.cos(ang)) + ez * drop
        return ((v[0] - ox) * SS, (v[1] - oy) * SS)

    wd = 3.3 * SS
    for fi in range(frames):
        ang = math.radians(-sweep / 2 + sweep * fi / (frames - 1))
        im = Image.new("RGBA", (FACE_S * SS, FACE_S * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        top = [px(0.16, ang), px(0.74, ang)]
        d.line(top, fill=white, width=int(wd))
        for q in top:
            d.ellipse([q[0] - wd / 2, q[1] - wd / 2, q[0] + wd / 2, q[1] + wd / 2], fill=white)
        facing = -math.cos(ang)                                   # > 0: that side of the knob looks at the camera
        if facing > 0.02:
            al = int(255 * min(1.0, facing / 0.30))
            side = [px(0.86, ang, 0.10), px(0.95, ang, 0.34), px(0.97, ang, 1.02)]
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).line(side, fill=(214, 214, 212, al), width=int(wd * 0.9), joint="curve")
            im.alpha_composite(lay)
        strip.paste(down(im, FACE_S, FACE_S), (0, fi * FACE_S))
    return strip


def face_toggle_strip(plate):
    """The wave toggle on the pedal: three rendered positions, each feathered into the plate at its edges."""
    x0, y0, w, h = ANCH["toggle_patch"]
    xx, yy = grid(w, h)
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
    feather = np.clip((edge - 1.0) / 7.0, 0.0, 1.0)
    strip = Image.new("RGBA", (w, h * 3), (0, 0, 0, 0))
    for i in range(3):
        im = Image.open(os.path.join(CHASSIS, "toggle_%d.png" % i)).convert("RGB")
        if im.size != (w, h):
            raise ValueError("toggle_%d.png is %s, anchors.json says %s" % (i, im.size, (w, h)))
        t = im.convert("RGBA")
        t.putalpha(Image.fromarray((feather * 255).astype(np.uint8), "L"))
        strip.paste(t, (0, i * h))
    return strip


def fs_box():
    f = ANCH["footswitch"]
    x0, x1 = int(f["left"][0]) - 2, int(f["right"][0]) + 3
    y0, y1 = int(f["top"][1]) - 2, int(f["bottom"][1]) + 3
    return x0, y0, x1 - x0, y1 - y0


def key_img(on):
    """The deck's footswitch key: the switch seen from above and its state in script."""
    p = Ink(CELL_W, CELL_H)
    im = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    st = stomp_dark(84, pressed=on)
    im.alpha_composite(st, ((CELL_W - 84) // 2, 4))
    if on:
        p.comic((CELL_W / 2, 106), "engaged", 27, fill=(255, 120, 96), edge=(70, 8, 10), track=0.6, sw=2.2, path=FONT_SCRIPT)
    else:
        p.comic((CELL_W / 2, 106), "bypassed", 27, fill=(150, 112, 110), edge=(40, 14, 18), track=0.6, sw=2.2, path=FONT_SCRIPT, shadow=False)
    im.alpha_composite(p.flat())
    return im


# ------------------------------------------------------------------------------------------------------------------
# Layout table: every live control, shared by TUI.json and the previews
# ------------------------------------------------------------------------------------------------------------------
FACE_COLS = [["Vol", "Tone"], ["Comp", "On"], ["Speed", "Depth", "Wave"]]
OURS_COL = ["Input", "Width", "Mix"]
DECK_COLS = FACE_COLS + [OURS_COL]
COL_TITLES = ("LEVEL", "BLEND", "WOBBLE", "OURS")
NAMES = {"Vol": "volume", "Tone": "tone", "Comp": "comp > lo-fi", "Speed": "speed", "Depth": "depth", "Wave": "wave",
         "Input": "input", "Width": "width", "Mix": "mix"}
DEMO_TEXT = {"Vol": "11:36", "Tone": "3:00", "Comp": "12:00", "Speed": "11:00", "Depth": "1:12", "Wave": "Triangle",
             "Input": "+0.0 dB", "Width": "28 %", "Mix": "100 %"}
NORM = {"Vol": 0.46, "Tone": 0.80, "Comp": 0.50, "Speed": 0.40, "Depth": 0.62, "Wave": 0.5, "On": 1.0,
        "Input": 24.0 / 36.0, "Width": 0.28, "Mix": 1.0}


def col_x(c):
    return COL_X0 + c * COL_PITCH + QPAD


def face_widgets():
    wg = []
    x0, y0, w, h = ANCH["toggle_patch"]                  # first: the knob pointers near it are drawn over its patch
    wg.append(dict(kind="toggle", param="Wave", x=x0, y=y0, cw=w, ch=h, strip="face_wave.png"))
    for p in ("Vol", "Tone", "Comp", "Speed", "Depth"):
        x, y = face_origin(p)
        wg.append(dict(kind="face", param=p, x=x, y=y, cw=FACE_S, ch=FACE_S, strip="face_%s.png" % p.lower()))
    lc = ANCH["led"]["c"]
    wg.append(dict(kind="button", param="On", x=int(round(lc[0])) - LED // 2, y=int(round(lc[1])) - LED // 2, cw=LED, ch=LED,
                   on="led_on.png", off="led_off.png", tag="led"))
    x, y, w, h = fs_box()
    wg.append(dict(kind="button", param="On", x=x, y=y, cw=w, ch=h, on="stomp_clear.png", off="stomp_clear.png", tag="footswitch"))
    return wg


def deck_widgets():
    wg = []
    for c, params in enumerate(DECK_COLS):
        for r, p in enumerate(params):
            x, y = col_x(c), ROW_TOPS[r]
            if p == "On":
                wg.append(dict(kind="button", param=p, x=x, y=y, cw=CELL_W, ch=CELL_H, on="key_on.png", off="key_off.png", tag="key", col=c))
            elif p == "Wave":
                wg.append(dict(kind="knob", param=p, x=x, y=y, cw=CELL_W, ch=CELL_H, kx=(CELL_W - WAVE) // 2, ky=26, size=WAVE,
                               strip="knob_wave.png", lever=True, col=c))
            else:
                wg.append(dict(kind="knob", param=p, x=x, y=y, cw=CELL_W, ch=CELL_H, kx=(CELL_W - CAP_O) // 2, ky=4, size=CAP_O,
                               strip="knob_ours.png", col=c))
    return wg


def all_widgets():
    return face_widgets() + deck_widgets()


def column_qrect(c):
    boxes = [(wd["x"], wd["y"], wd["cw"], wd["ch"]) for wd in deck_widgets() if wd["col"] == c]
    l = min(b[0] for b in boxes) - QPAD
    t = min(b[1] for b in boxes) - QPAD
    r = max(b[0] + b[2] for b in boxes) + QPAD
    btm = max(b[1] + b[3] for b in boxes) + QPAD
    return "%d %d %d %d" % (l, t, r - l, btm - t)


def pedal_rects():
    return [column_qrect(c) for c in range(len(DECK_COLS))]


# ------------------------------------------------------------------------------------------------------------------
# The page
# ------------------------------------------------------------------------------------------------------------------
def clock_deg(h, m=0):
    v = (h % 12) + m / 60.0
    return (v * 30.0 + 180.0) % 360.0 - 180.0


CARD_ROWS = [("1", "Spank", ((7, 0), (5, 0), (11, 0), (12, 0))),
             ("2", "Loop Junky", ((5, 0), (2, 0), (11, 0), (2, 0))),
             ("3", "Emulsion", ((12, 0), (4, 0), (10, 30), (1, 0))),
             ("4", "Bright Chop", ((9, 30), (5, 0), (12, 0), (4, 0))),
             ("5", "Seasick", ((4, 30), (1, 0), (8, 30), (4, 30)))]
CARD_INK = (74, 44, 38)
CARD_PAPER = (240, 231, 202)


def dial_glyph(p, cx, cy, hm, r=13.0):
    deg = clock_deg(*hm)
    p.d.ellipse([(cx - r) * PS, (cy - r) * PS, (cx + r) * PS, (cy + r) * PS], fill=rgba((250, 244, 224)))
    p.ring([cx - r, cy - r, cx + r, cy + r], width=1.6, fill=CARD_INK)
    for a in (-150, 150):
        p.line([polar(cx, cy, r + 1.0, a), polar(cx, cy, r + 4.0, a)], width=1.5, fill=CARD_INK)
    p.line([polar(cx, cy, 2.0, deg), polar(cx, cy, r - 2.5, deg)], width=2.6, fill=(200, 34, 40))
    p.d.ellipse([(cx - 2.3) * PS, (cy - 2.3) * PS, (cx + 2.3) * PS, (cy + 2.3) * PS], fill=rgba(CARD_INK))


def card_print(p):
    x0, y0, cw, ch = CARD
    p.comic((x0 + cw / 2, y0 + 30), "start here", 29, fill=LABEL, edge=LABEL_EDGE, track=0.6, sw=2.3, path=FONT_SCRIPT)
    p.text((x0 + cw / 2, y0 + 58), "FIVE PROGRAMS", 15, CARD_INK, track=1.6, path=FONT_SEMI)
    p.line([(x0 + 14, y0 + 74), (x0 + cw - 14, y0 + 74)], width=1.4, fill=CARD_INK)
    dxs = [x0 + 29 + i * 48 for i in range(4)]
    for hx, t in zip(dxs, ("COMP", "TONE", "SPEED", "DEPTH")):
        p.text((hx, y0 + 90), t, 15, (176, 34, 38), track=0.3, path=FONT_SEMI)
    for i, (num, name, vals) in enumerate(CARD_ROWS):
        ry = y0 + 104 + i * 94
        if i:
            p.line([(x0 + 14, ry), (x0 + cw - 14, ry)], width=0.9, fill=mix(CARD_PAPER, CARD_INK, 0.35))
        p.d.ellipse([(x0 + 26 - 13) * PS, (ry + 24 - 13) * PS, (x0 + 26 + 13) * PS, (ry + 24 + 13) * PS], fill=rgba((206, 40, 40)))
        p.text((x0 + 26, ry + 25), num, 19, PRINT, track=0, path=FONT_SEMI)
        p.text((x0 + 48, ry + 24), name.upper(), 19, CARD_INK, track=0.4, anchor="lm", path=FONT_SEMI)
        for hx, hm in zip(dxs, vals):
            dial_glyph(p, hx, ry + 64, hm)


def draw_page():
    plate = Image.open(os.path.join(CHASSIS, "pedal.png")).convert("RGBA")
    if plate.size != (W, HT):
        raise ValueError("tools/chassis/pedal.png must be %dx%d" % (W, HT))
    im = plate.copy()
    panel = teal_box(PW, PH, 14, seed=9, top=PANEL_TOP, low=PANEL_LOW, bevel=4.0, flake=0.0015)
    place_box(im, panel, PX, PY, shadow=(-5, 7, 9, 170))
    # the settings card: paper on the panel
    x0, y0, cw, ch = CARD
    sh = Image.new("RGBA", (W, HT), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 3, y0 + 6, x0 + cw + 3, y0 + ch + 6], radius=10, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    rng = np.random.default_rng(31)
    pa = np.zeros((ch, cw, 3), np.float32) + np.array(CARD_PAPER, np.float32)
    pa += ((value_noise(cw, ch, 24, rng) - 0.5) * 9.0)[..., None] + ((rng.random((ch, cw)) - 0.5) * 3.0)[..., None]
    pm = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(pm).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=9, fill=255)
    paper = to_img(pa).convert("RGBA")
    paper.putalpha(pm)
    im.alpha_composite(paper, (x0, y0))
    # deck hardware that never moves: knob bodies, the toggle's nut, the value windows
    p = Ink(W, HT)
    body, side = knob_body(CAP_O)
    for wd in deck_widgets():
        if wd["kind"] != "knob":
            continue
        s = wd["size"]
        cx, cy = wd["x"] + wd["kx"] + s // 2, wd["y"] + wd["ky"] + s // 2
        if wd.get("lever"):
            nut = toggle_nut(int(s * 0.80))
            im.alpha_composite(nut, (cx - nut.width // 2, cy - nut.height // 2))
            for i, dxg in enumerate((-30, 0, 30)):
                wave_glyph(p, cx + dxg, wd["y"] + 12 + (10 if i != 1 else 0), i)
        else:
            im.alpha_composite(body, (cx - side // 2, cy - side // 2))
        im.alpha_composite(value_slot(VAL_W, VAL_H), (wd["x"] + (CELL_W - VAL_W) // 2, wd["y"] + VAL_Y))
        p.comic((wd["x"] + CELL_W / 2, wd["y"] + NAME_Y), NAMES[wd["param"]], 24, fill=LABEL, edge=LABEL_EDGE, track=0.5, sw=2.1,
                path=FONT_SCRIPT)
    # print: the deck's heading, the column titles, two notes under the short columns, the card
    p.comic((COL_X0 + 2, 42), "control deck", 34, fill=LABEL, edge=LABEL_EDGE, track=0.6, sw=2.4, anchor="lm", path=FONT_SCRIPT)
    p.text((COL_X0 + 3 * COL_PITCH + 146, 46), "Q-LINK COLUMNS", 15, PRINT_SOFT, track=1.8, anchor="rm", path=FONT_SEMI)
    p.line([(COL_X0, 64), (COL_X0 + 3 * COL_PITCH + 146, 64)], width=1.2, fill=(196, 150, 84))
    for c, t in enumerate(COL_TITLES):
        p.text((COL_X0 + c * COL_PITCH + 73, 80), t, 16, (226, 180, 112), track=2.4, path=FONT_SEMI)
    nx = COL_X0 + 4
    p.line([(nx, 430), (nx + 300, 430)], width=1.0, fill=(150, 96, 70))
    p.text((nx, 452), "COMP > LO-FI BLENDS CLEAN COMPRESSION", 16, PRINT_SOFT, track=0.7, anchor="lm", path=FONT_SEMI)
    p.text((nx, 474), "INTO THE WARBLE. FULL LEFT IS CLEAN.", 16, PRINT_SOFT, track=0.7, anchor="lm", path=FONT_SEMI)
    p.text((nx, 504), "TONE ONLY DARKENS THE WOBBLE.", 16, PRINT_SOFT, track=0.7, anchor="lm", path=FONT_SEMI)
    p.text((nx, 526), "TRIANGLE IS THE CLASSIC WAVE.", 16, PRINT_SOFT, track=0.7, anchor="lm", path=FONT_SEMI)
    p.text((COL_X0, 590), "GREASYCRATEZ", 15, (196, 150, 84), track=2.6, anchor="lm", path=FONT_SEMI)
    card_print(p)
    im.alpha_composite(p.flat())
    return im


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
def knob_cell_def(wd):
    w, h = wd["cw"], wd["ch"]
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(wd["strip"], 127), "%d %d %d %d" % (wd["kx"], wd["ky"], wd["size"], wd["size"]),
                      "No", "Show", "Always"),
                entry("value", "Label", label("Value", argb(VALUE), 19.0), "%d %d %d %d" % ((w - VAL_W) // 2, VAL_Y - 1, VAL_W, VAL_H),
                      "No", "Show", "Always")]
    overlay = "menu overlay" if wd["param"] in CHOICES else "knob overlay"
    return component_definition(acts(overlay), children, "00000000")


def face_def(wd):
    """A live part on the pedal itself: the film strip only (its value shows on the deck)."""
    w, h = wd["cw"], wd["ch"]
    frames = 3 if wd["kind"] == "toggle" else 127
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(wd["strip"], frames), "0 0 %d %d" % (w, h), "No", "Show", "Always")]
    overlay = "menu overlay" if wd["param"] in CHOICES else "knob overlay"
    return component_definition(acts(overlay), children, "00000000")


def cell_name(wd):
    if wd["kind"] in ("face", "toggle"):
        return "face_%s" % wd["strip"].split(".")[0]
    return "deck_%s" % wd["strip"].split(".")[0]


def build_tui():
    cell_defs = {}
    for wd in all_widgets():
        if wd["kind"] == "button":
            continue
        name = cell_name(wd)
        if name not in cell_defs:
            cell_defs[name] = knob_cell_def(wd) if wd["kind"] == "knob" else face_def(wd)
    defs = list(cell_defs.items())
    bgc = "ff0c0c10"
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc)))
    defs.append(("menu overlay", overlay_component("MenuOverlay", menu_overlay_data(), bgc)))
    ch = []
    for wd in all_widgets():
        p = wd["param"]
        remap = [("Data", H(p))]
        bounds = "%d %d %d %d" % (wd["x"], wd["y"], wd["cw"], wd["ch"])
        if wd["kind"] == "button":
            ch.append(entry("%s %s" % (p, wd["tag"]), "Button", button_data(wd["on"], wd["off"], 1, 1), bounds, "No", "Hide", "Always",
                            remap=remap))
        else:
            ch.append(entry(p + (" pedal" if wd["kind"] != "knob" else ""), cell_name(wd), obj(("version", 1), ("handleName", "Data")),
                            bounds, "Yes", "Hide", "Always", remap=remap))
    tabs = [obj(("version", 1), ("tabName", "PEDAL"), ("fnKeyIndex", 0), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], ch, "ff0c0c10", bg_image="bg_pedal.png")),
                ("qlinkBoundsData", pedal_rects()))]
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    defs.extend(bdefs.items())
    tabs.append(obj(("version", 1), ("tabName", "BENT"), ("fnKeyIndex", 1), ("fnKeySubIndex", 0),
                    ("componentDefinition", component_definition([], bchildren, "ff0c0c10", bg_image="bg_bent.png")),
                    ("qlinkBoundsData", brects)))
    replacements = []
    for n, chs in CHOICES.items():
        replacements.append(obj(("key", H(n)), ("value", list(chs))))
    for n in BOOLS:
        replacements.append(obj(("key", H(n)), ("value", ["Off", "On"])))
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


def build_qlinks():
    def qmap(groups):
        m = {}
        for c, params in enumerate(groups):
            for r, p in enumerate(params):
                m[13 + c - 4 * r] = P[p]
        return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))

    entries = [obj(("Tab", 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(FACE_COLS + [OURS_COL]))),
               obj(("Tab", 2), ("SubTab", 1), ("Bank Direction", "Column"),
                   ("Q-Links", qmap(bent_spec.qlink_columns(bent_spec.SPEC))))]
    prog = qmap([["Tone", "Comp", "Speed", "Depth"], ["Vol", "Width", "Mix", "Wave"], ["Input", "On"], []])
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))),
               ("Program Mode Q-Links", prog))


# ------------------------------------------------------------------------------------------------------------------
# Previews
# ------------------------------------------------------------------------------------------------------------------
def frame(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))


def render_preview(bg, assets, qrect=None):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    for wd in all_widgets():
        p = wd["param"]
        if wd["kind"] == "face":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(NORM[p] * 126)), 127), (wd["x"], wd["y"]))
        elif wd["kind"] == "toggle":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(NORM[p] * 2)), 3), (wd["x"], wd["y"]))
        elif wd["kind"] == "knob":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(NORM[p] * 126)), 127), (wd["x"] + wd["kx"], wd["y"] + wd["ky"]))
            tracked(d, (wd["x"] + wd["cw"] / 2.0, wd["y"] + VAL_Y + VAL_H / 2.0), DEMO_TEXT.get(p, ""), font(FONT_SEMI, 19),
                    rgba(VALUE), track=0.2)
        else:
            im.alpha_composite(assets[wd["on"] if NORM[p] >= 0.5 else wd["off"]], (wd["x"], wd["y"]))
    if qrect:
        for q in qrect:
            x, y, w, h = map(int, q.split())
            d.rounded_rectangle([x, y, x + w, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def check_params(params_json):
    with open(params_json, encoding="utf-8") as f:
        params = json.load(f)["params"]
    names = [p["name"] for p in params]
    if names != PARAMS:
        for i, (a, b) in enumerate(zip(names, PARAMS)):
            if a != b:
                sys.exit('make_skin: parameter %d is "%s", the skin expects "%s"' % (i, a, b))
        sys.exit("make_skin: the plugin has %d parameters, the skin expects %d" % (len(names), len(PARAMS)))
    for p in params:
        if p["name"] in CHOICES and p.get("choices") and p["choices"] != CHOICES[p["name"]]:
            sys.exit("make_skin: choices of %s differ: %s" % (p["name"], p["choices"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    ap.add_argument("--marker-font", default="sedgwick", help="sedgwick (ships) or a path to a font for mock-ups only")
    a = ap.parse_args()
    if a.marker_font != "sedgwick":
        bent_board.set_marker_font("slopdogz", a.marker_font)
    check_params(a.params)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    bg_pedal = draw_page()
    for p in ("Vol", "Tone", "Comp", "Speed", "Depth"):
        save("face_%s.png" % p.lower(), face_pointer_strip(p))
    save("face_wave.png", face_toggle_strip(bg_pedal))
    save("knob_wave.png", lever_strip(WAVE))
    save("knob_ours.png", pointer_strip(CAP_O))
    x, y, w, h = fs_box()
    save("stomp_clear.png", Image.new("RGBA", (w, h), (0, 0, 0, 0)))
    save("key_on.png", key_img(True))
    save("key_off.png", key_img(False))
    save("led_on.png", led_img(LED, True))
    save("led_off.png", led_img(LED, False))
    bg_pedal.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui()) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        render_preview(bg_pedal, assets, pedal_rects()).convert("RGB").save(os.path.join(a.preview, "Junkz - PEDAL.png"))
        render_preview(bg_pedal, assets, None).convert("RGB").save(os.path.join(a.preview, "Junkz - PEDAL (clean).png"))
        bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, bent_spec.DEMO).convert("RGB").save(
            os.path.join(a.preview, "Junkz - BENT.png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
