// PS2X on-screen touch controller for Android builds of ps2EntryRunner.
//
// Replaces PS2Recomp's ps2xRuntime/src/lib/ps2_android_runtime.cpp (upstream: a TODO).
// Applied by scripts/apply_runtime_patches.py, which also adds two calls:
//   ps2x_touch_draw()  from PS2Runtime::run(), just before EndDrawing() (render thread)
//   ps2x_touch_apply() from PSPadBackend::readState() (game thread)
// Touch state is sampled on the render thread and handed to the game thread
// through atomics, so the game thread never touches raylib's input state.
//
// The overlay hides itself while a gamepad (e.g. Bluetooth) is connected, and
// fades after a few seconds without touches. MIT licensed, part of PS2Recomp-Port.
#if defined(__ANDROID__)

#include "raylib.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstddef>
#include <cstdio>

namespace
{
    // DualShock 2 button bits (same values as ps2_pad.cpp, active-high here).
    constexpr uint16_t B_SELECT = 0x0001, B_L3 = 0x0002, B_R3 = 0x0004, B_START = 0x0008;
    constexpr uint16_t B_UP = 0x0010, B_RIGHT = 0x0020, B_DOWN = 0x0040, B_LEFT = 0x0080;
    constexpr uint16_t B_L2 = 0x0100, B_R2 = 0x0200, B_L1 = 0x0400, B_R1 = 0x0800;
    constexpr uint16_t B_TRIANGLE = 0x1000, B_CIRCLE = 0x2000, B_CROSS = 0x4000, B_SQUARE = 0x8000;

    struct Button
    {
        uint16_t bit;
        float x, y, r; // x,y: fraction of width/height; r: fraction of the short side
        const char *label;
    };

    struct Stick
    {
        float x, y, r;
        bool right;
    };

    // Landscape layout tuned for an 11" 16:10 tablet (Xiaomi Pad 6), works on phones too.
    constexpr Button kButtons[] = {
        {B_TRIANGLE, 0.885f, 0.50f, 0.055f, "/\\"},
        {B_CROSS, 0.885f, 0.78f, 0.055f, "X"},
        {B_SQUARE, 0.815f, 0.64f, 0.055f, "[]"},
        {B_CIRCLE, 0.955f, 0.64f, 0.055f, "O"},
        {B_UP, 0.115f, 0.34f, 0.045f, "^"},
        {B_DOWN, 0.115f, 0.54f, 0.045f, "v"},
        {B_LEFT, 0.060f, 0.44f, 0.045f, "<"},
        {B_RIGHT, 0.170f, 0.44f, 0.045f, ">"},
        {B_L1, 0.060f, 0.10f, 0.050f, "L1"},
        {B_L2, 0.160f, 0.10f, 0.050f, "L2"},
        {B_R2, 0.840f, 0.10f, 0.050f, "R2"},
        {B_R1, 0.940f, 0.10f, 0.050f, "R1"},
        {B_SELECT, 0.440f, 0.93f, 0.040f, "SEL"},
        {B_START, 0.560f, 0.93f, 0.040f, "STA"},
        {B_L3, 0.255f, 0.93f, 0.035f, "L3"},
        {B_R3, 0.745f, 0.93f, 0.035f, "R3"},
    };
    constexpr Stick kSticks[] = {
        {0.135f, 0.78f, 0.110f, false},
        {0.700f, 0.80f, 0.085f, true},
    };

    std::atomic<uint16_t> g_buttons{0};
    std::atomic<uint32_t> g_sticks{0x80808080u}; // RX, RY, LX, LY packed (DS2 report order 4..7)
    std::atomic<bool> g_active{false};
    double g_lastTouch = -100.0;

    struct Geometry
    {
        float w, h, s;
    };

    Geometry geometry()
    {
        const float w = static_cast<float>(GetScreenWidth());
        const float h = static_cast<float>(GetScreenHeight());
        return {w, h, std::min(w, h)};
    }

    uint8_t axisByte(float v)
    {
        v = std::clamp(v, -1.0f, 1.0f);
        return static_cast<uint8_t>(std::lround(128.0f + v * 127.0f));
    }

    void sample(const Geometry &g, uint16_t &buttons, float stickXY[2][2], bool stickHeld[2])
    {
        buttons = 0;
        stickXY[0][0] = stickXY[0][1] = stickXY[1][0] = stickXY[1][1] = 0.0f;
        stickHeld[0] = stickHeld[1] = false;

        const int count = GetTouchPointCount();
        for (int i = 0; i < count; ++i)
        {
            const Vector2 p = GetTouchPosition(i);
            bool used = false;
            for (int s = 0; s < 2 && !used; ++s)
            {
                const Stick &st = kSticks[s];
                const float cx = st.x * g.w, cy = st.y * g.h, r = st.r * g.s;
                const float dx = p.x - cx, dy = p.y - cy;
                if (dx * dx + dy * dy <= (1.5f * r) * (1.5f * r))
                {
                    stickXY[s][0] = std::clamp(dx / r, -1.0f, 1.0f);
                    stickXY[s][1] = std::clamp(dy / r, -1.0f, 1.0f);
                    stickHeld[s] = true;
                    used = true;
                }
            }
            for (const Button &b : kButtons)
            {
                if (used)
                    break;
                const float dx = p.x - b.x * g.w, dy = p.y - b.y * g.h, r = b.r * g.s * 1.25f;
                if (dx * dx + dy * dy <= r * r)
                {
                    buttons |= b.bit;
                    used = true;
                }
            }
        }
    }
}

// Render thread: sample touches, publish state, draw the overlay.
void ps2x_touch_draw()
{
    const Geometry g = geometry();
    if (g.w <= 0.0f || g.h <= 0.0f)
        return;

    uint16_t buttons = 0;
    float st[2][2];
    bool held[2];
    sample(g, buttons, st, held);

    const uint32_t packed =
        (static_cast<uint32_t>(axisByte(st[1][0]))) |
        (static_cast<uint32_t>(axisByte(st[1][1])) << 8) |
        (static_cast<uint32_t>(axisByte(st[0][0])) << 16) |
        (static_cast<uint32_t>(axisByte(st[0][1])) << 24);
    g_buttons.store(buttons, std::memory_order_relaxed);
    g_sticks.store(packed, std::memory_order_relaxed);
    g_active.store(buttons != 0 || held[0] || held[1], std::memory_order_release);

    const double now = GetTime();
    static bool s_started = false;
    if (!s_started)
    {
        g_lastTouch = now; // fully visible for the first seconds after start
        s_started = true;
    }
    if (GetTouchPointCount() > 0)
        g_lastTouch = now;

    // Hide only once a physical pad is actually used (some devices and the
    // emulator report a gamepad that nobody holds); a touch brings it back.
    static bool s_padInUse = false;
    if (IsGamepadAvailable(0))
    {
        const bool axis = std::fabs(GetGamepadAxisMovement(0, GAMEPAD_AXIS_LEFT_X)) > 0.5f ||
                          std::fabs(GetGamepadAxisMovement(0, GAMEPAD_AXIS_LEFT_Y)) > 0.5f;
        if (GetGamepadButtonPressed() != GAMEPAD_BUTTON_UNKNOWN || axis)
            s_padInUse = true;
    }
    if (GetTouchPointCount() > 0)
        s_padInUse = false;

    static int s_logged = 0;
    if (s_logged < 2)
    {
        std::printf("ps2x_touch: overlay %s (%dx%d, gamepad=%d)\n", s_padInUse ? "hidden" : "drawn",
                    static_cast<int>(g.w), static_cast<int>(g.h), IsGamepadAvailable(0) ? 1 : 0);
        std::fflush(stdout);
        ++s_logged;
    }
    if (s_padInUse)
        return; // a physical pad is in use: keep the screen clean

    // full opacity while touching, fade to a faint hint after 4 s idle
    const double idle = now - g_lastTouch;
    const float alpha = idle < 4.0 ? 1.0f : std::max(0.25f, 1.0f - static_cast<float>(idle - 4.0) * 0.5f);
    const Color fill = Fade(WHITE, 0.16f * alpha);
    const Color line = Fade(WHITE, 0.45f * alpha);
    const Color press = Fade(SKYBLUE, 0.45f * alpha);

    for (int s = 0; s < 2; ++s)
    {
        const Stick &k = kSticks[s];
        const Vector2 c{k.x * g.w, k.y * g.h};
        const float r = k.r * g.s;
        DrawCircleV(c, r, fill);
        DrawCircleLines(static_cast<int>(c.x), static_cast<int>(c.y), r, line);
        const Vector2 knob{c.x + st[s][0] * r * 0.7f, c.y + st[s][1] * r * 0.7f};
        DrawCircleV(knob, r * 0.42f, held[s] ? press : line);
    }
    for (const Button &b : kButtons)
    {
        const Vector2 c{b.x * g.w, b.y * g.h};
        const float r = b.r * g.s;
        DrawCircleV(c, r, (buttons & b.bit) ? press : fill);
        DrawCircleLines(static_cast<int>(c.x), static_cast<int>(c.y), r, line);
        const int fs = std::max(10, static_cast<int>(r * 0.8f));
        const int tw = MeasureText(b.label, fs);
        DrawText(b.label, static_cast<int>(c.x) - tw / 2, static_cast<int>(c.y) - fs / 2, fs, line);
    }
}

// Game thread: merge the published touch state into a DualShock 2 report.
// btns is ACTIVE-LOW (0 = pressed), as built by PSPadBackend::readState.
void ps2x_touch_apply(uint16_t &btns, uint8_t *data)
{
    if (!g_active.load(std::memory_order_acquire))
        return;
    btns &= static_cast<uint16_t>(~g_buttons.load(std::memory_order_relaxed));
    const uint32_t s = g_sticks.load(std::memory_order_relaxed);
    const uint8_t rx = s & 0xFF, ry = (s >> 8) & 0xFF, lx = (s >> 16) & 0xFF, ly = (s >> 24) & 0xFF;
    if (rx != 0x80 || ry != 0x80)
    {
        data[4] = rx;
        data[5] = ry;
    }
    if (lx != 0x80 || ly != 0x80)
    {
        data[6] = lx;
        data[7] = ly;
    }
}

#endif // __ANDROID__
