#!/usr/bin/env python3
"""Junkz skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

0.3.0: the PEDAL page is one 3D scene (tools/face3d.py on the stomp3d kit, tools/stomp3d/README.md): the red gramophone
pedal with its artwork repainted after the pedal that inspired it (tools/gramophone.py, lettering in tools/lettering.py),
and a mahogany control deck with the same controls as four Q-Link columns, each with its name and live value, and a
brass plate of five settings. The bake is checked in (tools/chassis/), so this script needs only Pillow and numpy.
No maker name, logo, product name or copied artwork anywhere.

Two tabs: PEDAL (fnKeyIndex 0) and BENT (fnKeyIndex 1, tools/bent_board.py + tools/bent_spec.py, untouched).

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--scene <dir>] [--marker-font ...]
"""
import argparse
import json
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
sys.path.insert(0, os.path.join(HERE, "stomp3d"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action,  # noqa: E402
                    knob_overlay_data, menu_overlay_data, overlay_component)
import bent_board  # noqa: E402  the BENT page, shared look across the GreasyCratez family
import bent_spec   # noqa: E402
import face3d      # noqa: E402  the PEDAL page as a 3D scene
import gramophone  # noqa: E402
import lettering   # noqa: E402
import stomp3d     # noqa: E402
import skin        # noqa: E402  (tools/stomp3d/skin.py)

CHASSIS = os.path.join(HERE, "chassis")
CH = None           # stomp3d.Chassis, loaded in main()
FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")     # OFL (Barlow)
VALUE = (255, 236, 210)
LIT = (255, 58, 44)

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
# Layout table: every live control in flat page positions (the 3D bake says where each one lands on the screen)
# ------------------------------------------------------------------------------------------------------------------
FACE_COLS = [["Vol", "Tone"], ["Comp", "On"], ["Speed", "Depth", "Wave"]]
OURS_COL = ["Input", "Width", "Mix"]
DECK_COLS = FACE_COLS + [OURS_COL]
NAMES = {"Vol": "volume", "Tone": "tone", "Comp": "comp > lo-fi", "Speed": "speed", "Depth": "depth", "Wave": "wave",
         "Input": "input", "Width": "width", "Mix": "mix"}
DEMO_TEXT = {"Vol": "11:36", "Tone": "3:00", "Comp": "12:00", "Speed": "11:00", "Depth": "1:12", "Wave": "Triangle",
             "Input": "+0.0 dB", "Width": "28 %", "Mix": "100 %"}
NORM = {"Vol": 0.46, "Tone": 0.80, "Comp": 0.50, "Speed": 0.40, "Depth": 0.62, "Wave": 0.5, "On": 1.0,
        "Input": 24.0 / 36.0, "Width": 0.28, "Mix": 1.0}


def key_words(d, cx, cy, s, on):
    """The deck's footswitch key says what the pedal is doing, in the pedal's own script."""
    word = "engaged" if on else "bypassed"
    m, _ = lettering.script((150, 60), word, 12.4, s, at=(75, 30))
    if on:
        d.bitmap((cx - 75 * s, cy - 30 * s), lettering.grow(m, 1.5 * s), fill=(96, 8, 8, 255))
    d.bitmap((cx - 75 * s, cy - 30 * s), m, fill=(255, 240, 222, 255) if on else (206, 150, 142, 255))


def page_widgets():
    F, wg = face3d.FACE, []
    at = lambda q: (F[0] + q[0], F[1] + q[1])  # noqa: E731
    x, y = at(gramophone.TOGGLE)
    wg.append(dict(kind="lever", param="Wave", id="Wave pedal", cx=x, cy=y, pos=(-1, 0, 1), s=.80))       # first: knobs overlap its patch
    for p, q in gramophone.KNOBS.items():
        x, y = at(q)
        wg.append(dict(kind="knob", param=p, id=p + " pedal", cx=x, cy=y, size=face3d.PEDAL_KNOB, style="tall", wy=None, value=None))
    x, y = at(gramophone.LED)
    wg.append(dict(kind="led", param="On", id="On jewel", cx=x, cy=y, colors=[LIT], r=8.0, strip="led_jewel.png", frames=2))
    x, y = at(gramophone.FS)
    wg.append(dict(kind="stomp", param="On", id="On footswitch", cx=x, cy=y, size=88))
    for c, col in enumerate(DECK_COLS):
        for r, p in enumerate(col):
            x, y = face3d.col_x(c), face3d.ROWS[r]
            win = dict(wy=y + face3d.WIN_DY, ww=face3d.WIN_W, wh=face3d.WIN_H)
            if p == "On":
                wg.append(dict(kind="button", param=p, deck=c + 1, cx=x, cy=y + 16, w=128, h=72, pad=9, pad_y=9, radius=12, draw=key_words, lit=(188, 30, 24), glow=.22,
                               on="key_on.png", off="key_off.png"))
            elif p == "Wave":
                wg.append(dict(kind="lever", param=p, deck=c + 1, name=NAMES[p], cx=x, cy=y + 6, name_dy=-6, pos=(-1, 0, 1)))
                wg.append(dict(kind="value", param=p, id="Wave value", deck=c + 1, cx=x, **win))
            else:
                wg.append(dict(kind="knob", param=p, deck=c + 1, name=NAMES[p], cx=x, cy=y, size=face3d.KNOB, style="deck", **win))
    return wg


def placed(ch):
    wg = skin.place(ch, page_widgets())
    for w in wg:
        if w["kind"] == "value":
            w["box"] = [*ch.centred(w["cx"], w["wy"], w["ww"] - 6, 26), w["ww"] - 6, 26]
    return wg


def pedal_rects(face):
    """One frame per enamel field, evenly round its controls, just under the column's title."""
    return [skin.qrect([w for w in face if w.get("deck") == c + 1], col) for c, col in enumerate(DECK_COLS)]


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
def value_def(w, h):
    acts = [action("Mouse Down", "Q-Link", "Data", ""), action("Double Click", "Show Overlay", "Data", "menu overlay"),
            action("Enter Pressed", "Show Overlay", "Data", "menu overlay")]
    return component_definition(acts, [entry("value", "Label", skin._label(VALUE, 22.0), "0 0 %d %d" % (w, h), "No", "Show", "Always")], "00000000")


def build_tui(face):
    defs = list(skin.defs(face, VALUE).items())
    ch = []
    for w in face:
        remap = [("Data", H(w["param"]))]
        if w["kind"] == "value":
            defs.append(("wave value", value_def(*w["box"][2:])))
            ch.append(entry("Wave value", "wave value", obj(("version", 1), ("handleName", "Data")), "%d %d %d %d" % tuple(w["box"]), "No", "Hide", "Always", remap=remap))
        else:
            ch.append(skin.entry_for(w, H, remap))
    bgc = "ff0c0c10"
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc)))
    defs.append(("menu overlay", overlay_component("MenuOverlay", menu_overlay_data(), bgc)))
    tabs = [obj(("version", 1), ("tabName", "PEDAL"), ("fnKeyIndex", 0), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], ch, "ff0c0c10", bg_image="bg_pedal.png")),
                ("qlinkBoundsData", pedal_rects(face)))]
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
def render_preview(bg, face, assets, qrects=None):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    fnt = ImageFont.truetype(FONT_SEMI, 21)
    for w in face:
        if w["kind"] == "value":
            x, y, a, b = w["box"]
            d.text((x + a / 2, y + b / 2 + 7.4), DEMO_TEXT[w["param"]], font=fnt, fill=VALUE + (255,), anchor="ms")
        else:
            skin.preview(im, w, assets, NORM.get, DEMO_TEXT.get(w["param"], ""), fnt, VALUE)
    for q in qrects or ():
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
    ap.add_argument("--scene", help="only write the 3D scene for tools/stomp3d/bake.py into this folder")
    ap.add_argument("--marker-font", default="sedgwick", help="sedgwick (ships) or a path to a font for mock-ups only")
    a = ap.parse_args()
    if a.marker_font != "sedgwick":
        bent_board.set_marker_font("slopdogz", a.marker_font)
    check_params(a.params)
    if a.scene:
        face3d.build(page_widgets()).export(a.scene)
        return
    global CH
    CH = stomp3d.Chassis(CHASSIS)
    face = placed(CH)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    line = dict(color=(250, 250, 246), width=3.6, edge=None, r0=.10, r1=.74)
    skin.save_parts(CH, face, save, {"tall": line, "deck": line}, FONT_SEMI)
    bg_pedal = CH.background()
    bg_pedal.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui(face)) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        render_preview(bg_pedal, face, assets, pedal_rects(face)).convert("RGB").save(os.path.join(a.preview, "Junkz - PEDAL.png"))
        render_preview(bg_pedal, face, assets).convert("RGB").save(os.path.join(a.preview, "Junkz - PEDAL (clean).png"))
        bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, bent_spec.DEMO).convert("RGB").save(
            os.path.join(a.preview, "Junkz - BENT.png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
