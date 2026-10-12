# -*- coding: utf-8 -*-
"""
Global stylesheets for SecureScan AI Desktop Application
Dark professional theme with blue/cyan accents - airport security aesthetic
"""

# Color Palette
COLORS = {
    'bg_primary':     '#0A0E1A',   # Deep navy background
    'bg_secondary':   '#0F1526',   # Slightly lighter panels
    'bg_card':        '#141B2D',   # Card/panel background
    'bg_hover':       '#1A2238',   # Hover state
    'accent_blue':    '#0D6EFD',   # Primary blue
    'accent_cyan':    '#00D4FF',   # Cyan highlight
    'accent_green':   '#00C853',   # Safe/green alert
    'accent_yellow':  '#FFB300',   # Warning/yellow alert
    'accent_red':     '#FF1744',   # Danger/red alert
    'accent_orange':  '#FF6D00',   # Medium warning
    'text_primary':   '#E8EBF0',   # Primary text
    'text_secondary': '#8A93A8',   # Secondary/muted text
    'text_muted':     '#4A5568',   # Very muted
    'border_subtle':  '#1E2840',   # Subtle border
    'border_active':  '#0D6EFD',   # Active/focus border
    'glass_bg':       'rgba(13, 110, 253, 0.08)',  # Glassmorphism effect
}

GLOBAL_STYLE = """
/* ============================================================
   SecureScan AI - Global Stylesheet
   Dark professional theme for airport security system
   ============================================================ */

QMainWindow {
    background-color: #0A0E1A;
}

QWidget {
    background-color: #0A0E1A;
    color: #E8EBF0;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 12px;
}

/* ---- Scrollbars ---- */
QScrollBar:vertical {
    background: #0F1526;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #1E2840;
    border-radius: 4px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #0D6EFD;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #0F1526;
    height: 8px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #1E2840;
    border-radius: 4px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #0D6EFD;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ---- Menu Bar ---- */
QMenuBar {
    background-color: #0F1526;
    color: #E8EBF0;
    border-bottom: 1px solid #1E2840;
    padding: 2px;
}
QMenuBar::item {
    padding: 6px 12px;
    border-radius: 4px;
}
QMenuBar::item:selected {
    background-color: #1A2238;
    color: #00D4FF;
}
QMenu {
    background-color: #141B2D;
    color: #E8EBF0;
    border: 1px solid #1E2840;
    border-radius: 6px;
    padding: 4px;
}
QMenu::item {
    padding: 8px 24px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #1A2238;
    color: #00D4FF;
}
QMenu::separator {
    height: 1px;
    background: #1E2840;
    margin: 4px 0;
}

/* ---- Tab Widget ---- */
QTabWidget::pane {
    border: 1px solid #1E2840;
    background-color: #0F1526;
    border-radius: 0 6px 6px 6px;
}
QTabBar::tab {
    background-color: #0A0E1A;
    color: #8A93A8;
    padding: 10px 20px;
    border: 1px solid #1E2840;
    border-bottom: none;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background-color: #0F1526;
    color: #00D4FF;
    border-color: #0D6EFD;
    border-bottom: 2px solid #00D4FF;
}
QTabBar::tab:hover {
    background-color: #1A2238;
    color: #E8EBF0;
}

/* ---- Push Buttons ---- */
QPushButton {
    background-color: #141B2D;
    color: #E8EBF0;
    border: 1px solid #1E2840;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
    font-size: 12px;
}
QPushButton:hover {
    background-color: #1A2238;
    border-color: #0D6EFD;
    color: #00D4FF;
}
QPushButton:pressed {
    background-color: #0D6EFD;
    color: white;
}
QPushButton:disabled {
    background-color: #0F1526;
    color: #4A5568;
    border-color: #1E2840;
}

/* ---- Line Edit ---- */
QLineEdit {
    background-color: #141B2D;
    color: #E8EBF0;
    border: 1px solid #1E2840;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
    selection-background-color: #0D6EFD;
}
QLineEdit:focus {
    border-color: #00D4FF;
    background-color: #1A2238;
}
QLineEdit::placeholder {
    color: #4A5568;
}

/* ---- ComboBox ---- */
QComboBox {
    background-color: #141B2D;
    color: #E8EBF0;
    border: 1px solid #1E2840;
    border-radius: 6px;
    padding: 7px 12px;
    font-size: 12px;
    min-width: 120px;
}
QComboBox:hover {
    border-color: #0D6EFD;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 6px solid #8A93A8;
    width: 0;
    height: 0;
}
QComboBox QAbstractItemView {
    background-color: #141B2D;
    color: #E8EBF0;
    border: 1px solid #1E2840;
    border-radius: 6px;
    selection-background-color: #1A2238;
    selection-color: #00D4FF;
}

/* ---- Spin Box ---- */
QSpinBox, QDoubleSpinBox {
    background-color: #141B2D;
    color: #E8EBF0;
    border: 1px solid #1E2840;
    border-radius: 6px;
    padding: 7px 12px;
    font-size: 12px;
}
QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #00D4FF;
}

/* ---- Slider ---- */
QSlider::groove:horizontal {
    height: 4px;
    background: #1E2840;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #0D6EFD;
    border: 2px solid #00D4FF;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0D6EFD, stop:1 #00D4FF);
    border-radius: 2px;
}

/* ---- Progress Bar ---- */
QProgressBar {
    background-color: #1E2840;
    border-radius: 6px;
    border: none;
    height: 8px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0D6EFD, stop:1 #00D4FF);
    border-radius: 6px;
}

/* ---- Check Box ---- */
QCheckBox {
    color: #E8EBF0;
    spacing: 8px;
    font-size: 12px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 2px solid #1E2840;
    border-radius: 4px;
    background: #141B2D;
}
QCheckBox::indicator:checked {
    background: #0D6EFD;
    border-color: #0D6EFD;
}
QCheckBox::indicator:hover {
    border-color: #00D4FF;
}

/* ---- Table Widget ---- */
QTableWidget {
    background-color: #0F1526;
    gridline-color: #1E2840;
    color: #E8EBF0;
    border: 1px solid #1E2840;
    border-radius: 6px;
    font-size: 11px;
    selection-background-color: #1A2238;
    alternate-background-color: #141B2D;
}
QTableWidget::item {
    padding: 6px 10px;
    border: none;
}
QTableWidget::item:selected {
    background-color: #1A2238;
    color: #00D4FF;
}
QHeaderView::section {
    background-color: #141B2D;
    color: #8A93A8;
    padding: 8px 10px;
    border: none;
    border-bottom: 1px solid #1E2840;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* ---- Group Box ---- */
QGroupBox {
    border: 1px solid #1E2840;
    border-radius: 8px;
    margin-top: 16px;
    padding-top: 8px;
    font-weight: 600;
    color: #8A93A8;
    font-size: 11px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    top: -8px;
    padding: 0 6px;
    background-color: #0A0E1A;
    color: #00D4FF;
    font-size: 11px;
    letter-spacing: 0.5px;
}

/* ---- Label ---- */
QLabel {
    color: #E8EBF0;
    background: transparent;
}

/* ---- Tooltip ---- */
QToolTip {
    background-color: #141B2D;
    color: #E8EBF0;
    border: 1px solid #0D6EFD;
    border-radius: 4px;
    padding: 6px 10px;
    font-size: 11px;
}

/* ---- Status Bar ---- */
QStatusBar {
    background-color: #0F1526;
    color: #8A93A8;
    border-top: 1px solid #1E2840;
    padding: 4px;
    font-size: 11px;
}
QStatusBar::item {
    border: none;
}

/* ---- Splitter ---- */
QSplitter::handle {
    background: #1E2840;
}
QSplitter::handle:horizontal {
    width: 2px;
}
QSplitter::handle:vertical {
    height: 2px;
}

/* ---- Frame ---- */
QFrame[frameShape="4"],
QFrame[frameShape="5"] {
    color: #1E2840;
}
"""

# Additional component-specific styles
SIDEBAR_BUTTON_STYLE = """
QPushButton {
    background-color: transparent;
    color: #8A93A8;
    border: none;
    border-radius: 8px;
    padding: 12px 16px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #141B2D;
    color: #E8EBF0;
    border: none;
}
QPushButton:checked {
    background-color: rgba(13, 110, 253, 0.15);
    color: #00D4FF;
    border-left: 3px solid #00D4FF;
}
"""

ALERT_RED_STYLE = """
QFrame {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 rgba(255,23,68,0.2), stop:1 rgba(255,23,68,0.05));
    border: 2px solid #FF1744;
    border-radius: 10px;
}
"""

ALERT_YELLOW_STYLE = """
QFrame {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 rgba(255,179,0,0.2), stop:1 rgba(255,179,0,0.05));
    border: 2px solid #FFB300;
    border-radius: 10px;
}
"""

ALERT_GREEN_STYLE = """
QFrame {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 rgba(0,200,83,0.2), stop:1 rgba(0,200,83,0.05));
    border: 2px solid #00C853;
    border-radius: 10px;
}
"""

CARD_STYLE = """
QFrame {
    background-color: #141B2D;
    border: 1px solid #1E2840;
    border-radius: 10px;
}
"""

PRIMARY_BUTTON_STYLE = """
QPushButton {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #0D6EFD, stop:1 #0056CC);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
}
QPushButton:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #1A7FFF, stop:1 #0D6EFD);
    color: white;
}
QPushButton:pressed {
    background: #0056CC;
    color: white;
}
QPushButton:disabled {
    background: #1E2840;
    color: #4A5568;
}
"""

DANGER_BUTTON_STYLE = """
QPushButton {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #FF1744, stop:1 #C62828);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
}
QPushButton:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #FF4569, stop:1 #FF1744);
    color: white;
}
QPushButton:pressed {
    background: #C62828;
    color: white;
}
"""

SUCCESS_BUTTON_STYLE = """
QPushButton {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #00C853, stop:1 #00962E);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
}
QPushButton:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #33D673, stop:1 #00C853);
    color: white;
}
QPushButton:pressed {
    background: #00962E;
    color: white;
}
"""
