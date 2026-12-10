# Fase porting (ringkas, mengikuti console-reverse)

| Fase | Tujuan | Alat di repo ini |
| --- | --- | --- |
| 0 `PHASE_SETUP` | PS2Recomp terbangun | CI `linux`, `windows`, `android`; lokal: `scripts/setup-windows.ps1` |
| 1 `PHASE_EXTRACT` | disc + boot ELF | `scripts/prepare_game.py` (BIN/CUE/ISO) |
| 2 `PHASE_FUNCTION_MAP` | batas setiap fungsi | Ghidra + EmotionEngine Reloaded + `ExportPS2Functions.java` (`scripts/ghidra_export.sh`, atau GUI) |
| 3 `PHASE_RECOMPILE` | C++ dari ELF | `scripts/recompile.sh` |
| 4 `PHASE_BUILD_RUN` | program native yang boot | `cmake --build <build> --target ps2EntryRunner`, `/console-tester` |
| 5 `PHASE_IO_MENUS` | file, menu, input, audio, save | `/console-backend`, `/console-graphics`, `/console-sound`, `/console-controller`, `/console-saves` |

Aturan dari console-reverse yang berlaku untuk semua fase: jangan pernah clean build, jangan edit
kode hasil generate (`ps2xRuntime/src/runner/*.cpp`) atau header tanpa alasan kuat, perbaikan masuk
lewat TOML, runtime C++, atau game override. Tiga kali gagal pada masalah yang sama = berhenti dan
analisis ulang (Ghidra, PCSX2 A/B).

## Fase 2 di PC (GUI)

1. Jalankan `scripts/setup-windows.ps1` sekali (Ghidra 12.2 + EmotionEngine Reloaded).
2. Ghidra → File > Import → boot ELF dari `<workspace>/console/disc/`, bahasa `r5900:LE:32:default`.
3. Auto-analysis selesai → Script Manager → tambahkan folder `third_party/PS2Recomp/ps2xRecomp/tools/ghidra` → jalankan `ExportPS2Functions.java` → simpan TOML dan CSV di `<workspace>/console/`.

## Android

Runner Android tidak menerima argumen, jadi path ELF dimasukkan saat build:
`-Pps2xBootElf=/storage/emulated/0/Android/data/com.ps2x.runner/files/<ELF>`. Isi disc yang sudah
diekstrak disalin ke folder `files/` itu (lewat PC dengan kabel USB, atau `adb push`).
