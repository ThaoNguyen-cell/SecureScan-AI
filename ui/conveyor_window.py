# -*- coding: utf-8 -*-
"""
ConveyorWindow - Airport Security X-ray Conveyor Belt Simulator
Simulates real-time baggage X-ray scanning on a conveyor belt.
"""

import os
import sys
import time
import random
import threading
from typing import List, Optional

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFrame, QFileDialog,
    QSizePolicy, QScrollArea, QApplication, QMessageBox
)
from PyQt5.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QRect
)
from PyQt5.QtGui import (
    QFont, QColor, QPixmap, QPainter, QPen, QBrush,
    QLinearGradient
)

from ui.detection_engine import (
    DetectionEngine, AlertLevel, ScanResult, Detection
)

# ─────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────
SUPPORTED_EXTS  = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp'}
_internal_test_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'sixray_test', 'test', 'images')
_parent_test_dir   = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'sixray_test', 'test', 'images')
_fallback_dir      = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets', 'images')

if os.path.isdir(_internal_test_dir):
    DEFAULT_SCAN_DIR = _internal_test_dir
elif os.path.isdir(_parent_test_dir):
    DEFAULT_SCAN_DIR = _parent_test_dir
else:
    DEFAULT_SCAN_DIR = _fallback_dir
BELT_TICK_MS    = 30      # Belt animation interval (ms)
SCAN_SPEED      = 8       # Pixels per tick for scan reveal
ITEM_HOLD_MS    = 3200    # How long to show result before advancing


def _play_beep(level: AlertLevel):
    """Play alert beep in a daemon thread so it doesn't block the UI."""
    def _do():
        try:
            import winsound
            if level == AlertLevel.RED:
                for _ in range(3):
                    winsound.Beep(1200, 180)
                    time.sleep(0.08)
            elif level == AlertLevel.YELLOW:
                winsound.Beep(800, 300)
        except Exception:
            pass
    t = threading.Thread(target=_do, daemon=True)
    t.start()


# ─────────────────────────────────────────────────────────────
# Inference Worker
# ─────────────────────────────────────────────────────────────

class SingleInferenceWorker(QThread):
    done = pyqtSignal(object)  # ScanResult

    def __init__(self, engine: DetectionEngine, path: str):
        super().__init__()
        self.engine = engine
        self.path   = path

    def run(self):
        result = self.engine.infer(self.path)
        self.done.emit(result)


# ─────────────────────────────────────────────────────────────
# XRay Canvas
# ─────────────────────────────────────────────────────────────

class XRayCanvas(QWidget):
    """Big X-ray monitor: scan-line reveal + bounding boxes + belt."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(420)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self._pix: Optional[QPixmap]  = None    # scaled tinted pixmap
        self._scan_x: int             = 0       # scan reveal position
        self._detections: List[Detection] = []
        self._gt_boxes: List[dict]    = []      # Danh sách nhãn Ground Truth
        self._orig_w: int             = 640     # Chiều rộng ảnh gốc
        self._orig_h: int             = 480     # Chiều cao ảnh gốc
        self._level: AlertLevel       = AlertLevel.GREEN
        self._scanning: bool          = False
        self._scan_done: bool         = False
        self._belt_off: int           = 0       # belt stripe offset

        self._scan_timer = QTimer(self)
        self._scan_timer.timeout.connect(self._tick_scan)

        self._belt_timer = QTimer(self)
        self._belt_timer.timeout.connect(self._tick_belt)
        self._belt_timer.start(BELT_TICK_MS)

    # ── Public API ────────────────────────────────────────────

    def load_image(self, path: str):
        raw = QPixmap(path)
        if raw.isNull():
            return
        self._orig_w = max(raw.width(), 1)
        self._orig_h = max(raw.height(), 1)
        self._gt_boxes = self._load_ground_truth(path)
        cw = max(self.width() - 10, 700)
        ch = max(self.height() - 70, 380)
        scaled = raw.scaled(cw, ch, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._pix     = scaled    # Keep original image colors
        self._scan_x  = 0
        self._detections = []
        self._level   = AlertLevel.GREEN
        self._scanning   = True
        self._scan_done  = False
        self._scan_timer.start(BELT_TICK_MS)
        self.update()

        
    def _load_ground_truth(self, image_path: str) -> List[dict]:
        """Tự động tìm và giải mã tọa độ file nhãn .txt chuẩn (Ground Truth)."""
        gt_list = []
        # Tìm trong thư mục labels/ ngang cấp với images/
        label_path = image_path.replace('/images/', '/labels/').replace('\\images\\', '\\labels\\')
        label_path = os.path.splitext(label_path)[0] + '.txt'
        if not os.path.exists(label_path):
            label_path = os.path.splitext(image_path)[0] + '.txt'
        
        if not os.path.exists(label_path):
            return gt_list

        class_names = {0: 'Gun', 1: 'Knife', 2: 'Pliers', 3: 'Scissors', 4: 'Wrench'}
        try:
            with open(label_path, 'r', encoding='utf-8') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        cls_id = int(parts[0])
                        xc, yc, w, h = map(float, parts[1:5])
                        # Chuyển đổi tọa độ chuẩn hóa YOLO (0..1) sang pixel ảnh gốc
                        x1 = int((xc - w / 2.0) * self._orig_w)
                        y1 = int((yc - h / 2.0) * self._orig_h)
                        x2 = int((xc + w / 2.0) * self._orig_w)
                        y2 = int((yc + h / 2.0) * self._orig_h)
                        gt_list.append({
                            'cls_id': cls_id,
                            'label': class_names.get(cls_id, f'Class {cls_id}'),
                            'bbox': (x1, y1, x2, y2)
                        })
        except Exception:
            pass
        return gt_list

    def _compute_iou(self, bA, bB) -> float:
        """Tính chỉ số IoU giữa 2 bounding box (x1, y1, x2, y2)."""
        xA, yA = max(bA[0], bB[0]), max(bA[1], bB[1])
        xB, yB = min(bA[2], bB[2]), min(bA[3], bB[3])
        inter = max(0, xB - xA) * max(0, yB - yA)
        if inter == 0:
            return 0.0
        areaA = max(0, bA[2] - bA[0]) * max(0, bA[3] - bA[1])
        areaB = max(0, bB[2] - bB[0]) * max(0, bB[3] - bB[1])
        union = areaA + areaB - inter
        return inter / float(union) if union > 0 else 0.0

    def show_result(self, result: ScanResult):
        self._detections = result.detections
        self._level      = result.overall_level
        self.update()

    def clear(self):
        self._pix        = None
        self._scan_x     = 0
        self._detections = []
        self._gt_boxes   = []
        self._scanning   = False
        self._scan_done  = False
        self._scan_timer.stop()
        self.update()

    @property
    def scan_done(self) -> bool:
        return self._scan_done

    # ── Internal ──────────────────────────────────────────────


    def _tick_scan(self):
        if self._pix is None:
            return
        self._scan_x = min(self._scan_x + SCAN_SPEED, self._pix.width())
        if self._scan_x >= self._pix.width():
            self._scanning  = False
            self._scan_done = True
            self._scan_timer.stop()
        self.update()

    def _tick_belt(self):
        self._belt_off = (self._belt_off + 3) % 60
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        W, H = self.width(), self.height()
        BELT_H = 50

        # Background gradient — soft off-white, easy on eyes
        bg = QLinearGradient(0, 0, 0, H)
        bg.setColorAt(0.0, QColor('#EEF1F5'))
        bg.setColorAt(1.0, QColor('#E4E9F0'))
        painter.fillRect(0, 0, W, H, bg)

        # ── Conveyor belt strip ──
        belt_y = H - BELT_H
        self._paint_belt(painter, 0, belt_y, W, BELT_H)

        # ── X-ray image ──
        img_h = belt_y - 4
        if self._pix is not None:
            pw, ph = self._pix.width(), self._pix.height()
            dx = (W - pw) // 2
            dy = (img_h - ph) // 2
            dest = QRect(dx, dy, pw, ph)

            # Reveal clip
            painter.save()
            painter.setClipRect(QRect(dx, dy, self._scan_x, ph))
            painter.drawPixmap(dest, self._pix)
            painter.restore()

            # Scan line glow
            if self._scanning:
                lx = dx + self._scan_x
                for i in range(8, 0, -1):
                    a = max(0, 200 - i * 28)
                    painter.setPen(QPen(QColor(0, 255, 160, a), 1))
                    painter.drawLine(lx + i, dy, lx + i, dy + ph)
                    painter.drawLine(lx - i, dy, lx - i, dy + ph)
                painter.setPen(QPen(QColor(0, 255, 160, 255), 3))
                painter.drawLine(lx, dy, lx, dy + ph)

            # Bounding boxes
            if self._scan_done:
                sx = pw / float(self._orig_w)
                sy = ph / float(self._orig_h)

                # 1. Vẽ khung Ground Truth (Nhãn chuẩn - Nét đứt xanh lá)
                if self._gt_boxes:
                    gt_col = QColor('#00E676')
                    for gt in self._gt_boxes:
                        gx1, gy1, gx2, gy2 = gt['bbox']
                        bx1 = dx + int(gx1 * sx);  by1 = dy + int(gy1 * sy)
                        bx2 = dx + int(gx2 * sx);  by2 = dy + int(gy2 * sy)
                        bw  = bx2 - bx1;           bh  = by2 - by1

                        painter.setPen(QPen(gt_col, 2, Qt.DashLine))
                        painter.setBrush(Qt.NoBrush)
                        painter.drawRect(bx1, by1, bw, bh)

                        # Tag nhãn Ground Truth đặt ở đáy khung
                        tag = f"[GT] {gt['label']}"
                        tw  = max(len(tag) * 7 + 10, 70)
                        tr  = QRect(bx1, by2 + 2, tw, 18)
                        painter.fillRect(tr, QColor(0, 230, 118, 220))
                        painter.setPen(QColor('#002B11'))
                        painter.setFont(QFont('Segoe UI', 8, QFont.Bold))
                        painter.drawText(tr, Qt.AlignCenter, tag)

                # 2. Vẽ khung AI Predictions (Mô hình YOLOv8s dự đoán - Nét liền phát sáng)
                if self._detections:
                    for det in self._detections:
                        x1, y1, x2, y2 = det.bbox
                        bx1 = dx + int(x1 * sx);  by1 = dy + int(y1 * sy)
                        bx2 = dx + int(x2 * sx);  by2 = dy + int(y2 * sy)
                        bw  = bx2 - bx1;           bh  = by2 - by1

                        if   det.alert_level == AlertLevel.RED:    col = QColor('#FF1744')
                        elif det.alert_level == AlertLevel.YELLOW: col = QColor('#FFB300')
                        else:                                       col = QColor('#00C853')

                        # Glow layers
                        for g in [5, 3, 1]:
                            gc = QColor(col.red(), col.green(), col.blue(), 35)
                            painter.setPen(QPen(gc, g*3))
                            painter.setBrush(Qt.NoBrush)
                            painter.drawRect(bx1 - g*2, by1 - g*2, bw + g*4, bh + g*4)

                        painter.setPen(QPen(col, 2))
                        painter.drawRect(bx1, by1, bw, bh)

                        # Corner marks
                        cl = 14
                        painter.setPen(QPen(col, 3))
                        for (ax, ay) in [(bx1, by1), (bx2, by1), (bx1, by2), (bx2, by2)]:
                            sx2 = 1 if ax == bx1 else -1
                            sy2 = 1 if ay == by1 else -1
                            painter.drawLine(ax, ay, ax + cl*sx2, ay)
                            painter.drawLine(ax, ay, ax, ay + cl*sy2)

                        # Tỷ lệ trùng khớp IoU với nhãn Ground Truth
                        best_iou = 0.0
                        for gt in self._gt_boxes:
                            iou = self._compute_iou(det.bbox, gt['bbox'])
                            if iou > best_iou:
                                best_iou = iou

                        # Label tag ngắn gọn
                        if best_iou >= 0.5:
                            tag = f"{det.emoji} {det.label_en}  {det.confidence:.0%} · IoU {best_iou:.0%} ✓"
                        elif best_iou >= 0.1:
                            tag = f"{det.emoji} {det.label_en}  {det.confidence:.0%} · IoU {best_iou:.0%}"
                        else:
                            tag = f"{det.emoji} {det.label_en}  {det.confidence:.0%}"

                        tw  = max(len(tag) * 7 + 12, 80)
                        tr  = QRect(bx1, by1 - 20, tw, 19)
                        painter.fillRect(tr, col)
                        painter.setPen(Qt.white)
                        painter.setFont(QFont('Segoe UI', 8, QFont.Bold))
                        painter.drawText(tr, Qt.AlignCenter, tag)

        else:
            painter.setPen(QColor('#8A9BB5'))
            painter.setFont(QFont('Segoe UI', 14))
            painter.drawText(QRect(0, 0, W, H - BELT_H),
                             Qt.AlignCenter,
                             "📂  Import a baggage image folder to begin scanning")

        # HUD
        painter.setPen(QColor('#2B5BA8'))
        painter.setFont(QFont('Courier New', 9, QFont.Bold))
        painter.drawText(12, 22, 'X-RAY SCANNER  //  LANE A')
        painter.drawText(12, 38, '83.03_C1')
        painter.setPen(QColor('#00897B'))
        painter.setFont(QFont('Segoe UI', 8))
        painter.drawText(12, 54, '🟢 Nét đứt: Ground Truth  |  🔴/🟡 Nét liền: AI YOLOv8s')
        now = time.strftime('%H:%M:%S')
        painter.drawText(W - 220, 22, f'FRONT VIEW   {now}')
        painter.setPen(QColor('#8A9BB5'))
        painter.setFont(QFont('Courier New', 8))
        painter.drawText(12, H - BELT_H - 8, '38_A:2482_   SecureScan AI v1.0')

        painter.end()

    def _paint_belt(self, p: QPainter, x: int, y: int, w: int, h: int):
        # Light gray belt — industrial look, soft on eyes
        bg = QLinearGradient(0, y, 0, y + h)
        bg.setColorAt(0.0, QColor('#C8D0DA'))
        bg.setColorAt(0.4, QColor('#B8C2CE'))
        bg.setColorAt(1.0, QColor('#A8B4C2'))
        p.fillRect(x, y, w, h, bg)
        _c1 = QColor('#2B5BA8'); _c1.setAlpha(120)
        p.setPen(QPen(_c1, 2))
        p.drawLine(x, y, x + w, y)

        # Moving stripes — subtle on light background
        p.setPen(Qt.NoPen)
        sw, sg = 26, 34
        for i in range(-2, w // sg + 4):
            sx = i * (sw + sg) + (self._belt_off % (sw + sg))
            p.setBrush(QColor(255, 255, 255, 55))
            p.drawRect(sx, y + 5, sw, h - 10)

        # Rollers
        for rx in [x, x + w - 14]:
            rg = QLinearGradient(0, y, 0, y + h)
            rg.setColorAt(0.0, QColor('#9AAABB'))
            rg.setColorAt(1.0, QColor('#6A7A8A'))
            p.setBrush(rg)
            _c2 = QColor('#2B5BA8'); _c2.setAlpha(80)
            p.setPen(QPen(_c2, 1))
            p.drawRect(rx, y, 14, h)


# ─────────────────────────────────────────────────────────────
# Alert Level Widget
# ─────────────────────────────────────────────────────────────

class _BlockAlert(QFrame):
    """
    Large block alert indicator.
    When active, the entire background fills with the solid alert color.
    When inactive, it falls back to a muted grey block.
    """
    def __init__(self, level_name: str, sub_text: str,
                 active_color: str, parent=None):
        super().__init__(parent)
        self.setFixedHeight(68)
        self._active_color = active_color
        self._active = False
        self._pulse = 0.0

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(4)

        self._lbl_name = QLabel(level_name)
        self._lbl_name.setFont(QFont('Segoe UI', 12, QFont.Bold))
        self._lbl_name.setAlignment(Qt.AlignCenter)

        self._lbl_sub = QLabel(sub_text)
        self._lbl_sub.setFont(QFont('Segoe UI', 9))
        self._lbl_sub.setAlignment(Qt.AlignCenter)

        lay.addWidget(self._lbl_name)
        lay.addWidget(self._lbl_sub)

        self._update_style()

    def set_active(self, active: bool, pulse: float = 0.0):
        self._active = active
        self._pulse = pulse
        self._update_style()

    def _update_style(self):
        r = int(self._active_color[1:3], 16)
        g = int(self._active_color[3:5], 16)
        b = int(self._active_color[5:7], 16)

        r = int(self._active_color[1:3], 16)
        g = int(self._active_color[3:5], 16)
        b = int(self._active_color[5:7], 16)

        if self._active:
            # Active: Bright solid color
            alpha = int(210 + 45 * self._pulse)
            bg = f"rgba({r}, {g}, {b}, {alpha})"

            self.setStyleSheet(f"""
                QFrame {{
                    background: {bg};
                    border: 2px solid {self._active_color};
                    border-radius: 8px;
                }}
            """)
            # Dark blue/black text as requested
            self._lbl_name.setStyleSheet("color: #0A192F; background: transparent; border: none;")
            self._lbl_sub.setStyleSheet("color: #1A2A3A; background: transparent; border: none;")
        else:
            # Inactive: Pale tinted color
            self.setStyleSheet(f"""
                QFrame {{
                    background: rgba({r}, {g}, {b}, 25);
                    border: 2px solid rgba({r}, {g}, {b}, 60);
                    border-radius: 8px;
                }}
            """)
            self._lbl_name.setStyleSheet("color: #2D4A6E; background: transparent; border: none;")
            self._lbl_sub.setStyleSheet("color: #4A5A70; background: transparent; border: none;")


class AlertLevelWidget(QWidget):
    """
    Alert display using large block indicators for maximum visibility.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(280)
        self._level = AlertLevel.GREEN
        self._pulse = 0.0
        self._pdir  = 1

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Navy header bar ───────────────────────────────────
        header = QWidget()
        header.setFixedHeight(38)
        header.setStyleSheet("background: #1A2E4A;")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(12, 0, 12, 0)

        icon_lbl = QLabel("▐")
        icon_lbl.setFont(QFont('Segoe UI', 12, QFont.Bold))
        icon_lbl.setStyleSheet("color: #F0C040; background: transparent;")

        title_lbl = QLabel("ALERT STATUS")
        title_lbl.setFont(QFont('Segoe UI', 9, QFont.Bold))
        title_lbl.setStyleSheet(
            "color: #D0E4F8; background: transparent; letter-spacing: 2px;"
        )

        h_lay.addWidget(icon_lbl)
        h_lay.addSpacing(6)
        h_lay.addWidget(title_lbl, 1)
        root.addWidget(header)

        # ── Thin rule ─────────────────────────────────────────
        rule = QFrame(); rule.setFrameShape(QFrame.HLine)
        rule.setStyleSheet("color: #F0C040;")
        rule.setFixedHeight(2)
        root.addWidget(rule)

        # ── Block rows ────────────────────────────────────────
        rows_frame = QWidget()
        rows_frame.setStyleSheet(
            "background: #F7F9FC;"
            "border-left: 1px solid #CDD5DF;"
            "border-right: 1px solid #CDD5DF;"
        )
        rows_lay = QVBoxLayout(rows_frame)
        rows_lay.setContentsMargins(12, 12, 12, 12)
        rows_lay.setSpacing(10)

        self._row_red    = _BlockAlert("LEVEL RED", "Threat detected", '#D32F2F')
        self._row_yellow = _BlockAlert("LEVEL YELLOW", "Manual check", '#F57C00')
        self._row_green  = _BlockAlert("LEVEL GREEN", "Clear to proceed", '#388E3C')

        rows_lay.addWidget(self._row_red)
        rows_lay.addWidget(self._row_yellow)
        rows_lay.addWidget(self._row_green)


        root.addWidget(rows_frame)

        # ── Bottom rule ───────────────────────────────────────
        bot_rule = QFrame(); bot_rule.setFrameShape(QFrame.HLine)
        bot_rule.setStyleSheet("color: #1A2E4A;")
        bot_rule.setFixedHeight(2)
        root.addWidget(bot_rule)
        root.addStretch()

        # Pulse timer
        pt = QTimer(self)
        pt.timeout.connect(self._do_pulse)
        pt.start(35)
        self._refresh()

    def set_level(self, level: AlertLevel):
        self._level = level
        self._refresh()

    def _do_pulse(self):
        self._pulse += 0.07 * self._pdir
        if self._pulse >= 1.0: self._pulse = 1.0; self._pdir = -1
        elif self._pulse <= 0.0: self._pulse = 0.0; self._pdir = 1
        if self._level != AlertLevel.GREEN:   # only pulse for warnings
            self._refresh()

    def _refresh(self):
        p = self._pulse
        self._row_red.set_active(self._level == AlertLevel.RED,       p)
        self._row_yellow.set_active(self._level == AlertLevel.YELLOW, p)
        self._row_green.set_active(self._level == AlertLevel.GREEN,   p if self._level == AlertLevel.GREEN else 0.0)


# ─────────────────────────────────────────────────────────────
# Items Panel
# ─────────────────────────────────────────────────────────────

class ItemsPanel(QWidget):
    """Detected items list + decision text."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        hdr = QLabel("📋  DETECTED ITEMS")
        hdr.setFont(QFont('Segoe UI', 9, QFont.Bold))
        hdr.setStyleSheet("color: #5A6A82; padding: 2px 0; background: transparent;")
        lay.addWidget(hdr)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("background: transparent;")

        self._inner = QWidget()
        self._inner.setStyleSheet("background: transparent;")
        self._ilay = QVBoxLayout(self._inner)
        self._ilay.setContentsMargins(0, 0, 0, 0)
        self._ilay.setSpacing(4)
        self._ilay.addStretch()
        self._scroll.setWidget(self._inner)
        lay.addWidget(self._scroll, 1)

        self._dec = QLabel("⏳  Awaiting baggage scan...")
        self._dec.setWordWrap(True)
        self._dec.setFont(QFont('Segoe UI', 9))
        self._dec.setStyleSheet(
            "color: #4A5A70; background: #EEF2F7;"
            "border: 1px solid #CDD5DF; border-radius: 6px; padding: 8px;"
        )
        lay.addWidget(self._dec)

    def show_result(self, result: ScanResult):
        while self._ilay.count() > 1:
            item = self._ilay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not result.detections:
            e = QLabel("✅  No prohibited items detected")
            e.setFont(QFont('Segoe UI', 9))
            e.setStyleSheet("color: #1E8A4A; padding: 8px 4px; background: transparent;")
            e.setWordWrap(True)
            self._ilay.insertWidget(0, e)
        else:
            for i, det in enumerate(result.detections):
                self._ilay.insertWidget(i, self._make_card(det))

        if result.overall_level == AlertLevel.RED:
            txt   = "⛔  STOP BELT!\nMandatory manual inspection. Contact security officer."
            color = '#C0392B'
        elif result.overall_level == AlertLevel.YELLOW:
            txt   = "⚠️  Additional check required.\nOfficer discretion — clear or flag."
            color = '#B7770D'
        else:
            txt   = "✅  Cleared.\nNo prohibited items detected. Log and proceed."
            color = '#1E8A4A'

        self._dec.setText(txt)
        self._dec.setStyleSheet(
            f"color: {color}; background: #F5F7FA;"
            "border: 1px solid #CDD5DF; border-radius: 6px; padding: 8px;"
        )

    def _make_card(self, det: Detection) -> QFrame:
        if   det.alert_level == AlertLevel.RED:    bc = '#D32F2F'
        elif det.alert_level == AlertLevel.YELLOW: bc = '#F57C00'
        else:                                       bc = '#388E3C'

        f = QFrame()
        f.setStyleSheet(f"""
            QFrame {{
                background: white;
                border: 1px solid #E4E9F0;
                border-left: 5px solid {bc};
                margin-bottom: 2px;
            }}
        """)
        
        fl = QHBoxLayout(f)
        fl.setContentsMargins(12, 8, 12, 8)
        fl.setSpacing(4)

        nm  = QLabel(det.label_en.upper())
        nm.setFont(QFont('Segoe UI', 10, QFont.Bold))
        nm.setStyleSheet("color: #1A2A3A; border: none; background: transparent;")
        
        cf  = QLabel(f"{det.confidence:.0%}")
        cf.setFont(QFont('Segoe UI', 10, QFont.Bold))
        cf.setStyleSheet(f"color: {bc}; border: none; background: transparent;")
        cf.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        
        fl.addWidget(nm, 1)
        fl.addWidget(cf)
        
        return f


# ─────────────────────────────────────────────────────────────
# Speed Button (animated, active-state aware)
# ─────────────────────────────────────────────────────────────

class SpeedButton(QPushButton):
    """
    Speed selector button with:
    - Flash animation on click (white burst)
    - Press-down effect (padding shift)
    - Persistent active/selected highlight
    """

    _STYLE_NORMAL = """
        QPushButton {
            background: #D4DCE8;
            color: #3A5070;
            border: 1.5px solid #A8B8CC;
            border-radius: 6px;
            padding: 5px 12px;
            font-weight: bold;
            font-size: 10px;
        }
        QPushButton:hover {
            background: #BCC9DB;
            color: #1A3A60;
            border-color: #7A98BC;
        }
    """
    _STYLE_ACTIVE = """
        QPushButton {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 #2B7FD4, stop:1 #1A5AA8);
            color: white;
            border: 2px solid #5AABF0;
            border-radius: 6px;
            padding: 5px 12px;
            font-weight: bold;
            font-size: 10px;
        }
    """
    _STYLE_FLASH = """
        QPushButton {
            background: #EAF4FF;
            color: #1A5AA8;
            border: 2px solid #2B7FD4;
            border-radius: 6px;
            padding: 4px 12px 6px 12px;
            font-weight: bold;
            font-size: 10px;
        }
    """
    _STYLE_PRESS = """
        QPushButton {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 #1A5AA8, stop:1 #2B7FD4);
            color: white;
            border: 2px solid #5AABF0;
            border-radius: 6px;
            padding: 7px 12px 3px 12px;
            font-weight: bold;
            font-size: 10px;
        }
    """

    def __init__(self, label: str, parent=None):
        super().__init__(label, parent)
        self.setFont(QFont('Segoe UI', 9, QFont.Bold))
        self.setFixedSize(46, 34)
        self._is_active = False

        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._end_flash)

        self.setStyleSheet(self._STYLE_NORMAL)

    def set_active(self, active: bool):
        self._is_active = active
        if not self._flash_timer.isActive():
            self.setStyleSheet(self._STYLE_ACTIVE if active else self._STYLE_NORMAL)

    def mousePressEvent(self, event):
        self.setStyleSheet(self._STYLE_PRESS)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        # White flash burst on release
        self.setStyleSheet(self._STYLE_FLASH)
        self._flash_timer.start(130)
        super().mouseReleaseEvent(event)

    def _end_flash(self):
        self.setStyleSheet(self._STYLE_ACTIVE if self._is_active else self._STYLE_NORMAL)


# ─────────────────────────────────────────────────────────────
# Control Bar
# ─────────────────────────────────────────────────────────────

class ControlBar(QWidget):
    import_clicked = pyqtSignal()
    fwd_clicked  = pyqtSignal()
    rev_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()
    speed_changed  = pyqtSignal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(56)
        self.setStyleSheet("background: #FFFFFF; border-bottom: 2px solid #CDD5DF;")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 8, 16, 8)
        lay.setSpacing(10)

        ttl = QLabel("✈  SecureScan AI")
        ttl.setFont(QFont('Segoe UI', 13, QFont.Bold))
        ttl.setStyleSheet("color: #1A4A8A; background: transparent; border: none;")
        lay.addWidget(ttl)
        lay.addSpacing(20)

        self.btn_import = self._btn("📂  IMPORT", '#0D6EFD')
        self.btn_import.clicked.connect(self.import_clicked)
        lay.addWidget(self.btn_import)

        self.btn_fwd = self._btn("▶  FWD", '#00C853')
        self.btn_fwd.clicked.connect(self.fwd_clicked)
        lay.addWidget(self.btn_fwd)

        self.btn_rev = self._btn("◀  REV", '#FF9800')
        self.btn_rev.clicked.connect(self.rev_clicked)
        lay.addWidget(self.btn_rev)

        self.btn_stop = self._btn("⏹  STOP", '#D32F2F')
        self.btn_stop.clicked.connect(self.stop_clicked)
        self.btn_stop.setEnabled(False)
        lay.addWidget(self.btn_stop)

        lay.addStretch()

        spd = QLabel("SPEED:")
        spd.setFont(QFont('Segoe UI', 9))
        spd.setStyleSheet("color: #5A6A82; background: transparent; border: none;")
        lay.addWidget(spd)

        self._speed_btns: List[tuple] = []   # (SpeedButton, value)
        for lbl, val in [("0.5×", 0.5), ("1×", 1.0), ("2×", 2.0)]:
            b = SpeedButton(lbl)
            b.clicked.connect(lambda _, v=val, btn=b: self._on_speed_btn(v, btn))
            lay.addWidget(b)
            self._speed_btns.append((b, val))
            if lbl == "1×":          # 1× is selected by default
                b.set_active(True)

        self._badge = QLabel("0 items")
        self._badge.setFont(QFont('Segoe UI', 9, QFont.Bold))
        self._badge.setStyleSheet(
            "color: #2D4A6E; background: #DDE5F0; border: 1px solid #ACC0D8;"
            "border-radius: 10px; padding: 4px 10px;"
        )
        lay.addSpacing(8)
        lay.addWidget(self._badge)

    def _on_speed_btn(self, value: float, clicked_btn: 'SpeedButton'):
        """Deactivate all speed buttons, activate the clicked one, then emit signal."""
        for btn, _ in self._speed_btns:
            btn.set_active(btn is clicked_btn)
        self.speed_changed.emit(value)

    def _btn(self, text, color, small=False) -> QPushButton:
        b = QPushButton(text)
        b.setFont(QFont('Segoe UI', 9, QFont.Bold))
        pad = '5px 10px' if small else '7px 16px'
        b.setStyleSheet(f"""
            QPushButton {{ background:{color}; color:white; border:none;
                           border-radius:6px; padding:{pad}; }}
            QPushButton:hover {{ opacity: 0.85; }}
            QPushButton:disabled {{ background:#CDD5DF; color:#8A9BB5; }}
        """)
        return b

    def set_queue_count(self, n: int):
        self._badge.setText(f"{n} items")

    def set_running(self, running: bool):
        self.btn_fwd.setEnabled(not running)
        self.btn_rev.setEnabled(not running)
        self.btn_stop.setEnabled(running)
        self.btn_import.setEnabled(not running)


# ─────────────────────────────────────────────────────────────
# Info Bar
# ─────────────────────────────────────────────────────────────

class InfoBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(36)
        self.setStyleSheet("background: #F0F4F8; border-top: 1px solid #CDD5DF;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 4, 14, 4)
        lay.setSpacing(20)

        self._file  = self._mk("📄  —")
        self._mode  = self._mk("MODE: DEMO")
        self._conn  = self._mk("STATUS: CONNECTED (OK)")
        self._temp  = self._mk("TEMP: 38°C")
        self._errs  = self._mk("ERRORS: NONE")
        self._speed = self._mk("SPEED: NORMAL")
        self._count = self._mk("SCANNED: 0")
        self._clock = self._mk(time.strftime('%H:%M:%S'))

        lay.addWidget(self._file, 2)
        lay.addWidget(self._mode)
        lay.addWidget(self._conn)
        lay.addWidget(self._temp)
        lay.addWidget(self._errs)
        lay.addWidget(self._speed)
        lay.addWidget(self._count)
        lay.addStretch()
        lay.addWidget(self._clock)

        t = QTimer(self)
        t.timeout.connect(lambda: self._clock.setText(time.strftime('%H:%M:%S')))
        t.start(1000)

    def _mk(self, txt) -> QLabel:
        l = QLabel(txt)
        l.setFont(QFont('Courier New', 8))
        l.setStyleSheet("color: #5A6A82; background: transparent;")
        return l

    def update_file(self, n): self._file.setText(f"📄  {n}")
    def update_mode(self, n): self._mode.setText(f"MODE: {n}")
    def update_speed(self, n): self._speed.setText(f"SPEED: {n}")
    def update_count(self, n): self._count.setText(f"SCANNED: {n}")


# ─────────────────────────────────────────────────────────────
# Conveyor Window (Main)
# ─────────────────────────────────────────────────────────────

class ConveyorWindow(QMainWindow):
    """
    Main window — Airport X-ray conveyor belt simulator.

    Layout (vertical split):
      ┌──────────────────────────────────────────────┐
      │  ControlBar                                  │
      ├──────────────────────────────────┬───────────┤
      │  XRayCanvas  (~75% width)        │AlertLevel │
      │                                  ├───────────┤
      │                                  │ItemsPanel │
      ├──────────────────────────────────┴───────────┤
      │  InfoBar                                     │
      └──────────────────────────────────────────────┘
    """

    def __init__(self):
        super().__init__()
        self.engine   = DetectionEngine()
         # ── Nạp mô hình YOLOv8s thật và in log kiểm chứng ──────
        model_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'models', 'ex1_yolov8_5cls_100ep', 'best.pt'
        )
        if os.path.exists(model_path):
            if self.engine.load_model(model_path):
                print(f"[OK] Đã nạp thành công mô hình AI thật từ: {model_path}")
            else:
                print("[CẢNH BÁO] Nạp mô hình thất bại, hệ thống chuyển về chế độ Demo!")
        else:
            print(f"[CẢNH BÁO] Không tìm thấy file best.pt tại: {model_path}")
        # ────────────────────────────────────────────────────────
        self._queue   : List[str] = []
        self._idx     : int   = 0
        self._running : bool  = False
        self._paused  : bool  = False
        self._scanned : int   = 0
        self._speed   : float = 1.0
        self._worker  : Optional[SingleInferenceWorker] = None
        self._pending_result: Optional[ScanResult] = None

        self._next_timer = QTimer(self)
        self._next_timer.setSingleShot(True)
        self._next_timer.timeout.connect(self._advance_queue)

        self._check_timer = QTimer(self)
        self._check_timer.setInterval(80)
        self._check_timer.timeout.connect(self._check_scan_done)

        self._setup_window()
        self._build_ui()
        self._check_default_dir()

    def _setup_window(self):
        self.setWindowTitle("SecureScan AI — Airport X-Ray Conveyor Simulator")
        self.resize(1380, 840)
        self.setMinimumSize(1100, 700)
        self.setStyleSheet("""
            QMainWindow { background: #F0F4F8; }
            QWidget     { background: #F0F4F8; color: #2D3748;
                          font-family: 'Segoe UI', Arial, sans-serif; }
            QScrollBar:vertical { background: #E2E8F0; width: 6px; }
            QScrollBar::handle:vertical { background: #ACC0D8; border-radius: 3px; }
            QMessageBox { background: #FFFFFF; color: #2D3748; }
        """)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Toolbar
        self.ctrl = ControlBar()
        self.ctrl.import_clicked.connect(self._on_import)
        self.ctrl.fwd_clicked.connect(self._on_fwd)
        self.ctrl.rev_clicked.connect(self._on_rev)
        self.ctrl.stop_clicked.connect(self._on_stop)
        self.ctrl.speed_changed.connect(self._on_speed)
        root.addWidget(self.ctrl)

        # Content
        content = QWidget()
        cl = QHBoxLayout(content)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        root.addWidget(content, 1)

        self.canvas = XRayCanvas()
        cl.addWidget(self.canvas, 1)

        # Right panel
        right = QWidget()
        right.setFixedWidth(280)
        right.setStyleSheet("background:#FFFFFF; border-left:1px solid #CDD5DF;")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        cl.addWidget(right)

        self.alert_wgt = AlertLevelWidget()
        self.alert_wgt.setFixedHeight(248)
        rl.addWidget(self.alert_wgt)

        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #CDD5DF;")
        rl.addWidget(sep)

        self.items_panel = ItemsPanel()
        rl.addWidget(self.items_panel, 1)

        # Operator Actions
        op_actions = QWidget()
        op_actions.setStyleSheet("background: #F7F9FC;")
        opl = QHBoxLayout(op_actions)
        opl.setContentsMargins(12, 12, 12, 12)
        opl.setSpacing(10)

        self.btn_mark = QPushButton("🚩 MARK FOR SEARCH")
        self.btn_mark.setFont(QFont('Segoe UI', 9, QFont.Bold))
        self.btn_mark.setStyleSheet("background: #F57C00; color: white; border: none; border-radius: 6px; padding: 10px;")
        self.btn_mark.clicked.connect(self._on_mark_search)

        self.btn_clear = QPushButton("✅ CLEAR")
        self.btn_clear.setFont(QFont('Segoe UI', 9, QFont.Bold))
        self.btn_clear.setStyleSheet("background: #388E3C; color: white; border: none; border-radius: 6px; padding: 10px;")
        self.btn_clear.clicked.connect(self._on_clear)

        opl.addWidget(self.btn_mark, 1)
        opl.addWidget(self.btn_clear, 1)
        rl.addWidget(op_actions)

        # Info bar
        self.info_bar = InfoBar()
        if self.engine._model_loaded:
            self.info_bar.update_mode("YOLOv8s (Real Model)")
        root.addWidget(self.info_bar)

    def _check_default_dir(self):
        if os.path.isdir(DEFAULT_SCAN_DIR):
            self._load_dir(DEFAULT_SCAN_DIR)

    # ── Slots ─────────────────────────────────────────────────

    def _on_import(self):
        path = QFileDialog.getExistingDirectory(
            self, "Select Baggage Image Folder", DEFAULT_SCAN_DIR)
        if path:
            self._load_dir(path)

    def _load_dir(self, path: str):
        imgs = [os.path.join(path, f)
                for f in sorted(os.listdir(path))
                if os.path.splitext(f)[1].lower() in SUPPORTED_EXTS]
        if not imgs:
            QMessageBox.information(self, "No Images Found",
                                    f"No supported image files found in:\n{path}")
            return
        self._queue  = imgs * 9999
        self._idx    = 0
        self.ctrl.set_queue_count(len(imgs))
        self.info_bar.update_file(f"{len(imgs)} images — {os.path.basename(path)}/")

    def _on_fwd(self):
        if not self._queue:
            QMessageBox.information(self, "No Images Loaded",
                                    "Please import a baggage image folder first.")
            return
        self._running = True
        self._paused  = False
        self.ctrl.set_running(True)
        self.ctrl.btn_stop.setText("⏹  STOP")
        self.ctrl.btn_stop.setStyleSheet(
            "QPushButton { background:#D32F2F; color:white; border:none;"
            "border-radius:6px; padding:7px 16px; font-weight:bold; }"
        )
        self._advance_queue()

    def _on_rev(self):
        # Implement reverse logic or just visuals
        pass

    def _on_stop(self):
        if not self._running:
            return
        self._paused = True
        self._next_timer.stop()
        self._check_timer.stop()
        self.ctrl.btn_stop.setText("⏸  STOPPED")
        self.ctrl.btn_stop.setStyleSheet(
            "QPushButton { background:#FFB300; color:white; border:none;"
            "border-radius:6px; padding:7px 16px; font-weight:bold; }"
        )
        self.ctrl.set_running(False)
        self.ctrl.btn_fwd.setEnabled(True)
        self.ctrl.btn_rev.setEnabled(True)

    def _on_mark_search(self):
        # Action for Mark for Search
        if self._running:
            self._on_fwd() # Continue scan

    def _on_clear(self):
        # Action for Clear
        if self._running:
            self._on_fwd() # Continue scan

    def _on_speed(self, mult: float):
        self._speed = mult
        names = {0.5: "SLOW (0.5×)", 1.0: "NORMAL (1×)", 2.0: "FAST (2×)"}
        self.info_bar.update_speed(names.get(mult, f"{mult}×"))

    # ── Scan pipeline ─────────────────────────────────────────

    def _advance_queue(self):
        if not self._running or self._paused:
            return
        if self._idx >= len(self._queue):
            self._idx = 0
        path = self._queue[self._idx]
        self._idx += 1
        self._scan_one(path)

    def _scan_one(self, path: str):
        self._pending_result = None
        self.canvas.load_image(path)
        self.info_bar.update_file(os.path.basename(path))
        self._worker = SingleInferenceWorker(self.engine, path)
        self._worker.done.connect(self._on_done)
        self._worker.start()
        self._check_timer.start()

    def _check_scan_done(self):
        if self.canvas.scan_done and self._pending_result is not None:
            self._check_timer.stop()
            self._show_result(self._pending_result)
            self._pending_result = None

    def _on_done(self, result: ScanResult):
        self._pending_result = result
        if self.canvas.scan_done:
            self._check_timer.stop()
            self._show_result(result)
            self._pending_result = None

    def _show_result(self, result: ScanResult):
        self.canvas.show_result(result)
        self.alert_wgt.set_level(result.overall_level)
        self.items_panel.show_result(result)
        self._scanned += 1
        self.info_bar.update_count(self._scanned)
        _play_beep(result.overall_level)

        if result.overall_level == AlertLevel.RED:
            self._on_stop()
            self.ctrl.btn_stop.setText("⏹  RED ALERT")
            self.ctrl.btn_stop.setStyleSheet(
                "QPushButton { background:#FF1744; color:white; border:none;"
                "border-radius:6px; padding:7px 16px; font-weight:bold; }"
            )
        else:
            delay = max(800, int(ITEM_HOLD_MS / self._speed))
            self._next_timer.start(delay)


# ─────────────────────────────────────────────────────────────
# Standalone launch
# ─────────────────────────────────────────────────────────────

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setApplicationName("SecureScan AI")
    app.setFont(QFont('Segoe UI', 9))
    win = ConveyorWindow()
    win.show()
    sys.exit(app.exec_())
