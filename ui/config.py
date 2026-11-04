# -*- coding: utf-8 -*-
"""
ui/config.py
Cấu hình chung cho ứng dụng kiểm tra hành lý X-quang.
Chứa đường dẫn thư mục ảnh, danh sách mô hình, tên tiếng Việt của các vật phẩm
và các hàm hỗ trợ font chữ, âm thanh.
"""

import os
import time
import threading
from PyQt5.QtGui import QFont
from ui.detection_engine import AlertLevel

# ─────────────────────────────────────────────────────────────
# 1. Đường dẫn thư mục dữ liệu
# ─────────────────────────────────────────────────────────────
SUPPORTED_EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp'}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_internal_test_dir = os.path.join(BASE_DIR, 'sixray_test', 'test', 'images')
_parent_test_dir   = os.path.join(os.path.dirname(BASE_DIR), 'sixray_test', 'test', 'images')
_fallback_dir      = os.path.join(BASE_DIR, 'assets', 'images')

if os.path.isdir(_internal_test_dir):
    DEFAULT_SCAN_DIR = _internal_test_dir
elif os.path.isdir(_parent_test_dir):
    DEFAULT_SCAN_DIR = _parent_test_dir
else:
    DEFAULT_SCAN_DIR = _fallback_dir


# ─────────────────────────────────────────────────────────────
# 2. Danh sách mô hình & Tên vật phẩm tiếng Việt
# ─────────────────────────────────────────────────────────────
AVAILABLE_MODELS = [
    ("Mô hình YOLOv8s", os.path.join(BASE_DIR, 'models', 'ex1_yolov8_5cls_100ep', 'best.pt')),
    ("Mô hình YOLO11s", os.path.join(BASE_DIR, 'models', 'ex2_yolo11_5cls_100ep', 'best.pt')),
    ("Mô hình YOLOv9s", os.path.join(BASE_DIR, 'models', 'ex3_yolo9_5cls_100ep', 'best.pt')),
]

# Ánh xạ ID lớp trong file nhãn sang tên tiếng Anh chuẩn
DATASET_CLASS_NAMES = {
    0: 'Gun',
    1: 'Knife',
    2: 'Pliers',
    3: 'Scissors',
    4: 'Wrench',
}

# Ánh xạ sang tên tiếng Việt gần gũi cho người kiểm soát
VIETNAMESE_LABELS = {
    'Gun':       'Súng',
    'Knife':     'Dao',
    'Pliers':    'Kìm',
    'Scissors':  'Kéo',
    'Wrench':    'Cờ lê',
    'Explosive': 'Chất nổ',
    'Bullet':    'Đạn',
    'Baton':     'Dùi cui',
    'Handcuffs': 'Còng tay',
    'Lighter':   'Bật lửa',
    'PowerBank': 'Sạc dự phòng',
    'Hammer':    'Búa',
}


# ─────────────────────────────────────────────────────────────
# 3. Thông số băng chuyền
# ─────────────────────────────────────────────────────────────
BELT_TICK_MS = 30      # Chu kỳ cập nhật chuyển động băng chuyền (ms)
SCAN_SPEED   = 8       # Tốc độ quét ảnh (pixel / nhịp)
ITEM_HOLD_MS = 3200    # Thời gian dừng xem kết quả trước khi qua túi tiếp theo (ms)


# ─────────────────────────────────────────────────────────────
# 4. Hàm tiện ích
# ─────────────────────────────────────────────────────────────
def px_font(family: str, px: int, bold: bool = False) -> QFont:
    """Tạo font chữ theo kích thước pixel cố định để không bị lệch khi đổi DPI màn hình."""
    f = QFont(family)
    f.setPixelSize(px)
    f.setBold(bold)
    return f


def get_vn_name(label: str) -> str:
    """Lấy tên tiếng Việt của vật phẩm."""
    return VIETNAMESE_LABELS.get(label, label)


def play_beep(level: AlertLevel):
    """Phát tiếng bíp cảnh báo trong luồng riêng."""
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
