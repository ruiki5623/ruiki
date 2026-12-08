@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not defined RUIKI_PY set "RUIKI_PY=F:\Dev\Environment\Runtimes\Python\cpython-3.13.18-windows-x86_64-none\python.exe"
if exist "%RUIKI_PY%" (
    "%RUIKI_PY%" -B -m ruiki.desktop %*
) else (
    where uv >nul 2>nul
    if errorlevel 1 goto missing
    uv run --no-project --no-python-downloads --python 3.13 python -B -m ruiki.desktop %*
)
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" if "%~1"=="" pause
exit /b %RC%
:missing
echo Python 3.13 or uv not found. No dependency installed.
popd
if "%~1"=="" pause
exit /b 1
