# -*- coding: utf-8 -*-
"""
ui/conveyor_panels.py
Các bảng thông tin bên phải giao diện, thiết kế đơn giản, gần gũi với người dùng:
  1. AlertLevelWidget: Bảng đèn báo 3 mức (Báo động đỏ / Cảnh báo vàng / An toàn).
  2. MaterialTelemetryPanel: Bảng tỷ lệ 3 nhóm màu vật liệu trong túi hành lý.
  3. ItemsPanel: Danh sách các vật phẩm cấm phát hiện được.
"""

from typing import Optional

from PyQt5.QtWidgets import (
    QWidget, QFrame, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QScrollArea
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPainter

from ui.config import px_font, get_vn_name
from ui.detection_engine import AlertLevel, ScanResult, Detection
from ui.material_analyzer import MaterialProfile
from ui.passenger_tv_window import HeldBaggageItem


def make_section_header(title: str) -> QFrame:
    """Tạo tiêu đề nhóm nhẹ nhàng, dễ nhìn cho cột bên phải."""
    w = QFrame()
    w.setAttribute(Qt.WA_StyledBackground, True)
    w.setFixedHeight(32)
    w.setStyleSheet("QFrame { background: #F1F5F9; border-bottom: 1px solid #CBD5E1; border-top: 1px solid #CBD5E1; }")
    lay = QHBoxLayout(w)
    lay.setContentsMargins(12, 0, 12, 0)

    ttl_lbl = QLabel(title)
    ttl_lbl.setFont(px_font('Segoe UI', 12, True))
    ttl_lbl.setStyleSheet("color: #1E293B; background: transparent; border: none;")

    lay.addWidget(ttl_lbl, 1)
    return w


# ─────────────────────────────────────────────────────────────
# 1. Bảng đèn báo 3 mức (AlertLevelWidget)
# ─────────────────────────────────────────────────────────────

class _StatusRow(QFrame):
    """Một dòng trạng thái cảnh báo đơn giản."""

    def __init__(self, title_str: str, sub_str: str, active_hex: str, parent=None):
        super().__init__(parent)
        self.setFixedHeight(38)
        self._active_color = active_hex
        self._active = False

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(8)

        self._dot = QFrame()
        self._dot.setFixedSize(10, 10)

        self._lbl_title = QLabel(title_str)
        self._lbl_title.setFont(px_font('Segoe UI', 12, True))

        self._lbl_sub = QLabel(sub_str)
        self._lbl_sub.setFont(px_font('Segoe UI', 11, False))
        self._lbl_sub.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        lay.addWidget(self._dot)
        lay.addWidget(self._lbl_title)
        lay.addWidget(self._lbl_sub, 1)

        self._update_style()

    def set_active(self, active: bool):
        self._active = active
        self._update_style()

    def _update_style(self):
        if self._active:
            self.setStyleSheet(f"""
                QFrame {{
                    background: {self._active_color};
                    border: 1px solid {self._active_color};
                    border-radius: 5px;
                }}
            """)
            self._dot.setStyleSheet("background: #FFFFFF; border-radius: 5px; border: none;")
            self._lbl_title.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")
            self._lbl_sub.setStyleSheet("color: #F8FAFC; background: transparent; border: none;")
        else:
            self.setStyleSheet("""
                QFrame {
                    background: #F8FAFC;
                    border: 1px solid #E2E8F0;
                    border-radius: 5px;
                }
            """)
            self._dot.setStyleSheet(f"background: {self._active_color}; border-radius: 5px; border: none;")
            self._lbl_title.setStyleSheet("color: #475569; background: transparent; border: none;")
            self._lbl_sub.setStyleSheet("color: #94A3B8; background: transparent; border: none;")


class AlertLevelWidget(QWidget):
    """Bảng hiển thị mức độ cảnh báo hiện tại."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._level = AlertLevel.GREEN

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(make_section_header("Trạng thái kiểm tra"))

        box = QFrame()
        box.setAttribute(Qt.WA_StyledBackground, True)
        box.setStyleSheet("QFrame { background: #FFFFFF; }")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(6)

        self._row_red    = _StatusRow("Nguy hiểm",  "Dừng băng chuyền", '#DC2626')
        self._row_yellow = _StatusRow("Cảnh báo",   "Kiểm tra thêm",    '#D97706')
        self._row_green  = _StatusRow("An toàn",    "Cho phép qua",     '#16A34A')

        lay.addWidget(self._row_red)
        lay.addWidget(self._row_yellow)
        lay.addWidget(self._row_green)
        root.addWidget(box)

        self._refresh()

    def set_level(self, level: AlertLevel):
        self._level = level
        self._refresh()

    def _refresh(self):
        self._row_red.set_active(self._level == AlertLevel.RED)
        self._row_yellow.set_active(self._level == AlertLevel.YELLOW)
        self._row_green.set_active(self._level == AlertLevel.GREEN)


# ─────────────────────────────────────────────────────────────
# 2. Thanh màu & Bảng tỷ lệ màu vật liệu (MaterialTelemetryPanel)
# ─────────────────────────────────────────────────────────────

class SpectrumBar(QWidget):
    """Thanh ngang hiển thị tỷ lệ 3 màu vật liệu (Cam / Xanh lá / Xanh đậm)."""

    def __init__(self, height: int = 10, parent=None):
        super().__init__(parent)
        self.setFixedHeight(height)
        self._org = 0.0
        self._inorg = 0.0
        self._met = 0.0

    def set_ratios(self, org_pct: float, inorg_pct: float, met_pct: float):
        self._org = org_pct
        self._inorg = inorg_pct
        self._met = met_pct
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#E2E8F0'))
        p.drawRoundedRect(0, 0, w, h, 3, 3)

        total = self._org + self._inorg + self._met
        if total <= 0:
            p.end()
            return

        w_org = int(w * (self._org / 100.0))
        w_ino = int(w * (self._inorg / 100.0))
        w_met = max(0, w - w_org - w_ino)

        cx = 0
        if w_org > 0:
            p.setBrush(QColor('#D97706'))
            p.drawRect(cx, 0, w_org, h)
            cx += w_org
        if w_ino > 0:
            p.setBrush(QColor('#0D9488'))
            p.drawRect(cx, 0, w_ino, h)
            cx += w_ino
        if w_met > 0:
            p.setBrush(QColor('#1D4ED8'))
            p.drawRect(cx, 0, w_met, h)
        p.end()


class MaterialTelemetryPanel(QWidget):
    """Bảng hiển thị tỷ lệ % các nhóm vật liệu dựa theo màu sắc tia X."""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(make_section_header("Phân tích màu vật liệu"))

        body = QFrame()
        body.setAttribute(Qt.WA_StyledBackground, True)
        body.setStyleSheet("QFrame { background: #FFFFFF; }")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)

        self._bar = SpectrumBar(height=10)
        lay.addWidget(self._bar)

        grid = QGridLayout()
        grid.setContentsMargins(0, 2, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(5)

        self._val_org = self._add_row(grid, 0, "#D97706", "Chất hữu cơ (Màu cam)")
        self._val_ino = self._add_row(grid, 1, "#0D9488", "Hợp kim nhẹ / Vô cơ (Xanh lá)")
        self._val_met = self._add_row(grid, 2, "#1D4ED8", "Kim loại nặng (Xanh đậm)")
        lay.addLayout(grid)

        root.addWidget(body)

    @staticmethod
    def _add_row(grid: QGridLayout, row: int, color_hex: str, name: str) -> QLabel:
        swatch = QFrame()
        swatch.setFixedSize(10, 10)
        swatch.setStyleSheet(f"background: {color_hex}; border-radius: 2px; border: none;")

        lbl_name = QLabel(name)
        lbl_name.setFont(px_font('Segoe UI', 12, False))
        lbl_name.setStyleSheet("color: #334155; background: transparent; border: none;")

        lbl_val = QLabel("0%")
        lbl_val.setFont(px_font('Segoe UI', 12, True))
        lbl_val.setStyleSheet(f"color: {color_hex}; background: transparent; border: none;")
        lbl_val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        grid.addWidget(swatch, row, 0)
        grid.addWidget(lbl_name, row, 1)
        grid.addWidget(lbl_val, row, 2)
        return lbl_val

    def update_material(self, mat: Optional[MaterialProfile]):
        if mat is None:
            self._bar.set_ratios(0, 0, 0)
            self._val_org.setText("—")
            self._val_ino.setText("—")
            self._val_met.setText("—")
            return

        self._bar.set_ratios(mat.organic_pct, mat.inorganic_pct, mat.metal_pct)
        self._val_org.setText(f"{mat.organic_pct:.1f}%")
        self._val_ino.setText(f"{mat.inorganic_pct:.1f}%")
        self._val_met.setText(f"{mat.metal_pct:.1f}%")


# ─────────────────────────────────────────────────────────────
# 3. Danh sách vật phẩm phát hiện (ItemsPanel)
# ─────────────────────────────────────────────────────────────

class ItemsPanel(QWidget):
    """Bảng liệt kê các vật phẩm cấm được phát hiện trong túi hành lý."""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(make_section_header("Vật phẩm phát hiện"))

        body = QFrame()
        body.setAttribute(Qt.WA_StyledBackground, True)
        body.setStyleSheet("QFrame { background: #FFFFFF; }")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(6)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("background: transparent;")

        self._inner = QWidget()
        self._inner.setStyleSheet("background: transparent;")
        self._ilay = QVBoxLayout(self._inner)
        self._ilay.setContentsMargins(0, 0, 0, 0)
        self._ilay.setSpacing(8)
        self._ilay.addStretch()
        self._scroll.setWidget(self._inner)
        lay.addWidget(self._scroll, 1)

        root.addWidget(body, 1)

    def show_result(self, result: ScanResult):
        while self._ilay.count() > 1:
            item = self._ilay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not result.detections:
            e = QLabel("Không phát hiện vật phẩm nguy hiểm.")
            e.setFont(px_font('Segoe UI', 12, False))
            e.setStyleSheet(
                "color: #15803D; background: #F0FDF4; border: 1px solid #BBF7D0;"
                "border-radius: 5px; padding: 10px;"
            )
            e.setWordWrap(True)
            self._ilay.insertWidget(0, e)
        else:
            for i, det in enumerate(result.detections):
                self._ilay.insertWidget(i, self._make_card(det))

    @staticmethod
    def _make_card(det: Detection) -> QFrame:
        if det.alert_level == AlertLevel.RED:
            bc = '#DC2626'
        elif det.alert_level == AlertLevel.YELLOW:
            bc = '#D97706'
        else:
            bc = '#16A34A'

        f = QFrame()
        f.setAttribute(Qt.WA_StyledBackground, True)
        f.setStyleSheet(f"""
            QFrame {{
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-left: 4px solid {bc};
                border-radius: 4px;
            }}
        """)

        vl = QVBoxLayout(f)
        vl.setContentsMargins(10, 8, 10, 8)
        vl.setSpacing(3)

        top_row = QHBoxLayout()
        vn_name = get_vn_name(det.label)
        nm = QLabel(vn_name)
        nm.setFont(px_font('Segoe UI', 13, True))
        nm.setStyleSheet("color: #1E293B; border: none; background: transparent;")

        cf = QLabel(f"Độ tin cậy: {det.confidence:.0%}")
        cf.setFont(px_font('Segoe UI', 12, True))
        cf.setStyleSheet(f"color: {bc}; border: none; background: transparent;")
        cf.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        top_row.addWidget(nm, 1)
        top_row.addWidget(cf)
        vl.addLayout(top_row)

        if det.material is not None:
            mat = det.material
            mat_lbl = QLabel(f"Chất liệu: {mat.dominant_material}")
            mat_lbl.setFont(px_font('Segoe UI', 11, False))
            mat_lbl.setStyleSheet("color: #475569; border: none; background: transparent;")
            vl.addWidget(mat_lbl)

        return f



# ─────────────────────────────────────────────────────────────
# 4. Bảng thông tin thẻ hành lý & hành khách (BaggageTagPanel)
# ─────────────────────────────────────────────────────────────

class BaggageTagPanel(QWidget):
    """Bảng hiển thị tên hành khách, số hiệu chuyến bay và mã thẻ của kiện hành lý đang soi."""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(make_section_header("Thông tin thẻ hành lý"))

        body = QFrame()
        body.setAttribute(Qt.WA_StyledBackground, True)
        body.setStyleSheet("QFrame { background: #FFFFFF; }")
        grid = QGridLayout(body)
        grid.setContentsMargins(12, 8, 12, 8)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)

        self._lbl_pax    = self._add_info_row(grid, 0, "Hành khách:", True, "#0F172A")
        self._lbl_flight = self._add_info_row(grid, 1, "Chuyến bay:", True, "#1D4ED8")
        self._lbl_tag    = self._add_info_row(grid, 2, "Mã hành lý:", False, "#334155")

        root.addWidget(body)

    @staticmethod
    def _add_info_row(grid: QGridLayout, row: int, key_text: str, bold: bool, color: str) -> QLabel:
        k = QLabel(key_text)
        k.setFont(px_font('Segoe UI', 11, False))
        k.setStyleSheet("color: #64748B; background: transparent; border: none;")

        v = QLabel("—")
        v.setFont(px_font('Segoe UI', 12, bold))
        v.setStyleSheet(f"color: {color}; background: transparent; border: none;")
        v.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        grid.addWidget(k, row, 0)
        grid.addWidget(v, row, 1)
        return v

    def update_tag(self, item: Optional[HeldBaggageItem]):
        if item is None:
            self._lbl_pax.setText("—")
            self._lbl_flight.setText("—")
            self._lbl_tag.setText("—")
            return
        short_route = item.route.replace(" (SGN)", "").replace(" (HAN)", "").replace(" (DAD)", "").replace(" (HPH)", "").replace(" (PQC)", "").replace(" (HUI)", "").replace(" (CXR)", "").replace(" (VII)", "").replace(" (THD)", "")
        self._lbl_pax.setText(item.passenger_name)
        self._lbl_flight.setText(f"{item.flight_no} · {short_route}")
        self._lbl_tag.setText(item.bag_tag)
