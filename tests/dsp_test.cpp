// dsp_test.cpp - Junkz measurements. Exit 0 = all pass.
#include "junk_engine.h"
#include "junk_map.h"

#include <chrono>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace jk;
static int fails = 0;
#define CHECK(c, ...) do { if (!(c)) { ++fails; std::printf("FAIL: "); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
static float FS = 44100.0f;

static void defaults(float* v) { for (int i = 0; i < kNumParams; ++i) v[i] = kDef[i]; }
static jnz::Settings setOf(const ProgDef& pd)
{
    float v[kNumParams]; defaults(v);
    for (const KV& x : pd.kv) v[x.p] = x.v;
    return toSettings(v);
}
static jnz::Settings initS() { float v[kNumParams]; defaults(v); return toSettings(v); }

struct Out { std::vector<float> L, R; };
static Out run(jnz::Engine& e, const jnz::Settings& s, const std::vector<float>& in, int blk = 128)
{
    Out o; o.L.resize(in.size()); o.R.resize(in.size());
    e.set(s);
    for (size_t p = 0; p < in.size(); p += (size_t)blk)
    {
        const int n = (int)std::min((size_t)blk, in.size() - p);
        e.process(&in[p], &in[p], &o.L[p], &o.R[p], n);
    }
    return o;
}
static std::vector<float> sine(double f, double sec, float a)
{
    std::vector<float> v((size_t)(sec * FS));
    for (size_t i = 0; i < v.size(); ++i) v[i] = a * (float)std::sin(2.0 * 3.14159265358979 * f * (double)i / FS);
    return v;
}
static std::vector<float> pluck(double sec)
{
    std::vector<float> x((size_t)(sec * FS));
    const double notes[4] = { 110.0, 146.83, 164.81, 98.0 };
    for (size_t i = 0; i < x.size(); ++i)
    {
        const double t = (double)i / FS; const int k = (int)(t / 0.5); const double tt = t - k * 0.5;
        const double ph = std::fmod(tt * notes[k % 4], 1.0);
        x[i] = (float)(0.45 * (2 * ph - 1) * std::exp(-tt / 0.12));
    }
    return x;
}
static double rms(const std::vector<float>& v, size_t a, size_t b)
{
    double s = 0; size_t n = 0;
    for (size_t i = a; i < b && i < v.size(); ++i, ++n) s += (double)v[i] * v[i];
    return std::sqrt(s / (double)std::max<size_t>(1, n));
}
static double db(double x) { return 20.0 * std::log10(x + 1e-20); }
static float peak(const Out& o)
{
    float p = 0;
    for (size_t i = 0; i < o.L.size(); ++i) p = std::max(p, std::max(std::fabs(o.L[i]), std::fabs(o.R[i])));
    return p;
}
static bool finite(const Out& o)
{
    for (size_t i = 0; i < o.L.size(); ++i) if (!std::isfinite(o.L[i]) || !std::isfinite(o.R[i])) return false;
    return true;
}
static double hf(const std::vector<float>& v, size_t a)
{
    double e = 0; float z = 0;
    for (size_t i = a; i < v.size(); ++i) { float d = v[i] - z; z += 0.15f * (v[i] - z); e += (double)d * d; }
    return e;
}

int main()
{
    const auto pk = pluck(2.0);
    const size_t skip = (size_t)(0.25 * FS);

    jnz::Engine e;
    e.prepare(FS);
    auto s = initS();
    e.set(s); e.reset();
    auto o = run(e, s, pk);
    const double inR = rms(pk, skip, pk.size());
    const double outR = rms(o.L, skip, o.L.size());
    std::printf("Init pluck  in %.1f dB  out %.1f dB  delta %+.1f  peak %.3f\n", db(inR), db(outR), db(outR / inR), peak(o));
    CHECK(finite(o), "init not finite");
    CHECK(peak(o) < 0.95f, "init peak %.3f", peak(o));
    CHECK(db(outR / inR) > -2.5 && db(outR / inR) < 2.5, "init level delta %+.1f", db(outR / inR));

    // full compression squashes a loud tone toward a quiet one
    jnz::Settings comp = s; comp.comp = 0; comp.mix = 1; comp.width = 0;
    e.prepare(FS); e.set(comp); e.reset();
    auto loud = run(e, comp, sine(1000, 0.6, 0.40f));
    e.prepare(FS); e.set(comp); e.reset();
    auto quiet = run(e, comp, sine(1000, 0.6, 0.04f));
    const double rLoud = rms(loud.L, (size_t)(0.3 * FS), loud.L.size());
    const double rQuiet = rms(quiet.L, (size_t)(0.3 * FS), quiet.L.size());
    std::printf("comp ratio out/in loud-vs-quiet: in 20 dB, out %.1f dB\n", db(rLoud / rQuiet));
    CHECK(db(rLoud / rQuiet) < 12.0, "compressor did not squash (%.1f dB)", db(rLoud / rQuiet));
    CHECK(rQuiet > 1.0e-3, "quiet tone vanished");

    // full vibrato moves; depth 0 does not
    jnz::Settings vib = s; vib.comp = 1; vib.depth = 1; vib.speed = 0.45f; vib.wave = 1; vib.width = 0; vib.tone = 1;
    e.prepare(FS); e.set(vib); e.reset();
    auto moved = run(e, vib, sine(440, 0.8, 0.2f));
    vib.depth = 0;
    e.prepare(FS); e.set(vib); e.reset();
    auto still = run(e, vib, sine(440, 0.8, 0.2f));
    double dMove = 0; size_t nn = 0;
    for (size_t i = (size_t)(0.25 * FS); i < moved.L.size(); ++i, ++nn)
        dMove += std::fabs(moved.L[i] - still.L[i]);
    dMove /= (double)std::max<size_t>(1, nn);
    std::printf("vibrato depth difference %.4f\n", dMove);
    CHECK(dMove > 0.02, "depth did not move the vibrato (%.4f)", dMove);

    // tone darkens only the lo-fi path
    jnz::Settings dark = vib; dark.depth = 0.4f; dark.tone = 0.0f; dark.speed = 0.2f;
    jnz::Settings open = dark; open.tone = 1.0f;
    e.prepare(FS); e.set(dark); e.reset();
    auto d = run(e, dark, sine(2000, 0.5, 0.25f));
    e.prepare(FS); e.set(open); e.reset();
    auto b = run(e, open, sine(2000, 0.5, 0.25f));
    std::printf("tone HF dark %.3g  bright %.3g\n", hf(d.L, (size_t)(0.2 * FS)), hf(b.L, (size_t)(0.2 * FS)));
    CHECK(hf(b.L, (size_t)(0.2 * FS)) > hf(d.L, (size_t)(0.2 * FS)) * 1.5, "bright tone was not brighter");

    // tone does not change the clean (full comp) path
    jnz::Settings c0 = comp; c0.tone = 0; c0.depth = 1;
    jnz::Settings c1 = c0; c1.tone = 1;
    e.prepare(FS); e.set(c0); e.reset();
    auto a0 = run(e, c0, sine(1000, 0.4, 0.2f));
    e.prepare(FS); e.set(c1); e.reset();
    auto a1 = run(e, c1, sine(1000, 0.4, 0.2f));
    double diff = 0;
    for (size_t i = (size_t)(0.2 * FS); i < a0.L.size(); ++i) diff += std::fabs(a0.L[i] - a1.L[i]);
    CHECK(diff < 1.0e-2, "tone leaked into the clean path (%.4g)", diff);

    // true bypass
    jnz::Settings off = s; off.on = false;
    e.prepare(FS); e.set(off); e.reset();
    auto by = run(e, off, pk);
    double bdiff = 0;
    for (size_t i = skip; i < pk.size(); ++i) bdiff = std::max(bdiff, (double)std::fabs(by.L[i] - pk[i]));
    CHECK(bdiff < 1.0e-5, "bypass not exact (%.3g)", bdiff);

    // bend off is bit-identical with the bend knobs parked at full
    jnz::Settings stock = s;
    jnz::Settings knobs = s;
    knobs.bClock = knobs.bWow = knobs.bHiss = knobs.bSag = knobs.bFlutter = knobs.bExpand = knobs.bFilt = 1;
    knobs.bend = false;
    e.prepare(FS); e.set(stock); e.reset();
    auto A = run(e, stock, pk);
    e.prepare(FS); e.set(knobs); e.reset();
    auto B = run(e, knobs, pk);
    int mismatch = 0;
    for (size_t i = 0; i < A.L.size(); ++i)
        if (A.L[i] != B.L[i] || A.R[i] != B.R[i]) ++mismatch;
    CHECK(mismatch == 0, "bend off not bit-identical (%d samples)", mismatch);

    // every program: finite, under full scale, not silent
    for (const ProgDef& pd : programs())
    {
        e.prepare(FS);
        auto st = setOf(pd);
        e.set(st); e.reset();
        auto r = run(e, st, pk);
        const double rr = rms(r.L, skip, r.L.size());
        std::printf("  %-18s %+.1f dB  peak %.3f\n", pd.name, db(rr / inR), peak(r));
        CHECK(finite(r), "%s not finite", pd.name);
        CHECK(peak(r) < 0.98f, "%s peak %.3f", pd.name, peak(r));
        CHECK(db(rr / inR) > -5.0, "%s too quiet %+.1f", pd.name, db(rr / inR));
        CHECK(db(rr / inR) < 4.0, "%s too hot %+.1f", pd.name, db(rr / inR));
    }

    // silence stays silent
    std::vector<float> z((size_t)(0.4 * FS), 0.0f);
    e.prepare(FS); e.set(s); e.reset();
    auto sil = run(e, s, z);
    CHECK(peak(sil) < 1.0e-5f, "silence floor %.3g", peak(sil));

    // fuzz
    e.prepare(FS); e.set(s); e.reset();
    std::vector<float> noise((size_t)(0.5 * FS));
    uint32_t rng = 1;
    for (float& x : noise) { rng = rng * 1664525u + 1013904223u; x = ((int)(rng >> 9) / 8388608.0f - 1.0f) * 0.3f; }
    jnz::Settings wild = s;
    wild.comp = 0.7f; wild.depth = 1; wild.speed = 0.8f; wild.wave = 2; wild.bend = true;
    wild.bClock = 0.8f; wild.bWow = 1; wild.bFlutter = 1; wild.bExpand = 1; wild.bFilt = 0.7f; wild.bSag = 0.6f;
    e.set(wild);
    auto fz = run(e, wild, noise, 32);
    CHECK(finite(fz) && peak(fz) < 1.05f, "fuzz peak %.3f", peak(fz));

    auto t0 = std::chrono::steady_clock::now();
    e.prepare(48000); e.set(s); e.reset();
    std::vector<float> blk(128, 0.2f);
    for (int i = 0; i < 800; ++i) e.process(blk.data(), blk.data(), blk.data(), blk.data(), 128);
    const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    const double audioMs = 800 * 128 / 48.0;
    std::printf("CPU %.2f %% of one core at 48 kHz\n", 100.0 * ms / audioMs);

    if (fails) { std::printf("%d FAIL\n", fails); return 1; }
    std::printf("ALL PASS\n");
    return 0;
}
