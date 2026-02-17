import win32gui
import win32con
import time
import sys

def embed_godot_in_app():
    print("[EMBEDDER] Searching for windows...")
    
    # 1. Find Godot
    godot_hwnd = win32gui.FindWindow(None, "Godot Engine")
    if not godot_hwnd:
        # Try waiting
        print("Waiting for Godot...")
        for _ in range(5):
            godot_hwnd = win32gui.FindWindow(None, "Godot Engine")
            if godot_hwnd: break
            time.sleep(1)
            
    if not godot_hwnd:
        print("❌ Godot window not found!")
        return

    # 2. Find App (PyXA)
    # Note: Tauri window might handle FindWindow differently (Title changes)
    # Search for any window starting with PyXA or Vite
    app_hwnd = 0
    
    def callback(hwnd, extra):
        nonlocal app_hwnd
        title = win32gui.GetWindowText(hwnd)
        if "PyXA" in title or "Vite" in title:
            print(f"  Found Candidate: {title} ({hwnd})")
            if "Mission Control" not in title: # Avoid the popup
                app_hwnd = hwnd
                
    win32gui.EnumWindows(callback, None)
    
    if not app_hwnd:
        print("❌ PyXA App window not found!")
        return
        
    print(f"✅ Locking Godot ({godot_hwnd}) into App ({app_hwnd})")
    
    # 3. Strip Borders from Godot
    style = win32gui.GetWindowLong(godot_hwnd, win32con.GWL_STYLE)
    style = style & ~win32con.WS_POPUP
    style = style & ~win32con.WS_CAPTION 
    style = style & ~win32con.WS_THICKFRAME
    style = style | win32con.WS_CHILD # Must be a child window
    
    win32gui.SetWindowLong(godot_hwnd, win32con.GWL_STYLE, style)
    
    # 4. Reparent
    # This is the magic step
    try:
        win32gui.SetParent(godot_hwnd, app_hwnd)
        print("✅ SetParent Success")
    except Exception as e:
        print(f"❌ SetParent Failed: {e}")
        return

    # 5. Resize to fill right side
    # Get Parent Client Rect
    rect = win32gui.GetClientRect(app_hwnd) # (0, 0, w, h)
    w = rect[2]
    h = rect[3]
    
    # Godot Size
    gw = 460
    gh = h # Full height
    
    gx = w - gw
    gy = 0
    
    win32gui.MoveWindow(godot_hwnd, gx, gy, gw, gh, True)
    print(f"✅ Embedded at {gx},{gy} ({gw}x{gh})")

if __name__ == "__main__":
    embed_godot_in_app()
