@echo off
setlocal
cd /d "%~dp0" || exit /b 1
python -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
    python -B -m oso --abrir %*
    goto terminar
)
py -3 -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
    py -3 -B -m oso --abrir %*
    goto terminar
)
echo Instala Python 3.11 o posterior y activa la opcion de agregar Python al PATH.
if "%~1"=="" pause
exit /b 1

:terminar
if errorlevel 1 (
    if "%~1"=="" pause
    exit /b 1
)
exit /b 0
