#!/usr/bin/env python3
"""Bind open-source ps2sdk function names to PS2Recomp's Sony-SDK runtime handlers.

  python3 scripts/bind_sdk_aliases.py <elf> <toml> [--call-list ps2_call_list.h]

Homebrew built with ps2sdk names some library calls without the Sony "sce" prefix
(SifInitIopHeap vs sceSifInitIopHeap). When the ELF has a symbol table, a symbol X
that has no runtime handler but whose "sce"+X does is added to [general] stubs as
"sceX@0xADDR". Stripped retail ELFs have no symbols, so this is a no-op for them.
"""
import argparse
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def elf_functions(path):
    d = pathlib.Path(path).read_bytes()
    if d[:4] != b"\x7fELF" or d[4] != 1:
        return {}
    shoff, = struct.unpack_from("<I", d, 0x20)
    shentsize, shnum = struct.unpack_from("<HH", d, 0x2E)
    secs = [struct.unpack_from("<IIIIIIIIII", d, shoff + i * shentsize) for i in range(shnum)]
    out = {}
    for s in secs:
        if s[1] != 2:  # SHT_SYMTAB
            continue
        strtab = secs[s[6]]
        for off in range(s[4], s[4] + s[5], 16):
            name_off, value, size, info, other, shndx = struct.unpack_from("<IIIBBH", d, off)
            if info & 0xF != 2 or not value:  # STT_FUNC
                continue
            start = strtab[4] + name_off
            name = d[start:d.index(b"\0", start)].decode("ascii", "replace")
            out.setdefault(name, value)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("toml")
    ap.add_argument("--call-list", default=str(ROOT / "third_party/PS2Recomp/ps2xRuntime/include/ps2_call_list.h"))
    a = ap.parse_args()

    handlers = set(re.findall(r"X\(([A-Za-z_][A-Za-z0-9_]*)\)", pathlib.Path(a.call_list).read_text()))
    funcs = elf_functions(a.elf)
    toml = pathlib.Path(a.toml).read_text(encoding="utf-8")
    m = re.search(r"^stubs\s*=\s*\[(.*?)\]", toml, re.S | re.M)
    if not m:
        print("bind_sdk_aliases: no stubs list in the TOML; nothing done")
        return 0
    existing = m.group(1)
    adds = []
    for name, addr in sorted(funcs.items(), key=lambda kv: kv[1]):
        sce = "sce" + name
        if name in handlers or sce not in handlers:
            continue
        if re.search(r"@0x0*%x\b" % addr, existing, re.I):
            continue
        adds.append('  "%s@0x%08X",  # ps2sdk %s' % (sce, addr, name))
    if not adds:
        print("bind_sdk_aliases: no ps2sdk aliases needed")
        return 0
    body = existing.rstrip()
    if body and not body.endswith(","):
        body += ","
    new = "stubs = [" + body + "\n" + "\n".join(adds) + "\n]"
    pathlib.Path(a.toml).write_text(toml[:m.start()] + new + toml[m.end():], encoding="utf-8")
    print("bind_sdk_aliases: added %d binding(s)" % len(adds))
    for line in adds:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
