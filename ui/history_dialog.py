# -*- coding: utf-8 -*-
"""
ui/history_dialog.py
Cửa sổ tra cứu Lịch sử soi chiếu & Xác nhận xử lý (Audit Trail & Human-in-the-loop).
  - Lọc theo mức cảnh báo (Tất cả / Nguy hiểm / Cảnh báo / An toàn) & tìm theo mã thẻ/tệp.
  - Xem lại ảnh X-quang đã sao lưu kèm khung bao từ bảng detections & kiểm tra toàn vẹn SHA-256.
  - Nhân viên cập nhật quyết định xử lý (Cho qua / Kiểm tra tay / Tịch thu / Báo nhầm) + ghi chú.
  - Xuất báo cáo lịch sử ra tệp CSV chuẩn UTF-8 BOM.
"""

import os
from typing import Dict, List, Optional

import cv2
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFrame, QLabel,
    QLineEdit, QComboBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QFileDialog, QMessageBox, QTextEdit
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QBrush, QImage, QPixmap

from ui.config import px_font, get_vn_name
from ui.database import DatabaseManager, OperatorInfo, compute_file_sha256


_LEVEL_LABEL = {
    "RED": "Nguy hiểm (ĐỎ)",
    "YELLOW": "Cảnh báo (VÀNG)",
    "GREEN": "An toàn (XANH)",
}
_LEVEL_COLOR = {
    "RED": "#DC2626",
    "YELLOW": "#D97706",
    "GREEN": "#16A34A",
}
_ACTION_LABEL = {
    "CLEARED": "Cho qua",
    "MANUAL_INSPECT": "Kiểm tra tay",
    "CONFISCATED": "Tịch thu vật cấm",
    "FALSE_ALARM": "Xác nhận báo nhầm",
}
_ACTION_ITEMS = [
    ("CLEARED", "Cho qua (An toàn)"),
    ("MANUAL_INSPECT", "Giữ lại kiểm tra thủ công"),
    ("CONFISCATED", "Tịch thu vật phẩm cấm"),
    ("FALSE_ALARM", "Xác nhận báo động giả (False Alarm)"),
]


class HistoryDialog(QDialog):
    """Cửa sổ tra cứu lịch sử soi chiếu từ CSDL SQLite."""

    def __init__(self, db: DatabaseManager, operator: OperatorInfo, parent=None):
        super().__init__(parent)
        self.db = db
        self.operator = operator
        self._records: List[Dict] = []
        self._selected_record: Optional[Dict] = None

        scope = "Toàn hệ thống (ADMIN)" if operator.role == "ADMIN" else f"Ca trực của {operator.operator_id}"
        self.setWindowTitle(f"Lịch sử Soi chiếu & Xác nhận xử lý — {scope}")
        self.resize(1200, 700)
        self.setMinimumSize(1020, 620)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setStyleSheet("""
            QDialog { background: #EEF2F6; }
            QLabel  { color: #1E293B; background: transparent; border: none; }
            QLineEdit, QComboBox, QTextEdit {
                background: #FFFFFF; color: #0F172A;
                border: 1px solid #CBD5E1; border-radius: 5px;
                padding: 4px 8px; font-family: 'Segoe UI'; font-size: 12px;
            }
            QComboBox {
                padding-right: 24px;
            }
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
                background: #FFFFFF; color: #0F172A;
                border: 1px solid #CBD5E1;
                selection-background-color: #EFF6FF; selection-color: #1D4ED8;
            }
            QTableWidget {
                background: #FFFFFF; alternate-background-color: #F8FAFC;
                border: 1px solid #CBD5E1; gridline-color: #E2E8F0;
                font-family: 'Segoe UI'; font-size: 12px;
                selection-background-color: #DBEAFE; selection-color: #0F172A;
            }
            QHeaderView::section {
                background: #F1F5F9; color: #334155; font-weight: bold;
                border: none; border-bottom: 1px solid #CBD5E1;
                border-right: 1px solid #E2E8F0; padding: 6px;
            }
        """)

        self._build_ui()
        self._load_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # 1. Thanh thống kê & bộ lọc trên cùng
        top_card = QFrame()
        top_card.setObjectName("topBar")
        top_card.setStyleSheet("QFrame#topBar { background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 4px; }")
        tl = QHBoxLayout(top_card)
        tl.setContentsMargins(12, 8, 12, 8)
        tl.setSpacing(10)

        self.lbl_stats = QLabel("Tổng: 0  |  ĐỎ: 0  |  VÀNG: 0  |  XANH: 0")
        self.lbl_stats.setFont(px_font("Segoe UI", 12, True))
        self.lbl_stats.setStyleSheet("color: #0F172A; border: none;")
        tl.addWidget(self.lbl_stats)

        tl.addStretch()

        lbl_lvl = QLabel("Mức độ:")
        lbl_lvl.setStyleSheet("color: #334155; border: none;")
        tl.addWidget(lbl_lvl)
        self.cmb_level = QComboBox()
        self.cmb_level.addItem("Tất cả", None)
        self.cmb_level.addItem("Nguy hiểm (ĐỎ)", "RED")
        self.cmb_level.addItem("Cảnh báo (VÀNG)", "YELLOW")
        self.cmb_level.addItem("An toàn (XANH)", "GREEN")
        self.cmb_level.setFixedWidth(145)
        self.cmb_level.currentIndexChanged.connect(self._load_data)
        tl.addWidget(self.cmb_level)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Tìm mã thẻ, chuyến bay, tên tệp...")
        self.txt_search.setFixedWidth(220)
        self.txt_search.returnPressed.connect(self._load_data)
        tl.addWidget(self.txt_search)

        btn_find = self._btn("Lọc", "#2563EB", 64)
        btn_find.clicked.connect(self._load_data)
        tl.addWidget(btn_find)

        btn_export = self._btn("Xuất CSV", "#0D9488", 90)
        btn_export.clicked.connect(self._on_export_csv)
        tl.addWidget(btn_export)

        root.addWidget(top_card)

        # 2. Nội dung chính: Bảng trái + Chi tiết phải
        body = QHBoxLayout()
        body.setSpacing(10)

        # Trái: Bảng lịch sử
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Thời gian", "Mã thẻ", "Làn / NV", "Mô hình AI",
            "Mức cảnh báo", "Vật thể phát hiện", "Quyết định xử lý"
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(6, QHeaderView.Stretch)
        hdr.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        body.addWidget(self.table, 3)

        # Phải: Khung chi tiết ảnh + vật liệu + xác nhận xử lý
        right = QFrame()
        right.setObjectName("detailPanel")
        right.setFixedWidth(380)
        right.setStyleSheet("QFrame#detailPanel { background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 4px; }")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(12, 10, 12, 10)
        rl.setSpacing(8)

        lbl_prev_hdr = QLabel("Ảnh lưu trữ & Kiểm tra toàn vẹn")
        lbl_prev_hdr.setFont(px_font("Segoe UI", 12, True))
        lbl_prev_hdr.setStyleSheet("color: #0F172A; border: none;")
        rl.addWidget(lbl_prev_hdr)

        self.lbl_preview = QLabel("Chọn một dòng bên trái để xem chi tiết")
        self.lbl_preview.setFixedHeight(220)
        self.lbl_preview.setAlignment(Qt.AlignCenter)
        self.lbl_preview.setStyleSheet(
            "background: #0F172A; color: #94A3B8; border: 1px solid #CBD5E1; border-radius: 3px;"
        )
        rl.addWidget(self.lbl_preview)

        self.lbl_integrity = QLabel("Toàn vẹn SHA-256: —")
        self.lbl_integrity.setFont(px_font("Segoe UI", 11, False))
        self.lbl_integrity.setStyleSheet("color: #475569; border: none;")
        self.lbl_integrity.setWordWrap(True)
        rl.addWidget(self.lbl_integrity)

        self.lbl_detail = QLabel("Thông tin chi tiết: —")
        self.lbl_detail.setFont(px_font("Segoe UI", 11, False))
        self.lbl_detail.setStyleSheet(
            "background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 3px; padding: 8px; color: #1E293B;"
        )
        self.lbl_detail.setWordWrap(True)
        rl.addWidget(self.lbl_detail)

        # Khu vực cập nhật quyết định nhân viên
        lbl_act = QLabel("Cập nhật quyết định xử lý:")
        lbl_act.setFont(px_font("Segoe UI", 12, True))
        lbl_act.setStyleSheet("color: #0F172A; border: none;")
        rl.addWidget(lbl_act)

        self.cmb_action = QComboBox()
        for code, text in _ACTION_ITEMS:
            self.cmb_action.addItem(text, code)
        rl.addWidget(self.cmb_action)

        self.txt_note = QTextEdit()
        self.txt_note.setPlaceholderText("Ghi chú kiểm tra thủ công (VD: Dao rọc giấy trong ngăn phụ, hoặc báo nhầm móc chìa khóa)...")
        self.txt_note.setFixedHeight(64)
        rl.addWidget(self.txt_note)

        self.btn_save_dec = self._btn("Lưu quyết định xử lý", "#16A34A", 140)
        self.btn_save_dec.setEnabled(False)
        self.btn_save_dec.clicked.connect(self._on_save_decision)
        rl.addWidget(self.btn_save_dec)

        rl.addStretch()
        body.addWidget(right)
        root.addLayout(body, 1)

    @staticmethod
    def _btn(text: str, bg: str, min_w: int = 80) -> QPushButton:
        b = QPushButton(text)
        b.setMinimumWidth(min_w)
        b.setFixedHeight(30)
        b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet(f"""
            QPushButton {{
                background: {bg}; color: #FFFFFF; border: none; border-radius: 4px;
                padding: 4px 10px; font-family: 'Segoe UI'; font-size: 12px; font-weight: bold;
            }}
            QPushButton:disabled {{ background: #CBD5E1; color: #64748B; }}
        """)
        return b

    def _load_data(self):
        stats = self.db.get_summary_stats(self.operator.operator_id, self.operator.role)
        self.lbl_stats.setText(
            f"Tổng: {stats['total']}   |   ĐỎ: {stats['red']}   |   "
            f"VÀNG: {stats['yellow']}   |   XANH: {stats['green']}"
        )

        level = self.cmb_level.currentData()
        q = self.txt_search.text().strip()
        self._records = self.db.query_records(
            level=level,
            search_text=q,
            operator_id=self.operator.operator_id,
            role=self.operator.role,
            limit=300,
        )

        self.table.setRowCount(len(self._records))
        for r_idx, rec in enumerate(self._records):
            lvl = rec["overall_level"]
            action_txt = _ACTION_LABEL.get(rec.get("latest_action") or "", "Chưa xác nhận")
            det_txt = rec.get("detected_summary") or "Không phát hiện"
            vals = [
                str(rec["scan_id"]),
                rec["scanned_at"],
                rec["bag_tag"] or "—",
                f"{rec['lane_code']} / {rec['operator_id']}",
                rec["model_name"],
                _LEVEL_LABEL.get(lvl, lvl),
                det_txt,
                action_txt,
            ]
            for c_idx, val in enumerate(vals):
                item = QTableWidgetItem(val)
                if c_idx == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                elif c_idx == 5:
                    item.setForeground(QBrush(QColor(_LEVEL_COLOR.get(lvl, "#1E293B"))))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                self.table.setItem(r_idx, c_idx, item)

        self._selected_record = None
        self.btn_save_dec.setEnabled(False)
        if self._records:
            self.table.selectRow(0)

    def _on_row_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        idx = rows[0].row()
        if not (0 <= idx < len(self._records)):
            return

        rec = self._records[idx]
        self._selected_record = rec
        self.btn_save_dec.setEnabled(True)

        dets = self.db.get_detections(rec["scan_id"])
        decs = self.db.get_decisions(rec["scan_id"])

        # Hiển thị ảnh lưu trữ + vẽ bounding box từ bảng detections
        rel_path = rec.get("image_path")
        abs_path = self.db.resolve_archive_path(rel_path)
        if abs_path and os.path.isfile(abs_path):
            img = cv2.imread(abs_path)
            if img is not None:
                for d in dets:
                    color_bgr = (38, 38, 220) if d["alert_level"] == "RED" else (6, 119, 217)
                    cv2.rectangle(img, (d["x1"], d["y1"]), (d["x2"], d["y2"]), color_bgr, 2)
                    txt = f"{d['class_name']} {d['confidence']*100:.0f}%"
                    cv2.putText(img, txt, (d["x1"], max(16, d["y1"] - 4)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_bgr, 2)
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb.shape
                qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
                pm = QPixmap.fromImage(qimg).scaled(
                    self.lbl_preview.width() - 4,
                    self.lbl_preview.height() - 4,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
                self.lbl_preview.setPixmap(pm)
            else:
                self.lbl_preview.setPixmap(QPixmap())
                self.lbl_preview.setText("Không đọc được tệp ảnh lưu trữ")

            # Kiểm tra toàn vẹn SHA-256
            cur_sha = compute_file_sha256(abs_path)
            saved_sha = rec.get("image_sha256") or ""
            if cur_sha == saved_sha:
                self.lbl_integrity.setText(f"SHA-256 hợp lệ: {cur_sha[:18]}... ({rel_path})")
                self.lbl_integrity.setStyleSheet("color: #15803D;")
            else:
                self.lbl_integrity.setText("CẢNH BÁO: Mã băm SHA-256 không khớp với bản ghi DB!")
                self.lbl_integrity.setStyleSheet("color: #DC2626; font-weight: bold;")
        else:
            self.lbl_preview.setPixmap(QPixmap())
            self.lbl_preview.setText("Không lưu ảnh (hành lý sạch GREEN chỉ lưu metadata)")
            self.lbl_integrity.setText("Chính sách lưu trữ: Chỉ sao lưu tệp ảnh cho ca RED/YELLOW hoặc bị giữ lại.")
            self.lbl_integrity.setStyleSheet("color: #64748B;")

        # Hiển thị thông số chi tiết
        det_lines = (
            ", ".join(f"{get_vn_name(d['class_name'])} ({d['confidence']*100:.0f}%)" for d in dets)
            if dets else "Không phát hiện vật cấm"
        )
        dec_hist = (
            f"{_ACTION_LABEL.get(decs[0]['action'], decs[0]['action'])} ({decs[0]['operator_id']}, {decs[0]['decided_at']})"
            if decs else "Chưa xác nhận"
        )
        self.lbl_detail.setText(
            f"<b>Tệp:</b> {rec['image_filename']}  |  <b>Chuyến bay:</b> {rec['flight_no'] or '—'}<br>"
            f"<b>Suy luận:</b> {rec['model_name']} ({rec['inference_ms']:.1f} ms)<br>"
            f"<b>Vật liệu:</b> Hữu cơ {rec['organic_pct']:.1f}% · Vô cơ {rec['inorganic_pct']:.1f}% · "
            f"Kim loại {rec['metal_pct']:.1f}% (Mật độ: {rec['density_level']})<br>"
            f"<b>Phát hiện:</b> {det_lines}<br>"
            f"<b>Xử lý gần nhất:</b> {dec_hist}"
        )

        # Điền sẵn hành động & ghi chú hiện có
        latest_act = rec.get("latest_action")
        if latest_act:
            for i in range(self.cmb_action.count()):
                if self.cmb_action.itemData(i) == latest_act:
                    self.cmb_action.setCurrentIndex(i)
                    break
        self.txt_note.setPlainText(rec.get("latest_note") or "")

    def _on_save_decision(self):
        if not self._selected_record:
            return
        scan_id = self._selected_record["scan_id"]
        action = self.cmb_action.currentData()
        note = self.txt_note.toPlainText().strip()
        self.db.record_decision(scan_id, self.operator.operator_id, action, note)
        QMessageBox.information(self, "Đã lưu", f"Đã lưu quyết định xử lý cho lượt quét #{scan_id}.")
        self._load_data()

    def _on_export_csv(self):
        if not self._records:
            QMessageBox.information(self, "Không có dữ liệu", "Chưa có bản ghi nào để xuất CSV.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Xuất lịch sử soi chiếu ra CSV",
            "securescan_history.csv",
            "CSV Files (*.csv)",
        )
        if path:
            self.db.export_to_csv(path, self._records)
            QMessageBox.information(self, "Xuất thành công", f"Đã lưu {len(self._records)} bản ghi tại:\n{path}")
