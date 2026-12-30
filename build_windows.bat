@echo off
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PhotoOrganizer app.py
if errorlevel 1 (echo Build failed & pause & exit /b 1)
echo Done. See dist\PhotoOrganizer.exe
pause
