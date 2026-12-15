// junk_map.h - defaults, plain values -> engine Settings, factory programs.
//
// SPDX-License-Identifier: MIT
// Pots are 0..100 (7:00 = 0, 12:00 = 50, 5:00 = 100). Wave: 0 sine, 1 triangle, 2 square.

#pragma once

#include "junk_engine.h"
#include "junk_params.h"

#include <algorithm>
#include <cmath>
#include <initializer_list>

namespace jk {

constexpr float oc(float h) { return (h - 7.0f) * 10.0f; }

constexpr float kDef[kNumParams] = {
    46,                          // Vol, trimmed so Init sits near bypass
    80,                          // Tone ~3:00, the bright end (it only darkens the vibrato)
    50,                          // Comp at noon: the chorus emulsion
    40,                          // Speed 11:00
    62,                          // Depth ~1:00
    1,                           // Wave = triangle, the classic lo-fi setting
    1,                           // On
    0, 28, 100,                  // Input 0 dB, a little Width, Mix 100%
    0, 0, 0, 0, 0, 0, 0, 0       // BENT off
};

inline jnz::Settings toSettings(const float* v)
{
    auto pot = [&](int k) { return std::clamp(v[k] / 100.0f, 0.0f, 1.0f); };
    auto i = [&](int k) { return (int)std::lround(v[k]); };
    jnz::Settings s;
    s.vol = pot(kVol); s.tone = pot(kTone); s.comp = pot(kComp);
    s.speed = pot(kSpeed); s.depth = pot(kDepth);
    s.wave = std::clamp(i(kWave), 0, 2);
    s.on = v[kOn] >= 0.5f;
    s.inputDb = v[kInput];
    s.width = pot(kWidth); s.mix = pot(kMix);
    s.bend = v[kBend] >= 0.5f;
    s.bClock = pot(kBClock); s.bWow = pot(kBWow); s.bHiss = pot(kBHiss); s.bSag = pot(kBSag);
    s.bFlutter = pot(kBFlutter); s.bExpand = pot(kBExpand); s.bFilt = pot(kBFilt);
    return s;
}

struct KV { int p; float v; };
struct ProgDef { const char* name; std::initializer_list<KV> kv; };

inline const std::initializer_list<ProgDef>& programs()
{
    static const std::initializer_list<ProgDef> p = {
        { "Init", {} },
        { "Spank", { { kVol, 42 }, { kComp, oc(7) }, { kTone, oc(17) }, { kDepth, oc(12) } } },
        { "Loop Junky", { { kVol, 48 }, { kComp, oc(17) }, { kWave, 1 }, { kSpeed, oc(11) }, { kDepth, oc(14) }, { kTone, oc(14) } } },
        { "Emulsion", { { kVol, 46 }, { kComp, oc(12) }, { kWave, 0 }, { kSpeed, oc(10.5f) }, { kDepth, oc(13) }, { kTone, oc(16) }, { kWidth, 55 } } },
        { "Bright Chop", { { kVol, 44 }, { kComp, oc(9.5f) }, { kWave, 2 }, { kSpeed, oc(12) }, { kDepth, oc(16) }, { kTone, oc(17) } } },
        { "Seasick", { { kVol, 50 }, { kComp, oc(16.5f) }, { kSpeed, oc(8.5f) }, { kDepth, oc(16.5f) }, { kTone, oc(13) }, { kWidth, 40 } } },
        { "Drum Glue", { { kVol, 40 }, { kComp, oc(7.5f) }, { kInput, -6 }, { kMix, 55 }, { kDepth, oc(10) } } },
        { "Wide Chorus", { { kVol, 44 }, { kComp, oc(12.5f) }, { kWave, 0 }, { kSpeed, oc(11) }, { kDepth, oc(12) }, { kWidth, 85 }, { kTone, oc(16) } } },
        { "Soft Record", { { kVol, 52 }, { kComp, oc(15) }, { kTone, oc(10) }, { kSpeed, oc(9) }, { kDepth, oc(13) }, { kWave, 1 } } },
        { "Fast Square", { { kVol, 40 }, { kComp, oc(14) }, { kWave, 2 }, { kSpeed, oc(15) }, { kDepth, oc(11) }, { kTone, oc(15) } } },
        { "Bass Hold", { { kVol, 38 }, { kComp, oc(8) }, { kInput, 4 }, { kTone, oc(15) }, { kMix, 80 } } },
        { "Bent: Dying Clock", { { kVol, 48 }, { kBend, 1 }, { kBClock, 70 }, { kComp, oc(15) }, { kTone, oc(12) }, { kDepth, oc(13) } } },
        { "Bent: Wow Flutter", { { kVol, 46 }, { kBend, 1 }, { kBWow, 75 }, { kBFlutter, 55 }, { kComp, oc(16) }, { kSpeed, oc(10) }, { kDepth, oc(14) } } },
        { "Bent: Bad Expand", { { kVol, 36 }, { kBend, 1 }, { kBExpand, 80 }, { kBFilt, 45 }, { kComp, oc(14) }, { kDepth, oc(12) } } },
        { "Bent: Starved", { { kVol, 50 }, { kBend, 1 }, { kBSag, 70 }, { kComp, oc(8) }, { kBHiss, 25 } } },
    };
    return p;
}

}  // namespace jk
