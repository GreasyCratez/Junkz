"""The Junkz face print (0.2.0): the flat artwork that is laid on the 3D box by tools/render_pedal.py.

    python tools/face_paint.py            writes tools/chassis/face.png (the texture) and face_small.png (a look)

A red enamel ground with a hand-painted gramophone, after the real pedal's layout (briefs/Junkz-ref, never shipped):
- a morning-glory horn of copper petals whose seams run to the throat; our spin: the throat is a 45;
- JUNKZ in tall poster lettering drawn from our own strokes (no font), swelling toward the edges, the horn's neck
  behind it;
- a gramophone cabinet seen from the front and a little above: turntable and record (the footswitch stands on it),
  stepped mouldings, bead columns, a brass 45 RPM plaque, a flared plinth, a crank;
- script labels beside the knobs as on the real box, the Greasy.wtf mark where a maker's wordmark sits, a "gc" where
  a signature sits.
Everything is drawn from code with fixed seeds. Nothing is traced or copied. MIT, (c) 2026 GreasyCratez.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_geom as G  # noqa: E402
import gc_mark  # noqa: E402

K = 5                                                # texture pixels per face unit
FONT_SCRIPT = os.path.join(HERE, "fonts", "SedgwickAve-Regular.ttf")
FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")

RED = (186, 22, 26)                                  # the enamel (the 3D box uses the same colour)
NAVY = (12, 26, 66)
BLUE = (36, 104, 196)
TEAL = (62, 176, 160)
PALE = (196, 238, 224)
LABEL = (86, 206, 186)
LABEL_EDGE = (10, 30, 54)
OUTLINE = (52, 24, 12)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def value_noise(w, h, cell, rng, sx=1.0):
    """Smooth noise 0..1; sx > 1 stretches it sideways (wood grain)."""
    cw = max(1, int(cell * sx))
    small = rng.random((h // cell + 3, w // cw + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w + 2 * cw, h + 2 * cell), Image.BICUBIC)
    return np.asarray(im.crop((cw, cell, cw + w, cell + h)), np.float32) / 255.0


def tile(col, alpha):
    a = np.dstack([np.clip(col, 0, 255), np.clip(alpha, 0, 1) * 255.0]).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def shadow_of(lay, im, xy, off=(3, 5), blur=5, a=110):
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    sh.paste((24, 2, 4, a), (int(xy[0] + off[0] * K), int(xy[1] + off[1] * K)), im.getchannel("A"))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur * K)))


def P(pts):
    return [(x * K, y * K) for x, y in pts]


# ----------------------------------------------------------------------------------------------------------------
# Horn
# ----------------------------------------------------------------------------------------------------------------
HORN_C = (171.0, 224.0)
HORN_A, HORN_B = 150.0, 95.0
PETALS = 8


def horn_bottom(x):
    """y of the horn's lower rim at face x (None outside the horn)."""
    d = (x - HORN_C[0]) / HORN_A
    if abs(d) >= 1:
        return None
    return HORN_C[1] + HORN_B * math.sqrt(1 - d * d)


def _horn(lay):
    tx, ty = G.LED
    x0, x1 = int((HORN_C[0] - HORN_A - 6) * K), int((HORN_C[0] + HORN_A + 6) * K)
    y0, y1 = int((HORN_C[1] - HORN_B - 6) * K), int((HORN_C[1] + HORN_B + 6) * K)
    ww, hh = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    fx, fy = (xx + x0 + 0.5) / K, (yy + y0 + 0.5) / K
    dx, dy = fx - tx, fy - ty
    # where the ray from the throat through this pixel meets the rim ellipse
    ex, ey = dx / HORN_A, dy / HORN_B
    qx, qy = (tx - HORN_C[0]) / HORN_A, (ty - HORN_C[1]) / HORN_B
    A = ex * ex + ey * ey + 1e-9
    B = 2 * (qx * ex + qy * ey)
    Cc = qx * qx + qy * qy - 1.0
    s = (-B + np.sqrt(np.maximum(B * B - 4 * A * Cc, 0))) / (2 * A)
    t = 1.0 / np.maximum(s, 1e-6)
    hx, hy = qx + s * ex, qy + s * ey                       # the rim point, in unit-circle coordinates
    phi = np.arctan2(hy, hx)
    frac = ((phi - math.pi / 2) / (2 * math.pi) * PETALS + 0.5) % 1.0     # a petal's middle points straight down
    sp = np.sin(math.pi * frac)
    rim = 0.875 + 0.125 * sp ** 0.5
    tt = t / rim
    lower = smooth(-0.2, 0.5, hy)                           # 1 on the front lip (toward the viewer)
    rng = np.random.default_rng(17)
    stops_t = [0.0, 0.20, 0.34, 0.50, 0.70, 0.90, 1.0]
    stops_c = np.array([[5, 3, 3], [12, 7, 5], [50, 26, 14], [126, 70, 38], [204, 132, 88], [240, 184, 142], [214, 150, 108]],
                       np.float32)
    te = tt ** (1.0 - 0.36 * lower)                         # the front lip is foreshortened: it lights up sooner
    col = np.stack([np.interp(te, stops_t, stops_c[:, i]) for i in range(3)], -1)
    # every petal is a shallow trough, lit from the top left, one flank a little darker
    light = 0.86 + 0.22 * np.cos(phi + 2.2)
    petal = (0.52 + 0.48 * sp ** 0.7) * (1.0 + 0.20 * (0.5 - frac))
    col *= (petal * light)[..., None]
    # hand-painted: soft mottling, brush streaks along each petal, flecks of metal leaf
    col *= (0.93 + 0.14 * value_noise(ww, hh, 16 * K, rng))[..., None]
    streak = np.sin(frac * 60.0 + value_noise(ww, hh, 14 * K, rng) * 2.0)
    col *= (1.0 + 0.035 * streak * smooth(0.35, 0.7, tt))[..., None]
    n = int(ww * hh * 0.004)
    px_, py_ = rng.integers(0, ww, n), rng.integers(0, hh, n)
    col[py_, px_] += rng.uniform(16, 54, n)[:, None] * np.array([1.0, 0.82, 0.55], np.float32)
    col = np.asarray(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.35 * K)), np.float32)
    # seams from the throat to the rim, the painted outline and a pale lip inside it
    dist_px = np.hypot(dx, dy)
    seam_d = np.minimum(frac, 1 - frac) * (2 * math.pi / PETALS) * dist_px
    seam = np.clip(1.0 - (seam_d - 1.1) / 0.7, 0, 1) * smooth(0.26, 0.4, tt)
    rim_d = (1.0 - tt) * dist_px / np.maximum(tt, 0.05)
    edge = np.clip(1.0 - (rim_d - 2.2) / 0.7, 0, 1)
    lip = np.exp(-((rim_d - 5.2) / 1.7) ** 2)
    brown = np.array(OUTLINE, np.float32)
    col = col * (1 - 0.6 * lip[..., None]) + np.array([255.0, 222.0, 184.0]) * 0.6 * lip[..., None]
    col = col * (1 - seam[..., None]) + brown * seam[..., None]
    col = col * (1 - edge[..., None]) + brown * edge[..., None]
    # the throat is a 45: grooves, a sheen, a red label round the jewel
    rt = np.hypot(dx / 30.0, dy / 22.0)
    grooves = 0.5 + 0.5 * np.sin(rt * 60.0)
    rec = np.array([17.0, 15.0, 16.0])[None, None, :] + (grooves * 15.0)[..., None]
    ang = np.arctan2(dy / 22.0, dx / 30.0)
    rec += (np.exp(-((ang + 2.2) / 0.3) ** 2) * 60.0 + np.exp(-((ang - 0.95) / 0.3) ** 2) * 34.0)[..., None]
    rec = np.where((rt < 0.44)[..., None], np.array([170.0, 26.0, 30.0])[None, None, :] * (0.75 + 0.25 * (1 - rt / 0.44))[..., None], rec)
    rec = np.where((np.abs(rt - 0.44) < 0.02)[..., None], np.array([226.0, 196.0, 130.0])[None, None, :], rec)
    rec = np.where((rt < 0.20)[..., None], np.array([14.0, 6.0, 6.0])[None, None, :], rec)
    db = np.clip((1.0 - rt) * 22.0, 0, 1)[..., None]
    col = col * (1 - db) + rec * db
    alpha = np.clip((1.0 - tt) * dist_px / np.maximum(tt, 0.05) * K * 0.5 + 0.5, 0, 1)
    im = tile(col, alpha)
    shadow_of(lay, im, (x0, y0), off=(3, 6), blur=5, a=130)
    lay.alpha_composite(im, (x0, y0))


def _neck(lay):
    """The horn's tube, from under the front lip down behind the name into the tone arm's base."""
    y0u, y1u = 300.0, 424.0
    cxu = 172.0
    ww, hh = int(60 * K), int((y1u - y0u) * K)
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    v = yy / hh
    half = (19.0 - 9.0 * smooth(0.0, 0.55, v) + 3.0 * smooth(0.75, 1.0, v)) * K
    u = (xx - ww / 2 + 0.5) / half
    a = np.clip((1.0 - np.abs(u)) * half, 0, 1)
    shade = 0.42 + 0.66 * np.clip(1 - (u + 0.30) ** 2, 0, 1)
    col = np.array([166.0, 100.0, 56.0], np.float32)[None, None, :] * shade[..., None]
    col += (np.exp(-((u + 0.42) / 0.16) ** 2) * 78.0)[..., None] * np.array([1.0, 0.86, 0.66], np.float32)
    for rv in (0.12, 0.60, 0.92):
        ring = np.exp(-((v - rv) / 0.014) ** 2)
        col = col * (1 - 0.45 * ring[..., None]) + ring[..., None] * np.array([240.0, 200.0, 126.0]) * 0.45
    edge = np.clip((np.abs(u) - (1 - 1.3 * K / half)) * half / K, 0, 1)
    col = col * (1 - edge[..., None]) + np.array(OUTLINE, np.float32) * edge[..., None]
    im = tile(col, a)
    xy = (int(cxu * K - ww / 2), int(y0u * K))
    shadow_of(lay, im, xy, off=(3, 4), blur=3, a=110)
    lay.alpha_composite(im, xy)


# ----------------------------------------------------------------------------------------------------------------
# Gramophone
# ----------------------------------------------------------------------------------------------------------------
def _wood(lay, pts, c_top, c_bot, seed, grain=1.0, outline=True, side_light=0.0):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = int(min(xs) * K) - 2, int(min(ys) * K) - 2
    x1, y1 = int(max(xs) * K) + 3, int(max(ys) * K) + 3
    ww, hh = x1 - x0, y1 - y0
    m = Image.new("L", (ww, hh), 0)
    ImageDraw.Draw(m).polygon([(x * K - x0, y * K - y0) for x, y in pts], fill=255)
    rng = np.random.default_rng(seed)
    v = np.linspace(0, 1, hh, dtype=np.float32)[:, None]
    col = np.array(c_top, np.float32)[None, None, :] * (1 - v[..., None]) + np.array(c_bot, np.float32)[None, None, :] * v[..., None]
    col = np.repeat(col, ww, 1)
    g = value_noise(ww, hh, max(2, int(1.2 * K)), rng, sx=14.0) - 0.5
    g2 = value_noise(ww, hh, 8 * K, rng, sx=3.0) - 0.5
    col *= (1.0 + grain * (0.20 * g + 0.14 * g2))[..., None]
    if side_light:
        u = np.linspace(-1, 1, ww, dtype=np.float32)[None, :]
        col *= (1.0 - side_light * u)[..., None]
    im = tile(col, np.asarray(m, np.float32) / 255.0)
    lay.alpha_composite(im, (x0, y0))
    if outline:
        ImageDraw.Draw(lay).line(P(list(pts) + [pts[0]]), fill=OUTLINE + (255,), width=int(1.3 * K), joint="curve")


def _gramophone(lay):
    cx = 170.0
    d = ImageDraw.Draw(lay)
    hi, mid, lo, dk = (176, 112, 66), (132, 78, 44), (96, 54, 30), (62, 32, 18)
    # (y, half width) of each level, top to bottom
    top_back, top_front = (414, 96), (452, 116)
    slab_bot = (464, 116)
    cove_bot = (476, 102)
    cab_bot = (548, 102)
    mould_bot = (560, 114)
    plinth_bot = (600, 148)

    def trap(a, b):
        return [(cx - a[1], a[0]), (cx + a[1], a[0]), (cx + b[1], b[0]), (cx - b[1], b[0])]

    body = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    _wood(body, trap(mould_bot, plinth_bot), mid, dk, 3, side_light=0.10)         # the flared plinth
    _wood(body, trap(cab_bot, mould_bot), hi, mid, 4)                             # lower moulding
    _wood(body, trap(cove_bot, cab_bot), mid, lo, 5, side_light=0.08)             # cabinet front
    _wood(body, trap(slab_bot, cove_bot), lo, dk, 6)                              # the cove under the top slab
    _wood(body, trap(top_front, slab_bot), hi, mid, 7)                            # the slab's front edge
    _wood(body, trap(top_back, top_front), (150, 92, 54), (170, 108, 64), 8, grain=0.7)   # the top, seen from above
    shadow_of(lay, body, (0, 0), off=(4, 5), blur=5, a=130)
    lay.alpha_composite(body)
    d = ImageDraw.Draw(lay)
    # light catching the top edge of each step
    for (yv, hw) in (top_front, cab_bot):
        d.line(P([(cx - hw + 2, yv + 1.6), (cx + hw - 2, yv + 1.6)]), fill=(222, 164, 106, 255), width=int(0.9 * K))
    d.line(P([(cx - 146, 598.2), (cx + 146, 598.2)]), fill=(40, 18, 10, 255), width=int(1.6 * K))
    # carved side panels with a column of brass beads
    for sx in (cx - 92, cx + 72):
        d.rounded_rectangle(P([(sx, 484), (sx + 20, 541)]), radius=3 * K, fill=dk + (255,), outline=(40, 18, 10, 255), width=int(K))
        d.line(P([(sx + 2.5, 539), (sx + 17.5, 539)]), fill=(150, 92, 54, 255), width=int(0.8 * K))
        yb = 492.0
        while yb < 536:
            d.ellipse(P([(sx + 6, yb - 4), (sx + 14, yb + 4)]), fill=(206, 158, 80, 255), outline=(84, 50, 18, 255), width=int(0.7 * K))
            d.ellipse(P([(sx + 7.4, yb - 2.8), (sx + 10.4, yb + 0.2)]), fill=(255, 236, 180, 255))
            yb += 10.4
    # the brass plaque
    pw, ph, py = 118.0, 40.0, 512.5
    d.rounded_rectangle(P([(cx - pw / 2 + 2, py - ph / 2 + 3), (cx + pw / 2 + 2, py + ph / 2 + 3)]), radius=4 * K, fill=(58, 28, 16, 255))
    pl = Image.new("RGBA", (int(pw * K), int(ph * K)), (0, 0, 0, 0))
    v = np.linspace(0, 1, pl.height, dtype=np.float32)[:, None]
    rng = np.random.default_rng(23)
    brass = np.array([226.0, 180.0, 96.0])[None, None, :] * (1.06 - 0.26 * v[..., None]) * (
        0.94 + 0.12 * value_noise(pl.width, pl.height, 2 * K, rng, sx=16.0))[..., None]
    pm = Image.new("L", pl.size, 0)
    ImageDraw.Draw(pm).rounded_rectangle([0, 0, pl.width - 1, pl.height - 1], radius=4 * K, fill=255)
    pl = tile(brass, np.asarray(pm, np.float32) / 255.0)
    pd = ImageDraw.Draw(pl)
    pd.rounded_rectangle([0, 0, pl.width - 1, pl.height - 1], radius=4 * K, outline=(84, 50, 18, 255), width=int(1.3 * K))
    pd.rounded_rectangle([3.4 * K, 3.4 * K, pl.width - 3.4 * K, pl.height - 3.4 * K], radius=2 * K, outline=(120, 78, 30, 255), width=int(0.7 * K))
    fnt = ImageFont.truetype(FONT_SEMI, int(27 * K))
    for off, c in (((0.8 * K, 1.0 * K), (255, 236, 180, 255)), ((0, 0), (18, 92, 86, 255))):
        pd.text((pl.width / 2 + off[0], pl.height / 2 + off[1] - 0.6 * K), "45 RPM", font=fnt, fill=c, anchor="mm")
    lay.alpha_composite(pl, (int((cx - pw / 2) * K), int((py - ph / 2) * K)))
    for sx in (-1, 1):
        d.ellipse(P([(cx + sx * 53 - 1.8, py - 1.8), (cx + sx * 53 + 1.8, py + 1.8)]), fill=(84, 50, 18, 255))
    # turntable: brass platter rim, the record, its sheen
    rcx, rcy, rrx, rry = cx, G.FS[1] - 1.0, 88.0, 25.0
    d.ellipse(P([(rcx - rrx - 5, rcy - rry + 3), (rcx + rrx + 5, rcy + rry + 9)]), fill=(40, 18, 10, 255))
    d.ellipse(P([(rcx - rrx - 5, rcy - rry - 1), (rcx + rrx + 5, rcy + rry + 5)]), fill=(196, 146, 70, 255), outline=(84, 50, 18, 255),
              width=int(K))
    d.ellipse(P([(rcx - rrx, rcy - rry), (rcx + rrx, rcy + rry)]), fill=(15, 14, 16, 255))
    for i in range(11):
        f = 0.42 + 0.052 * i
        d.ellipse(P([(rcx - rrx * f, rcy - rry * f), (rcx + rrx * f, rcy + rry * f)]), outline=(44, 42, 48, 255), width=max(1, int(0.5 * K)))
    for a0, a1, al in ((196, 244, 104), (20, 60, 66)):
        for f in (0.5, 0.62, 0.74, 0.86, 0.95):
            d.arc(P([(rcx - rrx * f, rcy - rry * f), (rcx + rrx * f, rcy + rry * f)]), a0, a1, fill=(al, al, al + 8, 255), width=int(1.3 * K))
    # tone arm from a brass pivot at the back right, crank on the cabinet's right side
    pvx, pvy = cx + 98, G.FS[1] - 12
    ax, ay = cx + 60, G.FS[1] + 9
    d.line(P([(pvx + 1, pvy + 2.5), (ax + 1, ay + 2.5)]), fill=(8, 6, 6, 255), width=int(4.6 * K))
    d.line(P([(pvx, pvy), (ax, ay)]), fill=(150, 100, 40, 255), width=int(4.6 * K))
    d.line(P([(pvx - 0.6, pvy - 1.0), (ax - 0.6, ay - 1.0)]), fill=(250, 216, 140, 255), width=int(1.3 * K))
    d.ellipse(P([(pvx - 7.5, pvy - 7.5), (pvx + 7.5, pvy + 7.5)]), fill=(190, 140, 64, 255), outline=(84, 50, 18, 255), width=int(K))
    d.ellipse(P([(pvx - 4.4, pvy - 5.0), (pvx + 0.6, pvy)]), fill=(255, 232, 170, 255))
    d.rounded_rectangle(P([(ax - 8, ay - 4), (ax + 5, ay + 6)]), radius=2 * K, fill=(120, 78, 30, 255), outline=(60, 34, 12, 255), width=int(0.8 * K))
    crx, cry = cx + 102, 506.0
    pts = [(crx, cry), (crx + 15, cry - 3), (crx + 18, cry + 10), (crx + 26, cry + 14)]
    d.line(P(pts), fill=(40, 18, 10, 255), width=int(4.2 * K), joint="curve")
    d.line(P(pts), fill=(150, 100, 40, 255), width=int(2.2 * K), joint="curve")
    d.ellipse(P([(crx + 22, cry + 9), (crx + 33, cry + 20)]), fill=(206, 158, 80, 255), outline=(60, 34, 12, 255), width=int(K))
    d.ellipse(P([(crx + 24, cry + 10.6), (crx + 28, cry + 14.6)]), fill=(255, 236, 180, 255))


# ----------------------------------------------------------------------------------------------------------------
# JUNKZ: our own poster letters, drawn as flared strokes inside an envelope
# ----------------------------------------------------------------------------------------------------------------
def _spline(pts, n=40):
    """Catmull-Rom through pts -> a dense polyline."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = (np.array(q, np.float64) for q in p[i - 1:i + 3])
        for j in range(n):
            t = j / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(pts[-1], np.float64))
    return out


# each stroke: (points in the letter's unit box, width at the start, in the middle, at the end, ball at the end?)
LETTERS = {
    "J": [([(0.14, 0.055), (0.42, 0.035), (0.70, 0.06), (0.98, 0.03)], 0.9, 0.7, 0.5, True),
          ([(0.66, 0.05), (0.66, 0.40), (0.66, 0.74), (0.52, 0.93), (0.30, 0.955), (0.13, 0.86), (0.11, 0.74)], 1.25, 1.0, 0.75, True)],
    "U": [([(0.19, 0.03), (0.19, 0.36), (0.20, 0.70), (0.34, 0.93), (0.52, 0.955), (0.72, 0.90), (0.81, 0.68), (0.81, 0.34), (0.81, 0.03)],
           1.3, 0.95, 1.3, False)],
    "N": [([(0.17, 0.97), (0.17, 0.50), (0.17, 0.035)], 1.3, 1.0, 1.15, False),
          ([(0.17, 0.035), (0.50, 0.50), (0.83, 0.965)], 1.0, 0.85, 1.0, False),
          ([(0.83, 0.965), (0.83, 0.50), (0.83, 0.03)], 1.15, 1.0, 1.3, False)],
    "K": [([(0.19, 0.03), (0.19, 0.50), (0.19, 0.97)], 1.3, 1.0, 1.3, False),
          ([(0.21, 0.58), (0.46, 0.44), (0.66, 0.24), (0.80, 0.08), (0.93, 0.05)], 0.8, 0.9, 0.6, True),
          ([(0.42, 0.46), (0.60, 0.68), (0.78, 0.90), (0.95, 0.955)], 0.85, 1.0, 0.65, True)],
    "Z": [([(0.05, 0.10), (0.16, 0.045), (0.45, 0.06), (0.72, 0.04), (0.90, 0.05)], 0.6, 0.85, 1.0, False),
          ([(0.90, 0.05), (0.52, 0.50), (0.12, 0.945)], 1.0, 0.85, 1.0, False),
          ([(0.12, 0.945), (0.40, 0.93), (0.68, 0.955), (0.88, 0.93), (0.95, 0.83)], 1.0, 0.85, 0.55, True)],
}
BAN_X0, BAN_X1 = 15.0, 325.0
LETTER_W = {"J": 0.185, "U": 0.20, "N": 0.21, "K": 0.205, "Z": 0.20}


def ban_top(x):
    hb = horn_bottom(x)
    base = 268.0 if hb is None else max(268.0, hb + 9.0)
    return base


def ban_bot(x):
    dxn = (x - 170.0) / 80.0
    return 468.0 - 72.0 * math.exp(-dxn * dxn)


def _banner(lay):
    x0u, x1u = BAN_X0, BAN_X1
    y0u, y1u = 258.0, 480.0
    ww, hh = int((x1u - x0u + 16) * K), int((y1u - y0u) * K)
    ox, oy = (x0u - 8) * K, y0u * K
    mask = Image.new("L", (ww, hh), 0)
    md = ImageDraw.Draw(mask)
    total = sum(LETTER_W.values())
    gap = (1.0 - total) / 4.0
    xa = x0u
    span = x1u - x0u
    stroke_u = 17.0
    for ch in "JUNKZ":
        lw = LETTER_W[ch] * span
        for pts, w0, wm, w1, ball in LETTERS[ch]:
            path = _spline(pts)
            n = len(path)
            last = None
            for i, (lx, ly) in enumerate(path):
                X = xa + lx * lw
                top, bot = ban_top(X), ban_bot(X)
                Y = top + ly * (bot - top)
                s = i / (n - 1)
                wdt = (w0 * (1 - s) ** 2 + wm * 2 * s * (1 - s) + w1 * s * s) * stroke_u * (0.82 + 0.18 * min(1.6, (bot - top) / 110.0))
                r = wdt / 2 * K
                px_, py_ = X * K - ox, Y * K - oy
                md.ellipse([px_ - r, py_ - r, px_ + r, py_ + r], fill=255)
                last = (px_, py_, r)
            if ball and last:
                r = last[2] * 1.75
                md.ellipse([last[0] - r, last[1] - r, last[0] + r, last[1] + r], fill=255)
        xa += lw + gap * span
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(0.25 * K)), np.float32) / 255.0

    def contour(sig, th, soft=0.06):
        b = np.asarray(mask.filter(ImageFilter.GaussianBlur(sig * K)), np.float32) / 255.0
        return smooth(th - soft, th + soft, b)

    outer = contour(2.0, 0.10)
    glow = contour(3.0, 0.78, 0.04)
    core = contour(4.6, 0.912, 0.02)
    im = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    sh = tile(np.zeros((hh, ww, 3), np.float32) + np.array([30.0, 4.0, 6.0]), outer * 0.6)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2.2 * K)), (int(1.6 * K), int(2.6 * K)))
    v = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
    rng = np.random.default_rng(41)
    mottle = (0.93 + 0.14 * value_noise(ww, hh, 7 * K, rng))[..., None]
    for a, c0, c1 in ((outer, NAVY, NAVY), (smooth(0.4, 0.6, m), (52, 126, 214), BLUE), (glow, (84, 198, 178), TEAL),
                      (core, (196, 240, 226), (150, 224, 208))):
        col = (np.array(c0, np.float32)[None, None, :] * (1 - v) + np.array(c1, np.float32)[None, None, :] * v) * mottle
        im.alpha_composite(tile(np.repeat(col, 1, 1) + np.zeros((hh, ww, 3), np.float32), a))
    lay.alpha_composite(im, (int(ox), int(oy)))


# ----------------------------------------------------------------------------------------------------------------
# Lettering beside the knobs
# ----------------------------------------------------------------------------------------------------------------
def polar(cx, cy, r, a):
    """a: degrees clockwise from 12 o'clock."""
    t = math.radians(a)
    return cx + math.sin(t) * r, cy - math.cos(t) * r


def arc_text(lay, cx, cy, r, text, centre_deg, size, inward=False, track=0.6, fill=LABEL, edge=LABEL_EDGE, sw=1.7):
    """Script along a circle round (cx, cy). Outward: tops away from the centre, reading clockwise. Inward: tops
    toward the centre, reading anticlockwise (the way a label runs down the left side of a knob)."""
    fnt = ImageFont.truetype(FONT_SCRIPT, int(size * K))
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    widths = [probe.textlength(ch, font=fnt) / K for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    sgn = -1.0 if inward else 1.0
    a = centre_deg - sgn * math.degrees(total / r) / 2.0
    gs = int(size * K * 2.4)
    for ch, w_ in zip(text, widths):
        mid = a + sgn * math.degrees((w_ / 2.0) / r)
        if ch != " ":
            rot = -mid + (180.0 if inward else 0.0)
            for col, off, blur, stroke in (((24, 2, 6, 130), (0.8, 1.3), 1.0, True), (edge + (255,), (0, 0), 0, True), (fill + (255,), (0, 0), 0, False)):
                t = Image.new("RGBA", (gs, gs), (0, 0, 0, 0))
                td = ImageDraw.Draw(t)
                if stroke:
                    td.text((gs / 2, gs / 2), ch, font=fnt, fill=col, anchor="ms", stroke_width=int(sw * K), stroke_fill=col)
                else:
                    td.text((gs / 2, gs / 2), ch, font=fnt, fill=col, anchor="ms")
                if blur:
                    t = t.filter(ImageFilter.GaussianBlur(blur * K))
                t = t.rotate(rot, Image.BICUBIC)
                px_, py_ = polar(cx, cy, r, mid)
                lay.alpha_composite(t, (int(round((px_ + off[0]) * K - gs / 2)), int(round((py_ + off[1]) * K - gs / 2))))
        a += sgn * math.degrees((w_ + track) / r)


def arrow_arc(lay, cx, cy, r, a0, a1):
    d = ImageDraw.Draw(lay)
    pts = [polar(cx, cy, r, a0 + (a1 - a0) * i / 14.0) for i in range(15)]
    tip = pts[-1]
    back = polar(cx, cy, r, a1 - math.copysign(10, a1 - a0))
    ux, uy = tip[0] - back[0], tip[1] - back[1]
    n = math.hypot(ux, uy) or 1
    ux, uy = ux / n, uy / n
    head = [(tip[0] + ux * 5, tip[1] + uy * 5), (tip[0] - ux * 3 - uy * 4.6, tip[1] - uy * 3 + ux * 4.6),
            (tip[0] - ux * 3 + uy * 4.6, tip[1] - uy * 3 - ux * 4.6)]
    grown = [(x + (x - tip[0]) * 0.45, y + (y - tip[1]) * 0.45) for x, y in head]
    d.line(P(pts), fill=LABEL_EDGE + (255,), width=int(4.6 * K), joint="curve")
    d.polygon(P(grown), fill=LABEL_EDGE + (255,))
    d.line(P(pts), fill=LABEL + (255,), width=int(1.9 * K), joint="curve")
    d.polygon(P(head), fill=LABEL + (255,))


def wave_glyph(lay, cx, cy, kind, w=11.0, h=6.5):
    if kind == 0:
        pts = [(cx - w / 2 + w * i / 16.0, cy - h / 2 * math.sin(2 * math.pi * i / 16.0)) for i in range(17)]
    elif kind == 1:
        pts = [(cx - w / 2, cy + h / 2), (cx - w / 4, cy - h / 2), (cx, cy + h / 2), (cx + w / 4, cy - h / 2), (cx + w / 2, cy + h / 2)]
    else:
        pts = [(cx - w / 2, cy + h / 2), (cx - w / 2, cy - h / 2), (cx, cy - h / 2), (cx, cy + h / 2), (cx + w / 2, cy + h / 2),
               (cx + w / 2, cy - h / 2)]
    d = ImageDraw.Draw(lay)
    d.line(P(pts), fill=LABEL_EDGE + (255,), width=int(3.6 * K), joint="curve")
    d.line(P(pts), fill=LABEL + (255,), width=int(1.6 * K), joint="curve")


def _labels(lay):
    """The script sits under each knob, where the standing knob does not hide it from the camera."""
    R = G.KNOB_R
    k = G.KNOBS
    arc_text(lay, k["Vol"][0], k["Vol"][1], R + 21, "volume", 196, 21, inward=True)
    arc_text(lay, k["Speed"][0], k["Speed"][1], R + 21, "speed", 204, 21, inward=True)
    arc_text(lay, k["Tone"][0], k["Tone"][1], R + 21, "tone", 200, 21, inward=True)
    arc_text(lay, k["Depth"][0], k["Depth"][1], R + 21, "depth", 160, 21, inward=True)
    arc_text(lay, k["Comp"][0], k["Comp"][1], R + 20, "comp", 222, 19, inward=True)
    arc_text(lay, k["Comp"][0], k["Comp"][1], R + 20, "lo-fi", 138, 19, inward=True)
    arrow_arc(lay, k["Comp"][0], k["Comp"][1], R + 13, 181, 196)
    arrow_arc(lay, k["Comp"][0], k["Comp"][1], R + 13, 179, 164)
    tx, ty = G.TOGGLE
    for i, a in enumerate((-52, 0, 52)):
        gx, gy = polar(tx, ty, 20, a)
        wave_glyph(lay, gx, gy - (2 if i == 1 else 0), i, w=10.0, h=6.0)


def paint():
    """The whole top face as an RGB image, FW*K x FH*K."""
    w, h = G.FW * K, G.FH * K
    rng = np.random.default_rng(3)
    ground = np.zeros((h, w, 3), np.float32) + np.array(RED, np.float32)
    ground *= (0.97 + 0.06 * value_noise(w, h, 40 * K, rng))[..., None]
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    _neck(lay)
    _horn(lay)
    _gramophone(lay)
    _banner(lay)
    _labels(lay)
    mw = 100 * K
    gc_mark.stamp(lay, (w - mw) // 2, 13 * K, mw, (22, 8, 10))
    sig = Image.new("L", (40 * K, 30 * K), 0)
    ImageDraw.Draw(sig).text((3 * K, 0), "gc", font=ImageFont.truetype(FONT_SCRIPT, 17 * K), fill=255)
    ink = Image.new("RGBA", sig.size, (40, 12, 12, 230))
    ink.putalpha(sig)
    lay.alpha_composite(ink, (302 * K, 566 * K))
    out = Image.fromarray(np.clip(ground, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.alpha_composite(lay)
    return out.convert("RGB")


if __name__ == "__main__":
    out_dir = os.path.join(HERE, "chassis")
    os.makedirs(out_dir, exist_ok=True)
    im = paint()
    im.save(os.path.join(out_dir, "face.png"), optimize=True)
    im.resize((G.FW * 2, G.FH * 2), Image.LANCZOS).save(os.path.join(out_dir, "face_small.png"))
    print("face_paint: %dx%d -> %s" % (im.width, im.height, os.path.join(out_dir, "face.png")))
