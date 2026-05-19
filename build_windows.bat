@echo off
setlocal
cd /d "%~dp0"

echo =========================================
echo BeatVault Windows Build
echo =========================================
echo Working folder: %CD%
echo.

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set PY=py
) else (
    set PY=python
)

echo Using Python:
echo Python 3.11 is recommended for best PyInstaller/librosa compatibility.
%PY% --version
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Python was not found.
    pause
    exit /b 1
)

echo.
echo Installing requirements...
%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt
%PY% -m pip install --upgrade pyinstaller pyinstaller-hooks-contrib

echo.
echo Cleaning old folders...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo.
echo Building BeatVault. This can take several minutes because librosa/scipy are included.
echo A full log will be saved to build_log.txt
echo.

%PY% -m PyInstaller BeatVault.spec --noconfirm --clean > build_log.txt 2>&1

echo.
if exist dist\BeatVault.exe (
    echo SUCCESS: EXE created at:
    echo %CD%\dist\BeatVault.exe
    echo.
    pause
    exit /b 0
)

echo ERROR: dist\BeatVault.exe was not created.
echo.
echo Last 80 lines of build_log.txt:
powershell -NoProfile -Command "Get-Content build_log.txt -Tail 80"
echo.
echo Try running build_debug_console.bat next. It builds a console version that shows runtime errors.
echo.
pause
exit /b 1
