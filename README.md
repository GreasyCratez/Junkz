# Junkz

![Junkz](docs/screenshots/junkz.png)

A bright compressor blended into a smashed, warbling vibrato for Akai MPC standalones. **Comp** is the blend: full
left is clear, spanky compression, full right is the lo-fi vibrato, and the middle is the chorus. **Tone** darkens
only the vibrato. Triangle is the classic setting. Modelled on that real-time lo-fi compressor pedal (a GreasyCratez
recreation: our own code, no brand, logo or text of the original anywhere in the plugin). Plus Width, Mix, and a
circuit-bent BENT page.

- uid `Jnkz`, version 0.3.0, effect (stereo in / stereo out), BENT rev GC-78 (lacquer-red board, a gramophone in the copper).
- Needs MPC OS 3.10.1 or later, with External plugins enabled on the MPC (Preferences > Enhancements (Beta) > Enable
  Enhancements and External Plugin Support).
- Also runs on the **MPC Sample** as Knob FX (firmware v1.4.0 or later; MIDI Config > Dev Enhancements (Beta), then
  Custom Plug-In Support), installed from the MPC Sample's microSD card in SD Card Access mode.
- It does not run as an instrument. This is an effect.

## Install

Copy the folder `GreasyCratez - VST - Junkz` (from `build/` after building, or from the release zip) into a folder
named `VST2 Plugins` at the top of a drive the MPC can see, then load **Junkz** as an insert effect.

## Controls

The pedal face (o'clock, 7:00 = fully left, 5:00 = fully right):

| Control | What it does |
|---|---|
| **Vol** | Output level. The host may nudge this on load. |
| **Tone** | Darkens the vibrato only. Fully right is the bright end. It does not touch the clean compressed side. |
| **Comp** | The blend. Full left = compression, full right = lo-fi vibrato, noon = the chorus. |
| **Speed** | Vibrato rate, about 0.08 Hz to 7 Hz. Does nothing to the clean side. |
| **Depth** | Vibrato depth. Does nothing to the clean side. |
| **Wave** | Sine, Triangle or Square. Triangle is the classic lo-fi setting. |
| **On** | The footswitch (true bypass). Tap the footswitch or the red jewel. |

Ours, on the outboard column:

| Control | What it does |
|---|---|
| **Input** | Trim into the circuit, -24 .. +12 dB. |
| **Width** | Spreads the vibrato in stereo. The two channels still share one compressor. |
| **Mix** | Dry blend. |

## Pages and Q-Links

Two pages: **PEDAL** and **BENT**. Q-Links are vertical columns, top to bottom.

| Column | PEDAL | BENT |
|---|---|---|
| 1 | Vol, Tone | Clock, Wow, Hiss, Sag |
| 2 | Comp, On | Flutter, Expand, Filter, Bend |
| 3 | Speed, Depth, Wave | - |
| 4 | Input, Width, Mix | - |

Program Mode: Tone, Comp, Speed, Depth on the first column; then Vol, Width, Mix, Wave; then Input, On.

## Programs (15)

Init is the bright chorus (Tone about 3:00, Comp at noon, Triangle). Spank is full compression. Loop Junky is the
full lo-fi vibrato. Emulsion, Bright Chop and Seasick are the other face settings on the card. The rest are drum,
bass and bent variants. Bend off is the stock circuit, bit for bit.

## MPC Sample (Knob FX)

Six knobs, and they are the whole interface on the Sample (no skin): Comp, Speed, Mix, and with Shift: Depth, Tone,
Wave. Program 0 is an engaged pedal. Volume is not on a Sample knob (the host nudges parameter 0).

## Look

0.3.0 (2026-12-22) repaints the pedal to sit much closer to the one that inspired it. The PEDAL page is one 3D scene on
a wooden desk: the red enamel box with tall black scalloped knobs, and a gramophone drawn in ink and coloured pencil
with a deep fluted horn round the red lamp, tall flared letters either side of its neck and JUNKZ on the cabinet's
plaque. The hand script round the knobs and the poster letters are our own drawings, not fonts. To the right, a
mahogany control deck holds the same controls in four Q-Link columns with names and live values, and a brass plate of
five settings. Every knob, toggle, lamp and switch on both is live. Skin only: sound, parameters and the BENT page are
unchanged, and Q-Links.json is byte-identical to 0.2.0.

The artwork is `tools/gramophone.py` and `tools/lettering.py`, the page `tools/face3d.py`. It is baked once with Blender
(`python tools/stomp3d/bake.py`) and checked in under `tools/chassis/`; the normal build needs only Pillow and numpy.

## Status

0.3.0 is a skin-only change. It is tested on an MPC Key 61 (MPC OS 3.11), 2026-12-22. Not run on an MPC Sample.

## Changes

- 0.3.0: the face repainted closer to its inspiration, a new 3D control deck. Sound, parameters and Q-Link map unchanged.
- 0.2.0: new 3D pedal skin. Sound, parameters and Q-Link map unchanged.
- 0.1.x: first builds.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).
