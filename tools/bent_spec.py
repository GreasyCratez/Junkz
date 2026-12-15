"""bent_spec.py - Junkz's BENT page. The compressor and the bucket-brigade, after a bender got to them.

Drawn by tools/bent_board.py (the family's shared board). This file only says what is on Junkz's board.
Deep red lacquer, a gramophone in the copper, REV GC-78.

Q-Links in columns. The two-column layout is registered here at import, so bent_board.py stays the shared one.
"""

import math

import bent_board as bb

bb.MASKS.setdefault("lacquer", dict(sub=(52, 14, 18), pour=(148, 36, 42), hi=(176, 58, 60), hi2=(206, 92, 84),
                                     hatch=(184, 70, 68), panel=(36, 10, 14), line=(255, 232, 214),
                                     dim=(244, 196, 186), edge=(32, 8, 12), bevel=(168, 52, 54)))

_mascot_mask = bb.mascot_mask


def _horn_mask(kind, x, y, s=1.0):
    """A gramophone in the copper: a ribbed bell, a narrow throat, a disc and a little cabinet."""
    if kind != "horn":
        return _mascot_mask(kind, x, y, s)
    from PIL import Image, ImageDraw
    m = Image.new("L", (bb.W * bb.K, bb.H * bb.K), 0)
    d = ImageDraw.Draw(m)
    extras, dots = [], []

    def T(px, py):
        return (x + px * s, y + py * s)

    def ell(cx, cy, rx, ry, fill=255):
        ax, ay = T(cx, cy)
        bb._ell(d, ax, ay, rx * s, ry * s, fill)

    for i, rf in enumerate((1.0, 0.82, 0.64, 0.46)):
        ell(80, 70, 70 * rf, 48 * rf, 255 if i % 2 == 0 else 0)
    ell(80, 70, 16, 12, 0)
    # throat down to the disc
    d.polygon(bb.pts([T(68, 108), T(92, 108), T(98, 150), T(62, 150)]), fill=255)
    ell(80, 168, 28, 10)
    ell(80, 168, 8, 4, 0)
    d.rounded_rectangle([bb.P(T(48, 182)[0]), bb.P(T(48, 182)[1]), bb.P(T(112, 214)[0]), bb.P(T(112, 214)[1])],
                        radius=bb.P(4 * s), fill=255)
    return m, extras, dots


bb.mascot_mask = _horn_mask

COL_X = (40, 962)
ROW_Y = (44, 186, 328, 470)


def _slot_box(row, col):
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)


def qlink_columns(spec):
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


LPAD = bb.SLOT_W + 14
RPAD = -14


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


POTS_Y = 78
POTS_X = (430, 520, 610, 700, 790)
VCA = (500, 250)
BBD1, BBD2 = (680, 240), (680, 340)
FILT = (500, 390)
BATT = (860, 470)
TRIM = (430, 470)


def parts(d, lyr):
    _ = lyr
    for x, lab in zip(POTS_X, ("VOL", "TONE", "COMP", "SPEED", "DEPTH")):
        bb.pot(d, x, POTS_Y, 20, "")
        bb.silk_text(d, (x + 24, POTS_Y - 28), lab, 12)
    bb.dip(d, VCA[0], VCA[1], 8, 70, 36, lines=("THAT", "VCA"))
    bb.silk_text(d, (VCA[0] - 20, VCA[1] + 28), "U1", 12)
    bb.dip(d, BBD1[0], BBD1[1], 8, 84, 32, lines=("BBD", "L"))
    bb.dip(d, BBD2[0], BBD2[1], 8, 84, 32, lines=("BBD", "R"))
    bb.silk_text(d, (BBD1[0] + 50, BBD1[1] - 8), "U2", 12)
    bb.silk_text(d, (BBD2[0] + 50, BBD2[1] - 8), "U3", 12)
    bb.dip(d, FILT[0], FILT[1], 8, 64, 30, lines=("TONE",))
    bb.silk_text(d, (FILT[0] - 18, FILT[1] + 24), "U4", 12)
    bb.battery_9v(d, BATT[0], BATT[1], 140, 78)
    bb.silk_text(d, (BATT[0] + 28, BATT[1] - 20), "BT1  9V", 13, bold=True)
    bb.trimpot(d, TRIM[0], TRIM[1], 26, 55)
    bb.silk_text(d, (TRIM[0] - 10, TRIM[1] + 22), "RV6", 12)
    bb.electrolytic(d, 560, 470, 16, "100u")
    bb.resistor(d, 600, 690, 160)


SPEC = dict(
    mask="lacquer",
    title="JUNKZ",
    rev="REV GC-78",
    mascot=("horn", 560, 300, 0.85),
    seed=75,
    top=[
        dict(kind="knob", param="Clock", name="Clock", pad_dx=LPAD, to=(TRIM[0] - 8, TRIM[1] - 6),
             path=bb.route_hv(lpad(0), (TRIM[0] - 8, TRIM[1] - 6))),
        dict(kind="knob", param="Wow", name="Wow", pad_dx=LPAD, to=(BBD1[0] - 40, BBD1[1]),
             path=bb.route_hv(lpad(1), (BBD1[0] - 40, BBD1[1]))),
        dict(kind="knob", param="Hiss", name="Hiss", pad_dx=LPAD, to=(VCA[0] - 30, VCA[1] + 10),
             path=bb.route_hv(lpad(2), (VCA[0] - 30, VCA[1] + 10))),
        dict(kind="knob", param="Sag", name="Sag", pad_dx=LPAD, to=(BATT[0] - 40, BATT[1]),
             path=bb.route_hv(lpad(3), (BATT[0] - 40, BATT[1]))),
    ],
    bottom=[
        dict(kind="knob", param="Flutter", name="Flutter", pad_dx=RPAD, to=(BBD2[0] + 50, BBD2[1]),
             path=bb.route_hv(rpad(0), (BBD2[0] + 50, BBD2[1]))),
        dict(kind="knob", param="Expand", name="Expand", pad_dx=RPAD, to=(VCA[0] + 40, VCA[1] + 20),
             path=bb.route_hv(rpad(1), (VCA[0] + 40, VCA[1] + 20))),
        dict(kind="knob", param="Filter", name="Filter", pad_dx=RPAD, to=(FILT[0] + 36, FILT[1]),
             path=bb.route_hv(rpad(2), (FILT[0] + 36, FILT[1]))),
        dict(kind="toggle", param="Bend", name="BEND"),
    ],
    traces=[
        [(POTS_X[2], POTS_Y + 24), (POTS_X[2], 180), (VCA[0], 180), (VCA[0], VCA[1] - 24)],
        [(POTS_X[3], POTS_Y + 24), (POTS_X[3], 190), (BBD1[0], 190), (BBD1[0], BBD1[1] - 20)],
        [(VCA[0] + 40, VCA[1]), (BBD1[0] - 46, BBD1[1])],
        [(FILT[0], FILT[1] - 20), (FILT[0], 300), (VCA[0], 300)],
        [(BATT[0] - 70, BATT[1]), (TRIM[0] + 16, TRIM[1])],
    ],
    parts=parts,
    tape=[(BBD1[0], BBD1[1] - 4, 70, 16, -8, 75)],
    wires=[
        ((TRIM[0] + 10, TRIM[1] - 8), (TRIM[0] + 40, TRIM[1] - 40), (BBD1[0] - 20, BBD1[1] + 30), (BBD1[0] - 8, BBD1[1] + 8), (240, 180, 40)),
    ],
    leads=[],
    glue=[(560, 492, 18, 10)],
    kapton=[],
    sticker=(760, 520),
    notes=[
        (360, 430, "slow the clock", 18, -4),
        (520, 160, "wow", 18, -3),
        (400, 220, "hiss follows", 18, 3),
        (700, 430, "tired cell", 18, -4),
        (860, 200, "flutter", 18, 4),
        (640, 200, "mistrack", 18, -3),
        (620, 360, "let it ring", 18, 3),
        (842, 584, "flip it", 20, -5),
    ],
    arrows=[[(900, 560), (920, 552), (944, 540)]],
    skulls=[(900, 200, 10)],
    stars=[(760, 160)],
    tag=(860, 300),
    legend=(360, 560),
)

PRODUCT = "Junkz"
TABS = ["PEDAL", "BENT"]
ACTIVE = 1
DEMO = {"Clock": (0.35, "35 %"), "Wow": (0.2, "20 %"), "Hiss": (0.0, "Off"), "Sag": (0.15, "15 %"),
        "Flutter": (0.25, "25 %"), "Expand": (0.0, "Off"), "Filter": (0.4, "40 %"), "Bend": (1, "")}
