"""
PyXA - Python Extensible Agent
A Local-First Digital Operator for Windows 11

This is the main entry point for the PyXA application.
Theme: "Celestial Glassmorphism" (#2c435d)
"""

import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

# qfluentwidgets provides native Windows 11 Mica effects
from qfluentwidgets import (
    FluentWindow,
    setTheme,
    setThemeColor,
    Theme,
    NavigationItemPosition,
    FluentIcon,
)
from qfluentwidgets.components.widgets.frameless_window import FramelessWindow

from pyxa.ui.main_window import PyXAMainWindow


def main() -> None:
    """Initialize and run the PyXA application."""
    # Enable High DPI scaling for crisp UI on high-res displays
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    
    app = QApplication(sys.argv)
    
    # === Celestial Glassmorphism Theme Configuration ===
    # Primary color: #2c435d (deep celestial blue)
    setTheme(Theme.DARK)
    setThemeColor(QColor("#2c435d"))
    
    # Create and show the main window
    window = PyXAMainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
