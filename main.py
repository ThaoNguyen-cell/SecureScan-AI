#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SecureScan AI - He thong phat hien vat pham cam trong anh X-quang an ninh hang khong
Su dung hoc sau (YOLOv8/YOLOv11) de phan tich va canh bao theo thoi gian thuc
"""

import sys
import os
import torch  
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication, QDialog
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from ui.database import DatabaseManager
from ui.login_dialog import LoginDialog
from ui.conveyor_window import ConveyorWindow


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("SecureScan AI")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("VN Airport Security Research")

    app_font = QFont("Segoe UI", 9)
    app.setFont(app_font)

    db = DatabaseManager()
    login = LoginDialog(db)
    if login.exec_() != QDialog.Accepted:
        sys.exit(0)

    operator, lane_code = login.get_credentials()
    window = ConveyorWindow(db=db, operator=operator, lane_code=lane_code)
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

