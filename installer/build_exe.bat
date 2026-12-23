@echo off
rem Builds Oh!Key for Windows into the "dist" folder (same steps as GitHub Actions - see build.py):
rem   x64\OhKey.exe or x86\OhKey.exe (same bitness as your Python), OhKey-Setup-vX.Y.exe (needs Inno Setup 6), and the update zips.
rem Needs Python on THIS computer only. Takes 1-3 minutes.
cd /d "%~dp0.."
echo Installing build tools...
python -m pip install --upgrade pyinstaller pystray pillow hidapi pyyaml || goto :fail
python build.py --copy-to-parent || goto :fail
echo.
echo Done. Give people OhKey-Setup (or OhKey.exe). The update files were copied to the folder above.
explorer "%~dp0..\dist"
pause
exit /b 0
:fail
echo.
echo Build failed - see the messages above.
pause
exit /b 1
