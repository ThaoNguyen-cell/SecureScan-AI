# -*- coding: utf-8 -*-
"""
ui/conveyor_bars.py
Các thanh công cụ điều khiển trên và dưới của phần mềm:
  1. MaterialFilterBar: Thanh chọn chế độ lọc màu vật liệu (thiết kế sáng, gọn gàng).
  2. ControlBar: Thanh điều khiển băng chuyền, chọn chế độ Đối chiếu / Thực tế và chọn mô hình.
  3. InfoBar: Thanh trạng thái tối giản ở đáy cửa sổ.
"""

import time
from typing import List, Dict

from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QPushButton, QLabel, QComboBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal

from ui.config import AVAILABLE_MODELS, px_font
from ui.material_analyzer import FILTER_MODES


# ─────────────────────────────────────────────────────────────
# 1. Thanh chọn bộ lọc màu vật liệu (MaterialFilterBar)
# ─────────────────────────────────────────────────────────────

class MaterialFilterBar(QFrame):
    """Thanh nút chuyển đổi 6 chế độ màu sắc vật liệu X-quang."""
    filter_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(40)
        self.setStyleSheet("MaterialFilterBar { background: #F8FAFC; border-bottom: 1px solid #CBD5E1; }")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 5, 14, 5)
        lay.setSpacing(8)

        lbl = QLabel("Lọc màu vật liệu:")
        lbl.setFont(px_font('Segoe UI', 12, True))
        lbl.setStyleSheet("color: #334155; background: transparent; border: none;")
        lay.addWidget(lbl)
        lay.addSpacing(4)

        self._btns: Dict[str, tuple] = {}
        self._active_mode = "original"

        for mode_key, _, title_vi, accent_hex, tooltip in FILTER_MODES:
            btn = QPushButton(title_vi)
            btn.setToolTip(tooltip)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(28)
            btn.clicked.connect(lambda _, k=mode_key: self.set_mode(k))
            lay.addWidget(btn)
            self._btns[mode_key] = (btn, accent_hex)

        lay.addStretch()
        self._refresh_styles()

    def set_mode(self, mode_key: str):
        if mode_key not in self._btns:
            return
        self._active_mode = mode_key
        self._refresh_styles()
        self.filter_changed.emit(mode_key)

    def _refresh_styles(self):
        for k, (btn, accent_hex) in self._btns.items():
            if k == self._active_mode:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: {accent_hex};
                        color: #FFFFFF;
                        border: 1px solid {accent_hex};
                        border-radius: 4px;
                        padding: 3px 12px;
                        font-family: 'Segoe UI';
                        font-size: 12px;
                        font-weight: bold;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: #FFFFFF;
                        color: #334155;
                        border: 1px solid #CBD5E1;
                        border-left: 4px solid {accent_hex};
                        border-radius: 4px;
                        padding: 3px 12px;
                        font-family: 'Segoe UI';
                        font-size: 12px;
                    }}
                    QPushButton:hover {{
                        background: #F1F5F9;
                        border-color: #94A3B8;
                        border-left: 4px solid {accent_hex};
                    }}
                """)


# ─────────────────────────────────────────────────────────────
# 2. Nút chọn tốc độ (SpeedButton)
# ─────────────────────────────────────────────────────────────

class SpeedButton(QPushButton):
    """Nút chọn tốc độ quét (0.5x, 1x, 2x)."""

    _STYLE_NORMAL = """
        QPushButton {
            background: #F1F5F9;
            color: #475569;
            border: 1px solid #CBD5E1;
            border-radius: 4px;
            padding: 3px 6px;
            font-family: 'Segoe UI';
            font-size: 11px;
        }
        QPushButton:hover {
            background: #E2E8F0;
            color: #1E293B;
        }
    """
    _STYLE_ACTIVE = """
        QPushButton {
            background: #2563EB;
            color: #FFFFFF;
            border: 1px solid #1D4ED8;
            border-radius: 4px;
            padding: 3px 6px;
            font-family: 'Segoe UI';
            font-weight: bold;
            font-size: 11px;
        }
    """

    def __init__(self, label: str, parent=None):
        super().__init__(label, parent)
        self.setFixedSize(40, 28)
        self.setCursor(Qt.PointingHandCursor)
        self._is_active = False
        self.setStyleSheet(self._STYLE_NORMAL)

    def set_active(self, active: bool):
        self._is_active = active
        self.setStyleSheet(self._STYLE_ACTIVE if active else self._STYLE_NORMAL)


# ─────────────────────────────────────────────────────────────
# 3. Thanh điều khiển chính (ControlBar)
# ─────────────────────────────────────────────────────────────

class ControlBar(QFrame):
    """Thanh công cụ chính ở phía trên cửa sổ."""
    import_clicked       = pyqtSignal()
    fwd_clicked          = pyqtSignal()
    rev_clicked          = pyqtSignal()
    stop_clicked         = pyqtSignal()
    speed_changed        = pyqtSignal(float)
    model_changed        = pyqtSignal(str, str)
    display_mode_changed = pyqtSignal(str)  # 'demo' hoặc 'real'
    tv_clicked           = pyqtSignal()     # Mở màn hình TV thông báo hành khách
    history_clicked      = pyqtSignal()     # Mở cửa sổ Lịch sử soi chiếu (SQLite)
    switch_shift_clicked = pyqtSignal()     # Đổi ca / đăng nhập nhân viên khác

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(48)
        self.setStyleSheet("ControlBar { background: #FFFFFF; border-bottom: 1px solid #CBD5E1; }")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(6)

        # Cụm nút điều khiển băng chuyền
        self.btn_import = self._btn("Chọn thư mục", '#2563EB', 96)
        self.btn_import.clicked.connect(self.import_clicked)
        lay.addWidget(self.btn_import)

        self.btn_fwd = self._btn("Bắt đầu", '#16A34A', 72)
        self.btn_fwd.clicked.connect(self.fwd_clicked)
        lay.addWidget(self.btn_fwd)

        self.btn_rev = self._btn("Lùi lại", '#64748B', 58)
        self.btn_rev.clicked.connect(self.rev_clicked)
        lay.addWidget(self.btn_rev)

        self.btn_stop = self._btn("Tạm dừng", '#DC2626', 76)
        self.btn_stop.clicked.connect(self.stop_clicked)
        self.btn_stop.setEnabled(False)
        lay.addWidget(self.btn_stop)

        lay.addSpacing(6)

        # Cụm chuyển đổi 2 chế độ: Đối chiếu (Demo 2 khung) và Thực tế (1 khung)
        mode_lbl = QLabel("Xem:")
        mode_lbl.setFont(px_font('Segoe UI', 12, True))
        mode_lbl.setStyleSheet("color: #334155; background: transparent; border: none;")
        lay.addWidget(mode_lbl)

        self.btn_mode_demo = QPushButton("Đối chiếu")
        self.btn_mode_demo.setCursor(Qt.PointingHandCursor)
        self.btn_mode_demo.setFixedHeight(30)
        self.btn_mode_demo.setToolTip("Hiển thị cả khung Nhãn mẫu (xanh) và khung Dự đoán của máy học (đỏ/cam)")
        self.btn_mode_demo.clicked.connect(lambda: self.set_display_mode("demo"))
        lay.addWidget(self.btn_mode_demo)

        self.btn_mode_real = QPushButton("Thực tế")
        self.btn_mode_real.setCursor(Qt.PointingHandCursor)
        self.btn_mode_real.setFixedHeight(30)
        self.btn_mode_real.setToolTip("Chỉ hiển thị khung bao do mô hình máy học phát hiện")
        self.btn_mode_real.clicked.connect(lambda: self.set_display_mode("real"))
        lay.addWidget(self.btn_mode_real)

        self._current_display_mode = "demo"
        self._refresh_mode_buttons()

        lay.addStretch()

        # Chọn mô hình
        mdl_lbl = QLabel("Mô hình:")
        mdl_lbl.setFont(px_font('Segoe UI', 12, True))
        mdl_lbl.setStyleSheet("color: #334155; background: transparent; border: none;")
        lay.addWidget(mdl_lbl)

        self.model_combo = QComboBox()
        self.model_combo.setFixedWidth(135)
        self.model_combo.setFixedHeight(30)
        self.model_combo.setStyleSheet("""
            QComboBox {
                background: #F8FAFC;
                color: #1E293B;
                border: 1px solid #CBD5E1;
                border-radius: 5px;
                padding: 3px 24px 3px 8px;
                font-family: 'Segoe UI';
                font-size: 12px;
            }
            QComboBox:hover { border-color: #94A3B8; }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
                background: transparent;
            }
            QComboBox::down-arrow {
                width: 0px;
                height: 0px;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid #64748B;
                margin-right: 6px;
            }
            QComboBox QAbstractItemView {
                background: #FFFFFF;
                color: #1E293B;
                border: 1px solid #CBD5E1;
                selection-background-color: #EFF6FF;
                selection-color: #1D4ED8;
                font-size: 12px;
            }
        """)
        for m_name, m_path in AVAILABLE_MODELS:
            self.model_combo.addItem(m_name, m_path)
        self.model_combo.currentIndexChanged.connect(self._on_model_idx)
        lay.addWidget(self.model_combo)

        lay.addSpacing(8)

        # Chọn tốc độ
        spd = QLabel("Tốc độ:")
        spd.setFont(px_font('Segoe UI', 12, False))
        spd.setStyleSheet("color: #475569; background: transparent; border: none;")
        lay.addWidget(spd)

        self._speed_btns: List[tuple] = []
        for lbl, val in [("0.5x", 0.5), ("1x", 1.0), ("2x", 2.0)]:
            b = SpeedButton(lbl)
            b.clicked.connect(lambda _, v=val, btn=b: self._on_speed_btn(v, btn))
            lay.addWidget(b)
            self._speed_btns.append((b, val))
            if lbl == "1x":
                b.set_active(True)

        lay.addSpacing(8)

        # Nút mở màn hình TV thông báo hành khách bên ngoài phòng soi chiếu
        self.btn_tv = self._btn("Màn hình TV (0)", '#1E3A8A', 118)
        self.btn_tv.setToolTip("Mở màn hình TV công cộng hiển thị tên hành khách, chuyến bay có hành lý bị giữ lại")
        self.btn_tv.clicked.connect(self.tv_clicked)
        lay.addWidget(self.btn_tv)

        # Nút mở cửa sổ Lịch sử soi chiếu (CSDL SQLite)
        self.btn_history = self._btn("Lịch sử", '#0D9488', 68)
        self.btn_history.setToolTip("Tra cứu lịch sử soi chiếu, xem ảnh lưu trữ, xác nhận xử lý và xuất CSV")
        self.btn_history.clicked.connect(self.history_clicked)
        lay.addWidget(self.btn_history)

        # Nút đổi ca nhanh (Shift Rotation)
        self.btn_shift = self._btn("Đổi ca", '#475569', 64)
        self.btn_shift.setToolTip("Đóng ca hiện tại và đăng nhập nhân viên soi chiếu kế tiếp")
        self.btn_shift.clicked.connect(self.switch_shift_clicked)
        lay.addWidget(self.btn_shift)

    def set_tv_count(self, count: int):
        """Cập nhật số lượng hành lý đang chờ trên nút Màn hình TV."""
        self.btn_tv.setText(f"Màn hình TV ({count})")
        bg = '#B45309' if count > 0 else '#1E3A8A'
        self.btn_tv.setStyleSheet(f"""
            QPushButton {{
                background: {bg};
                color: #FFFFFF;
                border: none;
                border-radius: 4px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-size: 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{ opacity: 0.9; }}
        """)

    def set_display_mode(self, mode: str):
        if mode not in ("demo", "real"):
            return
        self._current_display_mode = mode
        self._refresh_mode_buttons()
        self.display_mode_changed.emit(mode)

    def _refresh_mode_buttons(self):
        active_demo = (self._current_display_mode == "demo")
        self.btn_mode_demo.setStyleSheet(f"""
            QPushButton {{
                background: {'#2563EB' if active_demo else '#F1F5F9'};
                color: {'#FFFFFF' if active_demo else '#475569'};
                border: 1px solid {'#1D4ED8' if active_demo else '#CBD5E1'};
                border-radius: 4px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-size: 12px;
                font-weight: {'bold' if active_demo else 'normal'};
            }}
        """)
        self.btn_mode_real.setStyleSheet(f"""
            QPushButton {{
                background: {'#2563EB' if not active_demo else '#F1F5F9'};
                color: {'#FFFFFF' if not active_demo else '#475569'};
                border: 1px solid {'#1D4ED8' if not active_demo else '#CBD5E1'};
                border-radius: 4px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-size: 12px;
                font-weight: {'bold' if not active_demo else 'normal'};
            }}
        """)

    def _on_model_idx(self, idx: int):
        if 0 <= idx < len(AVAILABLE_MODELS):
            name, path = AVAILABLE_MODELS[idx]
            self.model_changed.emit(name, path)

    def _on_speed_btn(self, value: float, clicked_btn: SpeedButton):
        for btn, _ in self._speed_btns:
            btn.set_active(btn is clicked_btn)
        self.speed_changed.emit(value)

    @staticmethod
    def _btn(text: str, color: str, min_w: int = 80) -> QPushButton:
        b = QPushButton(text)
        b.setMinimumWidth(min_w)
        b.setFixedHeight(30)
        b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet(f"""
            QPushButton {{
                background: {color};
                color: #FFFFFF;
                border: none;
                border-radius: 4px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-size: 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{ opacity: 0.9; }}
            QPushButton:disabled {{ background: #E2E8F0; color: #94A3B8; }}
        """)
        return b

    def set_queue_count(self, n: int):
        pass

    def set_running(self, running: bool):
        self.set_belt_state("forward" if running else "stopped")

    def set_belt_state(self, state: str):
        """Cập nhật trạng thái nút điều khiển theo chiều băng chuyền ('stopped' | 'forward' | 'reverse')."""
        if state == "forward":
            self.btn_fwd.setEnabled(False)
            self.btn_rev.setEnabled(True)
            self.btn_stop.setEnabled(True)
            self.btn_import.setEnabled(False)
        elif state == "reverse":
            self.btn_fwd.setEnabled(True)
            self.btn_rev.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.btn_import.setEnabled(False)
        else:
            self.btn_fwd.setEnabled(True)
            self.btn_rev.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.btn_import.setEnabled(True)


# ─────────────────────────────────────────────────────────────
# 4. Thanh thông tin dưới cùng (InfoBar)
# ─────────────────────────────────────────────────────────────

class InfoBar(QFrame):
    """Thanh trạng thái đơn giản ở dưới cùng cửa sổ."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(32)
        self.setStyleSheet("InfoBar { background: #FFFFFF; border-top: 1px solid #CBD5E1; }")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 4, 14, 4)
        lay.setSpacing(18)

        self._operator = self._mk("Ca trực: —")
        self._file  = self._mk("Tệp: —")
        self._mode  = self._mk("Mô hình: YOLO11s")
        self._count = self._mk("Đã kiểm tra: 0 túi")
        self._clock = self._mk(time.strftime('%H:%M:%S'))

        lay.addWidget(self._operator)
        lay.addWidget(self._file)
        lay.addWidget(self._mode)
        lay.addWidget(self._count)
        lay.addStretch()
        lay.addWidget(self._clock)

        t = QTimer(self)
        t.timeout.connect(lambda: self._clock.setText(time.strftime('%H:%M:%S')))
        t.start(1000)

    @staticmethod
    def _mk(txt: str) -> QLabel:
        l = QLabel(txt)
        l.setFont(px_font('Segoe UI', 11, False))
        l.setStyleSheet("color: #475569; background: transparent; border: none;")
        return l

    def update_operator(self, txt: str): self._operator.setText(txt)

    def update_file(self, n: str):
        short_n = n if len(n) <= 24 else f"{n[:15]}...{n[-6:]}"
        self._file.setText(f"Tệp: {short_n}")
        self._file.setToolTip(n)
    def update_mode(self, n: str): self._mode.setText(f"{n}")
    def update_view_mode(self, m: str): pass
    def update_filter(self, n: str): pass
    def update_speed(self, n: str): pass
    def update_count(self, n: int): self._count.setText(f"Đã kiểm tra: {n} túi")
