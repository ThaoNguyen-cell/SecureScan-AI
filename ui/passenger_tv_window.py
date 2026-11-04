# -*- coding: utf-8 -*-
"""
ui/passenger_tv_window.py
Giao diện Màn hình TV Thông báo bên ngoài phòng soi chiếu (PassengerTVWindow).
Chỉ hiển thị liên tục danh sách hành khách, số hiệu chuyến bay, hành trình,
mã thẻ hành lý và nơi liên hệ đối với các kiện hành lý cần kiểm tra trực tiếp.
"""

import os
import time
import hashlib
from dataclasses import dataclass
from typing import List

from PyQt5.QtWidgets import (
    QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QLabel, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QBrush

from ui.config import px_font


# ─────────────────────────────────────────────────────────────
# 1. Dữ liệu hành khách & chuyến bay mẫu (Gắn với thẻ hành lý)
# ─────────────────────────────────────────────────────────────

_SAMPLE_PASSENGERS = [
    "NGUYỄN VĂN HÙNG", "TRẦN THỊ MINH CHÂU", "LÊ HOÀNG NAM",
    "PHẠM QUỐC TUẤN", "HOÀNG THỊ LAN ANH", "VŨ ĐỨC THẮNG",
    "ĐẶNG MINH KHÔI", "BÙI THỊ THU HÀ", "ĐỖ QUANG HUY",
    "NGÔ THANH TÙNG", "DƯƠNG THỊ NGỌC MAI", "LÝ TRỌNG NGHĨA",
    "TRƯƠNG VĂN ĐẠT", "PHAN THỊ BÍCH NGỌC", "ĐINH HOÀNG LONG",
    "VÕ THÀNH ĐẠT", "MAI THỊ THANH TÂM", "LƯƠNG VĂN KIÊN",
]

_SAMPLE_FLIGHTS = [
    ("VN214",  "TP.HCM (SGN) → Hà Nội (HAN)",    "Khu vực kiểm tra an ninh"),
    ("VJ128",  "TP.HCM (SGN) → Đà Nẵng (DAD)",   "Khu vực kiểm tra an ninh"),
    ("QH104",  "TP.HCM (SGN) → Hải Phòng (HPH)", "Khu vực kiểm tra an ninh"),
    ("VN1186", "TP.HCM (SGN) → Phú Quốc (PQC)",  "Khu vực kiểm tra an ninh"),
    ("VJ322",  "TP.HCM (SGN) → Huế (HUI)",       "Khu vực kiểm tra an ninh"),
    ("VN1340", "TP.HCM (SGN) → Nha Trang (CXR)", "Khu vực kiểm tra an ninh"),
    ("QH208",  "TP.HCM (SGN) → Vinh (VII)",      "Khu vực kiểm tra an ninh"),
    ("VN256",  "TP.HCM (SGN) → Thanh Hóa (THD)", "Khu vực kiểm tra an ninh"),
]


@dataclass
class HeldBaggageItem:
    """Thông tin một kiện hành lý bị giữ lại để hiển thị ra màn hình TV."""
    bag_tag: str            # Mã thẻ hành lý (VD: VN-849201)
    passenger_name: str     # Họ và tên hành khách
    flight_no: str          # Số hiệu chuyến bay (VD: VN214)
    route: str              # Chặng bay (VD: TP.HCM → Hà Nội)
    counter: str            # Khu vực yêu cầu có mặt
    time_called: str        # Thời gian thông báo (HH:MM:SS)
    reason_internal: str = "Kiểm tra trực quan"


def get_baggage_tag_info(image_path: str) -> HeldBaggageItem:
    """
    Sinh thông tin thẻ hành lý (Họ tên hành khách, chuyến bay, mã thẻ)
    cố định theo từng tệp ảnh để mô phỏng dữ liệu đọc từ mã vạch / RFID của vali.
    """
    fname = os.path.basename(image_path) if image_path else "default"
    h = int(hashlib.md5(fname.encode('utf-8')).hexdigest(), 16)

    passenger = _SAMPLE_PASSENGERS[h % len(_SAMPLE_PASSENGERS)]
    flight_no, route, counter = _SAMPLE_FLIGHTS[(h // 7) % len(_SAMPLE_FLIGHTS)]
    tag_num = 100000 + (h % 899999)
    airline_prefix = flight_no[:2]
    bag_tag = f"{airline_prefix}-{tag_num}"

    return HeldBaggageItem(
        bag_tag=bag_tag,
        passenger_name=passenger,
        flight_no=flight_no,
        route=route,
        counter=counter,
        time_called=time.strftime("%H:%M:%S"),
    )


# ─────────────────────────────────────────────────────────────
# 2. Cửa sổ Màn hình TV Thông báo Hành khách (PassengerTVWindow)
# ─────────────────────────────────────────────────────────────

class PassengerTVWindow(QWidget):
    """
    Giao diện màn hình TV công cộng đặt bên ngoài khu vực soi chiếu.
    Chỉ hiển thị liên tục danh sách hành khách cần quay lại Khu vực kiểm tra an ninh
    để kiểm tra hành lý trực tiếp (không có nút bấm điều khiển trên màn hình TV).
    """
    count_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Window)
        self.setWindowTitle("Màn hình TV — Thông báo Hành lý Cần Kiểm tra An ninh")
        self.resize(1080, 580)
        self.setMinimumSize(880, 440)

        self._items: List[HeldBaggageItem] = []

        self.setStyleSheet("""
            QWidget {
                background: #0F172A;
                color: #F8FAFC;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
        """)

        self._build_ui()

        # Đồng hồ thời gian thực trên màn hình TV
        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self._update_clock)
        self._clock_timer.start(1000)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── 1. Phần Đầu Màn Hình TV (Header Sân bay) ──
        header = QFrame()
        header.setAttribute(Qt.WA_StyledBackground, True)
        header.setFixedHeight(78)
        header.setStyleSheet("QFrame { background: #1E3A8A; border-bottom: 3px solid #F59E0B; }")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(24, 10, 24, 10)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        lbl_main = QLabel("THÔNG BÁO KIỂM TRA HÀNH LÝ AN NINH")
        lbl_main.setFont(px_font('Segoe UI', 22, True))
        lbl_main.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")

        lbl_sub = QLabel("Xin mời quý hành khách có tên trong danh sách vui lòng quay lại Khu vực kiểm tra an ninh để phối hợp kiểm tra hành lý")
        lbl_sub.setFont(px_font('Segoe UI', 13, False))
        lbl_sub.setStyleSheet("color: #FDE68A; background: transparent; border: none;")

        title_col.addWidget(lbl_main)
        title_col.addWidget(lbl_sub)

        self._lbl_clock = QLabel(time.strftime("%H:%M:%S"))
        self._lbl_clock.setFont(px_font('Segoe UI', 24, True))
        self._lbl_clock.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")
        self._lbl_clock.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        h_lay.addLayout(title_col, 1)
        h_lay.addWidget(self._lbl_clock)
        root.addWidget(header)

        # ── 2. Bảng Danh Sách Hành Khách Hiển Thị Liên Tục ──
        body = QWidget()
        b_lay = QVBoxLayout(body)
        b_lay.setContentsMargins(24, 18, 24, 18)
        b_lay.setSpacing(10)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            "Giờ thông báo",
            "Họ và tên hành khách",
            "Chuyến bay",
            "Hành trình",
            "Mã thẻ hành lý",
            "Nơi liên hệ"
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(True)

        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #0F172A;
                alternate-background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 6px;
                gridline-color: #334155;
                font-family: 'Segoe UI';
                font-size: 14px;
            }
            QTableWidget::item {
                padding: 10px;
            }
            QHeaderView::section {
                background-color: #1E293B;
                color: #93C5FD;
                font-family: 'Segoe UI';
                font-size: 13px;
                font-weight: bold;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #3B82F6;
            }
        """)

        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.Stretch)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(5, QHeaderView.Stretch)

        b_lay.addWidget(self.table, 1)
        root.addWidget(body, 1)

    # ─────────────────────────────────────────────────────────
    # Các phương thức cập nhật dữ liệu
    # ─────────────────────────────────────────────────────────

    def _update_clock(self):
        self._lbl_clock.setText(time.strftime("%H:%M:%S"))

    def add_held_baggage(self, item: HeldBaggageItem):
        """Thêm một kiện hành lý bị giữ lại lên đầu bảng thông báo TV."""
        self._items = [x for x in self._items if x.bag_tag != item.bag_tag]
        item.time_called = time.strftime("%H:%M:%S")
        self._items.insert(0, item)
        self._refresh_table()

    def pending_count(self) -> int:
        return len(self._items)

    def _refresh_table(self):
        self.table.setRowCount(len(self._items))
        for r, item in enumerate(self._items):
            self.table.setRowHeight(r, 46)

            vals = [
                item.time_called,
                item.passenger_name,
                item.flight_no,
                item.route,
                item.bag_tag,
                item.counter
            ]

            for c, text in enumerate(vals):
                cell = QTableWidgetItem(text)
                if c in (0, 2, 4):
                    cell.setTextAlignment(Qt.AlignCenter)
                else:
                    cell.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)

                if c == 1:
                    cell.setForeground(QBrush(QColor('#FDE047')))
                    cell.setFont(px_font('Segoe UI', 15, True))
                elif c == 2:
                    cell.setForeground(QBrush(QColor('#38BDF8')))
                    cell.setFont(px_font('Segoe UI', 15, True))
                elif c == 5:
                    cell.setForeground(QBrush(QColor('#FB923C')))
                    cell.setFont(px_font('Segoe UI', 14, True))
                else:
                    cell.setFont(px_font('Segoe UI', 14, False))

                self.table.setItem(r, c, cell)

        self.count_changed.emit(len(self._items))
