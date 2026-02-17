# Godot ZeroMQ Setup Guide (Windows)

Since pre-compiled binaries for **godot_zeromq** are not distributed, you must compile the GDExtension manually.

## Prerequisites
1.  **Git**: For cloning the repository.
2.  **Visual Studio Build Tools**: C++ Compiler (MSVC).
3.  **Python**: For SCons.
4.  **SCons**: Install via `pip install scons`.
5.  **vcpkg**: Microsoft's C++ Library Manager.

## Step 1: Install Dependencies
Open PowerShell as Administrator:

```powershell
# Install SCons
pip install scons

# Install vcpkg (if not already installed)
git clone https://github.com/microsoft/vcpkg.git c:\vcpkg
cd c:\vcpkg
.\bootstrap-vcpkg.bat

# Install ZeroMQ and cppzmq
.\vcpkg install zeromq:x64-windows
.\vcpkg install cppzmq:x64-windows
```

## Step 2: Build the Extension
1.  Navigate to your Godot project's `addons` folder (create if missing).
    ```powershell
    cd d:\new-AI\Pyxa\Pyxa-v1\godot\addons
    ```
2.  Clone the repository:
    ```powershell
    git clone https://github.com/funatsufumiya/godot_zeromq.git
    cd godot_zeromq
    ```
3.  Initialize submodules (godot-cpp):
    ```powershell
    git submodule update --init --recursive
    ```
4.  Build for Release:
    ```powershell
    # Adjust VCPKG path if different
    # Use python -m SCons to avoid PATH issues
    python -m SCons target=template_release arch=x86_64 vcpkg_path="c:\vcpkg"
    ```

## Step 3: Verify
1.  Restart the Godot Editor.
2.  Check the **Output** tab for "ZMQ Extension Loaded".
3.  The `ZMQContext` class should now be available in GDScript.
