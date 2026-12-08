@echo off
setlocal
pushd "%~dp0" || goto failed
if not exist "scripts\diagnose_r25.py" goto incomplete
where uv >nul 2>nul
if errorlevel 1 goto incomplete
if not defined UV_PYTHON_INSTALL_DIR if exist "F:\Dev\Environment\Runtimes\Python\" set "UV_PYTHON_INSTALL_DIR=F:\Dev\Environment\Runtimes\Python"
set "PYTHONDONTWRITEBYTECODE=1"
echo Ruiki R25d synthetic diagnostics - no model downloads
echo Use only the existing E01 installation and a new report directory.
uv run --no-project --no-python-downloads --python 3.13 python "%CD%\scripts\diagnose_r25.py" %*
set "RC=%errorlevel%"
echo Diagnostic exit code: %RC%
popd
pause
exit /b %RC%
:incomplete
echo Extract the entire ZIP and ensure uv and Python 3.13 are available.
popd
:failed
pause
exit /b 1
