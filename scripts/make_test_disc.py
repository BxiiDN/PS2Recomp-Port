#!/usr/bin/env python3
"""Build synthetic PS2-style test discs from an open-source fixture ELF.

  python3 scripts/make_test_disc.py <fixture.elf> <outdir> [--serial SLUS_999.99]

Writes <outdir>/TESTDISC.iso (2048-byte sectors), TESTDISC.bin (raw 2352-byte
Mode 2 Form 1 sectors, EDC/ECC left zero) and TESTDISC.cue, each holding
SYSTEM.CNF + the ELF under a serial-style name. Used by CI to exercise the
BIN/CUE/ISO input path without any game data. Needs genisoimage or mkisofs.
"""
import argparse
import pathlib
import shutil
import subprocess
import sys
import tempfile

ap = argparse.ArgumentParser()
ap.add_argument("elf")
ap.add_argument("outdir")
ap.add_argument("--serial", default="SLUS_999.99")
a = ap.parse_args()

out = pathlib.Path(a.outdir)
out.mkdir(parents=True, exist_ok=True)
tool = shutil.which("genisoimage") or shutil.which("mkisofs")
if not tool:
    sys.exit("genisoimage/mkisofs not found")

with tempfile.TemporaryDirectory() as td:
    root = pathlib.Path(td)
    shutil.copyfile(a.elf, root / a.serial)
    (root / "SYSTEM.CNF").write_bytes(
        f"BOOT2 = cdrom0:\\{a.serial};1\r\nVER = 1.00\r\nVMODE = NTSC\r\n".encode())
    iso = out / "TESTDISC.iso"
    subprocess.run([tool, "-quiet", "-iso-level", "2", "-V", "PS2X_TEST", "-sysid", "PLAYSTATION",
                    "-o", str(iso), str(root)], check=True)

data = iso.read_bytes()
assert len(data) % 2048 == 0
sync = b"\x00" + b"\xff" * 10 + b"\x00"


def bcd(v):
    return ((v // 10) << 4) | (v % 10)


with open(out / "TESTDISC.bin", "wb") as f:
    for lba in range(len(data) // 2048):
        a150 = lba + 150
        m, s, fr = a150 // 4500, (a150 // 75) % 60, a150 % 75
        header = bytes([bcd(m), bcd(s), bcd(fr), 2])
        sub = b"\x00\x00\x08\x00" * 2
        f.write(sync + header + sub + data[lba * 2048:(lba + 1) * 2048] + b"\x00" * 280)
(out / "TESTDISC.cue").write_text('FILE "TESTDISC.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
print(f"wrote {out}/TESTDISC.iso .bin .cue ({len(data) // 2048} sectors)")
