"""Junkz's PEDAL page as a stomp3d scene (0.3.0): the red gramophone pedal, and beside it the control deck: a mahogany
cabinet with four enamel fields (one per Q-Link column) and a brass plate of five settings. make_skin.py --scene exports
it, tools/stomp3d/bake.py bakes it into tools/chassis/. MIT, (c) 2026 GreasyCratez.
"""
import hashlib
import inspect
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "stomp3d"))
import stomp3d  # noqa: E402
import gc_mark  # noqa: E402
import gramophone as G  # noqa: E402
import lettering as L  # noqa: E402
import skin  # noqa: E402

SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
K = stomp3d.K
FACE = (14, 8, G.FW, G.FH)
DECK = (384, 8, 884, 612)
CARD = (1044, 30, 212, 568)
F_X0, F_W, F_GAP = 400, 152, 8                     # the four enamel fields
F_TOP, F_LONG, F_SHORT = 62, 572, 405
NOTE = (400, 416, 312, 156)
ROWS = (142, 306, 470)
NAME_DY, WIN_DY, WIN_W, WIN_H = 50, 78, 108, 27
KNOB, PEDAL_KNOB = 68, 70

RED, RED_LO = (174, 9, 16), (152, 7, 13)
FIELD, FIELD_LO = (122, 17, 24), (96, 12, 18)
WOOD = (84, 48, 38)
BRASS, BRASS_LO = (214, 172, 112), (190, 144, 86)
GILT = (226, 182, 116)
CREAM = (255, 232, 204)
INK = (58, 28, 20)


def col_x(c):
    return F_X0 + F_W / 2 + (F_W + F_GAP) * c


def field_rects():
    return [(F_X0 + (F_W + F_GAP) * c, F_TOP, F_W, (F_SHORT if c < 2 else F_LONG) - F_TOP) for c in range(4)]


def rr(d, r, rad, inset=0, **kw):
    x, y, w, h = r
    d.rounded_rectangle([x + inset, y + inset, x + w - inset, y + h - inset], radius=max(1, rad - inset), **kw)


def cached(name, make):
    """Keep a painted picture in build/art until the code that paints it changes (painting takes longer than the rest)."""
    src = b"".join(open(os.path.join(HERE, n), "rb").read() for n in ("gramophone.py", "lettering.py")) + inspect.getsource(make).encode()
    path = os.path.join(HERE, "..", "build", "art", "%s_%s.png" % (name, hashlib.sha1(src).hexdigest()[:12]))
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        make().save(path, compress_level=1)
    return Image.open(path).convert("RGBA")


def mahogany():
    """The cabinet's top: long dark figure, fine pores, a lighter ribbon here and there."""
    w, h = DECK[2] * K, DECK[3] * K
    rng = np.random.default_rng(12)
    yy = np.arange(h, dtype=np.float32)[:, None] / K
    warp = G.noise(w, h, 60 * K, rng, sx=4.0) * 26
    fig = .5 + .5 * np.sin((yy + warp) * .42 + 5 * G.noise(w, h, 30 * K, rng, sx=6.0))
    fine = G.noise(w, h, 5, rng, sx=60)
    pore = np.clip(G.noise(w, h, 3, rng, sx=26) - .74, 0, 1) * 3.2
    t = np.clip(.26 + .30 * fig + .42 * fine, 0, 1)[..., None]
    col = np.array([50.0, 26, 21]) * (1 - t) + np.array([124.0, 72, 52]) * t
    col *= (1 - .5 * np.clip(pore, 0, 1))[..., None]
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([5 * K, 5 * K, w - 5 * K, h - 5 * K], radius=17 * K, fill=255)
    return G.tile(col, np.asarray(m.filter(ImageFilter.GaussianBlur(1.5 * K)), np.float32) / 255)


def pedal_art():
    return G.face(gc_mark)[0]


def clock_deg(h, m=0):
    return (((h % 12) + m / 60.0) * 30.0 + 180.0) % 360.0 - 180.0


CARD_ROWS = [("1", "SPANK", ((7, 0), (5, 0), (11, 0), (12, 0))), ("2", "LOOP JUNKY", ((5, 0), (2, 0), (11, 0), (2, 0))),
             ("3", "EMULSION", ((12, 0), (4, 0), (10, 30), (1, 0))), ("4", "BRIGHT CHOP", ((9, 30), (5, 0), (12, 0), (4, 0))),
             ("5", "SEASICK", ((4, 30), (1, 0), (8, 30), (4, 30)))]


def dial(d, cx, cy, hm, r=15.0):
    """A little black knob set to a clock position."""
    a = math.radians(clock_deg(*hm))
    pts = []
    for i in range(80):
        t = math.tau * i / 80
        q = r * (.95 + .05 * math.cos(10 * t))
        pts.append((cx + q * math.sin(t), cy - q * math.cos(t)))
    d.ellipse([cx - r + 1, cy - r + 2.4, cx + r + 1.6, cy + r + 2.8], fill=(138, 96, 56))
    d.polygon(pts, fill=(30, 20, 22))
    d.ellipse([cx - r * .74, cy - r * .74, cx + r * .74, cy + r * .74], outline=(74, 56, 56), width=1)
    d.line([(cx + 2 * math.sin(a), cy - 2 * math.cos(a)), (cx + (r - 2) * math.sin(a), cy - (r - 2) * math.cos(a))], fill=(255, 250, 240), width=2.6)


def script(pr, s, x, y, size, fill=G.TEAL, ink=G.TEAL_INK, out=1.5, anchor="m"):
    """Hand script on the page print, remembered for the legibility gate."""
    w = L.script_width(s, size)
    cx = x if anchor == "m" else x + w / 2
    pad = 40
    m, _ = L.script((w + 2 * pad, size * 4), s, size, K, at=(w / 2 + pad, size * 2))
    im = Image.new("RGBA", m.size, tuple(ink) + (0,))
    G.ink_script(im, m, K, fill, ink, out)
    pr.paste(im, cx - w / 2 - pad, y - size * 2)
    pr.note(s, (cx - w / 2, y - size * .55, cx + w / 2, y + size * .55), size * 1.7)


def build(widgets):
    """widgets = make_skin.page_widgets(): every live control in flat positions."""
    knob = dict(shape="fluted", cap=.89, flutes=10, skirt=(150, 150, 152), skirt_metal=1.0, cap_color=(12, 12, 15), rough=.24, coat=.9)
    sc = stomp3d.Scene(
        slabs=[dict(id="face", rect=list(FACE), height=.95, radius=20, color=RED, color2=RED_LO, finish="gloss", bevel=.085,
                    jacks=[[-1, 318], [1, 318]]),
               dict(id="card", rect=list(CARD), height=.47, radius=9, color=BRASS, color2=BRASS_LO, finish="satin", bevel=.022, ink_glow=.10,
                    screws=[[CARD[0] + 13, CARD[1] + 13], [CARD[0] + CARD[2] - 13, CARD[1] + 13], [CARD[0] + 13, CARD[1] + CARD[3] - 13],
                            [CARD[0] + CARD[2] - 13, CARD[1] + CARD[3] - 13]]),
               dict(id="deck", rect=list(DECK), height=.42, radius=22, color=WOOD, finish="satin", bevel=.10, ink_glow=.06)],
        styles={"tall": dict(knob, height=.44), "deck": dict(knob, height=.32)})
    pr = sc.print
    # ---- the pedal
    notes = G.label_notes()
    art = cached("face", pedal_art).copy()
    lim = Image.new("L", art.size, 0)
    ImageDraw.Draw(lim).rounded_rectangle([5 * K, 5 * K, art.width - 5 * K, art.height - 5 * K], radius=16 * K, fill=255)
    art.putalpha(ImageChops.multiply(art.getchannel("A"), lim))
    pr.paste(art, FACE[0], FACE[1])
    for t, b in notes:
        pr.note(t, (b[0] + FACE[0], b[1] + FACE[1], b[2] + FACE[0], b[3] + FACE[1]), 20, wide=True)
    pr.note("Greasy.wtf mark", (FACE[0] + G.MARK[0] - 46, FACE[1] + G.MARK[1] - 16, FACE[0] + G.MARK[0] + 46, FACE[1] + G.MARK[1] + 16))
    # ---- the cabinet: wood, a carved edge, four enamel fields let into it
    pr.paste(cached("mahogany", mahogany), DECK[0], DECK[1])
    fields = field_rects()
    sunk = Image.new("L", pr.im.size, 0)
    raised = Image.new("L", pr.im.size, 0)
    ds, dr = stomp3d.ScaledDraw(sunk), stomp3d.ScaledDraw(raised)
    d = pr.d
    for r in fields + [NOTE]:
        rr(ds, r, 11, 0, fill=255)
        rr(dr, r, 11, -4.5, outline=255, width=3)
    rr(ds, DECK, 22, 9, outline=255, width=2.2)
    pr.raise_mask(raised, 60, 1.6)
    pr.raise_mask(sunk, -80, 1.6)
    with pr.layer(opacity=.55, blur=2.2) as q:
        for r in fields + [NOTE]:
            rr(q, r, 12, -3, fill=(14, 6, 5, 255))
        rr(q, DECK, 22, 9, outline=(18, 8, 6, 255), width=3)
    for i, r in enumerate(fields + [NOTE]):
        x, y, w, h = r
        en = Image.new("RGBA", (w * K, h * K))
        v = np.linspace(0, 1, h * K, dtype=np.float32)[:, None, None]
        u = np.abs(np.linspace(-1, 1, w * K, dtype=np.float32))[None, :, None]
        col = (np.array(FIELD, np.float32) * (1 - v) + np.array(FIELD_LO, np.float32) * v) * (1.05 - .22 * u ** 3)
        m = Image.new("L", en.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * K - 1, h * K - 1], radius=11 * K, fill=255)
        en = G.tile(np.broadcast_to(col, (h * K, w * K, 3)) * G.pencil(w * K, h * K, 70 + i, .35)[..., None], np.asarray(m, np.float32) / 255)
        pr.paste(en, x, y)
        rr(d, r, 11, 4, outline=GILT, width=1.1)
    # heading
    script(pr, "control deck", 404, 37, 16.5, anchor="l")
    pr.text((F_X0 + 4 * F_W + 3 * F_GAP - 4, 38), "Q-LINK COLUMNS", SEMI, 18, GILT, track=1.9, anchor="rm")
    for c, t in enumerate(("LEVEL", "BLEND", "WOBBLE", "OURS")):
        pr.text((col_x(c), F_TOP + 14), t, SEMI, 18.5, GILT, track=2.6)
    # carved beads along the foot of the cabinet
    beads = Image.new("L", pr.im.size, 0)
    db = stomp3d.ScaledDraw(beads)
    y, n = 593, 42
    for i in range(n):
        x = F_X0 + 6 + (4 * F_W + 3 * F_GAP - 12) * i / (n - 1)
        d.ellipse([x - 5.6, y - 5.4, x + 5.6, y + 6.2], fill=(30, 14, 12))
        d.ellipse([x - 4.7, y - 4.7, x + 4.7, y + 4.7], fill=(126, 70, 50))
        d.ellipse([x - 3.0, y - 3.2, x + .4, y - .4], fill=(214, 152, 116))
        db.ellipse([x - 4.7, y - 4.7, x + 4.7, y + 4.7], fill=255)
    pr.raise_mask(beads, 90, 1.4)
    # names
    for w in widgets:
        if w.get("name"):
            script(pr, w["name"], w["cx"], w["cy"] + NAME_DY + w.get("name_dy", 0), 11.6)
    # the wave switch's three pictures
    wv = next(w for w in widgets if w["param"] == "Wave" and w.get("deck") and w["kind"] == "lever")
    for i, a in enumerate((-50, 0, 50)):
        x, y = wv["cx"] + 52 * math.sin(math.radians(a)), wv["cy"] + 4 - 41 * math.cos(math.radians(a))
        p = G.wave_pts(i, x, y, 22, 13)
        d.line(p, fill=G.TEAL_INK, width=5.4)
        d.line(p, fill=G.TEAL, width=2.6)
        pr.note("wave icon", (x - 11, y - 6.5, x + 11, y + 6.5))
    # notes
    nx, ny = NOTE[0] + 16, NOTE[1] + 18
    for i, t in enumerate(("COMP > LO-FI BLENDS CLEAN", "COMPRESSION INTO THE WARBLE.", "FULL LEFT IS CLEAN.", "TONE ONLY DARKENS THE WOBBLE.", "TRIANGLE IS THE CLASSIC WAVE.")):
        pr.text((nx, ny + i * 19.6 + (4 if i > 2 else 0)), t, SEMI, 17.6, CREAM, track=.5, anchor="lm")
    pr.mark(gc_mark, NOTE[0] + NOTE[2] / 2, NOTE[1] + NOTE[3] - 21, 84, GILT)
    # ---- the brass plate
    x0, y0, cw, ch = CARD
    art = Image.new("RGBA", (cw * K, ch * K), (0, 0, 0, 0))
    g = G.pencil(cw * K, ch * K, 81, .8)
    v = np.linspace(0, 1, ch * K, dtype=np.float32)[:, None, None]
    base = (np.array([226.0, 184, 124]) * (1 - v) + np.array([200.0, 152, 92]) * v) * g[..., None]
    m = Image.new("L", art.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([3 * K, 3 * K, cw * K - 3 * K, ch * K - 3 * K], radius=7 * K, fill=255)
    pr.paste(G.tile(base, np.asarray(m, np.float32) / 255), x0, y0)
    rr(d, CARD, 9, 6, outline=INK, width=1.6)
    script(pr, "start here", x0 + cw / 2, y0 + 33, 13.5, fill=(46, 158, 124), ink=(20, 24, 22), out=1.4)
    pr.text((x0 + cw / 2, y0 + 62), "FIVE PROGRAMS", SEMI, 17.6, INK, track=1.5)
    d.line([(x0 + 14, y0 + 76), (x0 + cw - 14, y0 + 76)], fill=INK, width=1.2)
    heads = ("COMP", "TONE", "SPEED", "DEPTH")
    ws = [stomp3d.text_width(SEMI, 17.4, t, 0) for t in heads]
    gap, x, dxs = (cw - 34 - sum(ws)) / 3, x0 + 17, []
    for t, w in zip(heads, ws):
        dxs.append(x + w / 2)
        pr.text((x + w / 2, y0 + 91), t, SEMI, 17.4, (150, 24, 26), track=0)
        x += w + gap
    for i, (num, name, vals) in enumerate(CARD_ROWS):
        ry = y0 + 104 + i * 90
        if i:
            d.line([(x0 + 14, ry), (x0 + cw - 14, ry)], fill=(150, 106, 64), width=1.0)
        d.ellipse([x0 + 14, ry + 10, x0 + 38, ry + 34], fill=(176, 24, 28), outline=INK, width=1.2)
        pr.text((x0 + 26, ry + 22), num, SEMI, 19, (255, 240, 220), track=0)
        pr.text((x0 + 47, ry + 22), name, SEMI, 20, INK, track=.7, anchor="lm")
        for hx, hm in zip(dxs, vals):
            dial(d, hx, ry + 60, hm)
    # ---- hardware from the live table
    skin.scene(sc, widgets, SEMI, window=(20, 12, 12), rim=(150, 104, 62), key=(74, 14, 18))
    for w in widgets:
        if w["kind"] == "value":
            sc.window(w["cx"], w["wy"], w["ww"], w["wh"], (20, 12, 12), rim=(150, 104, 62))
    return sc
