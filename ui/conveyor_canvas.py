# -*- coding: utf-8 -*-
"""
ui/conveyor_canvas.py
Khung hiển thị ảnh X-quang và băng chuyền (XRayCanvas).
Thiết kế tối giản, loại bỏ các chi tiết trang trí rườm rà để người kiểm soát
tập trung hoàn toàn vào hình ảnh hành lý.
"""

import os
from typing import List, Optional

import cv2
import numpy as np
from PyQt5.QtWidgets import QWidget, QSizePolicy
from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import (
    QColor, QPixmap, QPainter, QPen, QLinearGradient
)

from ui.config import BELT_TICK_MS, SCAN_SPEED, DATASET_CLASS_NAMES, get_vn_name, px_font
from ui.detection_engine import AlertLevel, ScanResult, Detection
from ui.material_analyzer import MaterialAnalyzer


class XRayCanvas(QWidget):
    """
    Màn hình hiển thị ảnh soi chiếu X-quang.
    Hỗ trợ 2 chế độ:
      - 'demo' (Đối chiếu): Hiển thị cả khung Nhãn mẫu (nét đứt xanh) và khung Dự đoán (nét liền đỏ/cam).
      - 'real' (Thực tế)  : Chỉ hiển thị khung do mô hình nhận diện ra.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(420)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self._raw_bgr: Optional[np.ndarray] = None
        self._pix: Optional[QPixmap]        = None
        self._filter_mode: str              = "original"
        self._display_mode: str             = "demo"
        self._speed_mult: float             = 1.0

        self._scan_x: int                 = 0
        self._detections: List[Detection] = []
        self._gt_boxes: List[dict]        = []
        self._orig_w: int                 = 640
        self._orig_h: int                 = 480
        self._scanning: bool              = False
        self._scan_done: bool             = False
        self._belt_off: int               = 0

        # Bộ đếm thời gian cho tia quét và băng chuyền
        self._scan_timer = QTimer(self)
        self._scan_timer.timeout.connect(self._tick_scan)

        self._belt_timer = QTimer(self)
        self._belt_timer.timeout.connect(self._tick_belt)
        self._belt_timer.start(BELT_TICK_MS)

    # ─────────────────────────────────────────────────────────
    # Các hàm điều khiển
    # ─────────────────────────────────────────────────────────

    def set_speed(self, mult: float):
        """Cập nhật hệ số tốc độ quét của băng chuyền (0.5x, 1x, 2x)."""
        self._speed_mult = max(0.2, float(mult))

    def set_filter_mode(self, mode: str):
        """Đổi bộ lọc màu vật liệu trên ảnh hiện tại."""
        self._filter_mode = mode
        if self._raw_bgr is not None:
            self._rebuild_filtered_pixmap(preserve_scan=True)
            self.update()

    def set_display_mode(self, mode: str):
        """Đổi giữa chế độ 'demo' (2 khung) và 'real' (1 khung)."""
        if mode in ("demo", "real"):
            self._display_mode = mode
            self.update()

    @property
    def display_mode(self) -> str:
        return self._display_mode

    def load_image(self, path: str):
        """Tải ảnh X-quang mới và bắt đầu quét."""
        bgr = cv2.imread(path)
        if bgr is None:
            raw = QPixmap(path)
            if raw.isNull():
                return
            self._orig_w = max(raw.width(), 1)
            self._orig_h = max(raw.height(), 1)
            self._raw_bgr = None
            cw = max(self.width() - 32, 680)
            ch = max(self.height() - 68, 380)
            self._pix = raw.scaled(cw, ch, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        else:
            self._raw_bgr = bgr
            self._orig_h, self._orig_w = bgr.shape[:2]
            self._rebuild_filtered_pixmap(preserve_scan=False)

        self._gt_boxes   = self._load_ground_truth(path)
        self._scan_x     = 0
        self._detections = []
        self._scanning   = True
        self._scan_done  = False
        self._scan_timer.start(BELT_TICK_MS)
        self.update()

    def show_result(self, result: ScanResult):
        """Cập nhật danh sách vật phẩm phát hiện được lên ảnh."""
        self._detections = result.detections
        self.update()

    def clear(self):
        """Xóa ảnh hiện tại."""
        self._raw_bgr    = None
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

    # ─────────────────────────────────────────────────────────
    # Xử lý nội bộ
    # ─────────────────────────────────────────────────────────

    def _rebuild_filtered_pixmap(self, preserve_scan: bool = True):
        if self._raw_bgr is None:
            return
        old_w = self._pix.width() if (self._pix is not None and preserve_scan) else 0
        filtered_bgr = MaterialAnalyzer.apply_filter(self._raw_bgr, self._filter_mode)
        qpix = MaterialAnalyzer.bgr_to_qpixmap(filtered_bgr)
        cw = max(self.width() - 32, 680)
        ch = max(self.height() - 68, 380)
        self._pix = qpix.scaled(cw, ch, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        if preserve_scan and self._scan_done and self._pix is not None:
            self._scan_x = self._pix.width()
        elif preserve_scan and old_w > 0 and self._pix is not None:
            self._scan_x = min(self._scan_x, self._pix.width())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._raw_bgr is not None:
            self._rebuild_filtered_pixmap(preserve_scan=True)

    def _load_ground_truth(self, image_path: str) -> List[dict]:
        """Đọc tọa độ nhãn mẫu (.txt) tương ứng với ảnh để phục vụ chế độ Đối chiếu (Demo)."""
        gt_list = []
        norm_p = os.path.normpath(image_path)
        img_token = os.sep + 'images' + os.sep
        lbl_token = os.sep + 'labels' + os.sep
        if img_token in norm_p:
            label_path = os.path.splitext(norm_p.replace(img_token, lbl_token))[0] + '.txt'
        else:
            label_path = os.path.splitext(norm_p)[0] + '.txt'

        if not os.path.exists(label_path):
            return gt_list

        try:
            with open(label_path, 'r', encoding='utf-8') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        cls_id = int(parts[0])
                        xc, yc, w, h = map(float, parts[1:5])
                        x1 = int((xc - w / 2.0) * self._orig_w)
                        y1 = int((yc - h / 2.0) * self._orig_h)
                        x2 = int((xc + w / 2.0) * self._orig_w)
                        y2 = int((yc + h / 2.0) * self._orig_h)
                        raw_label = DATASET_CLASS_NAMES.get(cls_id, f'Lớp {cls_id}')
                        gt_list.append({
                            'cls_id': cls_id,
                            'label': get_vn_name(raw_label),
                            'bbox': (x1, y1, x2, y2)
                        })
        except Exception:
            pass
        return gt_list

    @staticmethod
    def _compute_iou(bA, bB) -> float:
        """Tính tỷ lệ trùng khớp (IoU) giữa khung dự đoán và khung nhãn mẫu."""
        xA, yA = max(bA[0], bB[0]), max(bA[1], bB[1])
        xB, yB = min(bA[2], bB[2]), min(bA[3], bB[3])
        inter = max(0, xB - xA) * max(0, yB - yA)
        if inter == 0:
            return 0.0
        areaA = max(0, bA[2] - bA[0]) * max(0, bA[3] - bA[1])
        areaB = max(0, bB[2] - bB[0]) * max(0, bB[3] - bB[1])
        union = areaA + areaB - inter
        return inter / float(union) if union > 0 else 0.0

    def _tick_scan(self):
        if self._pix is None:
            return
        step = max(2, int(SCAN_SPEED * self._speed_mult))
        self._scan_x = min(self._scan_x + step, self._pix.width())
        if self._scan_x >= self._pix.width():
            self._scanning  = False
            self._scan_done = True
            self._scan_timer.stop()
        self.update()

    def _tick_belt(self):
        self._belt_off = (self._belt_off + 3) % 60
        self.update()

    # ─────────────────────────────────────────────────────────
    # Vẽ giao diện
    # ─────────────────────────────────────────────────────────

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        W, H = self.width(), self.height()
        BELT_H = 40

        # Nền sáng dịu mắt
        painter.fillRect(0, 0, W, H, QColor('#EEF2F6'))

        # Vẽ băng chuyền ở đáy
        belt_y = H - BELT_H
        self._paint_belt(painter, 0, belt_y, W, BELT_H)

        # Vẽ ảnh X-quang ở chính giữa
        img_h = belt_y
        if self._pix is not None:
            pw, ph = self._pix.width(), self._pix.height()
            dx = (W - pw) // 2
            dy = (img_h - ph) // 2
            dest = QRect(dx, dy, pw, ph)

            # Viền mảnh quanh tấm ảnh
            painter.setPen(QPen(QColor('#CBD5E1'), 1))
            painter.setBrush(QColor('#FFFFFF'))
            painter.drawRect(dx - 1, dy - 1, pw + 2, ph + 2)

            # Hiển thị phần ảnh đã quét
            painter.save()
            painter.setClipRect(QRect(dx, dy, self._scan_x, ph))
            painter.drawPixmap(dest, self._pix)
            painter.restore()

            # Đường tia quét
            if self._scanning:
                lx = dx + self._scan_x
                painter.setPen(QPen(QColor(37, 99, 235, 220), 2))
                painter.drawLine(lx, dy, lx, dy + ph)

            # Vẽ khung bao khi quét xong
            if self._scan_done:
                self._paint_boxes(painter, dx, dy, pw, ph)
        else:
            painter.setPen(QColor('#64748B'))
            painter.setFont(px_font('Segoe UI', 14, False))
            painter.drawText(
                QRect(0, 0, W, H - BELT_H),
                Qt.AlignCenter,
                "Nhấn 'Chọn thư mục ảnh' ở góc trên để bắt đầu"
            )

        painter.end()

    def _paint_boxes(self, painter: QPainter, dx: int, dy: int, pw: int, ph: int):
        """
        Vẽ các khung bao đơn giản, rõ ràng:
          - Chế độ 'demo': Vẽ cả khung Nhãn mẫu (nét đứt xanh) và khung Dự đoán (nét liền đỏ/cam).
          - Chế độ 'real': Chỉ vẽ khung Dự đoán của mô hình.
        """
        sx = pw / float(self._orig_w)
        sy = ph / float(self._orig_h)
        painter.setFont(px_font('Segoe UI', 11, True))
        fm = painter.fontMetrics()

        # 1. Khung Nhãn mẫu (Chỉ vẽ ở chế độ Đối chiếu / Demo)
        if self._display_mode == "demo" and self._gt_boxes:
            gt_col = QColor('#16A34A')
            for gt in self._gt_boxes:
                gx1, gy1, gx2, gy2 = gt['bbox']
                bx1 = dx + int(gx1 * sx);  by1 = dy + int(gy1 * sy)
                bx2 = dx + int(gx2 * sx);  by2 = dy + int(gy2 * sy)
                bw  = bx2 - bx1;           bh  = by2 - by1

                painter.setPen(QPen(gt_col, 2, Qt.DashLine))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(bx1, by1, bw, bh)

                tag = f"Mẫu: {gt['label']}"
                tw = max(fm.horizontalAdvance(tag) + 12, 65)
                tr = QRect(bx1, min(dy + ph - 19, by2 + 2), tw, 18)
                painter.fillRect(tr, QColor(22, 163, 74, 225))
                painter.setPen(Qt.white)
                painter.drawText(tr, Qt.AlignCenter, tag)

        # 2. Khung Dự đoán thực tế từ mô hình
        if self._detections:
            for det in self._detections:
                x1, y1, x2, y2 = det.bbox
                bx1 = dx + int(x1 * sx);  by1 = dy + int(y1 * sy)
                bx2 = dx + int(x2 * sx);  by2 = dy + int(y2 * sy)
                bw  = bx2 - bx1;           bh  = by2 - by1

                if   det.alert_level == AlertLevel.RED:    col = QColor('#DC2626')
                elif det.alert_level == AlertLevel.YELLOW: col = QColor('#D97706')
                else:                                       col = QColor('#16A34A')

                painter.setPen(QPen(col, 2))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(bx1, by1, bw, bh)

                vn_name = get_vn_name(det.label)
                if self._display_mode == "demo":
                    best_iou = 0.0
                    for gt in self._gt_boxes:
                        iou = self._compute_iou(det.bbox, gt['bbox'])
                        if iou > best_iou:
                            best_iou = iou
                    if best_iou >= 0.1:
                        tag = f"{vn_name} ({det.confidence:.0%} · Khớp {best_iou:.0%})"
                    else:
                        tag = f"{vn_name} ({det.confidence:.0%})"
                else:
                    tag = f"{vn_name} ({det.confidence:.0%})"

                tw = max(fm.horizontalAdvance(tag) + 14, 70)
                tr = QRect(bx1, max(dy + 2, by1 - 20), tw, 19)
                painter.fillRect(tr, col)
                painter.setPen(Qt.white)
                painter.drawText(tr, Qt.AlignCenter, tag)

    def _paint_belt(self, p: QPainter, x: int, y: int, w: int, h: int):
        """Vẽ dải băng chuyền đơn giản ở đáy màn hình."""
        bg = QLinearGradient(0, y, 0, y + h)
        bg.setColorAt(0.0, QColor('#CBD5E1'))
        bg.setColorAt(1.0, QColor('#94A3B8'))
        p.fillRect(x, y, w, h, bg)

        p.setPen(QPen(QColor('#64748B'), 1))
        p.drawLine(x, y, x + w, y)

        p.setPen(Qt.NoPen)
        sw, sg = 24, 36
        for i in range(-2, w // sg + 4):
            sx = i * (sw + sg) + (self._belt_off % (sw + sg))
            p.setBrush(QColor(255, 255, 255, 50))
            p.drawRect(sx, y + 5, sw, h - 10)
