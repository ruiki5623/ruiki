@echo off
setlocal
pushd "%~dp0" || goto badfolder
if not exist "scripts\setup_windows.py" goto badfolder
echo Ruiki R25 - Windows setup
echo This installs Python 3.13 if needed, then opens the setup wizard.
echo It does not require administrator rights or change system PATH.
where uv >nul 2>nul
if errorlevel 1 (
    echo uv was not found. Install uv from https://docs.astral.sh/uv/getting-started/installation/
    goto failed
)
if not defined UV_PYTHON_INSTALL_DIR if exist "F:\Dev\Environment\Runtimes\Python\" set "UV_PYTHON_INSTALL_DIR=F:\Dev\Environment\Runtimes\Python"
uv python find --no-python-downloads 3.13 >nul 2>nul
if errorlevel 1 (
    uv python install 3.13
    if errorlevel 1 goto failed
)
uv run --no-project --no-python-downloads --python 3.13 python "%CD%\scripts\setup_windows.py" %*
set "RC=%errorlevel%"
echo Setup exit code: %RC%
popd
pause
exit /b %RC%
:badfolder
echo Setup folder unavailable or incomplete. Extract the entire ZIP first.
pause
exit /b 1
:failed
echo Python provisioning failed. No existing installation will be removed.
popd
pause
exit /b 1
