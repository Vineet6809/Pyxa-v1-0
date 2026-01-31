"""
PyXA Main Window - The "Obsidian" Solid Shell (Modern v3)

User requested "Modern AI UI" and explicitly rejected "Glassmorphism".
This v3 design focuses on:
- Solid, Opaque Backgrounds (Deep Obsidian/Black).
- High Contrast Borders (Thin, clean).
- "Card" aesthetic rather than "Glass pane".
- Cyber/Tech accents (Neon Cyan/Purple) for the "AI" feel.

Phase 10: Functionalized with Chat Stream & Input.
"""

import sys
import math
import textwrap
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QHBoxLayout,
    QApplication,
    QGraphicsDropShadowEffect,
    QPushButton,
    QFrame,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QDialog,
    QComboBox,
    QFormLayout,
    QDialogButtonBox
)
from PyQt6.QtCore import Qt, QPoint, QPointF, QSize, pyqtSignal, QPropertyAnimation, QEasingCurve, QTimer, QRectF
from PyQt6.QtGui import (
    QFont, QColor, QPainter, QBrush, QPen, QLinearGradient, 
    QRadialGradient, QCursor, QPainterPath, QConicalGradient
)

from pyxa.core.agent_loop import agent_loop, AgentPhase
from pyxa.core.config import get_config, MODEL_PRESETS
from pyxa.ipc.godot_bridge import godot_bridge

# Disable Fluent/Mica interactions as user requested NO glassmorphism
HAS_FLUENT = False


# ============================================================================
# SETTINGS DIALOG
# ============================================================================

class SettingsDialog(QDialog):
    """Configuration dialog for Brain and UI settings."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PyXA Settings")
        self.setFixedWidth(400)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: #09090b;
                color: #f4f4f5;
            }}
            QLabel {{
                color: #f4f4f5;
                font-size: 10pt;
            }}
            QLineEdit, QComboBox {{
                background-color: #18181b;
                border: 1px solid #27272a;
                border-radius: 6px;
                padding: 8px;
                color: #f4f4f5;
                min-height: 20px;
            }}
            QLineEdit:focus, QComboBox:focus {{
                border: 1px solid #8b5cf6;
            }}
            QPushButton {{
                background-color: #8b5cf6;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #a78bfa;
            }}
        """)
        
        self._init_ui()
        self._load_settings()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)
        
        # Title
        title = QLabel("⚙️ Brain Settings")
        title.setFont(QFont("Segoe UI Variable Display", 14, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Form
        form = QFormLayout()
        form.setSpacing(12)
        
        # Provider
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["cloud", "local"])
        self.provider_combo.currentTextChanged.connect(self._on_provider_changed)
        form.addRow("Provider:", self.provider_combo)
        
        # Cloud Provider Preset
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["deepseek", "openai", "gemini", "groq"])
        self.preset_combo.currentTextChanged.connect(self._on_preset_changed)
        form.addRow("Cloud Service:", self.preset_combo)
        
        # API Key
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setPlaceholderText("Enter your API key...")
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("API Key:", self.api_key_edit)
        
        # Model
        self.model_combo = QComboBox()
        form.addRow("Model:", self.model_combo)
        
        layout.addLayout(form)
        
        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save_settings)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def _load_settings(self):
        """Load current settings into UI."""
        config = get_config().config.brain
        
        # Set provider
        idx = self.provider_combo.findText(config.provider)
        if idx >= 0:
            self.provider_combo.setCurrentIndex(idx)
        
        # Set API key
        self.api_key_edit.setText(config.api_key)
        
        # Determine preset from base_url
        for preset_name, preset in MODEL_PRESETS.items():
            if preset.get("base_url") == config.base_url:
                idx = self.preset_combo.findText(preset_name)
                if idx >= 0:
                    self.preset_combo.setCurrentIndex(idx)
                break
        
        # Load models for current preset
        self._on_preset_changed(self.preset_combo.currentText())
        
        # Set model
        idx = self.model_combo.findText(config.model)
        if idx >= 0:
            self.model_combo.setCurrentIndex(idx)
    
    def _on_provider_changed(self, provider: str):
        """Enable/disable cloud settings based on provider."""
        is_cloud = provider == "cloud"
        self.preset_combo.setEnabled(is_cloud)
        self.api_key_edit.setEnabled(is_cloud)
        self.model_combo.setEnabled(is_cloud)
    
    def _on_preset_changed(self, preset_name: str):
        """Update model list when preset changes."""
        preset = MODEL_PRESETS.get(preset_name, {})
        models = preset.get("models", [])
        
        self.model_combo.clear()
        self.model_combo.addItems(models)
    
    def _save_settings(self):
        """Save settings to config."""
        config_mgr = get_config()
        
        provider = self.provider_combo.currentText()
        preset_name = self.preset_combo.currentText()
        preset = MODEL_PRESETS.get(preset_name, {})
        
        config_mgr.update_brain(
            provider=provider,
            api_key=self.api_key_edit.text(),
            base_url=preset.get("base_url", ""),
            model=self.model_combo.currentText()
        )
        
        self.accept() 


class ModernColors:
    """The Obsidian/Cyber Palette."""
    BACKGROUND = QColor("#09090b")     # Zinc 950 (Solid Black/Grey)
    SURFACE = QColor("#18181b")        # Zinc 900 (Card Surface)
    BORDER = QColor("#27272a")         # Zinc 800
    
    ACCENT_PRIMARY = QColor("#8b5cf6") # Violet (AI feel)
    ACCENT_GLOW = QColor("#a78bfa")
    
    TEXT_MAIN = QColor("#f4f4f5")      # Zinc 100
    TEXT_SUB = QColor("#a1a1aa")       # Zinc 400
    
    STATUS_GREEN = QColor("#10b981")   # Emerald
    STATUS_AMBER = QColor("#f59e0b")
    STATUS_RED = QColor("#ef4444")
    
    # Message Colors
    MSG_USER_BG = QColor("#27272a")
    MSG_AI_BG = QColor("#2e1065")      # Deep Violet
    MSG_THOUGHT = QColor("#18181b")    # Subtle


class PulseIndicator(QWidget):
    """A glowing, pulsing status indicator (Solid/Tech style)."""
    def __init__(self, parent=None, color=ModernColors.STATUS_GREEN):
        super().__init__(parent)
        self.setFixedSize(14, 14)
        self._color = color
        self._anim_value = 0.0
        
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_anim)
        self._timer.start(200)  # OPTIMIZED: 50ms -> 200ms (5 FPS instead of 20) 
        
    def set_color(self, color: QColor):
        self._color = color
        self.update()
        
    def _update_anim(self):
        self._anim_value += 0.6  # OPTIMIZED: Larger step for slower timer
        if self._anim_value > 6.28:  # Full cycle
            self._anim_value = 0
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QPointF(float(self.rect().center().x()), float(self.rect().center().y()))
        
        # 1. Solid Core
        painter.setBrush(QBrush(self._color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(c, 4.0, 4.0)
        
        # 2. Tech Ring (Non-filled, sharp stroke)
        # Expands and fades
        ring_size = 5.0 + math.sin(self._anim_value) * 3.0
        alpha = int((1.0 - (math.sin(self._anim_value))) * 200) # Fade out as it expands
        
        ring_color = QColor(self._color)
        ring_color.setAlpha(max(0, min(255, alpha)))
        
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(ring_color, 1.5))
        painter.drawEllipse(c, ring_size, ring_size)


class SolidStatusPill(QFrame):
    """Solid card style status pill."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(50)
        # Modern CSS styling for Solid UI
        self.setStyleSheet(f"""
            SolidStatusPill {{
                background-color: {ModernColors.SURFACE.name()};
                border: 1px solid {ModernColors.BORDER.name()};
                border-radius: 12px;
            }}
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(12)
        
        self.pulse = PulseIndicator(color=ModernColors.STATUS_GREEN)
        layout.addWidget(self.pulse)
        
        self.label = QLabel("PyXA Online")
        self.label.setFont(QFont("Segoe UI Variable Display", 10, QFont.Weight.DemiBold))
        self.label.setStyleSheet(f"color: {ModernColors.TEXT_MAIN.name()}; border: none; background: transparent;")
        layout.addWidget(self.label)
        
        layout.addStretch()
        
    def update_status(self, phase: str):
        text = phase.title()
        self.label.setText(f"PyXA {text}")
        
        color_map = {
            AgentPhase.IDLE.value: ModernColors.STATUS_GREEN,
            AgentPhase.OBSERVING.value: ModernColors.STATUS_AMBER,
            AgentPhase.ACTING.value: ModernColors.ACCENT_PRIMARY,
            AgentPhase.HALTED.value: ModernColors.STATUS_RED
        }
        c = color_map.get(phase, ModernColors.TEXT_SUB)
        self.pulse.set_color(c)


class ChatBubble(QWidget):
    """A single chat message bubble."""
    def __init__(self, author: str, text: str):
        super().__init__()
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 4, 0, 4)
        
        # Author Label
        author_lbl = QLabel(author.upper())
        author_lbl.setFont(QFont("Segoe UI Variable Small", 7, QFont.Weight.Bold))
        
        # Message Body
        msg_lbl = QLabel(text)
        msg_lbl.setFont(QFont("Segoe UI Variable Text", 10))
        msg_lbl.setWordWrap(True)
        msg_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        
        # Styling based on Author
        bg_color = ModernColors.SURFACE.name()
        border_color = ModernColors.BORDER.name()
        text_color = ModernColors.TEXT_MAIN.name()
        
        if author == "User":
            bg_color = ModernColors.MSG_USER_BG.name()
            author_lbl.setStyleSheet(f"color: {ModernColors.ACCENT_GLOW.name()};")
        elif author == "PyXA":
            bg_color = ModernColors.MSG_AI_BG.name()
            author_lbl.setStyleSheet(f"color: {ModernColors.ACCENT_PRIMARY.name()};")
        elif author in ["System", "Thought"]:
            bg_color = ModernColors.BACKGROUND.name()
            text_color = ModernColors.TEXT_SUB.name()
            author_lbl.setStyleSheet(f"color: {ModernColors.TEXT_SUB.name()};")
            msg_lbl.setFont(QFont("Consolas", 9, QFont.Weight.Light)) # Code font for thoughts
            
        self.container = QFrame()
        self.container.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border: 1px solid {border_color};
                border-radius: 8px;
            }}
        """)
        
        c_layout = QVBoxLayout(self.container)
        c_layout.setContentsMargins(12, 8, 12, 8)
        c_layout.addWidget(author_lbl)
        c_layout.addWidget(msg_lbl)
        
        msg_lbl.setStyleSheet(f"color: {text_color}; border: none; background: transparent;")
        author_lbl.setStyleSheet(author_lbl.styleSheet() + "border: none; background: transparent;")
        
        self.layout.addWidget(self.container)

    def sizeHint(self):
        return self.layout.sizeHint()


class PyXAMainWindow(QWidget):
    """The Solid Modern Sidecar (Functional V3)."""
    
    SIDECAR_WIDTH = 380
    SIDECAR_HEIGHT = 700
    
    def __init__(self):
        super().__init__()
        
        # Frameless, but OPAQUE
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground) 
        
        self.setFixedSize(self.SIDECAR_WIDTH, self.SIDECAR_HEIGHT)
        self._position_sidecar()
        
        self._drag_pos = QPoint()
        self._init_ui()
        
        # Deep Shadow for "Floating" effect
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(60)
        shadow.setColor(QColor(0, 0, 0, 180))
        shadow.setOffset(0, 15)
        self.setGraphicsEffect(shadow)
        
        self._init_agent()

    def _init_agent(self):
        self.agent = agent_loop
        self.agent.phase_changed.connect(self.status_pill.update_status)
        # Connect Chat Stream
        self.agent.ui_log_signal.connect(self.append_message)
        self.agent.start()

    def _position_sidecar(self):
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = geo.right() - self.SIDECAR_WIDTH - 24
            y = geo.top() + 64
            self.move(x, y)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        
        # -- Header --
        header = QHBoxLayout()
        title = QLabel("PYXA /// OS")
        title.setFont(QFont("Segoe UI Variable Display", 14, QFont.Weight.Black))
        title.setStyleSheet(f"color: {ModernColors.ACCENT_PRIMARY.name()}; letter-spacing: 1px;")
        header.addWidget(title)
        
        # Provider Badge
        self.provider_badge = QLabel("☁️ Cloud")
        self.provider_badge.setFont(QFont("Segoe UI", 8))
        self.provider_badge.setStyleSheet(f"""
            QLabel {{
                color: {ModernColors.TEXT_SUB.name()};
                background: {ModernColors.SURFACE.name()};
                padding: 4px 8px;
                border-radius: 10px;
            }}
        """)
        header.addWidget(self.provider_badge)
        
        header.addStretch()
        
        # Settings Button
        settings_btn = QPushButton("⚙")
        settings_btn.setFixedSize(32, 32)
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.setStyleSheet(f"""
            QPushButton {{
                color: {ModernColors.TEXT_SUB.name()};
                border: none;
                background: {ModernColors.SURFACE.name()};
                border-radius: 16px;
                font-size: 14pt;
            }}
            QPushButton:hover {{
                background: {ModernColors.ACCENT_PRIMARY.name()};
                color: white;
            }}
        """)
        settings_btn.clicked.connect(self._open_settings)
        header.addWidget(settings_btn)
        
        close = QPushButton("✕")
        close.setFixedSize(32, 32)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setStyleSheet(f"""
            QPushButton {{
                color: {ModernColors.TEXT_SUB.name()};
                border: none;
                background: {ModernColors.SURFACE.name()};
                border-radius: 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: {ModernColors.STATUS_RED.name()};
                color: white;
            }}
        """)
        close.clicked.connect(self.hide)
        header.addWidget(close)
        layout.addLayout(header)
        
        # -- Status --
        self.status_pill = SolidStatusPill(self)
        layout.addWidget(self.status_pill)
        
        # -- Chat Stream (Replaces static Card) --
        self.chat_list = QListWidget()
        self.chat_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.chat_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.chat_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {ModernColors.SURFACE.name()};
                border: 1px solid {ModernColors.BORDER.name()};
                border-radius: 16px;
                outline: none;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
            }}
            QScrollBar::handle:vertical {{
                background: {ModernColors.BORDER.name()};
                border-radius: 3px;
            }}
        """)
        layout.addWidget(self.chat_list)
        
        # Add Welcome Message
        self.append_message("System", "PyXA Kernel Loaded. Waiting for input...")
        
        # -- Quick Actions Bar --
        quick_actions = QHBoxLayout()
        quick_actions.setSpacing(8)
        
        # Stop/Start Button (Toggle)
        self.stop_btn = QPushButton("⏹ Stop")
        self.stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._agent_running = True
        self._update_stop_button_style()
        self.stop_btn.clicked.connect(self._toggle_agent)
        quick_actions.addWidget(self.stop_btn)
        
        # Toggle Avatar Button
        self.avatar_btn = QPushButton("👁 Hide Avatar")
        self.avatar_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.avatar_btn.setStyleSheet(f"""
            QPushButton {{
                background: {ModernColors.SURFACE.name()};
                color: {ModernColors.TEXT_MAIN.name()};
                border: 1px solid {ModernColors.BORDER.name()};
                border-radius: 16px;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background: {ModernColors.BORDER.name()};
            }}
        """)
        self.avatar_btn.clicked.connect(self._toggle_avatar)
        quick_actions.addWidget(self.avatar_btn)
        
        quick_actions.addStretch()
        
        # Token Counter
        self.token_label = QLabel("Tokens: 0")
        self.token_label.setFont(QFont("Consolas", 8))
        self.token_label.setStyleSheet(f"color: {ModernColors.TEXT_SUB.name()};")
        quick_actions.addWidget(self.token_label)
        
        layout.addLayout(quick_actions)
        
        # -- Input --
        self.input_field = QLineEdit()
        self.input_field.setFixedHeight(56)
        self.input_field.setPlaceholderText("Command Line... (Ctrl+Enter to send)")
        self.input_field.setStyleSheet(f"""
            QLineEdit {{
                background-color: {ModernColors.SURFACE.name()};
                border: 1px solid {ModernColors.BORDER.name()};
                border-radius: 28px;
                padding-left: 20px;
                padding-right: 20px;
                color: {ModernColors.TEXT_MAIN.name()};
                font-size: 11pt;
                selection-background-color: {ModernColors.ACCENT_PRIMARY.name()};
            }}
            QLineEdit:focus {{
                border: 1px solid {ModernColors.ACCENT_PRIMARY.name()};
                background-color: #202024;
            }}
        """)
        self.input_field.returnPressed.connect(self._handle_input)
        layout.addWidget(self.input_field)
        
        # Avatar visibility state
        self._avatar_visible = True

    def _handle_input(self):
        text = self.input_field.text().strip()
        if not text:
            return
            
        # Clear field
        self.input_field.clear()
        
        # Send to Agent (via Thread Safe Queue)
        # Note: We don't display "User" message here directly if we trust the AgentLoop to echo it back
        # via ui_log_signal. But for responsiveness, showing it immediately is better.
        # However, checking agent_loop.py, it DOES emit "User" log when it gets from queue.
        # So we can just send it.
        self.agent.ui_input_queue.put(text)

    def append_message(self, author: str, text: str):
        """Append a new bubble to the chat."""
        # Create Widget
        bubble = ChatBubble(author, text)
        
        # Create List Item
        item = QListWidgetItem(self.chat_list)
        item.setSizeHint(bubble.sizeHint())
        
        # Add to list
        self.chat_list.addItem(item)
        self.chat_list.setItemWidget(item, bubble)
        
        # Scroll to bottom
        self.chat_list.scrollToBottom()
    
    def _open_settings(self):
        """Open the settings dialog."""
        dialog = SettingsDialog(self)
        if dialog.exec():
            # Settings saved, update UI
            self.update_provider_badge()
            self.append_message("System", "Settings updated. Restart may be required for some changes.")
    
    def _toggle_agent(self):
        """Toggle agent between running and stopped."""
        if self._agent_running:
            # Stop the agent
            if hasattr(self, 'agent') and self.agent:
                self.agent.request_stop()
            self._agent_running = False
            self.append_message("System", "Agent stopped.")
        else:
            # Start the agent
            if hasattr(self, 'agent') and self.agent:
                self.agent.request_resume()
                self.agent.start()
            self._agent_running = True
            self.append_message("System", "Agent resumed.")
        
        self._update_stop_button_style()
    
    def _update_stop_button_style(self):
        """Update stop/start button appearance."""
        if self._agent_running:
            self.stop_btn.setText("⏹ Stop")
            self.stop_btn.setStyleSheet(f"""
                QPushButton {{
                    background: {ModernColors.STATUS_RED.name()};
                    color: white;
                    border: none;
                    border-radius: 16px;
                    padding: 8px 16px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background: #dc2626;
                }}
            """)
        else:
            self.stop_btn.setText("▶ Start")
            self.stop_btn.setStyleSheet(f"""
                QPushButton {{
                    background: {ModernColors.STATUS_GREEN.name()};
                    color: white;
                    border: none;
                    border-radius: 16px;
                    padding: 8px 16px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background: #059669;
                }}
            """)
    
    def _stop_agent(self):
        """Stop the agent loop (legacy, now uses _toggle_agent)."""
        self._toggle_agent()
    
    def _toggle_avatar(self):
        """Toggle avatar visibility by sending command to Godot."""
        self._avatar_visible = not self._avatar_visible
        
        if self._avatar_visible:
            self.avatar_btn.setText("👁 Hide Avatar")
            # Send show command to Godot
            godot_bridge.send_command("show_avatar")
            self.append_message("System", "Avatar shown.")
        else:
            self.avatar_btn.setText("👁 Show Avatar")
            # Send hide command to Godot
            godot_bridge.send_command("hide_avatar")
            self.append_message("System", "Avatar hidden.")
    
    def update_tokens(self, input_tokens: int, output_tokens: int):
        """Update the token counter display."""
        total = input_tokens + output_tokens
        self.token_label.setText(f"Tokens: {total:,}")
    
    def update_provider_badge(self):
        """Update the provider badge based on current config."""
        config = get_config().config.brain
        if config.provider == "cloud":
            self.provider_badge.setText("☁️ Cloud")
        else:
            self.provider_badge.setText("💻 Local")

    def paintEvent(self, event):
        """Paint solid background with rounded corners."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect()
        
        # Solid Background
        painter.setBrush(QBrush(ModernColors.BACKGROUND))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(rect, 24, 24)
        
        # Subtle Border
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(ModernColors.BORDER, 2))
        painter.drawRoundedRect(rect.adjusted(1,1,-1,-1), 24, 24)

    # Mouse Drag
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
