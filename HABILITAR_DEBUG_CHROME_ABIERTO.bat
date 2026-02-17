@echo off
echo ========================================================
echo   CERRANDO CHROME PARA HABILITAR MODO DEBUG
echo ========================================================
echo.
echo Guardando trabajo...
timeout /t 2 >nul

taskkill /F /IM chrome.exe /T >nul 2>&1

echo.
echo Iniciando Chrome en puerto 9222...
echo Por favor, haz login en la pagina de la DIAN en la ventana que se abrira.
echo.

start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%LOCALAPPDATA%\Google\Chrome\User Data"

echo Listo. Ya puedes ejecutar el script de Python.
pause