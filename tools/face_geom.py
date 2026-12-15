"""Junkz face geometry, shared by the painter (face_paint.py) and the 3D bake (render_pedal.py). No dependencies.

Face units: 340 wide x 614 tall, origin top left, laid out from the reference photo (briefs/Junkz-ref, never shipped).
Model space (Blender): inches, x to the right, y to the back (top of the pedal), z up, origin under the box's centre.
"""
FW, FH = 340, 614
PED_W = 2.60                         # inches across
PED_L = PED_W * FH / FW              # 4.70 long
PED_H = 1.42                         # box height
UNIT = PED_W / FW                    # inches per face unit

KNOBS = {"Vol": (80, 60), "Speed": (260, 60), "Comp": (170, 132), "Tone": (80, 206), "Depth": (260, 206)}
KNOB_R = 33                          # face units (the cap's widest radius)
TOGGLE = (291, 136)
LED = (170, 270)                     # the horn's throat
FS = (170, 434)                      # footswitch
JACK_V = 316                         # the side jacks, face units from the top


def model_xy(u, v):
    """Face units -> model x, y."""
    return (u - FW / 2.0) * UNIT, (FH / 2.0 - v) * UNIT
