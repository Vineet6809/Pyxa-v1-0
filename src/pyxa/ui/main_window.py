"""
PyXA Main Window - The "Celestial Glassmorphism" UI Shell

This window implements:
- Windows 11 Mica effect via qfluentwidgets
- Frameless design with native DWM integration
- Calm, minimal, always-there presence

Theme: Celestial Glassmorphism (#2c435d)
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QColor

from qfluentwidgets import (
    FluentWindow,
    NavigationItemPosition,
    FluentIcon,
    SubtitleLabel,
    BodyLabel,
    PrimaryPushButton,
    TransparentPushButton,
    CardWidget,
    IconWidget,
)


class StatusCard(CardWidget):
    """A glassmorphic card showing PyXA's current status."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(100)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(16)
        
        # Status indicator
        self.status_icon = IconWidget(FluentIcon.ROBOT, self)
        self.status_icon.setFixedSize(48, 48)
        layout.addWidget(self.status_icon)
        
        # Text content
        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)
        
        self.title_label = SubtitleLabel("PyXA Ready", self)
        self.status_label = BodyLabel("Waiting for your command...", self)
        self.status_label.setTextColor(QColor(180, 180, 180), QColor(180, 180, 180))
        
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.status_label)
        layout.addLayout(text_layout)
        layout.addStretch()


class HomeInterface(QWidget):
    """The main home interface for PyXA."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("homeInterface")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 20, 36, 20)
        layout.setSpacing(20)
        
        # Header
        self.header = SubtitleLabel("PyXA - Digital Operator", self)
        self.header.setFont(QFont("Segoe UI Variable", 24, QFont.Weight.DemiBold))
        layout.addWidget(self.header)
        
        # Status card
        self.status_card = StatusCard(self)
        layout.addWidget(self.status_card)
        
        # Placeholder info
        info_label = BodyLabel(
            "🚧 Phase 0: Foundation\n\n"
            "• Vision Module: winsdk (Windows.Media.Ocr) — Placeholder ready\n"
            "• IPC Module: ZeroMQ (127.0.0.1:5555) — Placeholder ready\n"
            "• Avatar: Godot 4 Sidecar — Not yet connected\n\n"
            "Switch to the ARCHITECT role to implement the WinRT bridges.",
            self
        )
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        layout.addStretch()


class PyXAMainWindow(FluentWindow):
    """
    The main PyXA window with Mica backdrop.
    
    Uses qfluentwidgets' FluentWindow which automatically:
    - Enables Mica/Acrylic effects on Windows 11
    - Provides frameless window with native DWM shadows
    - Handles high DPI scaling
    """
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyXA")
        self.setMinimumSize(800, 600)
        self.resize(1000, 700)
        
        # Initialize sub-interfaces
        self.home_interface = HomeInterface(self)
        
        # Add navigation items
        self._init_navigation()
        
        # Apply custom styling
        self._apply_celestial_style()
    
    def _init_navigation(self):
        """Set up the navigation sidebar."""
        self.addSubInterface(
            self.home_interface,
            FluentIcon.HOME,
            "Home",
            NavigationItemPosition.TOP
        )
        
        # Placeholder navigation items for future modules
        # These will be populated when the ARCHITECT implements them
        self.navigationInterface.addSeparator()
    
    def _apply_celestial_style(self):
        """
        Apply the "Celestial Glassmorphism" custom styles.
        
        Primary color: #2c435d (deep celestial blue)
        The qfluentwidgets handles Mica automatically via setThemeColor()
        """
        # Additional QSS for fine-tuning can be added here
        self.setStyleSheet("""
            QLabel {
                font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
            }
        """)
