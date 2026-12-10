# PS2Recomp-Port

Workspace untuk mem-port game PS2 **milikmu sendiri** menjadi program native Windows 11 x64 dan Android ARM64 dengan [PS2Recomp](https://github.com/ran-j/PS2Recomp) (static recompilation MIPS R5900 → C++). Ini bukan emulator, VM, atau streaming: kode game diterjemahkan ke C++ lalu dikompilasi untuk perangkatnya.

Repo ini **tidak berisi dan tidak boleh berisi data game**: tidak ada ISO, BIN/CUE, ELF, IRX, aset, atau C++ hasil recompile dari game komersial. Semua itu tetap di PC-mu, di luar repo (default `~/PS2Port/<serial>`).

## Isi

| Path | Isi |
| --- | --- |
| `third_party/PS2Recomp` | submodule PS2Recomp (GPL-3), dipin ke commit yang sudah diuji |
| `tools/console-skill` | submodule [console-skill](https://github.com/Jakeschincariol/console-skill) (11 skill: reverse, backend, graphics, controller, mod, levels, sound, physics, saves, anywhere, tester) |
| `fixtures/freestanding` | program homebrew R5900 buatan sendiri (MIT), dibangun dengan `gcc-mipsel-linux-gnu -march=r5900` |
| `fixtures/ps2sdk-hello` | homebrew dengan ps2sdk resmi (image Docker `ps2dev/ps2dev`) |
| `runtime/ps2_android_runtime.cpp` | kontrol layar sentuh Android (D-pad, 2 stik analog, ○ × □ △, L1/L2/R1/R2, L3/R3, START/SELECT); sembunyi otomatis saat gamepad Bluetooth tersambung |
| `scripts/prepare_game.py` + `prepare-game.bat` | input BIN/CUE/ISO lokal → cek dump, SYSTEM.CNF, boot ELF, serial, CRC → ekstrak ke workspace di luar repo + `console/STATE.md` |
| `scripts/recompile.sh` | ELF + TOML → `ps2_recomp` → salin C++ ke runtime |
| `scripts/apply_runtime_patches.py` | menerapkan tambahan runtime (overlay sentuh) secara idempoten |
| `scripts/ghidra_export.sh` | Ghidra headless + EmotionEngine Reloaded + `ExportPS2Functions.java` |
| `scripts/setup-windows.ps1` | opsional: pasang toolchain lokal di Windows 11 lewat winget |
| `.github/workflows/ci.yml` | build + uji Linux, Windows (MSVC), Android APK, uji di emulator Android, dan Ghidra |

## Alur per game (setelah kamu punya dump dari disc-mu)

1. Dump disc dengan ImgBurn → `.iso` (atau `.bin/.cue`).
2. Seret file-nya ke `scripts/prepare-game.bat` → workspace `~/PS2Port/<serial>` berisi `console/disc/` dan `console/STATE.md`.
3. Peta fungsi: Ghidra + EmotionEngine Reloaded → `ExportPS2Functions.java` (lihat `docs/PHASES.md`).
4. `scripts/recompile.sh <workspace>/console/disc/<ELF> <workspace>/console/work --toml <toml>`.
5. Build `ps2EntryRunner` (Windows) / `gradle assembleRelease -Pps2xBootElf=...` (Android).
6. Uji dan perbaiki dengan `/console-tester`, `/console-backend`, `/console-graphics`, dst. Catat di `console/STATE.md`.

Status pipeline yang sudah benar-benar diuji ada di [`docs/STATUS.md`](docs/STATUS.md).

PlayStation adalah merek dagang Sony Interactive Entertainment. Proyek ini tidak berafiliasi dengan Sony.
