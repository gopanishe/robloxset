@echo off
setlocal
where py.exe >nul 2>&1
if errorlevel 1 goto usepython
py -3 "%~dp0robloxset" download-assets
goto result
:usepython
python "%~dp0robloxset" download-assets
:result
if errorlevel 1 goto failed
if not defined ROBLOXSET_HOME set "ROBLOXSET_HOME=%USERPROFILE%\RobloxStudioKit"
echo Log: "%ROBLOXSET_HOME%\download-assets.log"
pause
exit /b 0
:failed
echo Could not start download. Check Python 3.11+ and the error above.
pause
exit /b 1
