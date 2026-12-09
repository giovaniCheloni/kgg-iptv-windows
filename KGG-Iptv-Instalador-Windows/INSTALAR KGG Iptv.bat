@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Instalador do KGG Iptv
cd /d "%~dp0"

set "APPNAME=KGG Iptv"
set "DEST=%LOCALAPPDATA%\Programs\KGGIptv"
set "PYEXE="

echo ============================================================
echo    Instalador do KGG Iptv  (Windows)
echo ============================================================
echo.

if not exist "%~dp0app\iptvplayer.pyw" (
  echo ERRO: nao encontrei a pasta "app" ao lado deste instalador.
  echo Voce precisa EXTRAIR o arquivo .zip inteiro antes de instalar
  echo ^(botao direito no .zip ^> Extrair tudo^) e abrir o instalador de dentro da pasta extraida.
  echo.
  pause & exit /b 1
)

echo [1/5] Procurando o Python no seu computador...
call :achar_python
if defined PYEXE goto :python_ok

echo       Python nao encontrado. Vou instalar pelo Windows ^(winget^).
echo       Se o Windows pedir permissao, clique em SIM.
where winget >nul 2>nul
if errorlevel 1 goto :sem_winget
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
call :achar_python
if defined PYEXE goto :python_ok

:sem_winget
echo.
echo Nao consegui instalar o Python automaticamente.
echo Abra https://www.python.org/downloads/ , baixe o Python 3.12 ou mais novo,
echo e na instalacao MARQUE a caixa "Add python.exe to PATH". Depois rode este instalador de novo.
echo.
pause & exit /b 1

:python_ok
set "PYW=%PYEXE:python.exe=pythonw.exe%"
if not exist "%PYW%" set "PYW=%PYEXE%"
echo       Python encontrado: %PYEXE%
echo.

echo [2/5] Fechando o KGG Iptv se estiver aberto...
curl -s -X POST -d "{}" http://127.0.0.1:17845/api/quit >nul 2>nul
timeout /t 2 /nobreak >nul

echo [3/5] Copiando os arquivos para:
echo       %DEST%
if not exist "%DEST%" mkdir "%DEST%"
xcopy "%~dp0app\*" "%DEST%\" /E /Y /I /Q >nul
if errorlevel 1 ( echo ERRO ao copiar os arquivos. & pause & exit /b 1 )
copy /Y "%~dp0DESINSTALAR KGG Iptv.bat" "%DEST%\Desinstalar KGG Iptv.bat" >nul
copy /Y "%~dp0criar-atalho.ps1" "%DEST%\criar-atalho.ps1" >nul

echo [4/5] Criando os atalhos ^(Area de Trabalho e Menu Iniciar^)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\criar-atalho.ps1" -Pyw "%PYW%" -Script "%DEST%\iptvplayer.pyw" -Dir "%DEST%" -Icon "%DEST%\KGG Iptv.ico" -Name "%APPNAME%"
if errorlevel 1 echo       ^(nao consegui criar os atalhos; voce pode abrir pelo arquivo "Iniciar KGG Iptv.bat" na pasta de instalacao^)

echo [5/5] Registrando em "Aplicativos instalados" do Windows...
set "RK=HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\KGGIptv"
reg add "%RK%" /v DisplayName /t REG_SZ /d "%APPNAME%" /f >nul
reg add "%RK%" /v Publisher /t REG_SZ /d "KGG" /f >nul
reg add "%RK%" /v DisplayIcon /t REG_SZ /d "%DEST%\KGG Iptv.ico" /f >nul
reg add "%RK%" /v InstallLocation /t REG_SZ /d "%DEST%" /f >nul
reg add "%RK%" /v UninstallString /t REG_SZ /d "\"%DEST%\Desinstalar KGG Iptv.bat\"" /f >nul
reg add "%RK%" /v NoModify /t REG_DWORD /d 1 /f >nul
reg add "%RK%" /v NoRepair /t REG_DWORD /d 1 /f >nul

echo.
echo ============================================================
echo    Instalacao concluida!
echo    Abra pelo atalho "KGG Iptv" na Area de Trabalho.
echo ============================================================
echo.
choice /c SN /n /m "Abrir o KGG Iptv agora? (S/N): "
if errorlevel 2 exit /b 0
start "" "%PYW%" "%DEST%\iptvplayer.pyw"
exit /b 0

:achar_python
set "PYEXE="
where py >nul 2>nul
if not errorlevel 1 (
  for /f "usebackq delims=" %%P in (`py -3 -c "import sys;print(sys.executable if sys.version_info[:2]>=(3,8) else '')" 2^>nul`) do set "PYEXE=%%P"
)
if defined PYEXE if exist "%PYEXE%" exit /b 0
set "PYEXE="
for %%V in (313 312 311 310 39 38) do (
  if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
  if not defined PYEXE if exist "%ProgramFiles%\Python%%V\python.exe" set "PYEXE=%ProgramFiles%\Python%%V\python.exe"
)
exit /b 0
