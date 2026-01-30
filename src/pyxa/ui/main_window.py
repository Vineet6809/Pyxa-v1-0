"""
PyXA Main Window - The "Paimon" Celestial Shell

This module implements the "Sidecar" UI positioned on the right edge of the screen.
It features the "Celestial Glassmorphism" design language:
- Background: Deep Void (#2c435d) with 0.8 opacity
- Accents: Rose Gold (#ef7a35) and Lavender Mist (#b4a7d6)
- Typography: Segoe UI Variable (for native feel) + Quicksand (if available)

Optimized for:
- Frameless, transparent rendering
- "Always-there" presence without taskbar clutter
"""

import sys
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QApplication,
    QGraphicsDropShadowEffect,
    QPushButton,
    QFrame
)
from PyQt6.QtCore import Qt, QPoint, QSize, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QColor, QPainter, QBrush, QPen, QLinearGradient, QCursor

from pyxa.core.agent_loop import agent_loop, AgentPhase

# Try to import qfluentwidgets for advanced effects, but fail gracefully
try:
    from qfluentwidgets import WindowEffect
    HAS_FLUENT = True
except ImportError:
    HAS_FLUENT = False


class CelestialColors:
    """The Paimon/Celestial Color Palette."""
    DEEP_VOID = QColor("#2c435d")     # Main Background
    NIGHT_SKY = QColor("#1F2233")     # Input Background
    ROSE_GOLD = QColor("#ef7a35")     # Primary Accent
    LAVENDER_MIST = QColor("#b4a7d6") # Secondary Accent/Border
    STARLIGHT = QColor("#FFFFFF")     # Primary Text
    MOON_DUST = QColor("#9cabcb")     # Secondary Text


class StatusPill(QWidget):
    """
    The floating 'Pill' widget showing agent status and avatar preview.
    Initially small, expands logic to the main window.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(60)
        self.setSizePolicy(
            parent.sizePolicy().horizontalPolicy(),
            parent.sizePolicy().verticalPolicy()
        )
        
        # UI State
        self._status_text = "Idle"
        self._status_color = CelestialColors.MOON_DUST
        
        # Init internal layout
        self._init_ui()
        
    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(12)
        
        # Status Dot
        self.dot = QLabel()
        self.dot.setFixedSize(10, 10)
        self.dot.setStyleSheet(f"""
            background-color: #00e676;
            border-radius: 5px;
        """)
        layout.addWidget(self.dot)
        
        # Status Text
        self.label = QLabel("PyXA Ready")
        self.label.setFont(QFont("Segoe UI Variable", 10, QFont.Weight.DemiBold))
        self.label.setStyleSheet(f"color: {CelestialColors.STARLIGHT.name()};")
        layout.addWidget(self.label)
        
        layout.addStretch()
        
    def update_status(self, phase: str):
        """Update the visual status based on agent phase."""
        self._status_text = phase.title()
        self.label.setText(f"PyXA {self._status_text}")
        
        # Color mapping
        color = "#00e676"  # Ready/Idle (Green)
        if phase == AgentPhase.OBSERVING.value:
            color = "#ffeb3b" # Yellow
        elif phase == AgentPhase.DECIDING.value:
            color = "#2196f3" # Blue
        elif phase == AgentPhase.ACTING.value:
            color = "#ef7a35" # Orange (Rose Gold)
        elif phase == AgentPhase.VERIFYING.value:
            color = "#e91e63" # Pink
        elif phase == AgentPhase.HALTED.value:
            color = "#f44336" # Red
            
        self.dot.setStyleSheet(f"""
            background-color: {color};
            border-radius: 5px;
        """)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Pill Background (Glass)
        bg_color = CelestialColors.NIGHT_SKY
        bg_color.setAlphaF(0.9)
        
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(CelestialColors.LAVENDER_MIST, 1))
        painter.drawRoundedRect(self.rect().adjusted(1,1,-1,-1), 28, 28)


class PyXAMainWindow(QWidget):
    """
    The main PyXA window - a frameless, transparent sidecar panel.
    """
    
    # Sidecar dimensions
    SIDECAR_WIDTH = 340
    SIDECAR_HEIGHT = 600
    MARGIN_RIGHT = 24
    MARGIN_TOP = 120
    
    def __init__(self):
        super().__init__()
        
        # 1. Window Flags (Frameless, Tool, OnTop)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # 2. Size & Position
        self.setFixedSize(self.SIDECAR_WIDTH, self.SIDECAR_HEIGHT)
        self._position_sidecar()
        
        # 3. Enable Mica (if available via qfluentwidgets)
        # 3. Enable Mica (if available via qfluentwidgets AND DWM supported)
        if HAS_FLUENT:
            try:
                # Check DWM Composition (Prevent COM Exception 0x80263001)
                import ctypes
                composition_enabled = ctypes.c_bool()
                ctypes.windll.dwmapi.DwmIsCompositionEnabled(ctypes.byref(composition_enabled))
                
                if composition_enabled.value:
                    self.window_effect = WindowEffect()
                    self.window_effect.setMicaEffect(self.winId(), isDarkMode=True)
                    print("[UI] Mica Effect Enabled")
                else:
                    print("[UI] DWM Composition Disabled - Using Fallback Styling")
                    self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
                    self.setStyleSheet("""
                        PyXAMainWindow {
                            background-color: #2c435d;
                            border: 1px solid #b4a7d6;
                            border-radius: 10px;
                        }
                    """)
            except Exception as e:
                print(f"[UI] Mica Init Failed: {e}")
                # Fallback handled by generic painting or stylesheet above
        
        # 4. UI Setup
        self._drag_position = QPoint()
        self._init_ui()
        
        # 5. Shadows
        self._apply_shadow()
        
        # 6. Start Agent Loop
        self._init_agent()

    def _init_agent(self):
        """Connect and start the OODA-V loop."""
        self.agent = agent_loop
        self.agent.phase_changed.connect(self.status_pill.update_status)
        self.agent.start()
        print("[UI] Agent Loop Started")

    def _position_sidecar(self):
        """Snap to the right side of the primary screen."""
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = geo.right() - self.SIDECAR_WIDTH - self.MARGIN_RIGHT
            y = geo.top() + self.MARGIN_TOP
            self.move(x, y)

    def _init_ui(self):
        """Build the Celestial UI layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("PyXA")
        title.setFont(QFont("Segoe UI Variable Display", 18, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {CelestialColors.STARLIGHT.name()};")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Minimal 'Close' button behavior (just minimizes/hides)
        close_btn = QPushButton("×")
        close_btn.setFixedSize(24, 24)
        close_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        close_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: rgba(255,255,255,0.6);
                border: none;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton:hover { color: white; }
        """)
        close_btn.clicked.connect(self.hide) # type: ignore
        header_layout.addWidget(close_btn)
        
        layout.addLayout(header_layout)
        
        # Status Pill
        self.status_pill = StatusPill(self)
        layout.addWidget(self.status_pill)
        
        # Main Content Area (Placeholder for Chat)
        self.content_area = QFrame()
        self.content_area.setStyleSheet(f"""
            background-color: rgba(31, 34, 51, 0.4);
            border-radius: 12px;
            border: 1px solid rgba(180, 167, 214, 0.3);
        """)
        self.content_area.setSizePolicy(
            self.content_area.sizePolicy().horizontalPolicy(),
            self.content_area.sizePolicy().verticalPolicy()
        )
        layout.addWidget(self.content_area)
        
        # Input Area (Placeholder)
        input_label = QLabel("Waiting for command...")
        input_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        input_label.setStyleSheet(f"color: {CelestialColors.MOON_DUST.name()}; font-style: italic;")
        layout.addWidget(input_label)
        
        # Footer
        footer = QLabel("Phase 1: Foundation")
        footer.setFont(QFont("Segoe UI Variable Text", 8))
        footer.setStyleSheet(f"color: rgba(255,255,255,0.3);")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)

    def _apply_shadow(self):
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(0, 8)
        self.setGraphicsEffect(shadow)

    def paintEvent(self, event):
        """Paint the Celestial Glassmorphism background."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 1. Base Glass Tint
        bg_color = CelestialColors.DEEP_VOID
        bg_color.setAlphaF(0.85)  # High opacity for legibility
        
        painter.setBrush(QBrush(bg_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 24, 24)
        
        # 2. Gradient Border (Top-Left Light source)
        border_gradient = QLinearGradient(0, 0, self.width(), self.height())
        border_gradient.setColorAt(0.0, QColor(255, 255, 255, 100))
        border_gradient.setColorAt(1.0, QColor(255, 255, 255, 0))
        
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(border_gradient), 1.5))
        painter.drawRoundedRect(self.rect().adjusted(1,1,-1,-1), 24, 24)

    # === Dragging Logic ===
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            
    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()
