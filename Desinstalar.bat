@echo off
setlocal

echo ================================================
echo   Desinstalando Selector de Fondos
echo ================================================
echo.

del "%USERPROFILE%\Desktop\Selector de Fondos.lnk" 2>nul
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\SelectorDeFondos.lnk" 2>nul

set "INSTALL_DIR=%LOCALAPPDATA%\SelectorDeFondos"
if exist "%INSTALL_DIR%" rmdir /s /q "%INSTALL_DIR%"

echo.
echo Listo. Se quito el acceso directo, el inicio automatico y el programa.
echo ^(Tus fondos de pantalla en Imagenes\Wallpapers NO se borraron.^)
echo.
pause
