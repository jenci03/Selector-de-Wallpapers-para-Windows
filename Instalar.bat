@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo   Instalando Selector de Fondos de Pantalla
echo ================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo No se encontro Python instalado en esta PC.
    echo.
    echo 1. Ve a https://www.python.org/downloads/
    echo 2. Descarga e instala Python.
    echo 3. IMPORTANTE: marca la casilla "Add python.exe to PATH".
    echo 4. Vuelve a ejecutar este archivo ^(Instalar.bat^).
    echo.
    pause
    exit /b 1
)

echo Instalando dependencias de Python...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Hubo un problema instalando las dependencias. Revisa el mensaje de arriba.
    pause
    exit /b 1
)

python -m pip install pyinstaller >nul

echo.
echo Compilando la aplicacion como .exe independiente...
echo ^(esto puede tardar 1-2 minutos, por favor espera^)
pyinstaller --noconsole --onefile --name "SelectorDeFondos" main.py >nul 2>build_log.txt

if not exist "dist\SelectorDeFondos.exe" (
    echo.
    echo Algo fallo al compilar. Revisa build_log.txt para mas detalles.
    pause
    exit /b 1
)

set "INSTALL_DIR=%LOCALAPPDATA%\SelectorDeFondos"
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
copy /y "dist\SelectorDeFondos.exe" "%INSTALL_DIR%\SelectorDeFondos.exe" >nul

echo Creando acceso directo en el Escritorio...
powershell -NoProfile -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%USERPROFILE%\Desktop\Selector de Fondos.lnk'); $s.TargetPath='%INSTALL_DIR%\SelectorDeFondos.exe'; $s.WorkingDirectory='%INSTALL_DIR%'; $s.Description='Selector de fondos de pantalla (Ctrl+Alt+W)'; $s.Save()"

echo Activando inicio automatico con Windows...
powershell -NoProfile -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\SelectorDeFondos.lnk'); $s.TargetPath='%INSTALL_DIR%\SelectorDeFondos.exe'; $s.WorkingDirectory='%INSTALL_DIR%'; $s.Save()"

echo.
echo ================================================
echo   LISTO
echo   - El programa quedo instalado en:
echo     %INSTALL_DIR%
echo   - Se creo un acceso directo en el Escritorio
echo   - Arrancara solo cada vez que enciendas la PC
echo   - Presiona Ctrl+Alt+W para abrir el selector
echo ================================================
echo.
echo Abriendo la app ahora...
start "" "%INSTALL_DIR%\SelectorDeFondos.exe"
echo.
pause
