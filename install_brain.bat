@echo off
echo ==========================================
echo   PyXA Local Brain Installer (compile-mode)
echo ==========================================
echo.
echo 1. Setting up MSVC Environment...

REM Try common paths for vcvars64.bat
if exist "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" (
    call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
    goto :INSTALL
)

if exist "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" (
    call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
    goto :INSTALL
)

if exist "C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Auxiliary\Build\vcvars64.bat" (
    call "C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
    goto :INSTALL
)

echo [ERROR] Could not find vcvars64.bat. Please ensure Visual Studio C++ Build Tools are installed.
echo Checked: 18\BuildTools, 2022\Community, 2019\BuildTools
pause
exit /b 1

:INSTALL
echo.
echo 2. Installing llama-cpp-python...
echo (This may take 5-10 minutes to compile)
echo.

set CMAKE_ARGS="-DGGML_OPENBLAS=off"
set FORCE_CMAKE=1
pip install llama-cpp-python --force-reinstall --no-cache-dir --verbose

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Build failed.
    echo Please share the output above with the developer.
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Local Brain Engine installed!
echo You can now run: python run.py
pause
