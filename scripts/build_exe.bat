@echo off
echo [PyXA] Building Standalone Executable...
echo.

:: Ensure PyInstaller is installed
pip install pyinstaller -q

:: Clean previous builds
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

:: Run Build
pyinstaller pyxa.spec --clean --noconfirm

echo.
if exist "dist\pyxa\pyxa.exe" (
    echo [SUCCESS] Build complete! 
    echo Location: dist\pyxa\pyxa.exe
) else (
    echo [ERROR] Build failed. Check logs.
)
pause
