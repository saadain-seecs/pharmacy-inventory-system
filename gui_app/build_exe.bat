@echo off
REM Builds PharmaCare.exe (a double-clickable Windows program) with PyInstaller.
REM Run this file on Windows, inside the gui_app folder.  The result is dist\PharmaCare.exe
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name PharmaCare --collect-all customtkinter main.py
echo.
echo Done. Your program is in the "dist" folder: dist\PharmaCare.exe
echo (The person who runs it still needs MySQL with the pharmacy database - see README_GUI.md.)
pause
