@echo off
echo Instalando PyInstaller si no esta presente...
python -m pip install --upgrade pyinstaller
echo.
echo Compilando L4D2_Autoexec_Config.exe...
python -m PyInstaller --noconfirm --onefile --windowed --icon app_icon.ico --add-data "app_icon.ico;." --name L4D2_Autoexec_Config main.py
echo.
echo Listo! El ejecutable esta en: dist\L4D2_Autoexec_Config.exe
pause
