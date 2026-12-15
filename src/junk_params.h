// junk_params.h - Junkz parameter list.
//
// SPDX-License-Identifier: MIT
//
// PARAMETER ORDER IS FROZEN once released. Only ever append.
//
// Face pots hold 0..100, shown in o'clock (7:00 = 0, 12:00 = 50, 5:00 = 100), the same clock the
// maker's sheet uses. Parameter 0 is Volume: the host nudges it on load, and a nudge only changes level.

#pragma once

namespace jk {

enum P
{
    kVol,                                   // output level (harmless if the host nudges it)
    // --- the pedal face, left to right / top to bottom on the upright box ---------------------------
    kTone,                                  // darkens only the vibrato path
    kComp,                                  // blend: 0 = spanky compression, 100 = full lo-fi vibrato
    kSpeed,                                 // vibrato rate (lo-fi path only)
    kDepth,                                 // vibrato depth (lo-fi path only)
    kWave,                                  // 0 sine, 1 triangle (the classic), 2 square
    kOn,                                    // footswitch, true bypass
    // --- ours, the outboard column --------------------------------------------------------------------
    kInput,                                 // line trim into the circuit, dB
    kWidth,                                 // stereo spread of the vibrato (the pedal is mono)
    kMix,                                   // dry blend
    // --- BENT ------------------------------------------------------------------------------------------------
    kBClock, kBWow, kBHiss, kBSag, kBFlutter, kBExpand, kBFilt, kBend,
    kNumParams
};

}  // namespace jk
