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

%PY% -m PyInstaller BeatVault_Debug.spec --noconfirm --clean > build_debug_log.txt 2>&1

if exist dist\BeatVault_Debug.exe (
    echo SUCCESS: Debug EXE created:
    echo %CD%\dist\BeatVault_Debug.exe
    echo Run it from Command Prompt to see errors:
    echo dist\BeatVault_Debug.exe
) else (
    echo ERROR: Debug build failed. Last 80 lines:
    powershell -NoProfile -Command "Get-Content build_debug_log.txt -Tail 80"
)

pause
