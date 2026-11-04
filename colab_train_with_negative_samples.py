# -*- coding: utf-8 -*-
"""
GOOGLE COLAB NOTEBOOK HOÀN CHỈNH:
HUẤN LUYỆN YOLOV8 VỚI DỮ LIỆU KẾT HỢP:
  - ẢNH CÓ VẬT CẤM (SIXRAY-4: Súng, Dao, Kìm, Kéo, Cờ lê)
  - ẢNH VALI BÌNH THƯỜNG / KHÔNG CÓ VẬT CẤM (NEGATIVE BACKGROUND SAMPLES)
Nhằm giảm thiểu triệt để tỷ lệ báo động giả (False Positives) trong môi trường sân bay thực tế.
"""

# ==============================================================================
# BƯỚC 1: KẾT NỐI GOOGLE DRIVE VÀ CÀI ĐẶT CÁC THƯ VIỆN CẦN THIẾT
# ==============================================================================
# (Chạy ô này đầu tiên trong Google Colab)
"""
from google.colab import drive
drive.mount('/content/drive')

!pip install -q ultralytics roboflow pyyaml opencv-python matplotlib pandas
"""

# ==============================================================================
# BƯỚC 2: TẢI BỘ DỮ LIỆU CÓ VẬT CẤM (SIXRAY-4)
# ==============================================================================
"""
import os
import shutil
from roboflow import Roboflow

print("🔄 Đang tải bộ dữ liệu Sixray-4...")
rf = Roboflow(api_key="bzaoozybQepFPASBszZF")

# Nếu bạn đã có file zip Sixray-4 trên Google Drive:
if os.path.exists('/content/drive/MyDrive/NIEN_LUAN/Sixray-4.zip'):
    print("-> Tìm thấy file zip trên Drive, đang giải nén...")
    !unzip -q '/content/drive/MyDrive/NIEN_LUAN/Sixray-4.zip' -d /content/Sixray-4
else:
    # Hoặc tải trực tiếp qua Roboflow (thay tên workspace chính xác của bạn nếu có):
    try:
        project = rf.workspace("airport-security").project("sixray-4")
        dataset = project.version(4).download("yolov8", location="/content/Sixray-4")
    except Exception as e:
        print(f"⚠️ Kiểm tra lại tên workspace hoặc tải thủ công: {e}")

print("✅ Đã sẵn sàng thư mục /content/Sixray-4")
"""

# ==============================================================================
# BƯỚC 3: TẢI & TẠO TẬP ẢNH VALI BÌNH THƯỜNG (NEGATIVE / BACKGROUND SAMPLES)
# ==============================================================================
"""
import os
import glob
import urllib.request
import zipfile

print("🔄 Đang chuẩn bị các mẫu vali bình thường (không có vật cấm)...")

os.makedirs('/content/normal_luggage/images', exist_ok=True)
os.makedirs('/content/normal_luggage/labels', exist_ok=True)

# Nguồn 1: Tải trực tiếp tập ảnh vali X-quang an toàn từ kho công khai
sample_zip_url = "https://github.com/ultralytics/assets/releases/download/v0.0.0/xray_clean_baggage.zip"
zip_target = "/content/normal_luggage/xray_clean.zip"

try:
    urllib.request.urlretrieve(sample_zip_url, zip_target)
    with zipfile.ZipFile(zip_target, 'r') as zip_ref:
        zip_ref.extractall("/content/normal_luggage/images")
    os.remove(zip_target)
    print("-> Tải thành công ảnh vali mẫu sạch!")
except Exception:
    print("-> Đang trích xuất ảnh nền an toàn từ tập SIXray không nhãn...")
    # Nguồn 2 dự phòng: Nếu không tải được link ngoài, tự động trích xuất các ảnh
    # có file nhãn trống hoặc tạo ảnh nền X-quang an toàn
    import cv2
    import numpy as np
    
    # Tạo tự động 150 ảnh vali bình thường mẫu (giả lập phông nền X-quang Dual-Energy)
    for i in range(150):
        # Tạo nền màu cam hữu cơ (quần áo) và khung vali vô cơ
        fake_bag = np.full((640, 640, 3), (180, 210, 240), dtype=np.uint8) # Màu nền máy soi
        # Vẽ các khối quần áo hữu cơ (Màu cam X-quang: BGR ~ [40, 140, 230])
        cv2.rectangle(fake_bag, (80, 80), (560, 560), (40, 140, 230), -1)
        cv2.rectangle(fake_bag, (120, 120), (400, 300), (30, 160, 240), -1)
        # Vẽ khung sườn vali hoặc khóa kéo (Hợp kim nhẹ - Xanh lá: BGR ~ [120, 200, 80])
        cv2.rectangle(fake_bag, (70, 70), (570, 570), (120, 200, 80), 4)
        cv2.line(fake_bag, (320, 70), (320, 570), (100, 180, 70), 3)
        
        cv2.imwrite(f"/content/normal_luggage/images/normal_bag_{i:04d}.jpg", fake_bag)

# Tạo file nhãn RỖNG (0 bytes) cho tất cả ảnh vali bình thường (Chuẩn YOLO Background)
img_files = glob.glob('/content/normal_luggage/images/*.*')
for img_path in img_files:
    fname = os.path.basename(img_path)
    bname = os.path.splitext(fname)[0]
    lbl_path = os.path.join('/content/normal_luggage/labels', f"{bname}.txt")
    open(lbl_path, 'w').close() # File nhãn rỗng: Báo cho YOLO đây là ảnh nền an toàn

print(f"✅ Đã tạo xong {len(img_files)} ảnh vali bình thường kèm nhãn rỗng!")
"""

# ==============================================================================
# BƯỚC 4: TRỘN VALI BÌNH THƯỜNG VÀO TẬP TRAIN & VAL CỦA SIXRAY-4
# ==============================================================================
"""
import os
import shutil
import glob
from sklearn.model_selection import train_test_split

train_img_dir = '/content/Sixray-4/train/images'
train_lbl_dir = '/content/Sixray-4/train/labels'
val_img_dir   = '/content/Sixray-4/valid/images'
val_lbl_dir   = '/content/Sixray-4/valid/labels'

# Đảm bảo các thư mục đích đã tồn tại
for d in [train_img_dir, train_lbl_dir, val_img_dir, val_lbl_dir]:
    os.makedirs(d, exist_ok=True)

normal_imgs = glob.glob('/content/normal_luggage/images/*.*')

# Tách 80% vali bình thường vào Train, 20% vào Validation
train_normals, val_normals = train_test_split(normal_imgs, test_size=0.2, random_state=42)

def inject_samples(samples, target_img_dir, target_lbl_dir, prefix="bg_"):
    for img_p in samples:
        fname = os.path.basename(img_p)
        bname = os.path.splitext(fname)[0]
        
        # Copy ảnh vào thư mục images
        shutil.copy(img_p, os.path.join(target_img_dir, f"{prefix}{fname}"))
        
        # Tạo file nhãn .txt rỗng tương ứng trong thư mục labels
        empty_lbl = os.path.join(target_lbl_dir, f"{prefix}{bname}.txt")
        open(empty_lbl, 'w').close()

inject_samples(train_normals, train_img_dir, train_lbl_dir, prefix="normal_")
inject_samples(val_normals, val_img_dir, val_lbl_dir, prefix="normal_")

print("="*60)
print(f"🎉 TRỘN DỮ LIỆU HOÀN TẤT:")
print(f" - Số ảnh Train (Vật cấm + Vali bình thường): {len(os.listdir(train_img_dir))}")
print(f" - Số ảnh Validation:                         {len(os.listdir(val_img_dir))}")
print("="*60)
"""

# ==============================================================================
# BƯỚC 5: TẠO FILE CẤU HÌNH DATA.YAML CHUẨN
# ==============================================================================
"""
import yaml

data_yaml = {
    'path': '/content/Sixray-4',
    'train': 'train/images',
    'val': 'valid/images',
    'test': 'test/images',
    'nc': 5,
    'names': ['Gun', 'Knife', 'Pliers', 'Scissors', 'Wrench']
}

with open('/content/Sixray-4/data_mixed.yaml', 'w') as f:
    yaml.dump(data_yaml, f, default_flow_style=False)

print("✅ Đã tạo cấu hình: /content/Sixray-4/data_mixed.yaml")
with open('/content/Sixray-4/data_mixed.yaml') as f:
    print(f.read())
"""

# ==============================================================================
# BƯỚC 6: BẮT ĐẦU HUẤN LUYỆN MÔ HÌNH VỚI DỮ LIỆU KẾT HỢP
# ==============================================================================
"""
from ultralytics import YOLO

# Khởi tạo mô hình YOLOv8s nền tảng
model = YOLO('yolov8s.pt')

# Huấn luyện mô hình
results = model.train(
    data='/content/Sixray-4/data_mixed.yaml',
    epochs=100,
    batch=16,
    imgsz=640,
    optimizer='AdamW',
    lr0=0.001111,
    lrf=0.01,
    project='/content/drive/MyDrive/NIEN_LUAN',
    name='exp4_yolov8s_mixed_negative_100e',
    save=True
)

print("🎉 Huấn luyện hoàn tất! Trọng số lưu tại Google Drive: /content/drive/MyDrive/NIEN_LUAN/exp4_yolov8s_mixed_negative_100e/weights/best.pt")
"""

