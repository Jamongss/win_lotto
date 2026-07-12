@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================
echo  LottoApp Build Script
echo  Python + all libraries are bundled inside the exe.
echo  Target PC does NOT need Python installed.
echo ============================================================
echo.

REM ---------- [0/6] Detect Python ----------
echo [0/6] Detecting Python...
set "PY_CMD="

where py >nul 2>&1
if not errorlevel 1 (
    py -3.13 --version >nul 2>&1
    if not errorlevel 1 ( set "PY_CMD=py -3.13" & goto :py_found )
    py -3.12 --version >nul 2>&1
    if not errorlevel 1 ( set "PY_CMD=py -3.12" & goto :py_found )
    py -3.11 --version >nul 2>&1
    if not errorlevel 1 ( set "PY_CMD=py -3.11" & goto :py_found )
    py -3 --version >nul 2>&1
    if not errorlevel 1 ( set "PY_CMD=py -3" & goto :py_found )
)

where python3.13 >nul 2>&1
if not errorlevel 1 ( set "PY_CMD=python3.13" & goto :py_found )

where python3 >nul 2>&1
if not errorlevel 1 ( set "PY_CMD=python3" & goto :py_found )

where python >nul 2>&1
if not errorlevel 1 ( set "PY_CMD=python" & goto :py_found )

echo [FAIL] Python not found.
echo        Install Python 3.x from https://www.python.org/downloads/
goto :fail

:py_found
echo      Using: !PY_CMD!
!PY_CMD! --version
if errorlevel 1 ( echo [FAIL] Python execution failed & goto :fail )
echo.

REM ---------- [1/6] Detect Inno Setup ----------
echo [1/6] Detecting Inno Setup (ISCC.exe)...
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (
    where ISCC.exe >nul 2>&1
    if not errorlevel 1 set "ISCC=ISCC.exe"
)
if not defined ISCC (
    echo [FAIL] Inno Setup not found.
    echo        Install from https://jrsoftware.org/isdl.php
    goto :fail
)
echo      Using: !ISCC!
echo.

REM ---------- [2/6] Install dependencies ----------
echo [2/6] Checking build dependencies...
echo      (all will be bundled into exe - target PC needs none)

!PY_CMD! -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo      Installing PyInstaller...
    !PY_CMD! -m pip install pyinstaller
    if errorlevel 1 ( echo [FAIL] PyInstaller install failed & goto :fail )
) else ( echo      PyInstaller   : OK )

!PY_CMD! -m pip show customtkinter >nul 2>&1
if errorlevel 1 (
    echo      Installing customtkinter...
    !PY_CMD! -m pip install "customtkinter>=5.2.0"
    if errorlevel 1 ( echo [FAIL] customtkinter install failed & goto :fail )
) else ( echo      customtkinter : OK )

!PY_CMD! -m pip show pillow >nul 2>&1
if errorlevel 1 (
    echo      Installing Pillow...
    !PY_CMD! -m pip install "Pillow>=10.0.0"
    if errorlevel 1 ( echo [FAIL] Pillow install failed & goto :fail )
) else ( echo      Pillow        : OK )

!PY_CMD! -m pip show requests >nul 2>&1
if errorlevel 1 (
    echo      Installing requests...
    !PY_CMD! -m pip install "requests>=2.31.0"
    if errorlevel 1 ( echo [FAIL] requests install failed & goto :fail )
) else ( echo      requests      : OK )
echo.

REM ---------- [3/6] Clean previous build ----------
echo [3/6] Cleaning previous build artifacts...
if exist build        rmdir /s /q build
if exist dist         rmdir /s /q dist
if exist dist_package rmdir /s /q dist_package
if exist lotto_app.spec del /q lotto_app.spec
if exist app_icon.ico   del /q app_icon.ico
echo      Done
echo.

REM ---------- [4/6] Generate icon ----------
echo [4/6] Generating app_icon.ico...
!PY_CMD! generate_icon.py
if errorlevel 1 ( echo [FAIL] Icon generation failed & goto :fail )
if not exist "app_icon.ico" ( echo [FAIL] app_icon.ico not created & goto :fail )
echo.

REM ---------- [5/6] PyInstaller ----------
echo [5/6] Building exe with PyInstaller...
echo      Python interpreter + all libraries will be bundled.
echo      Target PC needs NO Python installation.
echo      (estimated time: 1~3 min)
echo.

!PY_CMD! -m PyInstaller ^
    --onefile ^
    --noconsole ^
    --name lotto_app ^
    --add-data "cfg;cfg" ^
    --add-data "lib;lib" ^
    --add-data "lotto;." ^
    --collect-data customtkinter ^
    --collect-all customtkinter ^
    --hidden-import customtkinter ^
    --hidden-import PIL ^
    --hidden-import PIL.Image ^
    --hidden-import PIL.ImageDraw ^
    --hidden-import PIL.ImageFont ^
    --hidden-import requests ^
    --hidden-import importlib.machinery ^
    --hidden-import logging.handlers ^
    --hidden-import logging.config ^
    --icon app_icon.ico ^
    lotto_app.py

if errorlevel 1 ( echo [FAIL] PyInstaller build failed & goto :fail )
if not exist "dist\lotto_app.exe" ( echo [FAIL] dist\lotto_app.exe not created & goto :fail )

echo.
echo      dist\lotto_app.exe created successfully
for %%F in ("dist\lotto_app.exe") do echo      Size: %%~zF bytes
echo.

REM ---------- [6/6] Inno Setup ----------
echo [6/6] Building installer with Inno Setup...
"!ISCC!" installer.iss
if errorlevel 1 ( echo [FAIL] Inno Setup compile failed & goto :fail )
echo.

echo ============================================================
echo  [OK] Build complete!
echo.
echo  Installer: %~dp0dist_package\LottoApp_Setup_2.2.1.exe
echo.
echo  Requirements for target PC:
echo    - Windows 10 / 11 (64-bit)
echo    - NO Python required
echo    - NO pip / libraries required
echo    - Internet connection optional (for lotto data update)
echo ============================================================
echo.
pause
endlocal
exit /b 0

:fail
echo.
echo ============================================================
echo  [FAIL] Build aborted. Check error messages above.
echo ============================================================
echo.
pause
endlocal
exit /b 1
