@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Desinstalar KGG Iptv
set "DEST=%LOCALAPPDATA%\Programs\KGGIptv"
echo Isto vai remover o programa KGG Iptv deste computador.
choice /c SN /n /m "Continuar? (S/N): "
if errorlevel 2 exit /b 0
curl -s -X POST -d "{}" http://127.0.0.1:17845/api/quit >nul 2>nul
timeout /t 2 /nobreak >nul
del /q "%USERPROFILE%\Desktop\KGG Iptv.lnk" >nul 2>nul
del /q "%OneDrive%\Desktop\KGG Iptv.lnk" >nul 2>nul
del /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\KGG Iptv.lnk" >nul 2>nul
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\KGGIptv" /f >nul 2>nul
echo.
echo Suas playlists, favoritos, "vistos" e senha ficam guardados em:
echo   %APPDATA%\KGGIptv
choice /c SN /n /m "Apagar tambem esses dados? (S/N): "
if not errorlevel 2 rmdir /s /q "%APPDATA%\KGGIptv" >nul 2>nul
echo.
echo Removendo o programa...
rem a pasta de instalacao e apagada por um comando separado, pois este arquivo esta dentro dela
start "" /min cmd /c timeout /t 2 /nobreak ^>nul ^& rmdir /s /q "%DEST%"
echo Pronto. KGG Iptv desinstalado.
timeout /t 3 >nul
exit /b 0
