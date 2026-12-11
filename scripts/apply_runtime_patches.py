#!/usr/bin/env python3
"""Apply PS2Recomp-Port's runtime additions to a PS2Recomp checkout.

  python3 scripts/apply_runtime_patches.py [--repo third_party/PS2Recomp] [--check]

Idempotent: each edit is keyed by a marker comment and skipped if present.
Fails loudly when an anchor is missing, so an upstream change cannot be
patched silently in the wrong place. Never touches headers or generated code.
"""
import argparse
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARK = "PS2X-PORT"

EDITS = [
    # (file, anchor, text inserted BEFORE the anchor, marker)
    (
        "ps2xRuntime/src/lib/ps2_pad.cpp",
        "    data[2] = static_cast<uint8_t>(btns & 0xFF);",
        "#if defined(__ANDROID__)\n"
        "    ps2x_touch_apply(btns, data); // PS2X-PORT touch\n"
        "#endif\n",
        "PS2X-PORT touch",
    ),
    (
        "ps2xRuntime/src/lib/ps2_pad.cpp",
        "bool PSPadBackend::readState(",
        "#if defined(__ANDROID__)\n"
        "void ps2x_touch_apply(uint16_t &btns, uint8_t *data); // PS2X-PORT decl\n"
        "#endif\n\n",
        "PS2X-PORT decl",
    ),
    (
        "ps2xRuntime/src/lib/ps2_runtime.cpp",
        "        EndDrawing();\n\n        if (WindowShouldClose())",
        "#if defined(__ANDROID__)\n"
        "        ps2x_touch_draw(); // PS2X-PORT overlay\n"
        "#endif\n",
        "PS2X-PORT overlay",
    ),
    (
        "ps2xRuntime/src/lib/ps2_runtime.cpp",
        "        SetConfigFlags(FLAG_WINDOW_RESIZABLE);",
        "#if defined(__ANDROID__)\n"
        "        // PS2X-PORT fullscreen: a logical 640x448 window is letterboxed by raylib on\n"
        "        // Android and drew into the top part of the emulator display; use the real\n"
        "        // display size and let run() fit the PS2 frame, as on desktop.\n"
        "        InitWindow(0, 0, title);\n"
        "#else\n",
        "PS2X-PORT fullscreen",
    ),
    (
        "ps2xRuntime/src/lib/ps2_runtime.cpp",
        "        InitAudioDevice();",
        "#endif // PS2X-PORT fullscreen-end\n",
        "PS2X-PORT fullscreen-end",
    ),
    (
        "ps2xRuntime/src/main.cpp",
        "        std::filesystem::path pathObj = getExecutablePath(argc, argv);",
        "        std::filesystem::path pathObj = ps2x_boot::resolve(argc, argv); // PS2X-PORT boot\n"
        "#if 0\n",
        "PS2X-PORT boot",
    ),
    (
        "ps2xRuntime/src/main.cpp",
        "        std::string filePathStr = pathObj.string();",
        "#endif // PS2X-PORT boot-end\n",
        "PS2X-PORT boot-end",
    ),
    (
        "ps2xRuntime/src/main.cpp",
        "int main(int argc, char *argv[])",
        '#include "ps2x_boot.h" // PS2X-PORT include\n\n',
        "PS2X-PORT include",
    ),
    (
        "ps2xRuntime/CMakeLists.txt",
        "    target_sources(ps2EntryRunner PRIVATE src/lib/ps2_android_runtime.cpp)",
        "    target_include_directories(ps2EntryRunner PRIVATE ${ANDROID_NDK}/sources/android/native_app_glue) # PS2X-PORT glue\n"
        "    target_link_libraries(ps2EntryRunner PRIVATE android)\n",
        "PS2X-PORT glue",
    ),
    (
        "ps2xRuntime/src/lib/ps2_runtime.cpp",
        "bool PS2Runtime::loadELF(const std::string &elfPath)",
        "#if defined(__ANDROID__)\n"
        "void ps2x_touch_draw(); // PS2X-PORT decl\n"
        "#endif\n\n",
        "PS2X-PORT decl",
    ),
]

COPIES = [
    ("runtime/ps2_android_runtime.cpp", "ps2xRuntime/src/lib/ps2_android_runtime.cpp"),
    ("runtime/ps2x_boot.h", "ps2xRuntime/src/ps2x_boot.h"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(ROOT / "third_party" / "PS2Recomp"))
    ap.add_argument("--check", action="store_true", help="only report, change nothing")
    a = ap.parse_args()
    repo = pathlib.Path(a.repo)
    ok = True

    for rel, anchor, text, marker in EDITS:
        p = repo / rel
        src = p.read_text(encoding="utf-8")
        if marker in src:
            print(f"ok      {rel}: {marker} already applied")
            continue
        n = src.count(anchor)
        if n != 1:
            print(f"ERROR   {rel}: anchor found {n} times: {anchor.splitlines()[0]!r}")
            ok = False
            continue
        if a.check:
            print(f"pending {rel}: {marker}")
            continue
        p.write_text(src.replace(anchor, text + anchor, 1), encoding="utf-8")
        print(f"patched {rel}: {marker}")

    for src_rel, dst_rel in COPIES:
        s, d = ROOT / src_rel, repo / dst_rel
        same = d.exists() and d.read_bytes() == s.read_bytes()
        if same:
            print(f"ok      {dst_rel}: up to date")
        elif a.check:
            print(f"pending {dst_rel}")
        else:
            shutil.copyfile(s, d)
            print(f"copied  {src_rel} -> {dst_rel}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
