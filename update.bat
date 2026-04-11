@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0" || exit /b 1

git --version >nul 2>&1 || (
    echo Git not installed
    exit /b 1
)

set "choice=%~1"

if "%choice%"=="" (
    echo Type "commit" for the latest commits or "stable" for the stable version:
    echo Tip: If you are not a developer, select "stable".
    set /p choice="> "
)

if "%choice%"=="commit" (
    git checkout main
    git pull
) else if "%choice%"=="stable" (
    for /f "delims=" %%i in ('git describe --tags ^(git rev-list --tags --max-count=1^)') do set "latest_tag=%%i"
    git fetch --tags
    git checkout !latest_tag!
) else (
    echo Invalid choice
)

endlocal