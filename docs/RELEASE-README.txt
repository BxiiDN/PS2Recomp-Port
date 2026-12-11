PS2Recomp-Port - Windows x64 (build uji Fase 0)
================================================

Ini BUKAN game. Isinya:
  ps2EntryRunner.exe   runtime PS2Recomp yang sudah dikompilasi bersama program uji (fixture)
  game\                program uji open-source (SLUS_999.99 + SYSTEM.CNF), BUKAN data game
  tools\               ps2_recomp.exe dan ps2_analyzer.exe (untuk Fase 1-3)
  *.dll                FFmpeg (video MPEG game)

Cara coba: klik dua kali ps2EntryRunner.exe (atau play.bat).
Program uji tidak menggambar apa pun: jendelanya hitam, dan hasilnya ditulis di jendela
konsol: "PS2 printf: PS2X_FIXTURE_OK" berarti recompile + runtime bekerja di PC ini.
Kalau folder game\ kosong, akan muncul layar yang menjelaskan di mana file harus diletakkan.

Untuk game sungguhan, runner harus dibangun ulang dari kode hasil recompile game itu
(lihat docs/PHASES.md di repo). Runner ini hanya bisa menjalankan program uji ini.
