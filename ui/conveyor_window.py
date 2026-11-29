# -*- coding: utf-8 -*-
"""
ui/conveyor_window.py
Cửa sổ chính của phần mềm hỗ trợ phát hiện vật phẩm cấm trong ảnh X-quang.
Kết nối màn hình soi chiếu nội bộ với Màn hình TV Thông báo Hành khách bên ngoài.
"""

import os
import sys
from typing import List, Optional

import torch
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QPushButton, QFileDialog, QApplication, QMessageBox, QDialog
)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal

from ui.config import (
    SUPPORTED_EXTS, DEFAULT_SCAN_DIR, AVAILABLE_MODELS, PER_CLASS_THRESHOLDS,
    ITEM_HOLD_MS, px_font, play_beep, get_vn_name
)
from ui.database import DatabaseManager, OperatorInfo
from ui.login_dialog import LoginDialog
from ui.history_dialog import HistoryDialog
from ui.detection_engine import DetectionEngine, AlertLevel, ScanResult
from ui.material_analyzer import FILTER_MODES
from ui.conveyor_canvas import XRayCanvas
from ui.conveyor_bars import ControlBar, MaterialFilterBar, InfoBar
from ui.conveyor_panels import (
    AlertLevelWidget, MaterialTelemetryPanel, ItemsPanel, BaggageTagPanel
)
from ui.passenger_tv_window import (
    PassengerTVWindow, HeldBaggageItem, get_baggage_tag_info
)


class SingleInferenceWorker(QThread):
    """Luồng chạy ngầm nhận diện ảnh để không làm đơ giao diện."""
    done = pyqtSignal(object)

    def __init__(self, engine: DetectionEngine, path: str):
        super().__init__()
        self.engine = engine
        self.path   = path

    def run(self):
        result = self.engine.infer(self.path)
        self.done.emit(result)


class ConveyorWindow(QMainWindow):
    """Cửa sổ chính của ứng dụng soi chiếu an ninh."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        operator: Optional[OperatorInfo] = None,
        lane_code: str = "T1-L01",
    ):
        super().__init__()
        self.db = db if db is not None else DatabaseManager()
        self.operator = operator if operator is not None else OperatorInfo(
            operator_id="tso01",
            full_name="Nguyễn Văn An (Nhân viên soi chiếu)",
            role="TSO",
        )
        self.lane_code = lane_code
        self._session_id: int = self.db.start_session(self.operator.operator_id, self.lane_code)
        self._last_scan_id: Optional[int] = None

        self.engine = DetectionEngine()

        default_name, default_path = AVAILABLE_MODELS[0]
        self._active_model_label: str = default_name
        self.engine.set_class_thresholds(PER_CLASS_THRESHOLDS.get(default_name))
        if os.path.exists(default_path):
            self.engine.load_model(default_path)

        self._queue   : List[str] = []
        self._idx     : int   = 0
        self._running : bool  = False
        self._paused  : bool  = False
        self._scanned : int   = 0
        self._speed   : float = 1.0
        self._worker  : Optional[SingleInferenceWorker] = None
        self._pending_result  : Optional[ScanResult] = None
        self._last_result     : Optional[ScanResult] = None
        self._current_bag_info: Optional[HeldBaggageItem] = None

        # Cửa sổ Màn hình TV Thông báo Hành khách bên ngoài phòng soi chiếu
        self.tv_window = PassengerTVWindow()
        self.tv_window.count_changed.connect(self._on_tv_count_changed)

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
        self.setWindowTitle("Phần mềm Hỗ trợ Phát hiện Vật phẩm cấm X-quang")
        self.resize(1380, 820)
        self.setMinimumSize(1120, 680)
        self.setStyleSheet("""
            QMainWindow { background: #EEF2F6; }
            QWidget     { background: #EEF2F6; color: #1E293B;
                          font-family: 'Segoe UI', Arial, sans-serif; }
            QScrollBar:vertical { background: #F1F5F9; width: 6px; }
            QScrollBar::handle:vertical { background: #CBD5E1; border-radius: 3px; }
            QMessageBox { background: #FFFFFF; color: #1E293B; }
        """)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 1. Thanh điều khiển chính
        self.ctrl = ControlBar()
        self.ctrl.import_clicked.connect(self._on_import)
        self.ctrl.fwd_clicked.connect(self._on_fwd)
        self.ctrl.rev_clicked.connect(self._on_rev)
        self.ctrl.stop_clicked.connect(self._on_stop)
        self.ctrl.speed_changed.connect(self._on_speed)
        self.ctrl.model_changed.connect(self._on_model_changed)
        self.ctrl.display_mode_changed.connect(self._on_display_mode_changed)
        self.ctrl.tv_clicked.connect(self._on_open_tv)
        self.ctrl.history_clicked.connect(self._on_open_history)
        self.ctrl.switch_shift_clicked.connect(self._on_switch_shift)
        root.addWidget(self.ctrl)

        # 2. Thanh lọc màu vật liệu
        self.filter_bar = MaterialFilterBar()
        self.filter_bar.filter_changed.connect(self._on_filter_changed)
        root.addWidget(self.filter_bar)

        # 3. Khung nội dung chính (Màn hình X-quang + Cột thông tin bên phải)
        content = QWidget()
        cl = QHBoxLayout(content)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        root.addWidget(content, 1)

        self.canvas = XRayCanvas()
        cl.addWidget(self.canvas, 1)

        right = QFrame()
        right.setAttribute(Qt.WA_StyledBackground, True)
        right.setFixedWidth(330)
        right.setStyleSheet("QFrame { background: #FFFFFF; border-left: 1px solid #CBD5E1; }")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        cl.addWidget(right)

        # Bảng 0: Thông tin hành khách & chuyến bay của kiện hành lý đang soi
        self.bag_panel = BaggageTagPanel()
        rl.addWidget(self.bag_panel)

        # Bảng 1: Trạng thái kiểm tra
        self.alert_wgt = AlertLevelWidget()
        rl.addWidget(self.alert_wgt)

        # Bảng 2: Phân tích màu vật liệu
        self.mat_panel = MaterialTelemetryPanel()
        rl.addWidget(self.mat_panel)

        # Bảng 3: Vật phẩm phát hiện
        self.items_panel = ItemsPanel()
        rl.addWidget(self.items_panel, 1)

        # Bảng 4: Nút xử lý của nhân viên
        op_actions = QFrame()
        op_actions.setAttribute(Qt.WA_StyledBackground, True)
        op_actions.setStyleSheet("QFrame { background: #F8FAFC; border-top: 1px solid #CBD5E1; }")
        opl = QHBoxLayout(op_actions)
        opl.setContentsMargins(12, 10, 12, 10)
        opl.setSpacing(10)

        self.btn_mark = QPushButton("Gửi lại")
        self.btn_mark.setCursor(Qt.PointingHandCursor)
        self.btn_mark.setFixedHeight(34)
        self.btn_mark.setToolTip("Giữ kiện hành lý này lại và phát thông báo tên hành khách, chuyến bay ra màn hình TV bên ngoài")
        self.btn_mark.setStyleSheet(
            "QPushButton { background: #D97706; color: white; border: none; border-radius: 4px;"
            "font-family: 'Segoe UI'; font-size: 12px; font-weight: bold; }"
            "QPushButton:hover { background: #B45309; }"
        )
        self.btn_mark.clicked.connect(self._on_mark_search)

        self.btn_clear = QPushButton("Cho qua")
        self.btn_clear.setCursor(Qt.PointingHandCursor)
        self.btn_clear.setFixedHeight(34)
        self.btn_clear.setToolTip("Xác nhận hành lý an toàn và tiếp tục băng chuyền")
        self.btn_clear.setStyleSheet(
            "QPushButton { background: #16A34A; color: white; border: none; border-radius: 4px;"
            "font-family: 'Segoe UI'; font-size: 12px; font-weight: bold; }"
            "QPushButton:hover { background: #15803D; }"
        )
        self.btn_clear.clicked.connect(self._on_clear)

        opl.addWidget(self.btn_mark, 1)
        opl.addWidget(self.btn_clear, 1)
        rl.addWidget(op_actions)

        # 4. Thanh trạng thái dưới cùng
        self.info_bar = InfoBar()
        self.info_bar.update_operator(
            f"Ca trực: {self.operator.operator_id} [{self.operator.role}] | Làn {self.lane_code}"
        )
        if self.engine._model_loaded:
            thr_tag = "Fβ" if self.engine.class_thresholds else "0.35"
            self.info_bar.update_mode(
                f"Mô hình: {AVAILABLE_MODELS[0][0].replace('Mô hình ', '')} ({thr_tag})"
            )
        root.addWidget(self.info_bar)

    def closeEvent(self, event):
        try:
            self.db.end_session(self._session_id)
        except Exception:
            pass
        if self.tv_window.isVisible():
            self.tv_window.close()
        super().closeEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        if Qt.Key_1 <= key <= Qt.Key_6:
            idx = key - Qt.Key_1
            if idx < len(FILTER_MODES):
                self.filter_bar.set_mode(FILTER_MODES[idx][0])
                return
        elif key == Qt.Key_Space:
            if self._running and not self._paused:
                self._on_stop()
            else:
                self._on_fwd()
            return
        super().keyPressEvent(event)

    def _check_default_dir(self):
        if os.path.isdir(DEFAULT_SCAN_DIR):
            self._load_dir(DEFAULT_SCAN_DIR)

    # ─────────────────────────────────────────────────────────
    # Các hàm xử lý nút bấm
    # ─────────────────────────────────────────────────────────

    def _on_open_tv(self):
        """Hiển thị cửa sổ Màn hình TV Thông báo Hành khách."""
        self.tv_window.show()
        self.tv_window.raise_()
        self.tv_window.activateWindow()

    def _on_open_history(self):
        """Mở cửa sổ Lịch sử soi chiếu & Xác nhận xử lý từ CSDL SQLite."""
        if self._running and not self._paused:
            self._on_stop()
        dlg = HistoryDialog(self.db, self.operator, self)
        dlg.exec_()

    def _on_switch_shift(self):
        """Đổi ca trực nhanh: đóng ca hiện tại và mở đăng nhập nhân viên mới."""
        if self._running and not self._paused:
            self._on_stop()
        dlg = LoginDialog(self.db, current_lane=self.lane_code, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            new_op, new_lane = dlg.get_credentials()
            if new_op is not None:
                try:
                    self.db.end_session(self._session_id)
                except Exception:
                    pass
                self.operator = new_op
                self.lane_code = new_lane
                self._session_id = self.db.start_session(self.operator.operator_id, self.lane_code)
                self._scanned = 0
                self.info_bar.update_count(0)
                self.info_bar.update_operator(
                    f"Ca trực: {self.operator.operator_id} [{self.operator.role}] | Làn {self.lane_code}"
                )
                QMessageBox.information(
                    self,
                    "Đổi ca thành công",
                    f"Đã mở ca soi chiếu mới (#{self._session_id}):\n"
                    f"Nhân viên: {self.operator.full_name}\n"
                    f"Làn soi chiếu: {self.lane_code}",
                )

    def _on_tv_count_changed(self, count: int):
        self.ctrl.set_tv_count(count)

    def _on_display_mode_changed(self, mode: str):
        self.canvas.set_display_mode(mode)

    def _on_model_changed(self, model_label: str, model_path: str):
        if os.path.exists(model_path):
            if self.engine.load_model(model_path):
                self._active_model_label = model_label
                self.engine.set_class_thresholds(PER_CLASS_THRESHOLDS.get(model_label))
                thr_tag = "Fβ" if self.engine.class_thresholds else "0.35"
                self.info_bar.update_mode(
                    f"Mô hình: {model_label.replace('Mô hình ', '')} ({thr_tag})"
                )
                if self._last_result is not None and os.path.exists(self._last_result.image_path):
                    new_res = self.engine.infer(self._last_result.image_path)
                    self._last_result = new_res
                    self.canvas.show_result(new_res)
                    self.alert_wgt.set_level(new_res.overall_level)
                    self.mat_panel.update_material(new_res.baggage_material)
                    self.items_panel.show_result(new_res)
                    try:
                        self._last_scan_id = self.db.save_scan(
                            self._session_id, new_res, self._current_bag_info, self._active_model_label
                        )
                    except Exception:
                        pass
        else:
            QMessageBox.warning(self, "Không tìm thấy mô hình", f"Không tìm thấy tệp:\n{model_path}")

    def _on_filter_changed(self, mode_key: str):
        self.canvas.set_filter_mode(mode_key)

    def _on_import(self):
        path = QFileDialog.getExistingDirectory(
            self, "Chọn thư mục ảnh X-quang", DEFAULT_SCAN_DIR
        )
        if path:
            self._load_dir(path)

    def _load_dir(self, path: str):
        imgs = [
            os.path.join(path, f)
            for f in sorted(os.listdir(path))
            if os.path.splitext(f)[1].lower() in SUPPORTED_EXTS
        ]
        if not imgs:
            QMessageBox.information(
                self, "Không tìm thấy ảnh",
                f"Không có tệp ảnh hợp lệ trong thư mục:\n{path}"
            )
            return
        self._queue = imgs * 9999
        self._idx   = 0
        self.info_bar.update_file(f"{len(imgs)} ảnh ({os.path.basename(path)})")

    def _on_fwd(self):
        if not self._queue:
            QMessageBox.information(
                self, "Chưa có ảnh",
                "Vui lòng chọn thư mục ảnh trước khi bắt đầu."
            )
            return
        self._running = True
        self._paused  = False
        self.ctrl.set_running(True)
        self.ctrl.btn_stop.setText("Tạm dừng")
        self.ctrl.btn_stop.setStyleSheet(
            "QPushButton { background:#DC2626; color:white; border:none;"
            "border-radius:4px; padding:4px 10px; font-family:'Segoe UI'; font-size:12px; font-weight:bold; }"
        )
        self._advance_queue()

    def _on_rev(self):
        if not self._queue:
            return
        self._idx = max(0, self._idx - 2)
        self._running = True
        self._paused  = False
        self.ctrl.set_running(True)
        self._advance_queue()

    def _on_stop(self):
        if not self._running:
            return
        self._paused = True
        self._next_timer.stop()
        self._check_timer.stop()
        self.ctrl.btn_stop.setText("Đã dừng")
        self.ctrl.btn_stop.setStyleSheet(
            "QPushButton { background:#D97706; color:white; border:none;"
            "border-radius:4px; padding:4px 10px; font-family:'Segoe UI'; font-size:12px; font-weight:bold; }"
        )
        self.ctrl.set_running(False)
        self.ctrl.btn_fwd.setEnabled(True)
        self.ctrl.btn_rev.setEnabled(True)

    def _on_mark_search(self):
        """
        Khi nhân viên nhấn 'Gửi lại':
        Đưa thông tin hành khách, chuyến bay, mã thẻ của kiện hành lý hiện tại
        ra màn hình TV bên ngoài phòng soi chiếu và lưu quyết định vào CSDL SQLite.
        """
        reason_note = "Nhân viên giữ lại kiểm tra thủ công"
        if self._current_bag_info is not None:
            if self._last_result and self._last_result.detections:
                items_str = ", ".join(
                    get_vn_name(d.label) for d in self._last_result.detections
                )
                reason_note = f"Nghi vấn: {items_str}"
                self._current_bag_info.reason_internal = reason_note
            self.tv_window.add_held_baggage(self._current_bag_info)

        if self._last_scan_id is not None:
            try:
                if self._last_result is not None:
                    self.db.ensure_image_archived(
                        self._last_scan_id,
                        self._last_result.image_path,
                        getattr(self._current_bag_info, "bag_tag", ""),
                        retain=True,
                    )
                self.db.record_decision(
                    self._last_scan_id,
                    self.operator.operator_id,
                    "MANUAL_INSPECT",
                    reason_note,
                )
            except Exception:
                pass

        if self._queue and (self._running or self._paused):
            self._on_fwd()

    def _on_clear(self):
        if self._last_scan_id is not None:
            try:
                self.db.record_decision(
                    self._last_scan_id,
                    self.operator.operator_id,
                    "CLEARED",
                    "Nhân viên xác nhận cho qua",
                )
            except Exception:
                pass
        if self._queue and (self._running or self._paused):
            self._on_fwd()

    def _on_speed(self, mult: float):
        self._speed = mult
        self.canvas.set_speed(mult)

    # ─────────────────────────────────────────────────────────
    # Luồng quét ảnh
    # ─────────────────────────────────────────────────────────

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
        self._last_result = None
        self._current_bag_info = get_baggage_tag_info(path)
        self.bag_panel.update_tag(self._current_bag_info)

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
        self._last_result = result
        self.canvas.show_result(result)
        self.alert_wgt.set_level(result.overall_level)
        self.mat_panel.update_material(result.baggage_material)
        self.items_panel.show_result(result)
        self._scanned += 1
        self.info_bar.update_count(self._scanned)
        play_beep(result.overall_level)

        # Tự động ghi nhận lượt quét vào CSDL SQLite (scan_records + detections)
        try:
            self._last_scan_id = self.db.save_scan(
                self._session_id,
                result,
                self._current_bag_info,
                self._active_model_label,
            )
        except Exception:
            self._last_scan_id = None

        # Hệ thống chỉ đóng vai trò hỗ trợ cảnh báo trực quan cho nhân viên kiểm soát.
        # TUYỆT ĐỐI KHÔNG tự ý đưa hành lý ra TV nếu con người chưa bấm nút 'Gửi lại'.
        if result.overall_level == AlertLevel.RED:
            self._on_stop()
            self.ctrl.btn_stop.setText("Dừng khẩn cấp")
            self.ctrl.btn_stop.setStyleSheet(
                "QPushButton { background:#B91C1C; color:white; border:none;"
                "border-radius:4px; padding:4px 10px; font-family:'Segoe UI'; font-size:12px; font-weight:bold; }"
            )
        else:
            delay = max(800, int(ITEM_HOLD_MS / self._speed))
            self._next_timer.start(delay)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setApplicationName("SecureScan AI")
    app.setFont(px_font('Segoe UI', 12))
    win = ConveyorWindow()
    win.show()
    sys.exit(app.exec_())
