# Junkz: design notes

Junkz is a GreasyCratez insert effect, modelled on the upright real-time lo-fi compressor pedal. uid `Jnkz`, slug
`junkz`, BENT **REV GC-78** (lacquer mask, gramophone). Started 2026-12-13. Not installed, not heard on hardware.

## Sources (numbers and behaviour only; no text, artwork or code copied)

- The maker's August 2011 manual: Volume; Tone darkens only the vibrato, not the compressed signal; the blend knob is
  full-left compression, full-right lo-fi vibrato, middle chorus; Speed and Depth affect only the lo-fi path; the
  waveform is sine, triangle or square, and triangle is the classic setting. There is no separate compression-amount
  knob. The sheet gives no schematic and no part values.
- Joel Korte's published description of the idea: a THAT-style compressor, bucket-brigade delay, op-amp filters.
  Topology only.
- The bright Vertical face, photographed straight on (`briefs/Junkz-ref/photo_front.jpg`, `photo_angle.jpg`). Reference
  only, never shipped. The horizontal box cannot meet the vertical Q-Link rule; the Vertical edition can, and it is
  the vivid red gramophone face.
- Tone3000, searched 2026-12-13: no capture of this pedal in the results. Nothing time-varying (the vibrato) can be
  captured as a static amp profile anyway. No files were downloaded.

Everything numeric below is **our reading**.

## The model (src/junk_engine.h)

Behavioural. A per-sample BBD netlist was not used.

```
in -> Input trim
   -> linked peak compressor (attack ~3 ms, release ~240 ms)
   -> a little even harmonic and a presence lift on the clean path only
   -> split
        clean: full bandwidth
        lo-fi: rational soft clip -> tone low-pass -> Hermite delay (centre 6.2 ms, depth up to 5.4 ms)
               -> the same low-pass again
   -> Comp blends them
   -> Volume -> Mix -> footswitch crossfade to the raw input (true bypass, about 6 ms)
```

- Tone cutoff runs from about 620 Hz to about 8 kHz, and only on the lo-fi path. The default is the bright end (~3:00).
- Speed is about 0.08 Hz to 7 Hz. Wave is a wavetable sine, a triangle, or a slewed square. Left and right squares
  slew independently so the stereo image can move when Width is up.
- The compressor is linked. Silence stays silent: hiss is gated by the detector.
- Bend amounts are multiplied by the Bend flag, so Bend off is bit-identical even with the bend knobs up.
- No latency is reported to the host.

## Measured (tests/dsp_test.cpp, 2026-12-13)

- Init about -1.2 dB against a decaying pluck, peak about 0.73. Every program inside about -4 .. +3 dB, peaks under 0.91.
- A 20 dB input difference comes out about 6.6 dB (the compressor is doing the job).
- Depth 0 against depth 1: mean absolute difference about 0.25.
- Tone high-frequency energy: dark about 4.6, bright about 530. Tone does not leak into the full-compression path.
- Bypass matches the raw input after the crossfade. Silence stays silent.
- CPU about 0.24 % of one PC core at 48 kHz. The MPC's figure is not measured.

## Face

**Repaint 0.3.0 (2026-12-22), user: "make junkz look more like its inspo".** What was wrong in 0.2.0 and what changed:

| Part | Real pedal | 0.2.0 | 0.3.0 |
|---|---|---|---|
| Name | thin flared letters either side of the neck, the name on the plaque | one fat bubble word across everything | WARM / LOFI in flared poster letters, JUNKZ on the plaque |
| Horn | tan petals sinking into a wide black throat, rounded pads on the front lip | copper petals, a record in the throat | twelve seams, the light swallowed round the lamp, five pads on the lip |
| Cabinet | dark carved wood, ogee foot, bead columns | light flat boxes | stepped mahogany mouldings, beads, crank with a black handle |
| Labels | hand script round the knobs' sides and tops, arrows for comp / lo-fi | a brush font under the knobs | our own script on the same arcs as the real one |
| Deck | (ours) | a flat maroon panel with 2D knobs | a 3D mahogany cabinet with enamel fields and a brass plate |

Files: `tools/gramophone.py` (art), `tools/lettering.py` (both alphabets), `tools/face3d.py` (scene), `tools/stomp3d/` (kit).
The reference photo was looked at, never traced or shipped. "WARM LOFI" is our wording; the maker's product name is not used.
The notes below describe the earlier faces; `face_geom.py`, `face_paint.py` and `render_pedal.py` are gone (git has them).

**3D plate 0.2.0 (2026-12-14), user: "pretty ugly ... make it look more realistic ... 3d like we did with swellz and
goldz".** The pedal is now a rendered object, the way Swellz is.

| Part | Real pedal | 0.1.1 | 0.2.0 |
|---|---|---|---|
| Box | red gloss enamel die-cast, rounded edges | flat red rectangle | modelled box, clear-coated, seen from the front and above, front wall and right wall visible |
| Knobs | tall black scalloped, white line on top and down the side | flat discs with chrome collars | modelled tall scalloped knobs; the white line is a film strip on each cap's plane and runs down the side |
| Footswitch, toggle, jacks | chrome on hex nuts | 2D height-map drawings | modelled chrome; the toggle is three rendered positions |
| Horn | copper petals, seams to the throat | petals round a centred throat | seams run to an off-centre throat, a lit front lip, brush streaks, metal-leaf flecks; the throat is still a 45 |
| Name | tall art-nouveau letters, blue outline, teal fill | a comic font, warped | our own flared-stroke letters in the same envelope, navy / blue / teal / pale core |
| Base | cabinet seen from the front and above | flat boxes | stepped mouldings in perspective, wood grain, bead columns, brass plaque, crank |
| Labels | script beside the knobs | arcs over the knobs | arcs under the knobs, where a standing knob does not hide them from this camera |
| Values and Q-Links | (none) | windows and frames on the face | on the control deck; the same four columns in the same order, so Q-Links.json did not change |

Still different on purpose: one readable word instead of two; the labels sit under the knobs; the lettering is brighter
than the real fill so it reads on the MPC screen. Files: `tools/face_geom.py` (shared positions), `tools/face_paint.py`
(the print), `tools/render_pedal.py` (Blender 5.1, Cycles, about ten seconds on the GPU), `tools/chassis/` (the baked
plate, anchors and toggle patches). Reference photos stay in `briefs/Junkz-ref` and are not shipped.

The notes below describe the earlier flat faces.

**Redraw 0.1.1 (2026-12-13), user: "pretty bad in its current state".** Compared with the photo, part by part:

| Part | Real pedal | 0.1.0 | 0.1.1 |
|---|---|---|---|
| Knob layout | Vol / Speed top, Comp centre, Tone / Depth on the horn | 2-1-2 on a bullseye | real layout, in the same three Q-Link columns |
| Horn | eight copper petals, dark throat | concentric rings | eight shaded petals, seams, a lip; the throat is a 45 |
| Labels | teal hand script arcing round each knob | comic caps under the knobs | teal script arcs over the knobs (Sedgwick Ave), comp / lo-fi with arrows |
| Wave | mini toggle with three wave glyphs | a small knob jammed at the edge | a chrome bat toggle (film strip, 3 positions) with drawn glyphs |
| Name | tall psychedelic lettering flanking the neck | flat banner + duplicate plaque | JUNKZ warped to swell at the ends, navy / blue / teal / pale inline |
| Base | turntable, carved cabinet, plaque, plinth, crank | a plain box | turntable + tone arm, studded side panels, 45 RPM plaque, plinth, crank |
| Outboard | (ours) | comic heading, uneven knob spacing | script "ours", even spacing, script card heading |

Still different on purpose: our lettering is one readable word, not two; the footswitch keeps the family's chrome on a
hex nut; the value windows under the knobs stay (the MPC draws the live values there).

The notes below describe 0.1.0.

The red enamel box, the brass horn (the throat is a 45), the banner **JUNKZ**, the plaque **JUNKZ**, the Greasy.wtf
mark at the top, and a script "gc" where a signature sat. Knob labels and the live values sit inside the Q-Link
cells. The banner sits under the columns, so the frames do not cross the word. Chrome collars on the scalloped knobs.
The waveform control is a small knob at the upper right (the photo's toggle), because the value "Triangle" has to be
readable.

Compared with the photo and left on purpose: our lettering and mark, not theirs; the script around the knobs is short
and inside the cells; the horn is a shaded brass bell rather than a traced illustration.

## What this is not

Not a component-level copy. Not a Tone3000 profile. The boost of a real 9 V pedal is scaled so program 0 sits near
unity on an MPC. Not heard on an MPC yet.
