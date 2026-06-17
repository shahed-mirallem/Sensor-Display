@echo off
echo Cleaning old build...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q SensorDisplay.spec 2>nul

echo Building SensorDisplay.exe...
pyinstaller --onefile --windowed --name SensorDisplay ^
  --collect-all ffpyplayer ^
  --collect-all pygame ^
  --hidden-import ffpyplayer ^
  --hidden-import ffpyplayer.player ^
  --hidden-import ffpyplayer.tools ^
  --hidden-import ffpyplayer.pic ^
  --hidden-import serial ^
  main.py

echo.
echo Done! Find SensorDisplay.exe in the dist\ folder.
echo Copy your media\ folder next to the .exe before running.
pause
