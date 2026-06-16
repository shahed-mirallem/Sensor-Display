@echo off
echo Building SensorDisplay.exe...
pyinstaller --onefile --windowed --name SensorDisplay main.py
echo.
echo Done! Find SensorDisplay.exe in the dist\ folder.
echo Copy your media\ folder next to the .exe before running.
pause
