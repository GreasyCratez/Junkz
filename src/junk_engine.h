// junk_engine.h - Junkz: spanky compression blended into a smashed, warbling vibrato.
//
// SPDX-License-Identifier: MIT
//
// Modelled on the real-time lo-fi compressor / vibrato pedal (THAT-style compression, a bucket-brigade
// vibrato, and a tone control that darkens only the vibrato). Every number below is our reading: the
// sheet describes the behaviour and names no part values.
//
//   in -> input trim
//      -> linked peak compressor (fast attack, long release, a fixed "always on" squash)
//      -> a little even harmonic and a gentle presence lift          ... the bright, clear side
//      -> split
//           clean path: that signal, full bandwidth
//           lo-fi path: soft smash -> tone low-pass (the BBD filters) -> modulated delay
//                       -> the same low-pass again (reconstruction)
//      -> Comp blends them: full left is compression, full right is vibrato, the middle is the chorus
//      -> Volume -> Mix with the trimmed input -> footswitch crossfade to the raw input (true bypass)
//
// Speed, Depth, Wave and Tone do nothing to the clean side, matching the sheet. The two channels share
// one gain computer so the image does not wander. The vibrato can be spread with Width (ours).
// Bend off leaves every bend term at zero, so the stock circuit is bit-for-bit the same.

#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace jnz {

constexpr float kPi = 3.14159265f;
constexpr int kDelay = 4096;
constexpr int kMask = kDelay - 1;
constexpr int kWaveN = 1024;

inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
inline float coef(float sec, float fs) { return 1.0f - std::exp(-1.0f / (sec * fs)); }

struct Settings
{
    float vol = 0.5f, tone = 0.8f, comp = 0.5f, speed = 0.4f, depth = 0.6f;
    float width = 0.3f, mix = 1.0f, inputDb = 0.0f;
    int wave = 1;
    bool on = true;
    bool bend = false;
    float bClock = 0, bWow = 0, bHiss = 0, bSag = 0, bFlutter = 0, bExpand = 0, bFilt = 0;
};

struct Pole
{
    float a = 1.0f, z = 0.0f;
    void set(float fc, float fs)
    {
        fc = clampf(fc, 8.0f, 0.45f * fs);
        a = 1.0f - std::exp(-2.0f * kPi * fc / fs);
    }
    float lp(float x) { z += a * (x - z); return z; }
    float hp(float x) { return x - lp(x); }
    void clear() { z = 0.0f; }
};

struct Engine
{
    void prepare(float sr)
    {
        sr_ = sr > 1000.0f ? sr : 48000.0f;
        if (!wtReady_)
        {
            for (int i = 0; i < kWaveN; ++i)
                wt_[i] = std::sin(2.0f * kPi * (float)i / (float)kWaveN);
            wtReady_ = true;
        }
        reset();
    }

    void set(const Settings& s) { cur_ = s; }

    void reset()
    {
        det_ = 0.0f;
        gain_ = 1.0f;
        lfo_ = 0.0f;
        flut_ = 0.0f;
        drift_ = 0.0f;
        driftTarget_ = 0.0f;
        sqL_ = sqR_ = 0.0f;
        w_ = 0;
        clk_ = 0;
        heldL_ = heldR_ = 0.0f;
        expEnv_ = 0.0f;
        rng_ = 0xA341316Cu;
        for (int i = 0; i < kDelay; ++i) dL_[i] = dR_[i] = 0.0f;
        presL_.clear(); presR_.clear();
        toneL_.clear(); toneR_.clear();
        recL_.clear(); recR_.clear();
        dcL_.clear(); dcR_.clear();
        smVol_ = smComp_ = smDepth_ = smMix_ = smIn_ = smOn_ = smWidth_ = -1.0f;
    }

    void process(const float* inL, const float* inR, float* outL, float* outR, int n)
    {
        if (!inL || !outL || n <= 0) return;
        if (!inR) inR = inL;
        if (!outR) outR = outL;

        const float fs = sr_;
        const bool bent = cur_.bend;
        const float sag = bent ? cur_.bSag : 0.0f;
        const float wow = bent ? cur_.bWow : 0.0f;
        const float hiss = bent ? cur_.bHiss : 0.0f;
        const float flutAmt = bent ? cur_.bFlutter : 0.0f;
        const float expand = bent ? cur_.bExpand : 0.0f;
        const float filt = bent ? cur_.bFilt : 0.0f;
        const float clock = bent ? cur_.bClock : 0.0f;

        const float volT = cur_.vol * cur_.vol * 3.2f;                 // 0.5 on the pot -> about unity
        const float compT = clampf(cur_.comp, 0.0f, 1.0f);
        const float depthT = clampf(cur_.depth, 0.0f, 1.0f);
        const float mixT = clampf(cur_.mix, 0.0f, 1.0f);
        const float inT = std::pow(10.0f, clampf(cur_.inputDb, -24.0f, 12.0f) / 20.0f);
        const float onT = cur_.on ? 1.0f : 0.0f;
        const float widthT = clampf(cur_.width, 0.0f, 1.0f);
        if (smVol_ < 0.0f)
        {
            smVol_ = volT; smComp_ = compT; smDepth_ = depthT; smMix_ = mixT;
            smIn_ = inT; smOn_ = onT; smWidth_ = widthT;
        }

        float fc = 620.0f * std::pow(13.5f, clampf(cur_.tone, 0.0f, 1.0f));   // ~620 Hz .. ~8.4 kHz
        fc = fc / (1.0f + clock * 7.0f);
        const float res = filt * 0.62f;
        const float spd = 0.08f * std::pow(90.0f, clampf(cur_.speed, 0.0f, 1.0f));  // 0.08 .. ~7.2 Hz
        const float flutHz = 3.5f + flutAmt * 12.0f;
        const int wave = cur_.wave < 0 ? 0 : (cur_.wave > 2 ? 2 : cur_.wave);
        const int hold = 1 + (int)(clock * 9.0f);

        const float att = coef(0.0032f, fs);
        const float rel = coef(0.24f + sag * 0.55f, fs);
        const float gAtt = coef(0.0035f, fs);
        const float gRel = coef(0.28f + sag * 0.6f, fs);
        const float sm = coef(0.018f, fs);
        const float sqA = coef(0.0014f, fs);
        const float xf = coef(0.006f, fs);
        const float driftA = coef(0.35f, fs);
        const float center = 0.0062f * fs;
        const float depthSamp = 0.0054f * fs;
        presL_.set(2600.0f, fs); presR_.set(2600.0f, fs);
        toneL_.set(fc, fs); toneR_.set(fc, fs);
        recL_.set(fc, fs); recR_.set(fc, fs);
        dcL_.set(12.0f, fs); dcR_.set(12.0f, fs);

        for (int i = 0; i < n; ++i)
        {
            smVol_ += sm * (volT - smVol_);
            smComp_ += sm * (compT - smComp_);
            smDepth_ += sm * (depthT - smDepth_);
            smMix_ += sm * (mixT - smMix_);
            smIn_ += sm * (inT - smIn_);
            smOn_ += xf * (onT - smOn_);
            smWidth_ += sm * (widthT - smWidth_);

            const float rawL = inL[i];
            const float rawR = inR[i];
            const float xL = rawL * smIn_;
            const float xR = rawR * smIn_;

            const float peak = 0.5f * (std::fabs(xL) + std::fabs(xR));
            det_ += (peak > det_ ? att : rel) * (peak - det_);
            const float thresh = 0.040f * (1.0f + sag * 1.4f);
            float target = 0.58f / (thresh + det_);
            target = clampf(target, 0.10f, 8.0f);
            gain_ += (target < gain_ ? gAtt : gRel) * (target - gain_);

            float cL = xL * gain_;
            float cR = xR * gain_;
            cL += 0.010f * cL * cL;
            cR += 0.010f * cR * cR;
            const float brightL = cL + 0.15f * presL_.hp(cL);
            const float brightR = cR + 0.15f * presR_.hp(cR);

            const float smash = 1.35f + expand * 1.4f;
            float sL = soft(cL * smash);
            float sR = soft(cR * smash);
            sL = lpRes(toneL_, sL, res);
            sR = lpRes(toneR_, sR, res);

            if (++clk_ >= hold) { clk_ = 0; heldL_ = sL; heldR_ = sR; }
            dL_[w_] = heldL_;
            dR_[w_] = heldR_;

            lfo_ += spd / fs;
            if (lfo_ >= 1.0f) lfo_ -= 1.0f;
            flut_ += flutHz / fs;
            if (flut_ >= 1.0f) flut_ -= 1.0f;
            if (wow > 0.0f)
            {
                if ((i & 255) == 0) driftTarget_ = (noise() * 0.5f + 0.5f) * wow;
                drift_ += driftA * (driftTarget_ - drift_);
            }
            else drift_ = 0.0f;

            const float off = smWidth_ * 0.22f;
            const float mod = flutAmt * 0.55f * sineAt(flut_);
            const float wob = drift_ * 0.0038f * fs;
            float backL = center + (lfoAt(lfo_, wave, sqL_, sqA) + mod) * depthSamp * smDepth_ + wob;
            float backR = center + (lfoAt(lfo_ + off, wave, sqR_, sqA) - mod) * depthSamp * smDepth_
                          + wob + smWidth_ * 0.00022f * fs;
            backL = clampf(backL, 1.5f, (float)(kDelay - 4));
            backR = clampf(backR, 1.5f, (float)(kDelay - 4));
            float vL = hermite(dL_, (float)w_ - backL);
            float vR = hermite(dR_, (float)w_ - backR);
            vL = recL_.lp(vL);
            vR = recR_.lp(vR);

            if (expand > 0.0f)
            {
                const float e = 0.5f * (std::fabs(sL) + std::fabs(sR));
                expEnv_ += (e > expEnv_ ? 0.25f : 0.008f) * (e - expEnv_);
                const float eg = 1.0f + expand * (0.85f - expEnv_ * 4.0f);
                vL *= eg;
                vR *= eg;
            }
            if (hiss > 0.0f)
            {
                const float gate = clampf(det_ * 30.0f, 0.0f, 1.0f);
                const float hn = noise() * hiss * 0.012f * gate;
                vL += hn;
                vR += hn * 0.85f;
            }

            const float wet = smComp_;
            float yL = brightL * (1.0f - wet) + vL * wet;
            float yR = brightR * (1.0f - wet) + vR * wet;
            yL *= smVol_;
            yR *= smVol_;
            yL = xL * (1.0f - smMix_) + yL * smMix_;
            yR = xR * (1.0f - smMix_) + yR * smMix_;
            yL = dcL_.hp(yL);
            yR = dcR_.hp(yR);

            const float b = smOn_;
            outL[i] = yL * b + rawL * (1.0f - b);
            outR[i] = yR * b + rawR * (1.0f - b);
            w_ = (w_ + 1) & kMask;
        }
    }

    float sr_ = 48000.0f;

private:
    static float wrap(float p)
    {
        p -= (float)(int)p;
        return p < 0.0f ? p + 1.0f : p;
    }

    float sineAt(float phase) const
    {
        phase = wrap(phase);
        const float x = phase * (float)kWaveN;
        const int i0 = (int)x & (kWaveN - 1);
        const float f = x - (float)(int)x;
        return wt_[i0] * (1.0f - f) + wt_[(i0 + 1) & (kWaveN - 1)] * f;
    }

    float lfoAt(float phase, int wave, float& slew, float sqA)
    {
        phase = wrap(phase);
        if (wave == 1)
            return phase < 0.5f ? (4.0f * phase - 1.0f) : (3.0f - 4.0f * phase);
        if (wave == 2)
        {
            const float target = phase < 0.5f ? 1.0f : -1.0f;
            slew += sqA * (target - slew);
            return slew;
        }
        return sineAt(phase);
    }

    static float soft(float x)
    {
        const float a = std::fabs(x);
        return x / (1.0f + 0.55f * a);
    }

    static float lpRes(Pole& p, float x, float res)
    {
        const float in = x + res * (x - p.z);
        return p.lp(in);
    }

    float hermite(const float* d, float pos) const
    {
        const int i1 = (int)std::floor(pos);
        const float f = pos - (float)i1;
        auto at = [&](int i) { return d[i & kMask]; };
        const float y0 = at(i1 - 1), y1 = at(i1), y2 = at(i1 + 1), y3 = at(i1 + 2);
        const float c0 = y1;
        const float c1 = 0.5f * (y2 - y0);
        const float c2 = y0 - 2.5f * y1 + 2.0f * y2 - 0.5f * y3;
        const float c3 = 0.5f * (y3 - y0) + 1.5f * (y1 - y2);
        return ((c3 * f + c2) * f + c1) * f + c0;
    }

    float noise()
    {
        rng_ = rng_ * 1664525u + 1013904223u;
        return (float)(rng_ >> 8) * (1.0f / 8388608.0f) - 1.0f;
    }

    Settings cur_{};
    float det_ = 0, gain_ = 1, lfo_ = 0, flut_ = 0, drift_ = 0, driftTarget_ = 0;
    float sqL_ = 0, sqR_ = 0;
    float smVol_ = -1, smComp_ = -1, smDepth_ = -1, smMix_ = -1, smIn_ = -1, smOn_ = -1, smWidth_ = -1;
    float heldL_ = 0, heldR_ = 0, expEnv_ = 0;
    int w_ = 0, clk_ = 0;
    uint32_t rng_ = 1;
    float dL_[kDelay] = {};
    float dR_[kDelay] = {};
    float wt_[kWaveN] = {};
    bool wtReady_ = false;
    Pole presL_, presR_, toneL_, toneR_, recL_, recR_, dcL_, dcR_;
};

}  // namespace jnz
