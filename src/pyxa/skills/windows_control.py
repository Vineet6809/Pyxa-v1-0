"""
PyXA Windows Control Skill - UI Automation Layer

ARCHITECTURAL PURPOSE (ARCHITECT Role):
This module provides programmatic control over Windows applications
via the Microsoft UI Automation API (wrapped by `uiautomation`).

This is MORE RELIABLE than coordinate-based clicking because:
1. It traverses the Accessibility Tree to find elements by name/role.
2. It uses the native Invoke() pattern, which works even if the
   element is partially obscured or off-screen.
3. It extracts text from UI elements directly, which is cheaper
   than OCR for structured applications.

References:
- PyXA Architecture: Section 2.1 "Grounding" (semantic hierarchy)
- PyXA Design: "Truth-first" principle via verification
"""

import re
import time
from typing import Optional, List, Dict, Any

# Import uiautomation with graceful fallback
try:
    import uiautomation as auto
    UI_AUTOMATION_AVAILABLE = True
except ImportError:
    UI_AUTOMATION_AVAILABLE = False
    print("[AUTOMATION] WARNING: uiautomation not installed. Windows control disabled.")

from pyxa.skills.registry import register_skill


class WindowController:
    """
    High-level controller for Windows UI Automation.
    
    Design Principles:
    - Defensive: All operations have timeouts and error handling.
    - Semantic: We find elements by name/role, not coordinates.
    - Verifiable: Operations return success/failure status.
    """
    
    DEFAULT_TIMEOUT = 5.0  # seconds
    
    def __init__(self):
        if not UI_AUTOMATION_AVAILABLE:
            raise RuntimeError("uiautomation library not available")
    
    # ═══════════════════════════════════════════════════════════════════════
    # WINDOW FINDING
    # ═══════════════════════════════════════════════════════════════════════
    
    def find_window(
        self, 
        title_regex: str, 
        timeout: float = DEFAULT_TIMEOUT
    ) -> Optional[auto.WindowControl]:
        """
        Locate a window by title using regex matching.
        
        Args:
            title_regex: Regular expression to match window title.
            timeout: Maximum time to wait for window to appear.
            
        Returns:
            WindowControl if found, None otherwise.
        """
        pattern = re.compile(title_regex, re.IGNORECASE)
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # Enumerate all top-level windows
            for window in auto.GetRootControl().GetChildren():
                if window.ControlType == auto.ControlType.WindowControl:
                    title = window.Name or ""
                    if pattern.search(title):
                        print(f"[AUTOMATION] Found window: {title}")
                        return window
            time.sleep(0.2)
        
        print(f"[AUTOMATION] Window not found matching: {title_regex}")
        
        # Debug: List all visible top-level windows to help the user/developer
        print("--- Available Windows ---")
        for win in auto.GetRootControl().GetChildren():
            if win.ControlType == auto.ControlType.WindowControl and win.Name:
                 print(f" - '{win.Name}'")
        print("-------------------------")
        
        return None
    
    def get_focused_window(self) -> Optional[auto.WindowControl]:
        """Get the currently focused/foreground window."""
        try:
            return auto.GetFocusedControl().GetParentControl()
        except Exception as e:
            print(f"[AUTOMATION] Error getting focused window: {e}")
            return None
    
    # ═══════════════════════════════════════════════════════════════════════
    # ELEMENT INTERACTION
    # ═══════════════════════════════════════════════════════════════════════
    
    def click_element(
        self, 
        window: auto.WindowControl, 
        name_or_id: str,
        control_type: Optional[str] = None
    ) -> bool:
        """
        Find and click an element within a window by name or AutomationId.
        
        Uses the Accessibility Tree for reliable element location.
        This is more robust than coordinate-based clicking.
        
        Args:
            window: The parent window control.
            name_or_id: The Name or AutomationId of the element.
            control_type: Optional filter (e.g., "Button", "MenuItem").
            
        Returns:
            True if element was found and clicked, False otherwise.
        """
        try:
            # Build search condition
            condition = auto.PropertyCondition(
                auto.PropertyId.NameProperty, name_or_id
            )
            
            # Search recursively
            element = self._find_element_recursive(window, name_or_id, control_type)
            
            if element:
                # Use Invoke pattern if available (most reliable)
                if element.GetPattern(auto.PatternId.InvokePattern):
                    element.GetInvokePattern().Invoke()
                    print(f"[AUTOMATION] Invoked: {name_or_id}")
                    return True
                # Fallback to Click()
                else:
                    element.Click()
                    print(f"[AUTOMATION] Clicked: {name_or_id}")
                    return True
            else:
                print(f"[AUTOMATION] Element not found: {name_or_id}")
                return False
                
        except Exception as e:
            print(f"[AUTOMATION] Click error: {e}")
            return False
    
    def _find_element_recursive(
        self, 
        parent: auto.Control, 
        name_or_id: str,
        control_type: Optional[str] = None,
        depth: int = 0,
        max_depth: int = 10
    ) -> Optional[auto.Control]:
        """
        Recursively search the Accessibility Tree for an element.
        
        Searches by Name first, then by AutomationId.
        """
        if depth > max_depth:
            return None
        
        for child in parent.GetChildren():
            # Check Name match
            if child.Name and name_or_id.lower() in child.Name.lower():
                if control_type is None or child.ControlTypeName == control_type:
                    return child
            
            # Check AutomationId match
            if child.AutomationId and name_or_id.lower() in child.AutomationId.lower():
                if control_type is None or child.ControlTypeName == control_type:
                    return child
            
            # Recurse into children
            found = self._find_element_recursive(
                child, name_or_id, control_type, depth + 1, max_depth
            )
            if found:
                return found
        
        return None
    
    def type_text(
        self, 
        window: auto.WindowControl, 
        element_name: str,
        text: str,
        clear_first: bool = True
    ) -> bool:
        """
        Type text into an editable element.
        
        Args:
            window: The parent window.
            element_name: Name/ID of the text field.
            text: Text to type.
            clear_first: Whether to clear existing text first.
            
        Returns:
            True if successful.
        """
        try:
            element = self._find_element_recursive(window, element_name, "Edit")
            if not element:
                element = self._find_element_recursive(window, element_name, "Document")
            
            if element:
                element.Click()
                time.sleep(0.1)
                
                if clear_first:
                    auto.SendKeys('^a')  # Select all
                    time.sleep(0.05)
                
                element.SendKeys(text)
                print(f"[AUTOMATION] Typed into {element_name}: {text[:30]}...")
                return True
            else:
                print(f"[AUTOMATION] Text field not found: {element_name}")
                return False
                
        except Exception as e:
            print(f"[AUTOMATION] Type error: {e}")
            return False
    
    # ═══════════════════════════════════════════════════════════════════════
    # TEXT EXTRACTION
    # ═══════════════════════════════════════════════════════════════════════
    
    def get_window_text(
        self, 
        window: auto.WindowControl,
        max_depth: int = 8
    ) -> str:
        """
        Extract all readable text from a window's Accessibility Tree.
        
        This is CHEAPER than OCR for structured applications because:
        1. No image processing required.
        2. Text is already semantically organized.
        3. Faster than network round-trip to vision model.
        
        Args:
            window: The window to extract text from.
            max_depth: Maximum tree traversal depth.
            
        Returns:
            Concatenated text content from all elements.
        """
        text_parts = []
        self._collect_text_recursive(window, text_parts, 0, max_depth)
        return "\n".join(text_parts)
    
    def _collect_text_recursive(
        self, 
        control: auto.Control, 
        text_parts: List[str],
        depth: int,
        max_depth: int
    ):
        """Recursively collect text from UI tree."""
        if depth > max_depth:
            return
        
        # Collect Name if meaningful
        name = control.Name
        if name and len(name.strip()) > 0:
            # Avoid duplicates
            if name not in text_parts[-5:] if text_parts else True:
                text_parts.append(name)
        
        # Collect Value for editable controls
        try:
            value_pattern = control.GetPattern(auto.PatternId.ValuePattern)
            if value_pattern:
                value = value_pattern.Value
                if value and value.strip():
                    text_parts.append(f"[Value: {value}]")
        except:
            pass
        
        # Recurse
        for child in control.GetChildren():
            self._collect_text_recursive(child, text_parts, depth + 1, max_depth)

    def move_window(
        self, 
        window: auto.WindowControl, 
        x: int, 
        y: int, 
        width: Optional[int] = None, 
        height: Optional[int] = None
    ) -> bool:
        """Move and optionally resize a window."""
        try:
            # Use MoveWindow which handles both pos and size efficiently
            # Note: width/height might be 0 if not provided
            current_rect = window.BoundingRectangle
            w = width if width and width > 0 else (current_rect.right - current_rect.left)
            h = height if height and height > 0 else (current_rect.bottom - current_rect.top)
            
            window.MoveWindow(x, y, w, h)
            print(f"[AUTOMATION] Moved window '{window.Name}' to ({x}, {y}) [{w}x{h}]")
            return True
        except AttributeError:
             # Fallback for older uiautomation versions or different control types
             try:
                 # Try separate Move/Resize via TransformPattern (if available)
                 transform = window.GetPattern(auto.PatternId.TransformPattern)
                 if transform:
                     transform.Move(x, y)
                     if width and height:
                         transform.Resize(width, height)
                     print(f"[AUTOMATION] Moved window (TransformPattern) to ({x}, {y})")
                     return True
             except Exception as e2:
                 print(f"[AUTOMATION] TransformPattern failed: {e2}")
        except Exception as e:
            print(f"[AUTOMATION] Move error: {e}")
            return False

    def get_window_rect(self, window: auto.WindowControl) -> Optional[tuple]:
        """Get window rectangle (x, y, right, bottom)."""
        try:
            rect = window.BoundingRectangle
            return (rect.left, rect.top, rect.right, rect.bottom)
        except Exception:
            return None


# ═══════════════════════════════════════════════════════════════════════════
# SINGLETON INSTANCE
# ═══════════════════════════════════════════════════════════════════════════
_controller: Optional[WindowController] = None

def get_controller() -> WindowController:
    """Get or create the singleton WindowController."""
    global _controller
    if _controller is None:
        _controller = WindowController()
    return _controller


# ═══════════════════════════════════════════════════════════════════════════
# REGISTERED SKILLS (Exposed to LLM)
# ═══════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════
# REGISTERED SKILLS (Exposed to LLM)
# ═══════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════
# REGISTERED SKILLS (Exposed to LLM)
# ═══════════════════════════════════════════════════════════════════════════

@register_skill(
    name="find_window",
    description="Find a window by title (supports regex). Returns window handle for further operations.",
    safe=True
)
def skill_find_window(title_regex: str) -> Dict[str, Any]:
    """Find a window by title pattern."""
    if not UI_AUTOMATION_AVAILABLE:
        return {"success": False, "error": "UI Automation not available"}
    
    controller = get_controller()
    window = controller.find_window(title_regex)
    
    if window:
        rect = controller.get_window_rect(window)
        return {
            "success": True,
            "window_title": window.Name,
            "window_handle": window.NativeWindowHandle,
            "rect": rect
        }
    else:
        return {"success": False, "error": f"Window not found: {title_regex}"}

@register_skill(
    name="move_window",
    description="Move valid window to x, y coordinates.",
    safe=False
)
def skill_move_window(window_title: str, x: int, y: int, width: int = 0, height: int = 0) -> Dict[str, Any]:
    """Move a window."""
    if not UI_AUTOMATION_AVAILABLE:
        return {"success": False, "error": "UI Automation not available"}
        
    controller = get_controller()
    window = controller.find_window(window_title)
    
    if not window:
         return {"success": False, "error": f"Window not found: {window_title}"}
         
    w = width if width > 0 else None
    h = height if height > 0 else None
    
    success = controller.move_window(window, x, y, w, h)
    return {"success": success}

# ... existing skills ...

@register_skill(
    name="click_ui_element",
    description="Click a button or UI element in a window by its name or ID. More reliable than coordinate clicking.",
    safe=False  # Not safe - has side effects
)
def skill_click_element(window_title: str, element_name: str) -> Dict[str, Any]:
    """Click an element in a window."""
    if not UI_AUTOMATION_AVAILABLE:
        return {"success": False, "error": "UI Automation not available"}
    
    controller = get_controller()
    window = controller.find_window(window_title)
    
    if not window:
        return {"success": False, "error": f"Window not found: {window_title}"}
    
    success = controller.click_element(window, element_name)
    return {
        "success": success,
        "window": window_title,
        "element": element_name
    }


@register_skill(
    name="read_window_text",
    description="Extract all readable text from a window. Cheaper than OCR for structured apps.",
    safe=True
)
def skill_read_window_text(window_title: str) -> Dict[str, Any]:
    """Read all text from a window."""
    if not UI_AUTOMATION_AVAILABLE:
        return {"success": False, "error": "UI Automation not available"}
    
    controller = get_controller()
    window = controller.find_window(window_title)
    
    if not window:
        return {"success": False, "error": f"Window not found: {window_title}"}
    
    text = controller.get_window_text(window)
    return {
        "success": True,
        "window": window_title,
        "text": text,
        "character_count": len(text)
    }


@register_skill(
    name="type_in_field",
    description="Type text into an input field within a window.",
    safe=False
)
def skill_type_in_field(window_title: str, field_name: str, text: str) -> Dict[str, Any]:
    """Type text into a field."""
    if not UI_AUTOMATION_AVAILABLE:
        return {"success": False, "error": "UI Automation not available"}
    
    controller = get_controller()
    window = controller.find_window(window_title)
    
    if not window:
        return {"success": False, "error": f"Window not found: {window_title}"}
    
    success = controller.type_text(window, field_name, text)
    return {
        "success": success,
        "window": window_title,
        "field": field_name,
        "typed_length": len(text)
    }


# Export list
__all__ = [
    "WindowController",
    "get_controller",
    "skill_find_window",
    "skill_move_window",
    "skill_click_element", 
    "skill_read_window_text",
    "skill_type_in_field",
]
