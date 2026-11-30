@echo off
chcp 65001 >nul
title Watch Dogs: Legion - Super Prekladatelsky Nastroj (SK / CZ)
cd /d "%~dp0"

where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [CHYBA / ERROR] Python 3 nebol najdeny v systeme PATH!
    echo Nainstalujte Python 3.8+ z https://www.python.org/ a zaskrtnite "Add Python to PATH".
    pause
    exit /b 1
)

python "%~dp0wdl_super_localization.py" %*
set "EXIT_CODE=%ERRORLEVEL%"
echo.
if not "%WDL_NO_PAUSE%"=="1" pause
exit /b %EXIT_CODE%
