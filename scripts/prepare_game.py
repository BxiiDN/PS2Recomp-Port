#!/usr/bin/env python3
"""Prepare a PS2 game workspace from YOUR OWN disc dump (BIN/CUE or ISO).

  python scripts/prepare_game.py <image.cue | image.bin | image.iso> [--workspace DIR] [--title NAME]

What it does, using console-skill's console-reverse tools (tools/console-skill):
  1. resolves a .cue to its .bin and checks the track mode (MODE1/2048, MODE2/2352, MODE1/2352)
  2. iso.py info   -> is the dump complete?
  3. iso.py boot   -> SYSTEM.CNF, boot ELF, serial, region
  4. iso.py extract-> <workspace>/console/disc   (the runtime's cdrom0: root)
  5. elf.py info   -> segments, CRC-32, PCSX2 CRC, IRX modules
  6. state.py init -> <workspace>/console/STATE.md (+ a .gitignore that keeps game data out of git)

The workspace is created OUTSIDE this repository (default: ~/PS2Port/<serial>) and the
disc image is only read, never copied into the repo. Use only a dump you made yourself
from a disc you own (e.g. ImgBurn "Create image file from disc").
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / "tools" / "console-skill" / "console-reverse"
DOWNLOAD_MARKERS = {"readme.html", "readme.htm", "readme.txt.url"}


def run(script, *args, json_out=False, check=True):
    cmd = [sys.executable, "-I", str(SKILL / script), *map(str, args)]
    if json_out:
        cmd.append("--json")
    p = subprocess.run(cmd, capture_output=True, text=True)
    if not json_out:
        sys.stdout.write(p.stdout)
        sys.stderr.write(p.stderr)
    if check and p.returncode != 0:
        if json_out:
            sys.stderr.write(p.stdout + p.stderr)
        sys.exit(f"stopped: {script} {args[0]} exited {p.returncode}")
    return json.loads(p.stdout) if json_out and p.stdout.strip() else p


def resolve_image(path: pathlib.Path) -> pathlib.Path:
    if path.suffix.lower() != ".cue":
        return path
    files, modes = [], []
    for line in path.read_text(errors="replace").splitlines():
        t = line.strip()
        if t.upper().startswith("FILE"):
            name = t[t.find('"') + 1:t.rfind('"')] if '"' in t else t.split()[1]
            files.append(path.parent / name)
        elif t.upper().startswith("TRACK"):
            modes.append(t.split()[-1].upper())
    if len(files) != 1:
        sys.exit(f"stopped: {path.name} lists {len(files)} files; PS2 DVD dumps have one data track")
    if not modes or modes[0] not in ("MODE1/2048", "MODE2/2352", "MODE1/2352"):
        sys.exit(f"stopped: first track mode {modes[:1]} is not a PS2 data track")
    if len(modes) > 1:
        print(f"note: {len(modes)} tracks in the cue; only the data track (1) is used")
    print(f"cue: {files[0].name} ({modes[0]})")
    return files[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--workspace")
    ap.add_argument("--title", default="")
    a = ap.parse_args()

    if not SKILL.is_dir():
        sys.exit("stopped: tools/console-skill is missing (git submodule update --init)")
    src = pathlib.Path(a.image).expanduser().resolve()
    if not src.is_file():
        sys.exit(f"stopped: no such file: {src}")
    siblings = {p.name.lower() for p in src.parent.iterdir()}
    if siblings & DOWNLOAD_MARKERS or any(n.endswith((".nfo", ".url")) for n in siblings):
        sys.exit("stopped: this folder looks like a downloaded package (readme/nfo/url next to the image). "
                 "Use an image you dumped yourself from your own disc.")
    image = resolve_image(src)
    if not image.is_file():
        sys.exit(f"stopped: image not found: {image}")

    print("== dump check")
    info = run("iso.py", "info", image, json_out=True, check=False)
    print(f"volume {info.get('volume_id')!r} layout {info.get('layout')} "
          f"{info.get('image_bytes')} of {info.get('expected_bytes')} bytes")
    if not info.get("complete"):
        sys.exit("stopped: the image is smaller than its volume (incomplete dump); dump the disc again")

    print("== SYSTEM.CNF")
    boot = run("iso.py", "boot", image, json_out=True)
    serial = boot.get("serial") or pathlib.Path(boot["elf"]).name
    print(f"boot ELF {boot['elf']}  serial {serial}  region {boot.get('region')}  vmode {boot.get('vmode')}")

    ws = pathlib.Path(a.workspace).expanduser().resolve() if a.workspace else \
        pathlib.Path.home() / "PS2Port" / serial.replace(" ", "_")
    if ROOT == ws or ROOT in ws.parents:
        sys.exit(f"stopped: the workspace {ws} is inside the source repo; game data must stay outside it")
    (ws / "console").mkdir(parents=True, exist_ok=True)

    print(f"== extract to {ws / 'console' / 'disc'}")
    run("iso.py", "extract", image, "--out", ws / "console" / "disc")
    elf = ws / "console" / "disc" / pathlib.Path(boot["elf"]).name
    print("== boot ELF")
    run("elf.py", "info", elf)

    print("== STATE.md")
    args = ["init", "--workspace", ws, "--serial", serial, "--ps2recomp", ROOT / "third_party" / "PS2Recomp"]
    if a.title:
        args += ["--game", a.title]
    run("state.py", *args, check=False)
    run("state.py", "set", "disc_image", str(image), "--workspace", ws, check=False)
    print(f"\nworkspace ready: {ws}\nnext: Ghidra export (docs/PHASES.md, phase 2), then scripts/recompile.sh")


if __name__ == "__main__":
    main()
