@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw iptvplayer.pyw & exit /b)
where pyw >nul 2>nul && (start "" pyw iptvplayer.pyw & exit /b)
echo Python nao encontrado. Vou instalar o Python pelo winget (confirme se o Windows pedir permissao)...
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
echo.
echo Quando terminar, feche esta janela e abra "Iniciar KGG Iptv.bat" novamente.
pause
