#!/usr/bin/env bash
# Builds fixture.elf for the PS2 EE (R5900) with Debian/Ubuntu's mipsel cross GCC.
#   sudo apt-get install gcc-mipsel-linux-gnu
set -euo pipefail
cd "$(dirname "$0")"
CC=${CC:-mipsel-linux-gnu-gcc}
"$CC" -march=r5900 -mabi=32 -msoft-float -mno-abicalls -fno-pic -G0 \
  -O1 -g -ffreestanding -fno-builtin -nostdlib -static \
  -Wl,-T,fixture.ld -Wl,-e,_start -Wl,-z,max-page-size=16 -Wl,--build-id=none \
  -o fixture.elf fixture.c
echo "built $(pwd)/fixture.elf"
