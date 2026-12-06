@echo off
setlocal
cd /d "%~dp0"
echo Ruiki R25 - Windows setup
echo This installs Python 3.13 if needed, then opens the setup wizard.
echo It does not require administrator rights or change system PATH.
where uv >nul 2>nul
if errorlevel 1 (
    echo uv was not found. Install uv from https://docs.astral.sh/uv/getting-started/installation/
    pause
    exit /b 1
)
if not defined UV_PYTHON_INSTALL_DIR if exist "F:\Dev\Environment\Runtimes\Python\" set "UV_PYTHON_INSTALL_DIR=F:\Dev\Environment\Runtimes\Python"
uv python find 3.13 >nul 2>nul
if errorlevel 1 (
    uv python install 3.13
    if errorlevel 1 goto failed
)
set "RUIKI_PY="
for /f "delims=" %%P in ('uv python find 3.13 2^>nul') do set "RUIKI_PY=%%P"
if not defined RUIKI_PY goto failed
"%RUIKI_PY%" "%~dp0scripts\setup_windows.py" %*
set "RC=%errorlevel%"
echo Setup exit code: %RC%
pause
exit /b %RC%
:failed
echo Python provisioning failed. No existing installation will be removed.
pause
exit /b 1
