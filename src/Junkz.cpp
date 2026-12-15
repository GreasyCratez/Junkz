// Junkz.cpp - a bright compressor blended into a warbling lo-fi vibrato, for standalone MPCs.
//
// SPDX-License-Identifier: MIT
//
// The DSP lives in src/junk_engine.h, the parameter list in src/junk_params.h, the programs in src/junk_map.h.
// Threads: the MoodRing 0.1.3 way. No host calls, no threads, prepare()/reset() only raise a flag.

#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include "junk_engine.h"
#include "junk_map.h"
#include "junk_params.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace jk;

class Junkz : public mpc::Plugin
{
public:
    Junkz() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        auto pot = [&](const char* id, const char* name, int idx) { addParam(floatParam(id, name, 0.0f, 100.0f, kDef[idx], "", 1)); };
        auto sw = [&](const char* id, const char* name, int idx) { addParam(boolParam(id, name, kDef[idx] >= 0.5f)); };
        pot("vol", "Vol", kVol);                 // output level; the host may nudge this on load
        pot("tone", "Tone", kTone);              // darkens the vibrato only
        pot("comp", "Comp", kComp);              // full left = compression, full right = lo-fi vibrato
        pot("speed", "Speed", kSpeed);           // vibrato rate
        pot("depth", "Depth", kDepth);           // vibrato depth
        addParam(choiceParam("wave", "Wave", { "Sine", "Triangle", "Square" }, (int)kDef[kWave]));
        sw("on", "On", kOn);                     // footswitch, true bypass
        addParam(floatParam("input", "Input", -24.0f, 12.0f, kDef[kInput], "dB", 1));
        pot("width", "Width", kWidth);           // stereo spread of the vibrato (ours)
        pot("mix", "Mix", kMix);
        pot("b_clock", "Clock", kBClock);        // a slower bucket-brigade clock
        pot("b_wow", "Wow", kBWow);              // irregular tape drift
        pot("b_hiss", "Hiss", kBHiss);           // hiss that follows the playing
        pot("b_sag", "Sag", kBSag);              // a tired compressor cell
        pot("b_flutter", "Flutter", kBFlutter);  // a second, faster wobble
        pot("b_expand", "Expand", kBExpand);     // a compander that mistracks
        pot("b_filt", "Filter", kBFilt);         // the tone filter starts to ring
        addParam(boolParam("b_bend", "Bend", false));
        if (numParams() != kNumParams) mpc::log("Junkz: parameter count mismatch");
        addPrograms();
    }

    void prepare(double sampleRate, int) override
    {
        pendingFs_.store(sampleRate > 1000.0 ? sampleRate : 48000.0, std::memory_order_release);
        resetPending_.store(true, std::memory_order_release);
    }

    void reset() override { resetPending_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        const double newFs = pendingFs_.exchange(0.0, std::memory_order_acq_rel);
        if (newFs > 0.0) { engine_.prepare((float)newFs); resetPending_.store(true); }
        float v[kNumParams];
        for (int i = 0; i < kNumParams; ++i) v[i] = param(i).toPlain(getNormalised(i));
        engine_.set(toSettings(v));
        if (resetPending_.exchange(false, std::memory_order_acq_rel)) engine_.reset();
        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];
        engine_.process(inL, inR, outL, outR, ctx.numFrames);
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        char buf[40];
        switch (index)
        {
            case kVol: case kTone: case kComp: case kSpeed: case kDepth: case kWidth: case kMix:
            {
                const int mins = (int)std::lround(std::clamp(v, 0.0f, 100.0f) * 6.0f);
                int h = 7 + mins / 60;
                const int m = mins % 60;
                if (h > 12) h -= 12;
                std::snprintf(buf, sizeof buf, "%d:%02d", h, m);
                out = buf; return true;
            }
            case kInput:
                std::snprintf(buf, sizeof buf, "%+.1f dB", (double)v); out = buf; return true;
            case kBClock: case kBWow: case kBHiss: case kBSag: case kBFlutter: case kBExpand: case kBFilt:
                if (v < 0.5f) { out = "Off"; return true; }
                std::snprintf(buf, sizeof buf, "%d %%", (int)std::lround(v)); out = buf; return true;
            default: break;
        }
        return false;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Junkz";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('J', 'n', 'k', 'z');
        i.version = 1000;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.sendsMidi = false;
        i.wantsMidi = false;
        i.tailSamples = 0;
        return i;
    }

    void addPrograms()
    {
        for (const ProgDef& pd : programs())
        {
            std::vector<float> v((size_t)numParams());
            for (int i = 0; i < numParams(); ++i) v[(size_t)i] = param(i).def;
            for (const KV& x : pd.kv) v[(size_t)x.p] = x.v;
            addProgram(pd.name, v);
        }
    }

    jnz::Engine engine_;
    std::atomic<double> pendingFs_{ 0.0 };
    std::atomic<bool> resetPending_{ true };
};

GC_PLUGIN_ENTRY(Junkz)
