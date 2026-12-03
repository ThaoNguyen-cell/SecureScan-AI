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
_internal_ex4 = os.path.join(BASE_DIR, 'models', 'ex4_rtdetr_5cls_100ep', 'best.pt')
_parent_ex4   = os.path.join(os.path.dirname(BASE_DIR), 'exp4_rtdetr_l_5cls_100e', 'exp4_rtdetr_l_5cls_100e', 'weights', 'best.pt')
_ex4_path     = _internal_ex4 if os.path.exists(_internal_ex4) else _parent_ex4

_internal_ex5 = os.path.join(BASE_DIR, 'models', 'ex5_yolov10x_5cls_100ep', 'best.pt')
_parent_ex5   = os.path.join(os.path.dirname(BASE_DIR), 'exp5_yolov10x_5cls_100e', 'exp5_yolov10x_5cls_100e', 'weights', 'best.pt')
_ex5_path     = _internal_ex5 if os.path.exists(_internal_ex5) else _parent_ex5

AVAILABLE_MODELS = [
    ("Mô hình YOLO11s",   os.path.join(BASE_DIR, 'models', 'ex2_yolo11_5cls_100ep', 'best.pt')),
    ("Mô hình RT-DETR-L", _ex4_path),
    ("Mô hình YOLOv9s",   os.path.join(BASE_DIR, 'models', 'ex3_yolo9_5cls_100ep', 'best.pt')),
    ("Mô hình YOLOv8s",   os.path.join(BASE_DIR, 'models', 'ex1_yolov8_5cls_100ep', 'best.pt')),
    ("Mô hình YOLOv10x",  _ex5_path),
]

# Ngưỡng tin cậy hiệu chuẩn theo rủi ro (F_beta trên tập Validation, không rò rỉ Test):
#   - RT-DETR-L (+5%): PP1a (F2 cho ĐỎ / F1 cho VÀNG) -> giảm bỏ sót dao còn 12.43%, FPR tổng 2.73%, FPR ĐỎ 0.53%
#   - YOLOv10x (+5%) : PP1b (F2 cho ĐỎ / F0.5 cho VÀNG) -> FPR tổng 2.07%, FPR ĐỎ 0.73%
#   - YOLO11s / YOLOv9s / YOLOv8s (+5%): giữ ngưỡng đồng nhất 0.35 (None) để bảo toàn FPR ĐỎ < 1%
PER_CLASS_THRESHOLDS = {
    "Mô hình RT-DETR-L": {
        "Gun":      0.34,
        "Knife":    0.24,
        "Pliers":   0.53,
        "Scissors": 0.72,
        "Wrench":   0.66,
    },
    "Mô hình YOLOv10x": {
        "Gun":      0.09,
        "Knife":    0.11,
        "Pliers":   0.71,
        "Scissors": 0.67,
        "Wrench":   0.70,
    },
    "Mô hình YOLO11s": None,
    "Mô hình YOLOv9s": None,
    "Mô hình YOLOv8s": None,
}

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
BELT_TICK_MS          = 16     # Chu kỳ cập nhật chuyển động băng chuyền (~60 FPS)
BELT_SPEED_PX_PER_SEC = 155.0  # Tốc độ trôi mặc định của băng chuyền (pixel / giây ở 1x)
BELT_BAG_GAP_RATIO    = 0.08   # Khoảng cách giữa 2 vali theo tỷ lệ chiều rộng màn hình
BELT_BAG_WIDTH_RATIO  = 0.56   # Chiều rộng tối đa mỗi vali (~1 vali giữa to rõ + 2 vali mép trái/phải)
SCAN_SPEED            = 8      # Giữ tương thích cấu hình cũ
ITEM_HOLD_MS          = 3200   # Giữ tương thích cấu hình cũ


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
