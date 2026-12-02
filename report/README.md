# Báo cáo học phần CT250H — Niên luận chuyên ngành (SecureScan-AI)

Thư mục này chứa toàn bộ mã nguồn báo cáo dạng Markdown, tài nguyên hình ảnh/sơ đồ, dữ liệu số liệu thực nghiệm (GĐ 1–4) và công cụ xuất bản Word (`.docx`) chuẩn định dạng `CT239H-Guideline`.

---

## 1. Cấu trúc thư mục

```text
report/
├── PHAN_MO_DAU_VA_PHU_LUC.md      # Tóm tắt, Danh mục từ viết tắt, Phụ lục A–C
├── CHUONG_1_GIOI_THIEU.md         # Chương 1: Giới thiệu
├── CHUONG_2_CO_SO_LY_THUYET.md    # Chương 2: Cơ sở lý thuyết
├── CHUONG_3_KET_QUA_UNG_DUNG.md   # Chương 3: Phân tích, thiết kế, thực nghiệm & ứng dụng
├── CHUONG_4_KET_LUAN.md           # Chương 4: Kết luận & hướng phát triển
├── TAI_LIEU_THAM_KHAO_IEEE.md     # 19 tài liệu tham khảo chuẩn IEEE
├── KHUNG_SUON_TOAN_BAO_CAO.md     # Khung sườn tổng thể toàn báo cáo
├── CHECKLIST_RA_SOAT.md           # Danh sách rà soát & các mục cần cập nhật tiếp
├── template/
│   └── Bìa.docx                   # Trang bìa mẫu tiếng Anh (CTU)
├── figures/                       # 12 ảnh PNG, 3 ảnh SVG, nguồn draw.io (.xml) & 2 script vẽ biểu đồ
├── metrics/
│   ├── stage1_2/                  # Bảng benchmark GĐ 1–2 + thư mục experiments/ (results.csv, args.yaml)
│   ├── stage3/                    # Số liệu GĐ 3 (+5% ảnh sạch) cho 5 mô hình + bản đối chiếu T4
│   └── stage4/                    # Số liệu hiệu chuẩn ngưỡng F_beta (Val & Test)
├── export_report_docx.py          # Script ghép toàn bộ .md -> output/Bao_cao_CT250H_Full_VI.docx
└── requirements-report.txt        # Thư viện Python riêng cho việc xuất báo cáo / vẽ biểu đồ
```

---

## 2. Cách cài đặt và xuất lại tệp Word (`.docx`)

Chỉ cần cài gói nhẹ dành riêng cho báo cáo (không cần cài PyTorch/Ultralytics):

```bash
pip install -r report/requirements-report.txt
python report/export_report_docx.py
```

Tệp Word xuất ra sẽ nằm tại `report/output/Bao_cao_CT250H_Full_VI.docx` (thư mục `report/output/` được cấu hình trong `.gitignore` để tránh xung đột tệp nhị phân trên Git).

Sau khi mở tệp Word lần đầu, nhấn **`Ctrl + A` rồi `F9`** (chọn *Update entire table*) để Microsoft Word cập nhật số trang cho Mục lục, Danh mục Bảng và Danh mục Hình ảnh.

---

## 3. Vẽ lại biểu đồ Chương 1 & Chương 3 (khi cần)

```bash
python report/figures/plot_gantt_14w.py
python report/figures/plot_chapter3_charts.py
```

Hai script tự đọc dữ liệu bằng đường dẫn tương đối từ `report/metrics/` và ghi đè ảnh `.png` / `.svg` trong `report/figures/`.

---

## 4. Lưu ý số liệu trong `metrics/stage3/`

- `stage3_exp3_yolov9s_neg5_100e/` là kết quả chính thức sử dụng trong báo cáo (huấn luyện trên GPU A100, `mAP@50-95 = 70,25%`).
- `stage3_exp3_yolov9s_neg5_100e_T4_ref/` là bản chạy đối chiếu trên GPU T4 (`mAP@50-95 = 69,48%`), giữ lại để tham chiếu so sánh.
- Trước khi chỉnh sửa tiếp nội dung, xem trước tệp `CHECKLIST_RA_SOAT.md` để nắm các mục đang chờ cập nhật.
