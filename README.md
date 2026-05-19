# BeatVault Responsive Build

This version fixes the layout for different screen sizes and removes the Storage meter from the left pane while keeping the Backup / Export button.

## Run from source
```bat
python -m pip install -r requirements.txt
python main.py
```

## Build Windows app folder
```bat
build_windows.bat
```

After building, copy this full folder to another PC:
```text
dist\BeatVault
```

## Build single EXE
```bat
build_onefile_windows.bat
```

The app uses Windows WASAPI loopback/system-audio capture through the soundcard package.
