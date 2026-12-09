@echo off
curl -s -X POST -d "{}" http://127.0.0.1:17845/api/quit >nul 2>nul
taskkill /f /im pythonw.exe >nul 2>nul
echo KGG Iptv encerrado.
timeout /t 2 >nul
