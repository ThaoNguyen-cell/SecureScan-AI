# -*- coding: utf-8 -*-
"""
ui/login_dialog.py
Hộp thoại đăng nhập ca soi chiếu theo phong cách Windows 11 / Fluent tối giản.
"""

from typing import Optional, Tuple

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFrame,
    QLabel, QLineEdit, QComboBox, QPushButton
)
from PyQt5.QtCore import Qt

from ui.config import px_font
from ui.database import DatabaseManager, OperatorInfo


DEFAULT_LANES = ["T1-L01", "T1-L02", "T1-L03", "T2-L01", "T2-L02"]


class LoginDialog(QDialog):
    """Cửa sổ đăng nhập nhân viên soi chiếu và chọn làn trực."""

    def __init__(self, db: DatabaseManager, current_lane: str = "T1-L01", parent=None):
        super().__init__(parent)
        self.db = db
        self.operator: Optional[OperatorInfo] = None
        self.lane_code: str = current_lane
        self._pw_visible: bool = False

        self.setWindowTitle("SecureScan AI — Đăng nhập")
        self.setFixedSize(420, 415)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setStyleSheet("""
            QDialog {
                background: #FFFFFF;
            }
            QLabel {
                color: #334155;
                background: transparent;
                border: none;
            }
            QLineEdit {
                background: #F8FAFC;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 8px 12px;
                font-family: 'Segoe UI';
                font-size: 13px;
            }
            QLineEdit:hover {
                border: 1px solid #94A3B8;
            }
            QLineEdit:focus {
                background: #FFFFFF;
                border: 1.5px solid #2563EB;
            }
            QFrame#pwBox {
                background: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
            }
            QFrame#pwBox:hover {
                border: 1px solid #94A3B8;
            }
            QLineEdit#pwInput {
                background: transparent;
                border: none;
                padding: 8px 4px 8px 12px;
                font-family: 'Segoe UI';
                font-size: 13px;
                color: #0F172A;
            }
            QComboBox {
                background: #F8FAFC;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 8px 12px;
                font-family: 'Segoe UI';
                font-size: 13px;
            }
            QComboBox:hover {
                border: 1px solid #94A3B8;
            }
            QComboBox:focus {
                background: #FFFFFF;
                border: 1.5px solid #2563EB;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 30px;
                border: none;
                background: transparent;
            }
            QComboBox::down-arrow {
                width: 0px;
                height: 0px;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #64748B;
                margin-right: 8px;
            }
            QComboBox QAbstractItemView {
                background: #FFFFFF;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 4px;
                outline: 0;
                selection-background-color: #EFF6FF;
                selection-color: #1D4ED8;
            }
        """)

        self._build_ui(current_lane)

    def _build_ui(self, current_lane: str):
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 24)
        root.setSpacing(0)

        # Nhãn hệ thống nhỏ + tiêu đề hiện đại
        badge = QLabel("SECURESCAN AI")
        badge.setFont(px_font("Segoe UI", 10, True))
        badge.setStyleSheet("color: #2563EB; letter-spacing: 1px; border: none;")

        ttl = QLabel("Đăng nhập ca soi chiếu")
        ttl.setFont(px_font("Segoe UI", 20, True))
        ttl.setStyleSheet("color: #0F172A; border: none;")

        sub = QLabel("Xác thực nhân viên an ninh trước khi vận hành băng chuyền")
        sub.setFont(px_font("Segoe UI", 12, False))
        sub.setStyleSheet("color: #64748B; border: none;")

        root.addWidget(badge)
        root.addSpacing(3)
        root.addWidget(ttl)
        root.addSpacing(4)
        root.addWidget(sub)
        root.addSpacing(20)

        # 1. Mã nhân viên
        lbl_op = QLabel("Mã nhân viên")
        lbl_op.setFont(px_font("Segoe UI", 12, True))
        self.txt_operator = QLineEdit()
        self.txt_operator.setFixedHeight(38)
        self.txt_operator.setText("tso01")
        self.txt_operator.setPlaceholderText("Nhập mã nhân viên (VD: tso01)")
        root.addWidget(lbl_op)
        root.addSpacing(5)
        root.addWidget(self.txt_operator)
        root.addSpacing(12)

        # 2. Mật khẩu kèm nút Hiện/Ẩn
        lbl_pw = QLabel("Mật khẩu")
        lbl_pw.setFont(px_font("Segoe UI", 12, True))

        pw_box = QFrame()
        pw_box.setObjectName("pwBox")
        pw_box.setFixedHeight(38)
        pw_lay = QHBoxLayout(pw_box)
        pw_lay.setContentsMargins(0, 0, 6, 0)
        pw_lay.setSpacing(4)

        self.txt_password = QLineEdit()
        self.txt_password.setObjectName("pwInput")
        self.txt_password.setEchoMode(QLineEdit.Password)
        self.txt_password.setText("1234")
        self.txt_password.setPlaceholderText("Nhập mật khẩu")
        self.txt_password.returnPressed.connect(self._on_login)

        self.btn_toggle_pw = QPushButton("Hiện")
        self.btn_toggle_pw.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_pw.setFixedSize(44, 26)
        self.btn_toggle_pw.setFocusPolicy(Qt.NoFocus)
        self.btn_toggle_pw.setStyleSheet("""
            QPushButton {
                background: transparent; color: #64748B; border: none;
                border-radius: 4px; font-family: 'Segoe UI'; font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background: #E2E8F0; color: #0F172A; }
        """)
        self.btn_toggle_pw.clicked.connect(self._toggle_pw)

        pw_lay.addWidget(self.txt_password, 1)
        pw_lay.addWidget(self.btn_toggle_pw)

        root.addWidget(lbl_pw)
        root.addSpacing(5)
        root.addWidget(pw_box)
        root.addSpacing(12)

        # 3. Làn soi chiếu
        lbl_lane = QLabel("Làn soi chiếu")
        lbl_lane.setFont(px_font("Segoe UI", 12, True))
        self.cmb_lane = QComboBox()
        self.cmb_lane.setFixedHeight(38)
        for lane in DEFAULT_LANES:
            self.cmb_lane.addItem(lane)
        if current_lane in DEFAULT_LANES:
            self.cmb_lane.setCurrentText(current_lane)

        root.addWidget(lbl_lane)
        root.addSpacing(5)
        root.addWidget(self.cmb_lane)
        root.addSpacing(8)

        # Thông báo lỗi gọn
        self.lbl_error = QLabel("")
        self.lbl_error.setFont(px_font("Segoe UI", 11, False))
        self.lbl_error.setStyleSheet("color: #DC2626; border: none;")
        self.lbl_error.setVisible(False)
        root.addWidget(self.lbl_error)

        root.addStretch()

        # Cụm nút hiện đại
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_cancel = QPushButton("Hủy")
        self.btn_cancel.setFixedHeight(38)
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background: #F1F5F9; color: #334155; border: 1px solid #E2E8F0;
                border-radius: 6px; font-family: 'Segoe UI'; font-size: 13px; font-weight: bold;
            }
            QPushButton:hover { background: #E2E8F0; color: #0F172A; }
        """)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_login = QPushButton("Đăng nhập")
        self.btn_login.setFixedHeight(38)
        self.btn_login.setCursor(Qt.PointingHandCursor)
        self.btn_login.setDefault(True)
        self.btn_login.setStyleSheet("""
            QPushButton {
                background: #0F172A; color: #FFFFFF; border: none;
                border-radius: 6px; font-family: 'Segoe UI'; font-size: 13px; font-weight: bold;
            }
            QPushButton:hover { background: #1E293B; }
            QPushButton:pressed { background: #2563EB; }
        """)
        self.btn_login.clicked.connect(self._on_login)

        btn_row.addWidget(self.btn_cancel, 1)
        btn_row.addWidget(self.btn_login, 2)
        root.addLayout(btn_row)

    def _toggle_pw(self):
        self._pw_visible = not self._pw_visible
        self.txt_password.setEchoMode(QLineEdit.Normal if self._pw_visible else QLineEdit.Password)
        self.btn_toggle_pw.setText("Ẩn" if self._pw_visible else "Hiện")

    def _on_login(self):
        op_id = self.txt_operator.text().strip()
        pw = self.txt_password.text()
        op = self.db.authenticate(op_id, pw)
        if op is None:
            self.lbl_error.setText("Sai mã nhân viên hoặc mật khẩu.")
            self.lbl_error.setVisible(True)
            self.txt_password.selectAll()
            self.txt_password.setFocus()
            return
        self.operator = op
        self.lane_code = self.cmb_lane.currentText()
        self.accept()

    def get_credentials(self) -> Tuple[Optional[OperatorInfo], str]:
        return self.operator, self.lane_code
