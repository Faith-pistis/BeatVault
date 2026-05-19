BeatVault Build Fix Package

Use this order:

1. Run:
   build_windows.bat

2. If dist is still empty, open:
   build_log.txt

3. Also try:
   build_windows_folder.bat

4. If it still fails, run:
   build_debug_console.bat

Why the old dist folder may have been empty:
- PyInstaller failed before creating the executable.
- librosa/scipy/numba hidden imports were missing.
- PyInstaller hooks were outdated.
- The build script hid the actual error.

This package saves build logs so the reason will be visible.
