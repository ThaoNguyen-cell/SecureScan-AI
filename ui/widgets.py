# -*- coding: utf-8 -*-
"""
Custom widgets for SecureScan AI
Reusable UI components with premium dark theme
"""

import math
import time
from typing import List, Optional

from PyQt5.QtWidgets import (
    QWidget, QLabel, QFrame, QVBoxLayout, QHBoxLayout,
    QPushButton, QGraphicsDropShadowEffect, QSizePolicy,
    QProgressBar, QScrollArea
)
from PyQt5.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
    pyqtSignal, QRect, QPoint, QSize, pyqtProperty
)
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QFontMetrics,
    QLinearGradient, QRadialGradient, QPainterPath,
    QPixmap, QIcon, QPalette
)


# ──────────────────────────────────────────────────────────────────────────────
# Alert Level Banner
# ──────────────────────────────────────────────────────────────────────────────

class AlertBanner(QWidget):
    """Animated full-width alert banner showing current threat level."""

    COLORS = {
        'green':  ('#00C853', '#00962E', '✅ THÔNG QUA',       'Không phát hiện vật phẩm bất thường'),
        'yellow': ('#FFB300', '#E65100', '⚠️ BẤT THƯỜNG',     'Phát hiện vật phẩm nguy hiểm tiềm tàng'),
        'red':    ('#FF1744', '#B71C1C', '🚨 BẤT THƯỜNG',     'PHÁT HIỆN VẬT PHẨM CỰC KỲ NGUY HIỂM'),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._level = 'green'
        self._alpha = 255
        self._blink = False
        self.setMinimumHeight(80)
        self.setMaximumHeight(80)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 0, 24, 0)

        self.icon_label = QLabel()
        self.icon_label.setFont(QFont("Segoe UI Emoji", 24))
        self.icon_label.setFixedWidth(50)
        self.icon_label.setAlignment(Qt.AlignCenter)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        self.title_label = QLabel()
        self.title_label.setFont(QFont("Segoe UI", 16, QFont.Bold))

        self.subtitle_label = QLabel()
        self.subtitle_label.setFont(QFont("Segoe UI", 10))
        self.subtitle_label.setStyleSheet("color: rgba(255,255,255,0.75);")

        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.subtitle_label)

        self.confidence_label = QLabel()
        self.confidence_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.confidence_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        layout.addWidget(self.icon_label)
        layout.addLayout(text_layout, stretch=1)
        layout.addWidget(self.confidence_label)

        self._blink_timer = QTimer(self)
        self._blink_timer.timeout.connect(self._blink_tick)

        self.set_level('green')

    def set_level(self, level: str, detail: str = '', confidence: float = 0.0):
        self._level = level
        color_main, color_dark, title, subtitle = self.COLORS[level]

        style = f"""
            QWidget {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {color_main}CC, stop:0.5 {color_main}99, stop:1 {color_dark}55);
                border-radius: 10px;
            }}
        """
        self.setStyleSheet(style)
        self.title_label.setText(title)
        self.title_label.setStyleSheet(f"color: white; font-weight: bold;")
        self.subtitle_label.setText(detail if detail else subtitle)

        if level == 'red':
            self._blink_timer.start(500)
            if confidence > 0:
                self.confidence_label.setText(f"Tin cậy: {confidence*100:.1f}%")
                self.confidence_label.setStyleSheet("color: white; font-weight: bold;")
        else:
            self._blink_timer.stop()
            self.setVisible(True)
            if confidence > 0:
                self.confidence_label.setText(f"Tin cậy: {confidence*100:.1f}%")
                self.confidence_label.setStyleSheet("color: rgba(255,255,255,0.85);")
            else:
                self.confidence_label.setText("")

    def _blink_tick(self):
        self._blink = not self._blink
        op = "CC" if self._blink else "88"
        c_main, c_dark, _, _ = self.COLORS['red']
        self.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {c_main}{op}, stop:0.5 {c_main}88, stop:1 {c_dark}55);
                border-radius: 10px;
            }}
        """)


# ──────────────────────────────────────────────────────────────────────────────
# Stat Card
# ──────────────────────────────────────────────────────────────────────────────

class StatCard(QFrame):
    """Small statistic card shown in the dashboard header."""

    def __init__(self, title: str, value: str, color: str, icon: str = '', parent=None):
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setStyleSheet(f"""
            QFrame#StatCard {{
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-top: 3px solid {color};
                border-radius: 10px;
                padding: 4px;
            }}
        """)
        self.setMinimumWidth(140)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)

        header = QHBoxLayout()
        icon_lbl = QLabel(icon)
        icon_lbl.setFont(QFont("Segoe UI Emoji", 18))
        icon_lbl.setFixedWidth(32)
        header.addWidget(icon_lbl)
        header.addStretch()

        self.value_label = QLabel(value)
        self.value_label.setFont(QFont("Segoe UI", 26, QFont.Bold))
        self.value_label.setStyleSheet(f"color: {color};")

        self.title_label = QLabel(title)
        self.title_label.setFont(QFont("Segoe UI", 10))
        self.title_label.setStyleSheet("color: #8A93A8;")

        layout.addLayout(header)
        layout.addWidget(self.value_label)
        layout.addWidget(self.title_label)

        # Drop shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(color))
        shadow.setOffset(0, 4)
        shadow.setBlurRadius(15)
        self.setGraphicsEffect(shadow)

    def update_value(self, value: str):
        self.value_label.setText(str(value))


# ──────────────────────────────────────────────────────────────────────────────
# Circular Gauge
# ──────────────────────────────────────────────────────────────────────────────

class CircularGauge(QWidget):
    """Circular progress gauge for confidence / accuracy display."""

    def __init__(self, title='', color='#0D6EFD', parent=None):
        super().__init__(parent)
        self._value = 0.0
        self._title = title
        self._color = QColor(color)
        self.setMinimumSize(120, 120)
        self.setMaximumSize(140, 140)

    def setValue(self, v: float):
        self._value = max(0.0, min(1.0, v))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2
        r = min(w, h) // 2 - 10

        # Track
        p.setPen(QPen(QColor('#1E2840'), 8, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(cx - r, cy - r, 2*r, 2*r, 225 * 16, -270 * 16)

        # Value arc
        if self._value > 0:
            grad = QConicalGradient = None
            span = int(-self._value * 270 * 16)
            p.setPen(QPen(self._color, 8, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(cx - r, cy - r, 2*r, 2*r, 225 * 16, span)

        # Center text
        p.setPen(QPen(QColor('#E8EBF0')))
        p.setFont(QFont("Segoe UI", 14, QFont.Bold))
        p.drawText(QRect(0, cy - 18, w, 28), Qt.AlignCenter, f"{self._value*100:.0f}%")

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QPen(QColor('#8A93A8')))
        p.drawText(QRect(0, cy + 12, w, 18), Qt.AlignCenter, self._title)


# ──────────────────────────────────────────────────────────────────────────────
# Detection Item Widget
# ──────────────────────────────────────────────────────────────────────────────

class DetectionItemWidget(QFrame):
    """Single detection result item card."""

    LEVEL_COLORS = {
        'red':    ('#FF1744', '#FF174422'),
        'yellow': ('#FFB300', '#FFB30022'),
        'green':  ('#00C853', '#00C85322'),
    }

    def __init__(self, label: str, label_vi: str, confidence: float,
                 level: str, emoji: str = '⚠️', parent=None):
        super().__init__(parent)
        color, bg = self.LEVEL_COLORS.get(level, self.LEVEL_COLORS['yellow'])

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {color}55;
                border-left: 4px solid {color};
                border-radius: 8px;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)

        emoji_lbl = QLabel(emoji)
        emoji_lbl.setFont(QFont("Segoe UI Emoji", 16))
        emoji_lbl.setFixedWidth(30)

        name_layout = QVBoxLayout()
        name_layout.setSpacing(2)

        vi_lbl = QLabel(label_vi)
        vi_lbl.setFont(QFont("Segoe UI", 12, QFont.Bold))
        vi_lbl.setStyleSheet(f"color: {color};")

        en_lbl = QLabel(label)
        en_lbl.setFont(QFont("Segoe UI", 9))
        en_lbl.setStyleSheet("color: #8A93A8;")

        name_layout.addWidget(vi_lbl)
        name_layout.addWidget(en_lbl)

        conf_lbl = QLabel(f"{confidence*100:.1f}%")
        conf_lbl.setFont(QFont("Segoe UI", 14, QFont.Bold))
        conf_lbl.setStyleSheet(f"color: {color};")
        conf_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        layout.addWidget(emoji_lbl)
        layout.addLayout(name_layout, stretch=1)
        layout.addWidget(conf_lbl)


# ──────────────────────────────────────────────────────────────────────────────
# Log Entry Widget
# ──────────────────────────────────────────────────────────────────────────────

class LogEntryWidget(QFrame):
    """Single activity log entry."""

    LEVEL_COLORS = {
        'red':    '#FF174488',
        'yellow': '#FFB30088',
        'green':  '#00C85388',
        'info':   '#0D6EFD88',
    }

    def __init__(self, timestamp: str, message: str, level: str = 'info', parent=None):
        super().__init__(parent)
        color = self.LEVEL_COLORS.get(level, self.LEVEL_COLORS['info'])

        self.setStyleSheet(f"""
            QFrame {{
                background-color: #0F1526;
                border-left: 3px solid {color};
                border-radius: 0;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)

        time_lbl = QLabel(timestamp)
        time_lbl.setFont(QFont("Consolas", 9))
        time_lbl.setStyleSheet("color: #4A5568;")
        time_lbl.setFixedWidth(80)

        msg_lbl = QLabel(message)
        msg_lbl.setFont(QFont("Segoe UI", 10))
        msg_lbl.setStyleSheet("color: #E8EBF0;")
        msg_lbl.setWordWrap(True)

        layout.addWidget(time_lbl)
        layout.addWidget(msg_lbl, stretch=1)


# ──────────────────────────────────────────────────────────────────────────────
# Scan Line Animation Widget
# ──────────────────────────────────────────────────────────────────────────────

class ScanLineOverlay(QWidget):
    """Animates a scanning line over the X-ray image during processing."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._pos = 0.0
        self._active = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._pos = 0.0
        self._active = True
        self._timer.start(16)
        self.show()

    def stop(self):
        self._active = False
        self._timer.stop()
        self.update()
        self.hide()

    def _tick(self):
        self._pos += 0.012
        if self._pos > 1.0:
            self._pos = 0.0
        self.update()

    def paintEvent(self, event):
        if not self._active:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        y = int(self._pos * h)

        grad = QLinearGradient(0, y - 20, 0, y + 20)
        grad.setColorAt(0.0, QColor(0, 212, 255, 0))
        grad.setColorAt(0.5, QColor(0, 212, 255, 180))
        grad.setColorAt(1.0, QColor(0, 212, 255, 0))

        p.fillRect(0, max(0, y - 20), w, 40, QBrush(grad))
        p.setPen(QPen(QColor(0, 212, 255, 220), 2))
        p.drawLine(0, y, w, y)
        p.end()


# ──────────────────────────────────────────────────────────────────────────────
# Pulse Indicator
# ──────────────────────────────────────────────────────────────────────────────

class PulseIndicator(QWidget):
    """Animated pulsing dot status indicator."""

    COLORS = {
        'active':  '#00C853',
        'warning': '#FFB300',
        'danger':  '#FF1744',
        'idle':    '#4A5568',
    }

    def __init__(self, state='idle', parent=None):
        super().__init__(parent)
        self._state = state
        self._pulse = 0.0
        self._growing = True
        self.setFixedSize(14, 14)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)

    def setState(self, state: str):
        self._state = state
        self.update()

    def _tick(self):
        step = 0.04
        if self._growing:
            self._pulse += step
            if self._pulse >= 1.0:
                self._growing = False
        else:
            self._pulse -= step
            if self._pulse <= 0.0:
                self._growing = True
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        color = QColor(self.COLORS.get(self._state, '#4A5568'))
        cx, cy = self.width() // 2, self.height() // 2
        r = 5

        if self._state != 'idle':
            pulse_r = r + self._pulse * 4
            alpha = int(80 * (1 - self._pulse))
            pulse_color = QColor(color)
            pulse_color.setAlpha(alpha)
            p.setBrush(QBrush(pulse_color))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPoint(cx, cy), int(pulse_r), int(pulse_r))

        p.setBrush(QBrush(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPoint(cx, cy), r, r)


# ──────────────────────────────────────────────────────────────────────────────
# Mini Donut Chart
# ──────────────────────────────────────────────────────────────────────────────

class DonutChart(QWidget):
    """Simple donut chart for threat distribution."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []  # [(value, color, label)]
        self.setMinimumSize(160, 160)
        self.setMaximumSize(180, 180)

    def setData(self, data: list):
        self._data = data
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2
        outer_r = min(w, h) // 2 - 8
        inner_r = outer_r - 22

        total = sum(d[0] for d in self._data)
        if total == 0:
            # Draw empty ring
            p.setPen(QPen(QColor('#1E2840'), 22))
            p.drawEllipse(cx - outer_r + 11, cy - outer_r + 11,
                         (outer_r - 11) * 2, (outer_r - 11) * 2)
            p.setPen(QPen(QColor('#4A5568')))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(QRect(0, 0, w, h), Qt.AlignCenter, "Không\ncó dữ liệu")
            return

        angle = 90 * 16
        for value, color, label in self._data:
            span = int((value / total) * 360 * 16)
            pen = QPen(QColor(color), 22, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(cx - outer_r + 11, cy - outer_r + 11,
                      (outer_r - 11) * 2, (outer_r - 11) * 2,
                      angle, -span)
            angle -= span

        # Center text
        p.setPen(QPen(QColor('#E8EBF0')))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.drawText(QRect(0, cy - 14, w, 18), Qt.AlignCenter, f"{int(total)}")
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QPen(QColor('#8A93A8')))
        p.drawText(QRect(0, cy + 4, w, 18), Qt.AlignCenter, "Tổng scan")
