# Status

Hanya hasil yang benar-benar dijalankan yang dicatat di sini. PS2Recomp dipin ke `ccc1655` (24 Nov 2026).

## Fase 0: toolchain dan runtime

| Item | Status | Bukti |
| --- | --- | --- |
| `ps2_analyzer`, `ps2_recomp` (Linux, GCC 13) | lulus | build lokal; dijalankan pada fixture |
| `ps2EntryRunner` (Linux, Ninja) | lulus | build lokal |
| Fixture freestanding → analyze → recompile → build → run | lulus | `PS2X_FIXTURE_OK`, fib20=6765, sort ok, 0 stub/syscall/missing function (console-tester `run.py`: PASS) |
| Input ISO dan BIN/CUE (MODE2/2352) | lulus | `prepare_game.py` pada disc uji sintetis; ELF hasil ekstrak identik byte-per-byte untuk kedua format |
| Overlay sentuh Android | terkompilasi (cek sintaks) | build Android di CI menentukan |
| Windows x64 MSVC, Android APK, emulator Android, Ghidra headless, fixture ps2sdk | menunggu CI | `.github/workflows/ci.yml` |
| Unit test upstream `ps2x_tests` dengan GCC | gagal di upstream | `code_generator_tests.cpp:1964` memakai `std::memcpy` tanpa `<cstring>`; di Linux CI test dimatikan, di Windows (MSVC) dijalankan |

## Belum dikerjakan / batasan yang diketahui

- **Akselerasi GPU untuk grafis game**: runtime PS2Recomp saat ini hanya punya backend GS berbasis CPU (`gs_cpu_backend`). Frame hasilnya ditampilkan lewat OpenGL/GLES (raylib), tapi rasterisasinya dilakukan CPU. Backend GS berbasis GPU belum ada di upstream maupun di sini.
- **Game Ultraman Nexus**: belum ada. Butuh dump dari disc milikmu sendiri; image yang tersedia sekarang tidak memenuhi syarat itu.
- Audio, save, dan kontrol diuji per game di Fase 5; fixture tidak memakai audio atau memory card.
