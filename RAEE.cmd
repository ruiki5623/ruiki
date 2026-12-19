@echo off
setlocal
if "%~2"=="" goto usage
if not exist "%~1" goto usage
if not exist "%~2\." goto usage
set "RAEE_PYTHON=%~f1"
set "RAEE_REPORTS=%~f2"
pushd "%~dp0" || exit /b 2
"%RAEE_PYTHON%" -E -B -m ruiki.raee_r28 --output-dir "%RAEE_REPORTS%"
set "RAEE_EXIT=%ERRORLEVEL%"
popd
exit /b %RAEE_EXIT%

:usage
echo Usage: RAEE.cmd "absolute-path-to-python.exe" "existing-report-directory"
exit /b 2
