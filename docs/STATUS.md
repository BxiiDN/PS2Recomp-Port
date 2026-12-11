# Status

Hanya hasil yang benar-benar dijalankan yang dicatat di sini. PS2Recomp dipin ke `ccc1655` (24 Nov 2026), console-skill ke `a508929`.

## Fase 0: toolchain dan runtime — selesai untuk fixture

CI hijau penuh pada run `48679104961` (11 Des 2026), semua job:

| Item | Hasil | Bukti |
| --- | --- | --- |
| Fixture freestanding R5900 (gcc `-march=r5900`) | dibangun | job `fixtures` |
| Fixture ps2sdk (image `ps2dev/ps2dev`) | dibangun | job `fixture-ps2sdk` |
| Input ISO dan BIN/CUE (MODE2/2352) | lulus | `prepare_game.py` pada disc uji sintetis; ELF hasil ekstrak dari keduanya identik |
| Linux x64: analyze → recompile → build → run | PASS | `PS2X_FIXTURE_OK`, fib20=6765; console-tester `run.py` |
| Linux x64: fixture ps2sdk (470 fungsi, 112 stub) | PASS | `PS2X_SDK_FIXTURE_OK`; butuh binding `SifInitIopHeap` → `sceSifInitIopHeap` (otomatis lewat `bind_sdk_aliases.py`) |
| Windows 11 x64 native (clang-cl + Ninja, STL MSVC) | PASS | `ps2EntryRunner.exe` menjalankan fixture di bawah Mesa llvmpipe; paket lolos `targets.py guard` |
| Unit test upstream `ps2x_tests` (Windows) | 522 lulus, 1 gagal | "VU0 macro mappings cover all S1/S2 enums" gagal di clang-cl; masalah upstream |
| Android APK (arm64-v8a + x86_64, NDK 28.2) | dibangun | job `android`, termasuk overlay sentuh |
| APK di emulator Android 14 (x86_64) | PASS | fixture ikut di dalam APK (tanpa adb push); logcat: `PS2X_FIXTURE_OK` 2 detik setelah start |
| Overlay sentuh Android | PASS (emulator) | dua screenshot: stik menyala lalu memudar, titik tanpa kontrol tidak berubah |
| Start tanpa argumen (klik dua kali) | PASS | Windows: `ps2EntryRunner.exe` menemukan `game\SYSTEM.CNF`; tanpa game muncul layar penjelasan, bukan langsung tertutup |
| Ghidra 12.2 + EmotionEngine Reloaded, headless | PASS | `ExportPS2Functions.java` → TOML + CSV (21 entri), lalu `ps2_recomp` sukses dengan TOML itu |

## Catatan teknis

- `cl.exe` tidak bisa mengompilasi upstream `ccc1655` (`__attribute__((flatten))` di `ps2_gs_memory.cpp`, C2988). Windows dibangun dengan clang-cl bawaan VS. Flag Release upstream (`ReleaseMode.cmake`) khusus cl.exe, jadi dipakai `RelWithDebInfo` dengan `-O2 -Ob2 -DNDEBUG`.
- Unit test upstream tidak terkompilasi di GCC (`code_generator_tests.cpp:1964`, `std::memcpy` tanpa `<cstring>`); di Linux test dimatikan.

## Belum diverifikasi / batasan

- **ARM64 di perangkat nyata**: library arm64-v8a sudah dibangun, tapi pengujian jalan dilakukan di emulator x86_64. Uji di Xiaomi Pad 6 belum dilakukan.
- **Overlay sentuh**: terlihat di emulator; belum diuji dengan jari di tablet asli.
- **Akselerasi GPU untuk grafis game**: runtime PS2Recomp hanya punya backend GS berbasis CPU (`gs_cpu_backend`). Frame ditampilkan lewat OpenGL/GLES (raylib), tapi rasterisasi GS dilakukan di CPU. Backend GS berbasis GPU belum ada di upstream maupun di sini.
- **Audio, memory card, IRX/IOP**: fixture tidak memakainya; diuji per game di Fase 5.
- **Ultraman Nexus**: belum ada port. Butuh dump dari disc milikmu sendiri.
