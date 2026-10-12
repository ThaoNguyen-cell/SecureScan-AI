# -*- coding: utf-8 -*-
"""
Main Window - SecureScan AI Desktop Application
Primary interface for airport security X-ray threat detection
"""

import os
import sys
import time
import datetime
import random
from typing import List, Optional

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QPushButton, QLabel, QFrame, QTabWidget, QScrollArea,
    QFileDialog, QStatusBar, QAction, QMenuBar, QMessageBox,
    QProgressBar, QSizePolicy, QSpacerItem, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QSlider,
    QDoubleSpinBox, QCheckBox, QGroupBox, QTextEdit,
    QLineEdit, QListWidget, QListWidgetItem, QAbstractItemView,
    QGridLayout, QDialog, QDialogButtonBox, QSpinBox
)
from PyQt5.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QSize, QPropertyAnimation,
    QEasingCurve, QRect
)
from PyQt5.QtGui import (
    QFont, QColor, QIcon, QPixmap, QPalette, QKeySequence,
    QPainter, QLinearGradient
)

from ui.detection_engine import (
    DetectionEngine, InferenceWorker, AlertLevel,
    ScanResult, Detection, THREAT_ITEMS
)
from ui.widgets import (
    AlertBanner, StatCard, DetectionItemWidget, LogEntryWidget,
    PulseIndicator, DonutChart, CircularGauge
)
from ui.xray_viewer import XRayPanel
from ui.styles import (
    PRIMARY_BUTTON_STYLE, DANGER_BUTTON_STYLE, SUCCESS_BUTTON_STYLE,
    SIDEBAR_BUTTON_STYLE, CARD_STYLE, ALERT_RED_STYLE, ALERT_YELLOW_STYLE,
    ALERT_GREEN_STYLE
)


# ──────────────────────────────────────────────────────────────────────────────
# Session statistics
# ──────────────────────────────────────────────────────────────────────────────

class SessionStats:
    def __init__(self):
        self.reset()

    def reset(self):
        self.total_scans = 0
        self.red_alerts = 0
        self.yellow_alerts = 0
        self.green_passes = 0
        self.session_start = time.time()
        self.inference_times: List[float] = []

    @property
    def avg_inference_ms(self):
        return sum(self.inference_times) / len(self.inference_times) if self.inference_times else 0

    @property
    def false_alarm_rate(self):
        if self.total_scans == 0:
            return 0.0
        return (self.red_alerts + self.yellow_alerts) / self.total_scans


# ──────────────────────────────────────────────────────────────────────────────
# Main Window
# ──────────────────────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    """Primary application window."""

    def __init__(self):
        super().__init__()
        self.engine = DetectionEngine()
        self.stats = SessionStats()
        self.current_result: Optional[ScanResult] = None
        self.worker: Optional[InferenceWorker] = None
        self._log_entries: List[dict] = []
        self._batch_queue: List[str] = []
        self._batch_results: List[ScanResult] = []

        self._init_window()
        self._build_ui()
        self._build_menu()
        self._connect_signals()
        self._start_clock()
        self._add_welcome_log()

    # ── Window Setup ──────────────────────────────────────────────────────────

    def _init_window(self):
        self.setWindowTitle("SecureScan AI  —  Hệ thống phát hiện vật phẩm cấm X-quang")
        self.setMinimumSize(1400, 820)
        self.resize(1600, 950)
        self.setStyleSheet("QMainWindow { background-color: #0A0E1A; }")

    # ── Menu Bar ──────────────────────────────────────────────────────────────

    def _build_menu(self):
        bar = self.menuBar()

        # File menu
        file_m = bar.addMenu("📂 File")
        act_open = QAction("Mở ảnh...", self)
        act_open.setShortcut(QKeySequence("Ctrl+O"))
        act_open.triggered.connect(self._open_image)
        act_batch = QAction("Xử lý hàng loạt...", self)
        act_batch.setShortcut(QKeySequence("Ctrl+B"))
        act_batch.triggered.connect(lambda: self.tabs.setCurrentIndex(2))
        act_export = QAction("Xuất báo cáo...", self)
        act_export.setShortcut(QKeySequence("Ctrl+E"))
        act_export.triggered.connect(self._export_report)
        act_quit = QAction("Thoát", self)
        act_quit.setShortcut(QKeySequence("Ctrl+Q"))
        act_quit.triggered.connect(self.close)
        for a in [act_open, act_batch, file_m.addSeparator(), act_export,
                  file_m.addSeparator(), act_quit]:
            if isinstance(a, QAction):
                file_m.addAction(a)

        # Model menu
        model_m = bar.addMenu("🤖 Mô hình")
        act_load_model = QAction("Tải mô hình YOLO...", self)
        act_load_model.triggered.connect(self._load_model)
        act_sim = QAction("Chế độ Demo (Mô phỏng)", self)
        act_sim.setCheckable(True)
        act_sim.setChecked(True)
        self._act_sim = act_sim
        for a in [act_load_model, model_m.addSeparator(), act_sim]:
            if isinstance(a, QAction):
                model_m.addAction(a)

        # View menu
        view_m = bar.addMenu("🖥 Hiển thị")
        act_fullscreen = QAction("Toàn màn hình", self)
        act_fullscreen.setShortcut(QKeySequence("F11"))
        act_fullscreen.triggered.connect(self._toggle_fullscreen)
        view_m.addAction(act_fullscreen)

        # Help menu
        help_m = bar.addMenu("ℹ Trợ giúp")
        act_about = QAction("Giới thiệu hệ thống", self)
        act_about.triggered.connect(self._show_about)
        help_m.addAction(act_about)

    # ── Main UI Layout ────────────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ─ Header Bar ─
        root.addWidget(self._build_header())

        # ─ Main Content ─
        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)

        # Sidebar
        content.addWidget(self._build_sidebar())

        # Center content area (tabs)
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        self.tabs.setDocumentMode(True)
        self.tabs.addTab(self._build_scan_tab(),      "🔬  Phân tích")
        self.tabs.addTab(self._build_dashboard_tab(), "📊  Dashboard")
        self.tabs.addTab(self._build_batch_tab(),     "📁  Hàng loạt")
        self.tabs.addTab(self._build_log_tab(),       "📋  Nhật ký")
        self.tabs.addTab(self._build_settings_tab(),  "⚙  Cài đặt")

        content.addWidget(self.tabs, stretch=1)
        root.addLayout(content, stretch=1)

        # Status bar
        self._build_status_bar()

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setFixedHeight(62)
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #050810, stop:0.4 #0A0E1A, stop:1 #050810);
                border-bottom: 1px solid #1E2840;
            }
        """)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)

        # Logo + Title
        logo_lbl = QLabel("🛡")
        logo_lbl.setFont(QFont("Segoe UI Emoji", 28))
        logo_lbl.setFixedWidth(46)

        title_block = QVBoxLayout()
        title_block.setSpacing(0)
        title1 = QLabel("SecureScan AI")
        title1.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title1.setStyleSheet("color: #00D4FF; letter-spacing: 1px;")
        title2 = QLabel("Hệ thống phát hiện vật phẩm cấm X-quang an ninh hàng không")
        title2.setFont(QFont("Segoe UI", 9))
        title2.setStyleSheet("color: #8A93A8;")
        title_block.addWidget(title1)
        title_block.addWidget(title2)

        layout.addWidget(logo_lbl)
        layout.addLayout(title_block)
        layout.addStretch()

        # Status indicators
        for label, state, color in [
            ("Hệ thống AI", "active", "#00C853"),
            ("Camera", "idle", "#FFB300"),
            ("Mạng", "active", "#00C853"),
        ]:
            ind_frame = QHBoxLayout()
            dot = PulseIndicator(state)
            lbl = QLabel(label)
            lbl.setFont(QFont("Segoe UI", 9))
            lbl.setStyleSheet(f"color: {color};")
            ind_frame.addWidget(dot)
            ind_frame.addWidget(lbl)
            ind_frame.setSpacing(6)

            cont = QWidget()
            cont.setLayout(ind_frame)
            layout.addWidget(cont)
            layout.addSpacing(16)

        # Clock
        self.clock_label = QLabel()
        self.clock_label.setFont(QFont("Consolas", 13, QFont.Bold))
        self.clock_label.setStyleSheet("color: #00D4FF;")
        self.clock_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.clock_label.setFixedWidth(160)

        layout.addWidget(self.clock_label)
        return header

    # ── Sidebar ───────────────────────────────────────────────────────────────

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setFixedWidth(210)
        sidebar.setStyleSheet("""
            QFrame {
                background-color: #0A0E1A;
                border-right: 1px solid #1E2840;
            }
        """)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 20, 12, 20)
        layout.setSpacing(4)

        # Section: Quick Actions
        sec_lbl = QLabel("THAO TÁC NHANH")
        sec_lbl.setFont(QFont("Segoe UI", 9, QFont.Bold))
        sec_lbl.setStyleSheet("color: #4A5568; letter-spacing: 1px; padding: 4px 8px;")
        layout.addWidget(sec_lbl)

        self.btn_open = QPushButton("  📂  Mở ảnh X-quang")
        self.btn_open.setStyleSheet(PRIMARY_BUTTON_STYLE)
        self.btn_open.setFixedHeight(40)
        self.btn_open.clicked.connect(self._open_image)
        layout.addWidget(self.btn_open)

        self.btn_analyze = QPushButton("  🔍  Phân tích ngay")
        self.btn_analyze.setStyleSheet(SUCCESS_BUTTON_STYLE)
        self.btn_analyze.setFixedHeight(40)
        self.btn_analyze.setEnabled(False)
        self.btn_analyze.clicked.connect(self._run_inference)
        layout.addWidget(self.btn_analyze)

        self.btn_stop = QPushButton("  ⏹  Dừng")
        self.btn_stop.setStyleSheet(DANGER_BUTTON_STYLE)
        self.btn_stop.setFixedHeight(36)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_inference)
        layout.addWidget(self.btn_stop)

        layout.addSpacing(16)

        # Section: Navigation
        sec_lbl2 = QLabel("ĐIỀU HƯỚNG")
        sec_lbl2.setFont(QFont("Segoe UI", 9, QFont.Bold))
        sec_lbl2.setStyleSheet("color: #4A5568; letter-spacing: 1px; padding: 4px 8px;")
        layout.addWidget(sec_lbl2)

        nav_items = [
            ("🔬  Phân tích X-quang", 0),
            ("📊  Dashboard",          1),
            ("📁  Xử lý hàng loạt",   2),
            ("📋  Nhật ký hoạt động",  3),
            ("⚙   Cài đặt hệ thống",   4),
        ]
        self._nav_buttons = []
        for label, tab_idx in nav_items:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setStyleSheet(SIDEBAR_BUTTON_STYLE)
            btn.setFixedHeight(40)
            btn.clicked.connect(lambda checked, idx=tab_idx: self.tabs.setCurrentIndex(idx))
            self._nav_buttons.append(btn)
            layout.addWidget(btn)

        self._nav_buttons[0].setChecked(True)
        self.tabs_connected = False

        layout.addStretch()

        # Model info
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #1E2840;")
        layout.addWidget(sep)

        self.model_info_label = QLabel("🤖 Chế độ Demo")
        self.model_info_label.setFont(QFont("Segoe UI", 9))
        self.model_info_label.setStyleSheet("color: #8A93A8; padding: 4px;")
        self.model_info_label.setWordWrap(True)

        version_lbl = QLabel("v1.0.0  |  YOLOv8")
        version_lbl.setFont(QFont("Segoe UI", 8))
        version_lbl.setStyleSheet("color: #4A5568; padding: 2px 4px;")

        layout.addWidget(self.model_info_label)
        layout.addWidget(version_lbl)

        return sidebar

    # ── Scan Tab ──────────────────────────────────────────────────────────────

    def _build_scan_tab(self) -> QWidget:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Left: X-ray viewer
        left_col = QVBoxLayout()
        left_col.setSpacing(10)

        # Alert Banner
        self.alert_banner = AlertBanner()
        left_col.addWidget(self.alert_banner)

        # X-ray panel
        self.xray_panel = XRayPanel()
        left_col.addWidget(self.xray_panel, stretch=1)

        layout.addLayout(left_col, stretch=3)

        # Right panel
        right_panel = self._build_right_panel()
        layout.addWidget(right_panel, stretch=1)

        return tab

    def _build_right_panel(self) -> QWidget:
        panel = QFrame()
        panel.setFixedWidth(310)
        panel.setStyleSheet("""
            QFrame {
                background-color: #0A0E1A;
                border: none;
            }
        """)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Detection Results
        det_card = QFrame()
        det_card.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        det_layout = QVBoxLayout(det_card)
        det_layout.setContentsMargins(14, 14, 14, 14)
        det_layout.setSpacing(8)

        det_header = QHBoxLayout()
        det_title = QLabel("Kết quả phát hiện")
        det_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        det_title.setStyleSheet("color: #E8EBF0;")
        self.det_count_label = QLabel("0 vật phẩm")
        self.det_count_label.setFont(QFont("Segoe UI", 10))
        self.det_count_label.setStyleSheet("color: #8A93A8;")
        det_header.addWidget(det_title)
        det_header.addStretch()
        det_header.addWidget(self.det_count_label)
        det_layout.addLayout(det_header)

        self.det_scroll = QScrollArea()
        self.det_scroll.setWidgetResizable(True)
        self.det_scroll.setFrameShape(QFrame.NoFrame)
        self.det_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.det_scroll.setMinimumHeight(180)
        self.det_scroll.setMaximumHeight(260)

        self.det_container = QWidget()
        self.det_container_layout = QVBoxLayout(self.det_container)
        self.det_container_layout.setContentsMargins(0, 0, 0, 0)
        self.det_container_layout.setSpacing(6)
        self.det_container_layout.addStretch()
        self.det_scroll.setWidget(self.det_container)
        det_layout.addWidget(self.det_scroll)

        layout.addWidget(det_card)

        # Confidence gauge
        conf_card = QFrame()
        conf_card.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        conf_layout = QVBoxLayout(conf_card)
        conf_layout.setContentsMargins(14, 14, 14, 14)
        conf_lbl = QLabel("Độ tin cậy")
        conf_lbl.setFont(QFont("Segoe UI", 12, QFont.Bold))
        conf_lbl.setStyleSheet("color: #E8EBF0;")
        conf_layout.addWidget(conf_lbl)

        gauge_row = QHBoxLayout()
        self.gauge_main = CircularGauge("Max", "#0D6EFD")
        self.gauge_avg = CircularGauge("Trung bình", "#00C853")
        gauge_row.addStretch()
        gauge_row.addWidget(self.gauge_main)
        gauge_row.addSpacing(16)
        gauge_row.addWidget(self.gauge_avg)
        gauge_row.addStretch()
        conf_layout.addLayout(gauge_row)

        layout.addWidget(conf_card)

        # Scan Info Card
        info_card = QFrame()
        info_card.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(14, 14, 14, 14)
        info_layout.setSpacing(8)

        info_title = QLabel("Thông tin lần quét")
        info_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        info_title.setStyleSheet("color: #E8EBF0;")
        info_layout.addWidget(info_title)

        def make_info_row(label: str, default: str = "—"):
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setStyleSheet("color: #8A93A8; font-size: 11px;")
            val = QLabel(default)
            val.setStyleSheet("color: #E8EBF0; font-size: 11px; font-weight: 600;")
            val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(val)
            return row, val

        r1, self.info_time = make_info_row("Thời điểm quét")
        r2, self.info_inference = make_info_row("Thời gian xử lý")
        r3, self.info_model = make_info_row("Mô hình AI")
        r4, self.info_img_size = make_info_row("Kích thước ảnh")
        r5, self.info_session = make_info_row("Lần quét #")

        for r in [r1, r2, r3, r4, r5]:
            info_layout.addLayout(r)

        layout.addWidget(info_card)

        # Action buttons
        btn_row = QHBoxLayout()
        self.btn_approve = QPushButton("✅  Thông qua")
        self.btn_approve.setStyleSheet(SUCCESS_BUTTON_STYLE)
        self.btn_approve.setEnabled(False)
        self.btn_approve.clicked.connect(lambda: self._manual_decision('approve'))

        self.btn_flag = QPushButton("🚨  Bất thường")
        self.btn_flag.setStyleSheet(DANGER_BUTTON_STYLE)
        self.btn_flag.setEnabled(False)
        self.btn_flag.clicked.connect(lambda: self._manual_decision('flag'))

        btn_row.addWidget(self.btn_approve)
        btn_row.addWidget(self.btn_flag)
        layout.addLayout(btn_row)

        layout.addStretch()
        return panel

    # ── Dashboard Tab ─────────────────────────────────────────────────────────

    def _build_dashboard_tab(self) -> QWidget:
        tab = QScrollArea()
        tab.setWidgetResizable(True)
        tab.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # Top stat cards row
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)
        self.card_total   = StatCard("Tổng lượt quét",   "0",     "#0D6EFD", "🔬")
        self.card_red     = StatCard("Bất thường (ĐỎ)",    "0",     "#FF1744", "🚨")
        self.card_yellow  = StatCard("Bất thường (VÀNG)",  "0",     "#FFB300", "⚠️")
        self.card_green   = StatCard("Thông qua",          "0",     "#00C853", "✅")
        self.card_speed   = StatCard("Tốc độ TB (ms)",    "—",     "#00D4FF", "⚡")
        self.card_acc     = StatCard("Tỷ lệ cảnh báo",   "0%",    "#9C27B0", "📈")
        for c in [self.card_total, self.card_red, self.card_yellow,
                  self.card_green, self.card_speed, self.card_acc]:
            cards_layout.addWidget(c)
        layout.addLayout(cards_layout)

        # Charts row
        charts_row = QHBoxLayout()
        charts_row.setSpacing(12)

        # Donut chart
        donut_card = QFrame()
        donut_card.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        donut_layout = QVBoxLayout(donut_card)
        donut_layout.setContentsMargins(16, 16, 16, 16)
        donut_lbl = QLabel("Phân bố mức cảnh báo")
        donut_lbl.setFont(QFont("Segoe UI", 12, QFont.Bold))
        donut_lbl.setStyleSheet("color: #E8EBF0;")
        donut_layout.addWidget(donut_lbl)
        donut_inner = QHBoxLayout()
        self.donut_chart = DonutChart()
        donut_inner.addStretch()
        donut_inner.addWidget(self.donut_chart)
        donut_inner.addStretch()
        donut_layout.addLayout(donut_inner)

        # Legend
        legend = QVBoxLayout()
        legend.setSpacing(6)
        for label, color in [("🔴 Bất thường - Nguy hiểm", "#FF1744"),
                               ("🟡 Bất thường - Tiềm tàng", "#FFB300"),
                               ("🟢 Thông qua - An toàn", "#00C853")]:
            l = QLabel(label)
            l.setFont(QFont("Segoe UI", 10))
            l.setStyleSheet(f"color: {color};")
            legend.addWidget(l)
        donut_layout.addLayout(legend)
        charts_row.addWidget(donut_card, stretch=1)

        # Recent scans
        recent_card = QFrame()
        recent_card.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(16, 16, 16, 16)
        recent_lbl = QLabel("Lịch sử quét gần đây")
        recent_lbl.setFont(QFont("Segoe UI", 12, QFont.Bold))
        recent_lbl.setStyleSheet("color: #E8EBF0;")
        recent_layout.addWidget(recent_lbl)

        self.recent_table = QTableWidget(0, 5)
        self.recent_table.setHorizontalHeaderLabels(
            ["Thời gian", "Tên file", "Phát hiện", "Mức độ", "Xử lý (ms)"]
        )
        self.recent_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.recent_table.setAlternatingRowColors(True)
        self.recent_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.recent_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.recent_table.verticalHeader().setVisible(False)
        recent_layout.addWidget(self.recent_table)
        charts_row.addWidget(recent_card, stretch=2)

        layout.addLayout(charts_row)

        # Performance metrics
        perf_card = QFrame()
        perf_card.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        perf_layout = QVBoxLayout(perf_card)
        perf_layout.setContentsMargins(16, 16, 16, 16)
        perf_lbl = QLabel("Thống kê hiệu năng phiên làm việc")
        perf_lbl.setFont(QFont("Segoe UI", 12, QFont.Bold))
        perf_lbl.setStyleSheet("color: #E8EBF0;")
        perf_layout.addWidget(perf_lbl)

        perf_grid = QGridLayout()
        perf_grid.setSpacing(12)
        perf_items = [
            ("Thời gian phiên", "session_duration", "#00D4FF"),
            ("Tỷ lệ bất thường (ĐỎ)", "red_rate", "#FF1744"),
            ("Tỷ lệ bất thường (VÀNG)", "yellow_rate", "#FFB300"),
            ("Tỷ lệ thông qua", "green_rate", "#00C853"),
            ("Tốc độ inference min", "min_speed", "#00D4FF"),
            ("Tốc độ inference max", "max_speed", "#FF6D00"),
        ]
        self._perf_values = {}
        for i, (label, key, color) in enumerate(perf_items):
            lbl_w = QLabel(label + ":")
            lbl_w.setStyleSheet("color: #8A93A8; font-size: 11px;")
            val_w = QLabel("—")
            val_w.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 600;")
            self._perf_values[key] = val_w
            perf_grid.addWidget(lbl_w, i // 3, (i % 3) * 2)
            perf_grid.addWidget(val_w, i // 3, (i % 3) * 2 + 1)
        perf_layout.addLayout(perf_grid)
        layout.addWidget(perf_card)

        tab.setWidget(content)
        return tab

    # ── Batch Tab ─────────────────────────────────────────────────────────────

    def _build_batch_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Header
        header_row = QHBoxLayout()
        title = QLabel("Xử lý ảnh hàng loạt")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setStyleSheet("color: #E8EBF0;")
        header_row.addWidget(title)
        header_row.addStretch()

        btn_add = QPushButton("  ➕  Thêm ảnh")
        btn_add.setStyleSheet(PRIMARY_BUTTON_STYLE)
        btn_add.clicked.connect(self._batch_add_images)

        self.btn_batch_run = QPushButton("  ▶  Chạy tất cả")
        self.btn_batch_run.setStyleSheet(SUCCESS_BUTTON_STYLE)
        self.btn_batch_run.clicked.connect(self._batch_run)
        self.btn_batch_run.setEnabled(False)

        btn_clear = QPushButton("  🗑  Xóa danh sách")
        btn_clear.clicked.connect(self._batch_clear)

        header_row.addWidget(btn_add)
        header_row.addWidget(self.btn_batch_run)
        header_row.addWidget(btn_clear)
        layout.addLayout(header_row)

        # Content splitter
        splitter = QSplitter(Qt.Horizontal)

        # Left: file list
        list_frame = QFrame()
        list_frame.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        list_layout = QVBoxLayout(list_frame)
        list_layout.setContentsMargins(12, 12, 12, 12)

        list_header = QHBoxLayout()
        list_title = QLabel("Danh sách ảnh")
        list_title.setFont(QFont("Segoe UI", 11, QFont.Bold))
        list_title.setStyleSheet("color: #E8EBF0;")
        self.batch_count_lbl = QLabel("0 ảnh")
        self.batch_count_lbl.setStyleSheet("color: #8A93A8;")
        list_header.addWidget(list_title)
        list_header.addStretch()
        list_header.addWidget(self.batch_count_lbl)
        list_layout.addLayout(list_header)

        self.batch_list = QListWidget()
        self.batch_list.setAlternatingRowColors(True)
        list_layout.addWidget(self.batch_list)
        splitter.addWidget(list_frame)

        # Right: batch results
        result_frame = QFrame()
        result_frame.setStyleSheet("""
            QFrame {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
            }
        """)
        result_layout = QVBoxLayout(result_frame)
        result_layout.setContentsMargins(12, 12, 12, 12)

        result_title = QLabel("Kết quả xử lý")
        result_title.setFont(QFont("Segoe UI", 11, QFont.Bold))
        result_title.setStyleSheet("color: #E8EBF0;")
        result_layout.addWidget(result_title)

        self.batch_progress = QProgressBar()
        self.batch_progress.setFixedHeight(6)
        self.batch_progress.setValue(0)
        result_layout.addWidget(self.batch_progress)

        self.batch_result_table = QTableWidget(0, 6)
        self.batch_result_table.setHorizontalHeaderLabels(
            ["File", "Phát hiện", "Mức độ", "Tin cậy", "Xử lý (ms)", "Hành động"]
        )
        self.batch_result_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.batch_result_table.setAlternatingRowColors(True)
        self.batch_result_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.batch_result_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.batch_result_table.verticalHeader().setVisible(False)
        result_layout.addWidget(self.batch_result_table)

        splitter.addWidget(result_frame)
        splitter.setSizes([300, 700])
        layout.addWidget(splitter, stretch=1)

        # Summary
        self.batch_summary_label = QLabel("Sẵn sàng")
        self.batch_summary_label.setStyleSheet("color: #8A93A8; font-size: 11px;")
        layout.addWidget(self.batch_summary_label)

        return tab

    # ── Log Tab ───────────────────────────────────────────────────────────────

    def _build_log_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        # Controls
        ctrl_row = QHBoxLayout()
        log_title = QLabel("Nhật ký hoạt động hệ thống")
        log_title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        log_title.setStyleSheet("color: #E8EBF0;")
        ctrl_row.addWidget(log_title)
        ctrl_row.addStretch()

        filter_lbl = QLabel("Lọc:")
        filter_lbl.setStyleSheet("color: #8A93A8;")
        self.log_filter = QComboBox()
        self.log_filter.addItems(["Tất cả", "🚨 Đỏ", "⚠️ Vàng", "✅ Xanh", "ℹ Thông tin"])
        self.log_filter.currentIndexChanged.connect(self._filter_log)

        btn_clear_log = QPushButton("🗑 Xóa log")
        btn_clear_log.clicked.connect(self._clear_log)

        btn_export_log = QPushButton("💾 Xuất CSV")
        btn_export_log.clicked.connect(self._export_log)

        ctrl_row.addWidget(filter_lbl)
        ctrl_row.addWidget(self.log_filter)
        ctrl_row.addWidget(btn_clear_log)
        ctrl_row.addWidget(btn_export_log)
        layout.addLayout(ctrl_row)

        # Log scroll area
        self.log_scroll = QScrollArea()
        self.log_scroll.setWidgetResizable(True)
        self.log_scroll.setFrameShape(QFrame.NoFrame)

        self.log_container = QWidget()
        self.log_container_layout = QVBoxLayout(self.log_container)
        self.log_container_layout.setContentsMargins(0, 0, 0, 0)
        self.log_container_layout.setSpacing(1)
        self.log_container_layout.addStretch()
        self.log_scroll.setWidget(self.log_container)
        layout.addWidget(self.log_scroll, stretch=1)

        # Log count
        self.log_count_lbl = QLabel("0 entries")
        self.log_count_lbl.setStyleSheet("color: #4A5568; font-size: 10px;")
        layout.addWidget(self.log_count_lbl)

        return tab

    # ── Settings Tab ──────────────────────────────────────────────────────────

    def _build_settings_tab(self) -> QWidget:
        tab = QScrollArea()
        tab.setWidgetResizable(True)
        tab.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        title = QLabel("Cài đặt hệ thống")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setStyleSheet("color: #E8EBF0;")
        layout.addWidget(title)

        # Model settings
        model_grp = QGroupBox("  🤖  Mô hình AI")
        model_grp.setStyleSheet("""
            QGroupBox {
                background-color: #141B2D;
                border: 1px solid #1E2840;
                border-radius: 10px;
                margin-top: 20px;
                padding-top: 12px;
                font-weight: bold;
                color: #00D4FF;
                font-size: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                top: -10px;
                padding: 0 8px;
                background-color: #141B2D;
            }
        """)
        model_inner = QVBoxLayout(model_grp)
        model_inner.setSpacing(12)

        model_path_row = QHBoxLayout()
        model_path_lbl = QLabel("File mô hình (.pt):")
        model_path_lbl.setStyleSheet("color: #8A93A8;")
        self.model_path_edit = QLineEdit()
        self.model_path_edit.setPlaceholderText("Chưa chọn (Đang dùng Demo mode)")
        self.model_path_edit.setReadOnly(True)
        btn_browse = QPushButton("Duyệt...")
        btn_browse.clicked.connect(self._load_model)
        model_path_row.addWidget(model_path_lbl)
        model_path_row.addWidget(self.model_path_edit, stretch=1)
        model_path_row.addWidget(btn_browse)
        model_inner.addLayout(model_path_row)

        thresh_row = QHBoxLayout()
        conf_lbl = QLabel("Ngưỡng tin cậy (Confidence):")
        conf_lbl.setStyleSheet("color: #8A93A8;")
        self.conf_slider = QSlider(Qt.Horizontal)
        self.conf_slider.setRange(10, 95)
        self.conf_slider.setValue(50)
        self.conf_slider.setFixedWidth(200)
        self.conf_val_lbl = QLabel("0.50")
        self.conf_val_lbl.setFixedWidth(40)
        self.conf_slider.valueChanged.connect(
            lambda v: (self.conf_val_lbl.setText(f"{v/100:.2f}"),
                       setattr(self.engine, 'confidence_threshold', v/100))
        )
        thresh_row.addWidget(conf_lbl)
        thresh_row.addWidget(self.conf_slider)
        thresh_row.addWidget(self.conf_val_lbl)
        thresh_row.addStretch()
        model_inner.addLayout(thresh_row)

        iou_row = QHBoxLayout()
        iou_lbl = QLabel("Ngưỡng IOU:")
        iou_lbl.setStyleSheet("color: #8A93A8;")
        self.iou_slider = QSlider(Qt.Horizontal)
        self.iou_slider.setRange(10, 90)
        self.iou_slider.setValue(45)
        self.iou_slider.setFixedWidth(200)
        self.iou_val_lbl = QLabel("0.45")
        self.iou_val_lbl.setFixedWidth(40)
        self.iou_slider.valueChanged.connect(
            lambda v: (self.iou_val_lbl.setText(f"{v/100:.2f}"),
                       setattr(self.engine, 'iou_threshold', v/100))
        )
        iou_row.addWidget(iou_lbl)
        iou_row.addWidget(self.iou_slider)
        iou_row.addWidget(self.iou_val_lbl)
        iou_row.addStretch()
        model_inner.addLayout(iou_row)

        layout.addWidget(model_grp)

        # Alert settings
        alert_grp = QGroupBox("  🚨  Cài đặt cảnh báo")
        alert_grp.setStyleSheet(model_grp.styleSheet())
        alert_inner = QVBoxLayout(alert_grp)
        alert_inner.setSpacing(10)

        self.chk_sound = QCheckBox("Bật âm thanh cảnh báo")
        self.chk_sound.setChecked(True)
        self.chk_auto_flag = QCheckBox("Tự động đánh dấu hành lý khi phát hiện mức ĐỎ")
        self.chk_auto_flag.setChecked(True)
        self.chk_log_all = QCheckBox("Ghi log tất cả lần quét (kể cả an toàn)")
        self.chk_log_all.setChecked(True)
        self.chk_auto_next = QCheckBox("Tự động quét ảnh tiếp theo (Batch mode)")

        for chk in [self.chk_sound, self.chk_auto_flag, self.chk_log_all, self.chk_auto_next]:
            alert_inner.addWidget(chk)

        layout.addWidget(alert_grp)

        # Display settings
        disp_grp = QGroupBox("  🖥  Hiển thị")
        disp_grp.setStyleSheet(model_grp.styleSheet())
        disp_inner = QVBoxLayout(disp_grp)
        disp_inner.setSpacing(10)

        bbox_row = QHBoxLayout()
        bbox_lbl = QLabel("Độ dày khung nhận diện:")
        bbox_lbl.setStyleSheet("color: #8A93A8;")
        self.bbox_thick = QSpinBox()
        self.bbox_thick.setRange(1, 6)
        self.bbox_thick.setValue(2)
        bbox_row.addWidget(bbox_lbl)
        bbox_row.addWidget(self.bbox_thick)
        bbox_row.addStretch()
        disp_inner.addLayout(bbox_row)

        self.chk_show_conf = QCheckBox("Hiển thị độ tin cậy trong nhãn bounding box")
        self.chk_show_conf.setChecked(True)
        disp_inner.addWidget(self.chk_show_conf)

        layout.addWidget(disp_grp)

        # Save settings button
        btn_save = QPushButton("💾  Lưu cài đặt")
        btn_save.setStyleSheet(PRIMARY_BUTTON_STYLE)
        btn_save.setFixedWidth(160)
        btn_save.clicked.connect(self._save_settings)
        layout.addWidget(btn_save, alignment=Qt.AlignLeft)

        layout.addStretch()
        tab.setWidget(content)
        return tab

    # ── Status Bar ────────────────────────────────────────────────────────────

    def _build_status_bar(self):
        sb = self.statusBar()
        self.status_model = QLabel("  🤖 Demo Mode")
        self.status_ready = QLabel("  ✅ Sẵn sàng")
        self.status_scan_count = QLabel("  🔬 0 lần quét")

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(200)
        self.progress_bar.setFixedHeight(12)
        self.progress_bar.setVisible(False)

        sb.addPermanentWidget(self.status_model)
        sb.addPermanentWidget(self.status_ready)
        sb.addPermanentWidget(self.status_scan_count)
        sb.addPermanentWidget(self.progress_bar)

    # ── Signal Connections ────────────────────────────────────────────────────

    def _connect_signals(self):
        self.xray_panel.open_image_requested.connect(self._open_image)
        self.xray_panel.analyze_requested.connect(self._run_inference)
        self.tabs.currentChanged.connect(self._on_tab_changed)

    # ── Clock Timer ───────────────────────────────────────────────────────────

    def _start_clock(self):
        self._update_clock()
        timer = QTimer(self)
        timer.timeout.connect(self._update_clock)
        timer.start(1000)

    def _update_clock(self):
        now = datetime.datetime.now()
        self.clock_label.setText(now.strftime("  %H:%M:%S\n%d/%m/%Y"))

    # ── Tab Change ────────────────────────────────────────────────────────────

    def _on_tab_changed(self, idx):
        for i, btn in enumerate(self._nav_buttons):
            btn.setChecked(i == idx)
        if idx == 1:
            self._refresh_dashboard()

    # ── Image Loading ─────────────────────────────────────────────────────────

    def _open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Mở ảnh X-quang",
            os.path.expanduser("~"),
            "Ảnh (*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.webp);;Tất cả (*.*)"
        )
        if path:
            self.xray_panel.load_image(path)
            self.btn_analyze.setEnabled(True)
            self.alert_banner.set_level('green', 'Ảnh đã tải — Nhấn Phân tích để bắt đầu phân tích')
            self._add_log(f"Đã mở ảnh: {os.path.basename(path)}", 'info')
            self.tabs.setCurrentIndex(0)

    # ── Inference ─────────────────────────────────────────────────────────────

    def _run_inference(self):
        if self.xray_panel._current_path is None and not self.engine._simulation_mode:
            QMessageBox.warning(self, "Chưa chọn ảnh", "Vui lòng mở ảnh X-quang trước.")
            return

        path = self.xray_panel._current_path or "__demo__"

        self.btn_analyze.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_approve.setEnabled(False)
        self.btn_flag.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)

        self.xray_panel.show_scan_animation(True)
        self.status_ready.setText("  ⚙ Đang phân tích...")

        self.worker = InferenceWorker(self.engine, [path])
        self.worker.result_ready.connect(self._on_result)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.start()

    def _stop_inference(self):
        if self.worker:
            self.worker.cancel()
        self._finish_inference()

    def _finish_inference(self):
        self.xray_panel.show_scan_animation(False)
        self.btn_analyze.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.status_ready.setText("  ✅ Sẵn sàng")

    def _on_result(self, result: ScanResult):
        self.current_result = result
        self._finish_inference()
        self._update_scan_ui(result)
        self._update_stats(result)
        self._add_to_recent_table(result)

    def _on_error(self, msg: str):
        self._finish_inference()
        self._add_log(f"Lỗi: {msg}", 'info')
        QMessageBox.warning(self, "Lỗi phân tích", msg)

    def _update_scan_ui(self, result: ScanResult):
        # Alert banner
        level = result.overall_level.value
        if result.detections:
            top = result.detections[0]
            detail = f"Phát hiện: {', '.join(d.label_vi for d in result.detections)}"
            self.alert_banner.set_level(level, detail, top.confidence)
        else:
            self.alert_banner.set_level('green', 'Thông qua — Không phát hiện vật phẩm bất thường')

        # Detection items
        for i in reversed(range(self.det_container_layout.count())):
            w = self.det_container_layout.itemAt(i).widget()
            if w:
                w.deleteLater()

        if result.detections:
            self.det_count_label.setText(f"{len(result.detections)} vật phẩm")
            for det in result.detections:
                item_w = DetectionItemWidget(
                    det.label, det.label_vi, det.confidence,
                    det.alert_level.value, det.emoji
                )
                self.det_container_layout.insertWidget(0, item_w)
        else:
            self.det_count_label.setText("Không phát hiện")
            no_threat = QLabel("✅  Thông qua — Không phát hiện vật phẩm bất thường")
            no_threat.setFont(QFont("Segoe UI", 11))
            no_threat.setStyleSheet("color: #00C853; padding: 20px; text-align: center;")
            no_threat.setAlignment(Qt.AlignCenter)
            self.det_container_layout.insertWidget(0, no_threat)

        # Confidence gauges
        if result.detections:
            max_conf = max(d.confidence for d in result.detections)
            avg_conf = sum(d.confidence for d in result.detections) / len(result.detections)
            self.gauge_main.setValue(max_conf)
            self.gauge_avg.setValue(avg_conf)
        else:
            self.gauge_main.setValue(0)
            self.gauge_avg.setValue(0)

        # Info panel
        self.info_time.setText(datetime.datetime.now().strftime("%H:%M:%S %d/%m"))
        self.info_inference.setText(f"{result.inference_time_ms:.1f} ms")
        self.info_model.setText(self.engine.model_name)
        self.info_session.setText(str(self.stats.total_scans))

        # Action buttons
        self.btn_approve.setEnabled(True)
        self.btn_flag.setEnabled(True)

        # X-ray overlay
        self.xray_panel.set_result(result)

        # Log
        level_map = {AlertLevel.RED: 'red', AlertLevel.YELLOW: 'yellow', AlertLevel.GREEN: 'green'}
        lvl = level_map[result.overall_level]
        det_str = ", ".join(d.label_vi for d in result.detections) if result.detections else "Thông qua"
        self._add_log(
            f"Quét #{self.stats.total_scans}: {det_str}  [{result.inference_time_ms:.0f}ms]",
            lvl
        )

    def _update_stats(self, result: ScanResult):
        self.stats.total_scans += 1
        self.stats.inference_times.append(result.inference_time_ms)

        if result.overall_level == AlertLevel.RED:
            self.stats.red_alerts += 1
        elif result.overall_level == AlertLevel.YELLOW:
            self.stats.yellow_alerts += 1
        else:
            self.stats.green_passes += 1

        self.status_scan_count.setText(f"  🔬 {self.stats.total_scans} lần quét")

    def _add_to_recent_table(self, result: ScanResult):
        row = self.recent_table.rowCount()
        self.recent_table.insertRow(row)

        time_str = datetime.datetime.now().strftime("%H:%M:%S")
        fname = os.path.basename(result.image_path) if result.image_path != "__demo__" else "Demo"
        det_str = result.primary_label
        level_str = {"red": "🔴 Đỏ", "yellow": "🟡 Vàng", "green": "🟢 Xanh"}.get(
            result.overall_level.value, "—"
        )
        conf_str = f"{result.detections[0].confidence*100:.1f}%" if result.detections else "—"
        speed_str = f"{result.inference_time_ms:.1f}"

        for col, val in enumerate([time_str, fname, det_str, level_str, conf_str, speed_str]):
            item = QTableWidgetItem(val)
            item.setTextAlignment(Qt.AlignCenter)
            if col == 3:  # Level column color coding
                colors = {"🔴 Bất thường": "#FF1744", "🟡 Bất thường": "#FFB300", "🟢 Thông qua": "#00C853"}
                item.setForeground(QColor(colors.get(level_str, "#E8EBF0")))
            self.recent_table.setItem(row, col, item)

        self.recent_table.scrollToBottom()

    # ── Dashboard Refresh ─────────────────────────────────────────────────────

    def _refresh_dashboard(self):
        self.card_total.update_value(str(self.stats.total_scans))
        self.card_red.update_value(str(self.stats.red_alerts))
        self.card_yellow.update_value(str(self.stats.yellow_alerts))
        self.card_green.update_value(str(self.stats.green_passes))

        if self.stats.inference_times:
            self.card_speed.update_value(f"{self.stats.avg_inference_ms:.0f}")
        alarm_rate = (self.stats.red_alerts + self.stats.yellow_alerts)
        rate = alarm_rate / self.stats.total_scans if self.stats.total_scans > 0 else 0
        self.card_acc.update_value(f"{rate*100:.1f}%")

        # Donut
        self.donut_chart.setData([
            (self.stats.red_alerts,    "#FF1744", "Đỏ"),
            (self.stats.yellow_alerts, "#FFB300", "Vàng"),
            (self.stats.green_passes,  "#00C853", "Xanh"),
        ])

        # Perf metrics
        elapsed = time.time() - self.stats.session_start
        h, rem = divmod(int(elapsed), 3600)
        m, s = divmod(rem, 60)
        self._perf_values['session_duration'].setText(f"{h:02d}:{m:02d}:{s:02d}")

        n = self.stats.total_scans
        if n > 0:
            self._perf_values['red_rate'].setText(f"{self.stats.red_alerts/n*100:.1f}%")
            self._perf_values['yellow_rate'].setText(f"{self.stats.yellow_alerts/n*100:.1f}%")
            self._perf_values['green_rate'].setText(f"{self.stats.green_passes/n*100:.1f}%")  # Thông qua

        if self.stats.inference_times:
            self._perf_values['min_speed'].setText(f"{min(self.stats.inference_times):.1f} ms")
            self._perf_values['max_speed'].setText(f"{max(self.stats.inference_times):.1f} ms")

    # ── Batch Processing ──────────────────────────────────────────────────────

    def _batch_add_images(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Chọn ảnh X-quang",
            os.path.expanduser("~"),
            "Ảnh (*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.webp)"
        )
        for p in paths:
            if p not in self._batch_queue:
                self._batch_queue.append(p)
                item = QListWidgetItem(os.path.basename(p))
                item.setToolTip(p)
                self.batch_list.addItem(item)

        self.batch_count_lbl.setText(f"{len(self._batch_queue)} ảnh")
        self.btn_batch_run.setEnabled(len(self._batch_queue) > 0)

    def _batch_run(self):
        if not self._batch_queue:
            return
        self.batch_result_table.setRowCount(0)
        self._batch_results.clear()
        self.batch_progress.setRange(0, len(self._batch_queue))
        self.batch_progress.setValue(0)
        self.btn_batch_run.setEnabled(False)

        self.worker = InferenceWorker(self.engine, self._batch_queue)
        self.worker.result_ready.connect(self._on_batch_result)
        self.worker.progress_updated.connect(self._on_batch_progress)
        self.worker.finished.connect(self._on_batch_done)
        self.worker.start()

    def _on_batch_result(self, result: ScanResult):
        self._batch_results.append(result)
        row = self.batch_result_table.rowCount()
        self.batch_result_table.insertRow(row)

        fname = os.path.basename(result.image_path)
        det_str = result.primary_label
        level_map = {AlertLevel.RED: "🔴 Bất thường", AlertLevel.YELLOW: "🟡 Bất thường", AlertLevel.GREEN: "🟢 Thông qua"}
        level_str = level_map[result.overall_level]
        conf_str = f"{result.detections[0].confidence*100:.1f}%" if result.detections else "—"
        speed = f"{result.inference_time_ms:.1f} ms"
        action = "Kiểm tra thủ công" if result.overall_level == AlertLevel.RED else "Thông qua"

        level_colors = {"🔴 Bất thường": "#FF174440", "🟡 Bất thường": "#FFB30040", "🟢 Thông qua": "#00C85340"}

        for col, val in enumerate([fname, det_str, level_str, conf_str, speed, action]):
            item = QTableWidgetItem(val)
            item.setTextAlignment(Qt.AlignCenter)
            bg = level_colors.get(level_str, "transparent")
            item.setBackground(QColor(bg))
            self.batch_result_table.setItem(row, col, item)

        self._update_stats(result)

    def _on_batch_progress(self, current: int, total: int):
        self.batch_progress.setValue(current)
        self.batch_summary_label.setText(f"Đang xử lý: {current}/{total}")

    def _on_batch_done(self):
        self.btn_batch_run.setEnabled(True)
        n = len(self._batch_results)
        reds = sum(1 for r in self._batch_results if r.overall_level == AlertLevel.RED)
        yellows = sum(1 for r in self._batch_results if r.overall_level == AlertLevel.YELLOW)
        self.batch_summary_label.setText(
            f"✅ Hoàn thành {n} ảnh  —  🔴 {reds} bất thường (nghiêm trọng)  |  🟡 {yellows} bất thường (tiềm tàng)"
        )
        self._add_log(f"Batch xử lý xong {n} ảnh: {reds} bất thường đỏ, {yellows} bất thường vàng", 'info')

    def _batch_clear(self):
        self._batch_queue.clear()
        self._batch_results.clear()
        self.batch_list.clear()
        self.batch_result_table.setRowCount(0)
        self.batch_count_lbl.setText("0 ảnh")
        self.batch_summary_label.setText("Sẵn sàng")
        self.btn_batch_run.setEnabled(False)
        self.batch_progress.setValue(0)

    # ── Log ───────────────────────────────────────────────────────────────────

    def _add_log(self, message: str, level: str = 'info'):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        entry = {'time': timestamp, 'msg': message, 'level': level}
        self._log_entries.append(entry)

        widget = LogEntryWidget(timestamp, message, level)
        idx = self.log_container_layout.count() - 1  # before stretch
        self.log_container_layout.insertWidget(idx, widget)

        # Scroll to bottom
        QTimer.singleShot(50, lambda: self.log_scroll.verticalScrollBar().setValue(
            self.log_scroll.verticalScrollBar().maximum()
        ))
        self.log_count_lbl.setText(f"{len(self._log_entries)} entries")

    def _add_welcome_log(self):
        self._add_log("🚀 SecureScan AI khởi động thành công", 'info')
        self._add_log("🤖 Đang chạy ở chế độ Demo (Mô phỏng)", 'info')
        self._add_log("📋 Tải mô hình YOLO tại Menu → Mô hình → Tải mô hình YOLO", 'info')

    def _filter_log(self, idx):
        # Simple re-render (in production: filter the list)
        pass  # Full filter impl left for integration

    def _clear_log(self):
        self._log_entries.clear()
        for i in reversed(range(self.log_container_layout.count() - 1)):
            w = self.log_container_layout.itemAt(i).widget()
            if w:
                w.deleteLater()
        self.log_count_lbl.setText("0 entries")

    def _export_log(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Xuất nhật ký", "log_securescan.csv",
            "CSV files (*.csv)"
        )
        if path:
            import csv
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=['time', 'msg', 'level'])
                writer.writeheader()
                writer.writerows(self._log_entries)
            self._add_log(f"Đã xuất log: {path}", 'info')

    # ── Model Loading ─────────────────────────────────────────────────────────

    def _load_model(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Chọn file mô hình YOLO",
            os.path.expanduser("~"),
            "YOLO Model (*.pt *.onnx);;Tất cả (*.*)"
        )
        if path:
            self.model_path_edit.setText(path)
            success = self.engine.load_model(path)
            if success:
                self.model_info_label.setText(f"🤖 {os.path.basename(path)}")
                self.status_model.setText(f"  🤖 {os.path.basename(path)}")
                self._add_log(f"Đã tải mô hình: {os.path.basename(path)}", 'info')
                self._act_sim.setChecked(False)
            else:
                self._add_log("Không thể tải mô hình — đang dùng Demo", 'info')

    # ── Manual Decision ───────────────────────────────────────────────────────

    def _manual_decision(self, decision: str):
        action = "✅ Thông qua" if decision == 'approve' else "🚨 Bất thường — Gắn cờ kiểm tra"
        self._add_log(f"Quyết định thủ công: {action}", 'info')
        self.btn_approve.setEnabled(False)
        self.btn_flag.setEnabled(False)
        QMessageBox.information(
            self, "Đã ghi nhận",
            f"Quyết định: {action}\nĐã ghi vào nhật ký hệ thống."
        )

    # ── Settings ──────────────────────────────────────────────────────────────

    def _save_settings(self):
        QMessageBox.information(self, "Lưu cài đặt", "✅ Cài đặt đã được lưu thành công!")
        self._add_log("Cài đặt hệ thống đã được cập nhật", 'info')

    # ── Export Report ─────────────────────────────────────────────────────────

    def _export_report(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Xuất báo cáo", "bao_cao_securescan.txt",
            "Text files (*.txt)"
        )
        if not path:
            return
        lines = [
            "=" * 60,
            "BÁO CÁO PHIÊN LÀM VIỆC - SECURESCAN AI",
            "=" * 60,
            f"Thời gian: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Tổng lượt quét: {self.stats.total_scans}",
            f"Bất thường (ĐỎ): {self.stats.red_alerts}",
            f"Bất thường (VÀNG): {self.stats.yellow_alerts}",
            f"Thông qua (XANH): {self.stats.green_passes}",
            f"Tốc độ trung bình: {self.stats.avg_inference_ms:.1f} ms",
            "",
            "NHẬT KÝ HOẠT ĐỘNG:",
            "-" * 40,
        ]
        for entry in self._log_entries:
            lines.append(f"[{entry['time']}] [{entry['level'].upper()}] {entry['msg']}")

        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        self._add_log(f"Đã xuất báo cáo: {path}", 'info')
        QMessageBox.information(self, "Xuất thành công", f"Báo cáo đã được lưu tại:\n{path}")

    # ── About Dialog ──────────────────────────────────────────────────────────

    def _show_about(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Giới thiệu SecureScan AI")
        dlg.setFixedSize(520, 380)
        dlg.setStyleSheet("QDialog { background-color: #0A0E1A; }")

        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(12)

        logo_lbl = QLabel("🛡")
        logo_lbl.setFont(QFont("Segoe UI Emoji", 48))
        logo_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(logo_lbl)

        title = QLabel("SecureScan AI")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        title.setStyleSheet("color: #00D4FF;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Hệ thống phát hiện vật phẩm cấm X-quang an ninh hàng không")
        subtitle.setFont(QFont("Segoe UI", 10))
        subtitle.setStyleSheet("color: #8A93A8;")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #1E2840;")
        layout.addWidget(sep)

        info = QLabel(
            "Đề tài nghiên cứu: Xây dựng hệ thống hỗ trợ phát hiện vật phẩm cấm\n"
            "trong ảnh X-quang an ninh hàng không sử dụng học sâu\n\n"
            "Mô hình: YOLOv8 / YOLOv11 (Ultralytics)\n"
            "Dataset: SIXray, PIDray, OPIXray\n"
            "Nhóm thực hiện: Nguyễn Thị Ngọc Trân, Nguyễn Thị Ngọc Quý,\n"
            "                Trần Thị Thảo Nguyên\n\n"
            "Phiên bản: 1.0.0  —  2024"
        )
        info.setFont(QFont("Segoe UI", 10))
        info.setStyleSheet("color: #E8EBF0;")
        info.setAlignment(Qt.AlignCenter)
        layout.addWidget(info)

        btn_ok = QPushButton("Đóng")
        btn_ok.setStyleSheet(PRIMARY_BUTTON_STYLE)
        btn_ok.clicked.connect(dlg.accept)
        btn_ok.setFixedWidth(100)
        layout.addWidget(btn_ok, alignment=Qt.AlignCenter)

        dlg.exec_()

    # ── Fullscreen ────────────────────────────────────────────────────────────

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
