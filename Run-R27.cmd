@echo off
setlocal
cd /d "%~dp0"
set "PY=F:\Dev\Environment\Runtimes\Python\cpython-3.13.18-windows-x86_64-none\python.exe"
if not exist "%PY%" (
  echo Expected Python missing. Run with your existing Python 3.13 executable manually.
  exit /b 1
)
set "PYTHONUTF8=1"
"%PY%" -B -m ruiki.desktop --data "L:\Ruiki\R27-data" --baseline "L:\Ruiki\R25" %*
set "RC=%ERRORLEVEL%"
echo Exit code: %RC%
pause
exit /b %RC%
