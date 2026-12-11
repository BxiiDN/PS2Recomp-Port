**Build uji Fase 0. Ini bukan game.** Runner di rilis ini dikompilasi dari program uji open-source (fixture), jadi hanya bisa menjalankan program uji itu. Port game butuh dump dari disc milikmu sendiri dan build ulang (lihat `docs/PHASES.md`).

| File | Isi |
| --- | --- |
| `PS2Recomp-Port-windows-x64.zip` | `ps2EntryRunner.exe` + fixture di `game\` + `tools\ps2_recomp.exe`, `ps2_analyzer.exe`. Klik dua kali `ps2EntryRunner.exe` |
| `PS2Recomp-Port-android-fixture.apk` | APK arm64-v8a + x86_64 dengan fixture terpasang di dalamnya dan kontrol sentuh. Cukup instal lalu buka |
| `PS2Recomp-tools-linux-x64.tar.gz` | `ps2_recomp`, `ps2_analyzer` untuk Linux |

Yang akan terlihat: layar hitam (program uji tidak menggambar). Di Windows, jendela konsol menampilkan `PS2 printf: PS2X_FIXTURE_OK`. Di Android, kontrol sentuh tampil di atas layar hitam.

Diuji di CI sebelum rilis: Windows (Mesa llvmpipe, start tanpa argumen seperti klik dua kali), emulator Android 14 x86_64 (fixture + screenshot overlay sentuh), Linux. Belum diuji di perangkat ARM64 asli. Detail: `docs/STATUS.md`.
