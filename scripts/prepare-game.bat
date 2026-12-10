@echo off
rem Drag your own disc dump (.cue, .bin or .iso) onto this file.
setlocal
if "%~1"=="" (
  echo Seret file .cue / .bin / .iso hasil dump disc milikmu ke file ini.
  pause
  exit /b 2
)
echo Image ini harus hasil dump sendiri dari disc PS2 milikmu.
set /p OK=Ketik YA untuk lanjut: 
if /I not "%OK%"=="YA" exit /b 1
py -3 "%~dp0prepare_game.py" "%~1" || python "%~dp0prepare_game.py" "%~1"
pause
