# -*- coding: utf-8 -*-
"""
X-Ray Viewer Panel
Displays the X-ray image with detection bounding boxes, Dual-Energy Material Filters, and annotations
"""

import os
from typing import List, Optional
import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
    QFrame, QSlider, QComboBox, QSizePolicy, QScrollArea,
    QToolButton, QButtonGroup, QSpacerItem
)
from PyQt5.QtCore import Qt, QRectF, QPointF, QTimer, pyqtSignal, QSize
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPixmap,
    QImage, QLinearGradient, QPainterPath, QTransform, QCursor
)

from ui.detection_engine import Detection, ScanResult, AlertLevel
from ui.material_analyzer import MaterialAnalyzer, FILTER_MODES
from ui.widgets import ScanLineOverlay
from ui.styles import PRIMARY_BUTTON_STYLE, CARD_STYLE


# ──────────────────────────────────────────────────────────────────────────────
# X-Ray Canvas Widget (the actual image rendering)
# ──────────────────────────────────────────────────────────────────────────────

class XRayCanvas(QWidget):
    """Renders the X-ray image with detection overlays, zoom/pan, and Dual-Energy filters."""

    BBOX_COLORS = {
        AlertLevel.RED:    QColor('#FF1744'),
        AlertLevel.YELLOW: QColor('#FFB300'),
        AlertLevel.GREEN:  QColor('#00C853'),
    }

    clicked = pyqtSignal(QPointF)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._raw_bgr: Optional[np.ndarray] = None
        self._pixmap: Optional[QPixmap] = None
        self._detections: List[Detection] = []
        self._scale = 1.0
        self._offset = QPointF(0, 0)
        self._drag_start = None
        self._hovered_det: Optional[int] = None
        self._show_boxes = True
        self._show_labels = True
        self._color_filter = 'original'
        self._zoom_factor = 1.0
        self._image_scale = 1.0
        self._img_rect = QRectF()

        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(400, 300)

    def load_image(self, path: str):
        bgr = cv2.imread(path)
        if bgr is not None:
            self._raw_bgr = bgr
            filtered = MaterialAnalyzer.apply_filter(bgr, self._color_filter)
            pm = MaterialAnalyzer.bgr_to_qpixmap(filtered)
        else:
            self._raw_bgr = None
            pm = QPixmap(path)
            if pm.isNull():
                pm = self._create_placeholder()
        self._pixmap = pm
        self._scale = 1.0
        self._offset = QPointF(0, 0)
        self._detections = []
        self._fit_to_window()
        self.update()

    def load_placeholder(self, text: str = "Chọn ảnh X-quang để bắt đầu phân tích"):
        self._raw_bgr = None
        pm = self._create_placeholder(text)
        self._pixmap = pm
        self._detections = []
        self.update()

    def set_detections(self, detections: List[Detection], image_w: int = 640, image_h: int = 480):
        self._detections = detections
        self._orig_w = image_w
        self._orig_h = image_h
        self.update()

    def set_show_boxes(self, v: bool):
        self._show_boxes = v
        self.update()

    def set_show_labels(self, v: bool):
        self._show_labels = v
        self.update()

    def set_color_filter(self, mode: str):
        self._color_filter = mode
        if self._raw_bgr is not None:
            filtered = MaterialAnalyzer.apply_filter(self._raw_bgr, self._color_filter)
            self._pixmap = MaterialAnalyzer.bgr_to_qpixmap(filtered)
        self.update()

    def reset_zoom(self):
        self._scale = 1.0
        self._offset = QPointF(0, 0)
        self._fit_to_window()
        self.update()

    def _fit_to_window(self):
        if self._pixmap is None:
            return
        w, h = self.width(), self.height()
        pw, ph = self._pixmap.width(), self._pixmap.height()
        if pw == 0 or ph == 0:
            return
        scale = min(w / pw, h / ph) * 0.95
        self._image_scale = scale
        self._offset = QPointF(
            (w - pw * scale) / 2,
            (h - ph * scale) / 2
        )

    def resizeEvent(self, event):
        self._fit_to_window()
        super().resizeEvent(event)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        factor = 1.12 if delta > 0 else 0.89
        self._image_scale = max(0.2, min(5.0, self._image_scale * factor))
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MiddleButton:
            self._drag_start = event.pos()
        elif event.button() == Qt.RightButton:
            self.reset_zoom()

    def mouseMoveEvent(self, event):
        if self._drag_start and (event.buttons() & Qt.MiddleButton):
            delta = event.pos() - self._drag_start
            self._offset += QPointF(delta.x(), delta.y())
            self._drag_start = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        self._drag_start = None

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        w, h = self.width(), self.height()

        # Background grid
        self._draw_background(p, w, h)

        if self._pixmap is None:
            self._draw_empty_state(p, w, h)
            return

        # Image transform
        pw = self._pixmap.width() * self._image_scale
        ph = self._pixmap.height() * self._image_scale
        ix = self._offset.x() + (w - pw) / 2 if self._offset.x() == 0 else self._offset.x()
        iy = self._offset.y() + (h - ph) / 2 if self._offset.y() == 0 else self._offset.y()

        self._img_rect = QRectF(ix, iy, pw, ph)

        p.drawPixmap(self._img_rect.toRect(), self._pixmap)

        # Bounding boxes
        if self._show_boxes and self._detections:
            self._draw_detections(p, ix, iy, pw, ph)

    def _draw_background(self, p: QPainter, w: int, h: int):
        p.fillRect(0, 0, w, h, QColor('#050810'))
        p.setPen(QPen(QColor('#0D1526'), 1))
        step = 24
        for x in range(0, w, step):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, step):
            p.drawLine(0, y, w, y)

    def _draw_empty_state(self, p: QPainter, w: int, h: int):
        p.setPen(QPen(QColor('#1E2840'), 2, Qt.DashLine))
        r = min(w, h) // 3
        p.drawEllipse(w//2 - r, h//2 - r, 2*r, 2*r)

        p.setPen(QPen(QColor('#4A5568')))
        p.setFont(QFont("Segoe UI Emoji", 36))
        p.drawText(0, h//2 - 60, w, 60, Qt.AlignCenter, "🔬")

        p.setFont(QFont("Segoe UI", 14))
        p.drawText(0, h//2 + 10, w, 30, Qt.AlignCenter, "Kéo & thả ảnh X-quang vào đây")
        p.setFont(QFont("Segoe UI", 10))
        p.setPen(QPen(QColor('#4A5568')))
        p.drawText(0, h//2 + 45, w, 20, Qt.AlignCenter, "hoặc nhấn nút 'Mở ảnh' bên dưới")

    def _draw_detections(self, p: QPainter, ix: float, iy: float, pw: float, ph: float):
        orig_w = getattr(self, '_orig_w', 640)
        orig_h = getattr(self, '_orig_h', 480)
        sx = pw / orig_w
        sy = ph / orig_h

        for i, det in enumerate(self._detections):
            x1, y1, x2, y2 = det.bbox
            rx1 = ix + x1 * sx
            ry1 = iy + y1 * sy
            rx2 = ix + x2 * sx
            ry2 = iy + y2 * sy

            color = self.BBOX_COLORS.get(det.alert_level, QColor('#FFB300'))

            # Outer glow
            glow = QPen(color, 6)
            glow.setColor(QColor(color.red(), color.green(), color.blue(), 60))
            p.setPen(glow)
            p.setBrush(Qt.NoBrush)
            p.drawRect(int(rx1 - 3), int(ry1 - 3), int(rx2 - rx1 + 6), int(ry2 - ry1 + 6))

            # Main box
            p.setPen(QPen(color, 2))
            p.drawRect(int(rx1), int(ry1), int(rx2 - rx1), int(ry2 - ry1))

            # Corner accents
            cl = 12
            p.setPen(QPen(color, 3))
            p.drawLine(int(rx1), int(ry1), int(rx1 + cl), int(ry1))
            p.drawLine(int(rx1), int(ry1), int(rx1), int(ry1 + cl))
            p.drawLine(int(rx2), int(ry1), int(rx2 - cl), int(ry1))
            p.drawLine(int(rx2), int(ry1), int(rx2), int(ry1 + cl))
            p.drawLine(int(rx1), int(ry2), int(rx1 + cl), int(ry2))
            p.drawLine(int(rx1), int(ry2), int(rx1), int(ry2 - cl))
            p.drawLine(int(rx2), int(ry2), int(rx2 - cl), int(ry2))
            p.drawLine(int(rx2), int(ry2), int(rx2), int(ry2 - cl))

            # Label
            if self._show_labels:
                mat_tag = f" [{det.material.material_tag}]" if det.material else ""
                label_text = f" {det.emoji} {det.label_en}  {det.confidence*100:.0f}%{mat_tag} "
                bg_color = QColor(color.red(), color.green(), color.blue(), 200)
                fm = p.fontMetrics()
                lw = fm.horizontalAdvance(label_text)
                lh = fm.height() + 8

                lx = int(rx1)
                ly = int(ry1) - lh - 2
                if ly < 0:
                    ly = int(ry1) + 2

                p.fillRect(lx, ly, lw, lh, bg_color)
                p.setPen(QPen(Qt.white))
                p.setFont(QFont("Segoe UI", 9, QFont.Bold))
                p.drawText(lx + 4, ly + lh - 6, label_text)

    def _create_placeholder(self, text='Ảnh X-quang') -> QPixmap:
        pm = QPixmap(640, 480)
        pm.fill(QColor('#0A1020'))
        p = QPainter(pm)
        p.setPen(QPen(QColor('#1E2840')))
        p.setFont(QFont("Segoe UI", 16))
        p.drawText(0, 0, 640, 480, Qt.AlignCenter, text)
        p.end()
        return pm


# ──────────────────────────────────────────────────────────────────────────────
# Full X-Ray Panel (canvas + toolbar)
# ──────────────────────────────────────────────────────────────────────────────

class XRayPanel(QFrame):
    """Complete X-ray viewer panel with image controls."""

    open_image_requested = pyqtSignal()
    analyze_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("XRayPanel")
        self.setStyleSheet("""
            QFrame#XRayPanel {
                background-color: #0A0E1A;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.canvas = XRayCanvas()
        self.canvas.load_placeholder()

        self.scan_overlay = ScanLineOverlay(self.canvas)
        self.scan_overlay.hide()

        toolbar = self._build_toolbar()
        layout.addWidget(toolbar)

        layout.addWidget(self.canvas, stretch=1)

        info_bar = self._build_info_bar()
        layout.addWidget(info_bar)

        self._current_path = None

    def _build_toolbar(self) -> QWidget:
        bar = QFrame()
        bar.setFixedHeight(46)
        bar.setStyleSheet("""
            QFrame {
                background-color: #0F1526;
                border-bottom: 1px solid #1E2840;
                border-radius: 10px 10px 0 0;
            }
        """)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(6)

        title = QLabel("MÀN HÌNH PHÂN TÍCH X-QUANG (DUAL-ENERGY)")
        title.setFont(QFont("Segoe UI", 10, QFont.Bold))
        title.setStyleSheet("color: #E8EBF0;")

        layout.addWidget(title)
        layout.addStretch()

        filter_lbl = QLabel("Lọc vật liệu:")
        filter_lbl.setStyleSheet("color: #8A93A8; font-size: 11px;")
        self.filter_combo = QComboBox()
        for _, short_code, title_txt, _, _ in FILTER_MODES:
            self.filter_combo.addItem(f"{short_code} - {title_txt}")
        self.filter_combo.setFixedWidth(210)
        self.filter_combo.currentIndexChanged.connect(self._on_filter_changed)

        btn_style = """
            QPushButton {
                background: #141B2D; color: #8A93A8;
                border: 1px solid #1E2840; border-radius: 5px;
                padding: 4px 10px; font-size: 11px;
            }
            QPushButton:checked {
                background: rgba(13,110,253,0.2); color: #00D4FF;
                border-color: #0D6EFD;
            }
            QPushButton:hover { border-color: #0D6EFD; color: #E8EBF0; }
        """
        self.btn_boxes = QPushButton("Khung")
        self.btn_boxes.setCheckable(True)
        self.btn_boxes.setChecked(True)
        self.btn_boxes.setStyleSheet(btn_style)
        self.btn_boxes.toggled.connect(self.canvas.set_show_boxes)

        self.btn_labels = QPushButton("Nhãn")
        self.btn_labels.setCheckable(True)
        self.btn_labels.setChecked(True)
        self.btn_labels.setStyleSheet(btn_style)
        self.btn_labels.toggled.connect(self.canvas.set_show_labels)

        self.btn_reset = QPushButton("⟳ Reset")
        self.btn_reset.setStyleSheet(btn_style)
        self.btn_reset.clicked.connect(self.canvas.reset_zoom)

        layout.addWidget(filter_lbl)
        layout.addWidget(self.filter_combo)
        layout.addWidget(self.btn_boxes)
        layout.addWidget(self.btn_labels)
        layout.addWidget(self.btn_reset)

        return bar

    def _build_info_bar(self) -> QWidget:
        bar = QFrame()
        bar.setFixedHeight(36)
        bar.setStyleSheet("""
            QFrame {
                background-color: #0F1526;
                border-top: 1px solid #1E2840;
                border-radius: 0 0 10px 10px;
            }
        """)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 0, 12, 0)

        self.file_label = QLabel("Chưa có ảnh")
        self.file_label.setStyleSheet("color: #4A5568; font-size: 11px;")

        self.size_label = QLabel("")
        self.size_label.setStyleSheet("color: #4A5568; font-size: 11px;")
        self.size_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self.hint_label = QLabel("Scroll để zoom  •  Kéo giữa chuột để di chuyển  •  Chuột phải để reset")
        self.hint_label.setStyleSheet("color: #2A3348; font-size: 10px;")
        self.hint_label.setAlignment(Qt.AlignCenter)

        layout.addWidget(self.file_label)
        layout.addWidget(self.hint_label, stretch=1)
        layout.addWidget(self.size_label)
        return bar

    def _on_filter_changed(self, idx):
        if 0 <= idx < len(FILTER_MODES):
            self.canvas.set_color_filter(FILTER_MODES[idx][0])

    def load_image(self, path: str):
        self._current_path = path
        self.canvas.load_image(path)
        fname = os.path.basename(path)
        self.file_label.setText(fname)
        pm = QPixmap(path)
        if not pm.isNull():
            self.size_label.setText(f"{pm.width()} × {pm.height()} px")

    def show_scan_animation(self, active: bool):
        if active:
            self.scan_overlay.setGeometry(self.canvas.rect())
            self.scan_overlay.start()
        else:
            self.scan_overlay.stop()

    def set_result(self, result: 'ScanResult'):
        if result.detections:
            pm = QPixmap(self._current_path) if self._current_path else None
            w = pm.width() if pm else 640
            h = pm.height() if pm else 480
            self.canvas.set_detections(result.detections, w, h)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            exts = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp')
            if any(path.lower().endswith(e) for e in exts):
                self.load_image(path)
                self.analyze_requested.emit()
