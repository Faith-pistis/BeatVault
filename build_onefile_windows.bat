@echo off
setlocal
cd /d "%~dp0"
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --icon=assets\beatvault.ico --name BeatVault main.py --clean --noconfirm
echo.
echo Build finished. Your EXE is: dist\BeatVault.exe
pause
