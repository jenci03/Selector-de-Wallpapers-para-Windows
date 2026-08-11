@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo   Instalando Selector de Fondos (version simple)
echo ================================================
echo.

if not exist "SelectorDeFondos.exe" (
    echo No se encontro "SelectorDeFondos.exe" en esta carpeta.
    echo.
    echo Este instalador espera que copies estos 2 archivos juntos
    echo en la misma carpeta:
    echo   - SelectorDeFondos.exe
    echo   - Instalar_en_otra_PC.bat  ^(este archivo^)
    echo.
    pause
    exit /b 1
)

set "INSTALL_DIR=%LOCALAPPDATA%\SelectorDeFondos"
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
copy /y "SelectorDeFondos.exe" "%INSTALL_DIR%\SelectorDeFondos.exe" >nul

echo Creando acceso directo en el Escritorio...
powershell -NoProfile -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%USERPROFILE%\Desktop\Selector de Fondos.lnk'); $s.TargetPath='%INSTALL_DIR%\SelectorDeFondos.exe'; $s.WorkingDirectory='%INSTALL_DIR%'; $s.Description='Selector de fondos de pantalla (Ctrl+Alt+W)'; $s.Save()"

echo Activando inicio automatico con Windows...
powershell -NoProfile -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\SelectorDeFondos.lnk'); $s.TargetPath='%INSTALL_DIR%\SelectorDeFondos.exe'; $s.WorkingDirectory='%INSTALL_DIR%'; $s.Save()"

echo.
echo ================================================
echo   LISTO
echo   - Ya aparece "Selector de Fondos" en el Escritorio
echo   - Se abrira solo cada vez que se encienda la PC
echo   - Para usarlo: Ctrl + Alt + W
echo ================================================
echo.
start "" "%INSTALL_DIR%\SelectorDeFondos.exe"
pause
