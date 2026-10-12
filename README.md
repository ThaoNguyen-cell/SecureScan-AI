# 🛡 SecureScan AI — Hệ thống phát hiện vật phẩm cấm X-quang

> **Đề tài nghiên cứu:** Xây dựng hệ thống hỗ trợ phát hiện vật phẩm cấm trong ảnh X-quang an ninh hàng không sử dụng học sâu

---

## 🚀 Chạy ứng dụng

```bash
python main.py
```

## 📦 Cài đặt dependencies

```bash
pip install PyQt5 opencv-python numpy Pillow
# Khi đã có model YOLO:
pip install ultralytics
```

---

## 🗂 Cấu trúc dự án

```
An ninh san bay GIAO DIEN/
│
├── main.py                    # Entry point chính
├── requirements.txt           # Danh sách thư viện
│
├── ui/
│   ├── __init__.py
│   ├── main_window.py         # Cửa sổ chính (MainWindow)
│   ├── xray_viewer.py         # Khung xem ảnh X-quang + bounding box
│   ├── detection_engine.py    # Engine YOLO + chế độ demo
│   ├── widgets.py             # Custom widgets (alert, gauge, chart...)
│   └── styles.py              # Global stylesheet dark theme
│
├── assets/
│   ├── images/                # Ảnh X-quang test
│   └── sounds/                # File âm thanh cảnh báo (tùy chọn)
│
└── resources/                 # Tài nguyên khác
```

---

## 🎯 Tính năng chính

### 📊 Tab Phân tích
- Kéo & thả ảnh X-quang vào cửa sổ
- Phân tích bằng mô hình YOLO (hoặc chế độ demo)
- Hiển thị bounding box màu theo mức độ nguy hiểm
- Gauge độ tin cậy, thông tin chi tiết từng vật phẩm

### 🚦 Hệ thống phân luồng 3 mức
| Mức | Màu | Vật phẩm | Hành động |
|-----|-----|-----------|-----------|
| Báo động | 🔴 Đỏ | Súng, dao lớn, chất nổ, đạn dược | Báo động ngay, dừng băng chuyền |
| Cảnh báo | 🟡 Vàng | Kéo, cờ lê, bật lửa, sạc dự phòng | Cảnh báo hình ảnh + âm thanh |
| An toàn | 🟢 Xanh | Không phát hiện | Cho qua, ghi log |

### 📈 Dashboard
- Thống kê phiên làm việc theo thời gian thực
- Biểu đồ phân bố mức cảnh báo (donut chart)
- Bảng lịch sử quét gần đây
- Số liệu hiệu năng inference

### 📁 Xử lý hàng loạt (Batch)
- Thêm nhiều ảnh cùng lúc
- Chạy phân tích song song
- Xuất kết quả tổng hợp

### 📋 Nhật ký hoạt động
- Ghi lại tất cả lần quét có dấu thời gian
- Lọc theo mức độ
- Xuất CSV

### ⚙ Cài đặt
- Tải mô hình YOLO (.pt) tùy chỉnh
- Điều chỉnh ngưỡng Confidence & IOU
- Bật/tắt âm thanh, tự động đánh dấu

---

## 🤖 Tích hợp mô hình YOLO thực

1. Huấn luyện mô hình theo hướng dẫn trong `Phương án 2`
2. Mở app → Menu **Mô hình** → **Tải mô hình YOLO...**
3. Chọn file `best.pt` đã huấn luyện
4. Ứng dụng tự động chuyển từ Demo sang Inference thực

---

## 🏗 Nhóm thực hiện

| Thành viên | Vai trò |
|------------|---------|
| Nguyễn Thị Ngọc Trân | Trưởng nhóm + Dữ liệu |
| Nguyễn Thị Ngọc Quý | Huấn luyện AI (YOLOv8/v11) |
| Trần Thị Thảo Nguyên | Phát triển giao diện PyQt5 |

---

## 📚 Tài liệu tham khảo

- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)
- SIXray Dataset (> 1M ảnh)
- PIDray Dataset (47,677 ảnh, 12 lớp)
- OPIXray Dataset (~8,885 ảnh)
