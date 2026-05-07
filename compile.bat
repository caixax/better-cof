@echo off
setlocal enableextensions

echo ==========================================
echo  BetterCof Build Script
echo ==========================================
echo.

:: Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    pause
    exit /b 1
)

:: Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip is not installed
    pause
    exit /b 1
)

:: Install dependencies
echo [1/3] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)
echo      Done.
echo.

:: Clean previous builds
echo [2/3] Cleaning previous builds...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
echo      Done.
echo.

:: Build with PyInstaller
echo [3/3] Building executable with PyInstaller...
pyinstaller BetterCof.spec
if errorlevel 1 (
    echo [ERROR] Build failed
    pause
    exit /b 1
)
echo      Done.
echo.

echo ==========================================
echo  Build completed successfully!
echo  Output: dist\BetterCof.exe
echo ==========================================
echo.

pause
