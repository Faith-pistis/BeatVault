@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set PY=py
) else (
    set PY=python
)

%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt
%PY% -m pip install --upgrade pyinstaller pyinstaller-hooks-contrib

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist BeatVault_folder.spec del /q BeatVault_folder.spec

%PY% -m PyInstaller --noconfirm --clean --windowed --name BeatVault ^
  --collect-all PySide6 ^
  --collect-all sounddevice ^
  --collect-all soundcard ^
  --collect-all soundfile
  --add-data "assets;assets" ^
  main.py > build_folder_log.txt 2>&1

if exist dist\BeatVault\BeatVault.exe (
    echo SUCCESS: Folder build created:
    echo %CD%\dist\BeatVault\BeatVault.exe
) else (
    echo ERROR: Folder build failed. Last 80 lines:
    powershell -NoProfile -Command "Get-Content build_folder_log.txt -Tail 80"
)

pause
