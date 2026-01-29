"""
PyXA Main Window - The "Celestial Glassmorphism" UI Shell

This window implements:
- Frameless, transparent design
- Sidecar layout (positioned on the right side of the screen)
- Celestial Glassmorphism color palette (#2c435d with 0.8 opacity)
- Status Card widget

Theme: Celestial Glassmorphism (#2c435d)
"""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QApplication,
    QGraphicsDropShadowEffect,
)
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QFont, QColor, QPainter, QBrush, QPen, QLinearGradient


class StatusCard(QWidget):
    """
    A glassmorphic card showing PyXA's current status.
    
    Displays a rounded rectangle with the Celestial color palette
    and a status indicator.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(80)
        self.setMinimumWidth(280)
        
        # Status text
        self._status_title = "PyXA"
        self._status_text = "Asleep"
        self._status_color = QColor("#6b7a8a")  # Muted gray-blue for "asleep"
        
        # Enable transparency
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    
    def set_status(self, title: str, text: str, color: QColor = None):
        """Update the status display."""
        self._status_title = title
        self._status_text = text
        if color:
            self._status_color = color
        self.update()
    
    def paintEvent(self, event):
        """Custom paint for glassmorphic card effect."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Card background - Semi-transparent Celestial color
        card_color = QColor("#2c435d")
        card_color.setAlphaF(0.85)
        
        # Draw rounded rectangle
        painter.setBrush(QBrush(card_color))
        painter.setPen(QPen(QColor(255, 255, 255, 40), 1))  # Subtle border
        painter.drawRoundedRect(0, 0, self.width(), self.height(), 16, 16)
        
        # Status indicator circle
        painter.setBrush(QBrush(self._status_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(20, 28, 24, 24)
        
        # Title text
        painter.setPen(QColor(255, 255, 255))
        title_font = QFont("Segoe UI Variable", 14, QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.drawText(56, 38, self._status_title)
        
        # Status text
        painter.setPen(QColor(180, 190, 200))
        status_font = QFont("Segoe UI Variable", 11)
        painter.setFont(status_font)
        painter.drawText(56, 58, self._status_text)


class PyXAMainWindow(QWidget):
    """
    The main PyXA window - a frameless, transparent sidecar panel.
    
    Features:
    - Frameless window (no title bar)
    - Transparent background with glassmorphic content
    - Positioned on the right side of the screen
    - Click-and-drag to move
    - Celestial Glassmorphism theme (#2c435d at 0.8 opacity)
    """
    
    # Sidecar dimensions
    SIDECAR_WIDTH = 320
    SIDECAR_HEIGHT = 500
    MARGIN_RIGHT = 20
    MARGIN_TOP = 100
    
    def __init__(self):
        super().__init__()
        
        # Frameless and transparent window flags
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool  # Prevents taskbar icon
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Set window size
        self.setFixedSize(self.SIDECAR_WIDTH, self.SIDECAR_HEIGHT)
        
        # Position on right side of screen
        self._position_sidecar()
        
        # For dragging the window
        self._drag_position = QPoint()
        
        # Build UI
        self._init_ui()
        
        # Add drop shadow effect
        self._apply_shadow()
    
    def _position_sidecar(self):
        """Position the window on the right side of the primary screen."""
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            x = screen_geometry.right() - self.SIDECAR_WIDTH - self.MARGIN_RIGHT
            y = screen_geometry.top() + self.MARGIN_TOP
            self.move(x, y)
    
    def _init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # Header label
        header = QLabel("PyXA")
        header.setFont(QFont("Segoe UI Variable", 20, QFont.Weight.Bold))
        header.setStyleSheet("color: white;")
        layout.addWidget(header)
        
        # Subtitle
        subtitle = QLabel("Digital Operator")
        subtitle.setFont(QFont("Segoe UI Variable", 11))
        subtitle.setStyleSheet("color: rgba(180, 190, 200, 1);")
        layout.addWidget(subtitle)
        
        layout.addSpacing(20)
        
        # Status Card
        self.status_card = StatusCard(self)
        layout.addWidget(self.status_card)
        
        # Spacer
        layout.addStretch()
        
        # Footer info
        footer = QLabel("Phase 0: Foundation")
        footer.setFont(QFont("Segoe UI Variable", 9))
        footer.setStyleSheet("color: rgba(140, 150, 160, 1);")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)
    
    def _apply_shadow(self):
        """Apply a soft drop shadow to the window."""
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 80))
        shadow.setOffset(0, 8)
        self.setGraphicsEffect(shadow)
    
    def paintEvent(self, event):
        """Paint the glassmorphic background."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Main background - Celestial Glassmorphism
        # Base color: #2c435d with 0.8 opacity
        bg_color = QColor("#2c435d")
        bg_color.setAlphaF(0.8)
        
        # Draw rounded rectangle background
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))  # Subtle glass edge
        painter.drawRoundedRect(0, 0, self.width(), self.height(), 20, 20)
    
    # === Window Dragging ===
    
    def mousePressEvent(self, event):
        """Start dragging the window."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event):
        """Move the window while dragging."""
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()
