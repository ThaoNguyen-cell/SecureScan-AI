# KHUNG SƯỜN CÁC MỤC TOÀN BÁO CÁO NIÊN LUẬN CHUYÊN NGÀNH (`CT250H`)

> **Tên đề tài (VI):** Tìm hiểu và xây dựng ứng dụng hỗ trợ phát hiện vật phẩm cấm trong ảnh X-quang an ninh hàng không sử dụng học sâu  
> **Tên đề tài (EN):** *Building a Deep Learning-Based Assistant Application for Prohibited Item Detection in Aviation Security X-Ray Imagery (SecureScan AI)*  
> **Chuẩn cấu trúc:** 4 cấp đề mục (`Heading 1` → `Heading 4`) theo `CT239H-Guideline.docx` & tiêu chí chấm điểm `CT250H.pdf`.  
> **Trạng thái đồng bộ:** Đã cập nhật đủ **CSDL `SQLite` 5 bảng**, **Đăng nhập/Đổi ca & Lịch sử (`SHA-256`)**, **5 trọng số `+5%` ảnh sạch** và **Hiệu chuẩn ngưỡng $F_\beta$ (Giai đoạn 4)**.

---

## PHẦN ĐẦU TRANG *(FRONT MATTER – đánh số trang La Mã `i, ii, iii...`)*
- **TRANG BÌA** *(COVER PAGE)* — `[ ]`
- **LỜI CẢM ƠN** *(ACKNOWLEDGEMENTS – tùy chọn)* — `[ ]`
- **TÓM TẮT** *(ABSTRACT – 150–200 từ)* — `[ ]`
- **MỤC LỤC** *(TABLE OF CONTENTS – tự động 4 cấp)* — `[ ]`
- **DANH MỤC BẢNG** *(LIST OF TABLES)* — `[ ]`
- **DANH MỤC HÌNH ẢNH & SƠ ĐỒ** *(LIST OF FIGURES)* — `[ ]`
- **DANH MỤC TỪ VIẾT TẮT** *(LIST OF ABBREVIATIONS)* — `[ ]`

---

## CHƯƠNG 1: GIỚI THIỆU *(CHAPTER 1: INTRODUCTION)* — `[x]` [`CHUONG_1_GIOI_THIEU.md`](CHUONG_1_GIOI_THIEU.md)
- **1.1. ĐẶT VẤN ĐỀ** *(1.1. PROBLEM STATEMENT)*
- **1.2. MỤC TIÊU VÀ PHẠM VI NGHIÊN CỨU** *(1.2. OBJECTIVES AND SCOPE)*
  - *1.2.1. Mục tiêu chung* *(General Objective)*
  - *1.2.2. Mục tiêu cụ thể* *(Specific Objectives – 3 trụ cột: Dữ liệu, Thuật toán AI, Ứng dụng Desktop)*
  - *1.2.3. Phạm vi nghiên cứu* *(Scope – 5 lớp vật cấm, ảnh 2D JPEG, môi trường mô phỏng Windows)*
- **1.3. PHƯƠNG PHÁP NGHIÊN CỨU** *(1.3. RESEARCH METHODOLOGY)*
- **1.4. QUẢN LÝ DỰ ÁN** *(1.4. PROJECT MANAGEMENT )*
  - *1.4.1. Quy trình phát triển* *(Development Process – Mô hình lặp & tăng trưởng 4 bước)*
  - *1.4.2. Phân công công việc * *(Work Breakdown  – **Bảng 1.1**)*
  - *1.4.3. Tiến độ thực hiện và quản lý rủi ro* *(Project Schedule & Risk Management – **Hình 1.1** Biểu đồ Gantt 14 tuần, **Bảng 1.2** Kế hoạch `T1`–`T12`, **Bảng 1.3** Rủi ro `R-01`–`R-04`)*
- **1.5. BỐ CỤC BÁO CÁO** *(1.5. REPORT ORGANIZATION)*

---

## CHƯƠNG 2: CƠ SỞ LÝ THUYẾT *(CHAPTER 2: THEORETICAL FOUNDATION)* — `[x]` [`CHUONG_2_CO_SO_LY_THUYET.md`](CHUONG_2_CO_SO_LY_THUYET.md)
- **2.1. TỔNG QUAN NGHIÊN CỨU VÀ THỰC TIỄN LIÊN QUAN** *(2.1. RELATED WORK)*
  - *2.1.1. Thực tiễn công nghệ soi chiếu an ninh hàng không* *(CT 3D, Multi-View 16-bit, APIDS + Remote Screening, lọc vật liệu & TIP)*
  - *2.1.2. Nghiên cứu học thuật trên bộ dữ liệu SIXray và khoảng trống thực tế*
- **2.2. ẢNH X-QUANG NĂNG LƯỢNG KÉP VÀ CÁC KIẾN TRÚC PHÁT HIỆN ĐỐI TƯỢNG** *(2.2. AVIATION X-RAY IMAGING AND OBJECT DETECTION)*
  - *2.2.1. Nguyên lý ảnh X-quang năng lượng kép* *(Phổ màu theo $Z_{\text{eff}}$ & thách thức chồng lấp)*
  - *2.2.2. Họ kiến trúc CNN một giai đoạn* *(`YOLOv8s`, `YOLOv9s`, `YOLOv10x`, `YOLO11s`)*
  - *2.2.3. Họ kiến trúc lai Transformer không NMS* *(`RT-DETR-L`)*
  - *2.2.4. So sánh tổng quan 5 kiến trúc* *(**Bảng 2.1**)*
  - *2.2.5. Tối ưu hóa huấn luyện* *(`AdamW` & `Cosine Annealing`)*
- **2.3. HỆ THỐNG ĐỘ ĐO ĐÁNH GIÁ VÀ CƠ SỞ HIỆU CHUẨN NGƯỠNG** *(2.3. EVALUATION METRICS AND THRESHOLD CALIBRATION)*
  - *2.3.1. Các độ đo phát hiện đối tượng và tỷ lệ bỏ sót* *(`IoU`, `Precision`, `Recall`, `FNR`, `mAP@0.5`, `mAP@0.5:0.95`)*
  - *2.3.2. Tỷ lệ báo động giả (`FPR`) và quy đổi `Precision` thực tế (`1:k`)*
  - *2.3.3. Độ đo hiệu năng triển khai đơn luồng (`batch=1`)* *(`Mean ± Std`, `P50`, `IQR`, `P95`, `P99`, `FPS`)*
  - *2.3.4. Cơ sở toán học cho hiệu chuẩn ngưỡng tin cậy theo mức độ rủi ro* *($F_\beta$-score: $F_2$ ĐỎ / $F_1, F_{0.5}$ VÀNG)*
- **2.4. CÔNG CỤ VÀ CÔNG NGHỆ SỬ DỤNG** *(2.4. TOOLS AND TECHNOLOGIES – **Bảng 2.2**: `PyTorch`, `Ultralytics`, `OpenCV`, `PyQt5`, `SQLite 3`, `Roboflow`, `OpenDataLab`, `Colab/Kaggle`)*

---

## CHƯƠNG 3: KẾT QUẢ ỨNG DỤNG VÀ THỰC NGHIỆM *(CHAPTER 3: APPLICATION RESULTS)* — `[ ]` *(chưa viết)*

- **3.1. ĐẶC TẢ YÊU CẦU PHẦN MỀM** *(3.1. SOFTWARE REQUIREMENT SPECIFICATION)*
  - *3.1.1. Mô tả tổng quan hệ thống* *(Overall Description – Bối cảnh trạm soi chiếu mô phỏng & 3 tác nhân: `TSO`, `Admin`, `Passenger`)*
  - *3.1.2. Yêu cầu cụ thể và quy tắc nghiệp vụ* *(Specific Requirements – Định dạng ảnh, phân cấp 3 mức `RED/YELLOW/GREEN`, chính sách lưu ảnh không dùng `BLOB` + kiểm tra toàn vẹn `SHA-256`, phân quyền `TSO/ADMIN`)*
  - *3.1.3. Yêu cầu chức năng và đặc tả Use Case* *(Functional Requirements & Use Case Specifications)*
    - **Hình 3.1:** Sơ đồ Use Case tổng quát (`UC-01` → `UC-08`)
    - **Bảng 3.1:** Bảng yêu cầu chức năng (`FR-01` → `FR-10`)
    - **Bảng 3.2:** Đặc tả chi tiết 8 Use Case trọng tâm:
      - `UC-01`: Đăng nhập ca trực & Đổi ca nhanh (`LoginDialog`)
      - `UC-02`: Tải thư mục ảnh X-quang đầu vào
      - `UC-03`: Điều khiển băng chuyền mô phỏng (Chạy / Tạm dừng / Lùi / Tốc độ)
      - `UC-04`: Chuyển đổi mô hình AI trực tiếp & tự suy luận lại trên ảnh đang dừng
      - `UC-05`: Phát hiện vật cấm, phân cấp `RED/YELLOW/GREEN`, phát âm thanh & ghi nhận CSDL
      - `UC-06`: Lọc màu vật liệu 6 chế độ (`MaterialAnalyzer`) & xem chi tiết ảnh X-quang
      - `UC-07`: Giữ lại hành lý & đồng bộ màn hình phụ hành khách (`Passenger TV`)
      - `UC-08`: Tra cứu lịch sử soi chiếu, kiểm tra `SHA-256`, cập nhật quyết định xử lý & xuất `CSV` (`HistoryDialog`)
  - *3.1.4. Yêu cầu phi chức năng* *(Non-functional Requirements – Hiệu năng suy luận `batch=1`, độ ổn định Windows, toàn vẹn dữ liệu `FK`/`CHECK`/`SHA-256`, khả năng bảo trì)*

- **3.2. THIẾT KẾ HỆ THỐNG VÀ THUẬT TOÁN** *(3.2. SYSTEM AND ALGORITHM DESIGN)*
  - *3.2.1. Kiến trúc ứng dụng* *(Application Architecture)*
    - **Hình 3.2:** Sơ đồ kiến trúc phân lớp `SecureScan-AI` (Presentation Layer: `PyQt5` ↔ Core Logic Layer: `DetectionEngine`, `MaterialAnalyzer`, `DatabaseManager` ↔ Persistence & Model Layer: `securescan.db` + `data/archive/` + 5 trọng số `.pt`)
  - *3.2.2. Thiết kế dữ liệu và Cơ sở dữ liệu* *(Data and Database Design)*
    - *3.2.2.1. Thiết kế dữ liệu huấn luyện & kiểm thử* *(Phân bố 5 lớp `Sixray-4` – **Bảng 3.3**; quy trình chuẩn hóa `2.000` ảnh hành lý sạch `sixray_negative` từ `OpenDataLab/SIXray`)*
    - *3.2.2.2. Thiết kế Cơ sở dữ liệu quan hệ `SQLite` (5 bảng 3NF)* *(**Hình 3.3** Sơ đồ ERD 5 bảng từ `docs/database_erd.md`; **Bảng 3.4** Lược đồ chi tiết, ràng buộc `PK/FK/CHECK`, 8 `INDEX` trong `schema.sql` và chính sách lưu `image_path` + `SHA-256`)*
  - *3.2.3. Thiết kế chi tiết Thuật toán và Phần mềm* *(Detailed Design)*
    - *3.2.3.1. Thiết kế quy trình thực nghiệm 4 giai đoạn đồng bộ* *(Giai đoạn 1: `Pilot Probe` 12 epoch → Giai đoạn 2: Đối chuẩn `Test` & độ trễ `batch=1` → Giai đoạn 3: Khử báo động giả với `+5%` ảnh sạch → Giai đoạn 4: Hiệu chuẩn ngưỡng $F_\beta$ trên tập `Val`)*
    - *3.2.3.2. Sơ đồ lớp và Sơ đồ tuần tự (UML)* *(**Hình 3.4** Class Diagram lõi phần mềm; **Hình 3.5** Sequence Diagram luồng quét 1 kiện hành lý → suy luận → lưu `SQLite` → cảnh báo; **Hình 3.6** Sequence Diagram luồng đổi mô hình AI & áp ngưỡng $F_\beta$)*
    - *3.2.3.3. Thiết kế `DetectionEngine` và cơ chế ngưỡng theo lớp* *(Nạp đa kiến trúc `YOLO`/`RTDETR`, áp `PER_CLASS_THRESHOLDS`, phân cấp `RED/YELLOW/GREEN`)*
    - *3.2.3.4. Thiết kế `MaterialAnalyzer` (6 chế độ lọc màu & ước lượng $Z_{\text{eff}}$)* *(Phân vùng `HSV`, `LAB + Gamma + CLAHE` cho chế độ `high_pen`, bản đồ mật độ `zeff_heatmap`)*
    - *3.2.3.5. Thiết kế giao diện & Xử lý kỹ thuật trên Windows* *(Giao diện băng chuyền, `LoginDialog`, `HistoryDialog`, `PassengerTVWindow`; xử lý xung đột DLL `PyTorch–PyQt5` và lỗi `.git`)*

- **3.3. KIỂM THỬ VÀ ĐÁNH GIÁ THỰC NGHIỆM** *(3.3. TESTING AND EXPERIMENTAL RESULTS)*
  - *3.3.1. Kế hoạch và kịch bản kiểm thử* *(Test Plan – Kịch bản kiểm thử phần mềm & CSDL `TC-01` → `TC-12`; giao thức đo lường AI đồng bộ trên `831` ảnh Test + `1.500` ảnh sạch + benchmark `batch=1`)*
  - *3.3.2. Kết quả thực nghiệm AI và Phân tích* *(AI Experimental Results and Analysis)*
    - *3.3.2.1. Giai đoạn 1 – Tối ưu học suất (`Pilot Probe` 12 epoch)* *(**Bảng 3.5** Kết quả dò `lr0` của 4 kiến trúc mới & cải thiện `+5,26%` → `+7,92%` `mAP@50-95`)*
    - *3.3.2.2. Giai đoạn 2 – Đối chuẩn 5 kiến trúc trên tập `Test` (`831` ảnh) & Hiệu năng `batch=1`* *(**Bảng 3.6** Độ chính xác tổng thể & từng lớp `Val → Test`; **Bảng 3.7** Độ trễ `Tesla T4 GPU`; **Bảng 3.8** Độ trễ `CPU 20 luồng` + khảo sát phụ `YOLO11s imgsz=1024`)*
    - *3.3.2.3. Giai đoạn 3 – Giảm báo động giả bằng `+5%` ảnh sạch (5/5 mô hình)* *(**Bảng 3.9** Đối chứng Trước `0%` → Sau `+5%`: giảm `33%–50%` `FPR` tổng và `41%–56%` `FPR` ĐỎ `< 1%`; biểu đồ so sánh **Hình 3.7**)*
    - *3.3.2.4. Giai đoạn 4 – Hiệu chuẩn ngưỡng theo rủi ro ($F_\beta$-score trên `Val` → `Test`)* *(**Bảng 3.10** So sánh `0,35` vs `F2/F1` vs `F2/F0.5`: `RT-DETR-L +5%` giảm `Knife FNR` còn `12,43%` & giảm thêm 36% `FPR` tổng xuống `2,73%`; lý giải khác biệt độ hiệu chuẩn xác suất với họ `YOLO`)*
    - *3.3.2.5. Đối chiếu tham khảo các nghiên cứu gần đây (2024–2026) và thảo luận*
  - *3.3.3. Kết quả kiểm thử tích hợp ứng dụng `SecureScan-AI` và CSDL `SQLite`* *(System & Database Testing Results)*
    - **Bảng 3.11:** Kết quả thực thi các ca kiểm thử (`TC-01` → `TC-12`: Pass/Fail)
    - **Hình 3.8 – 3.11:** Ảnh chụp giao diện thực tế (`LoginDialog`, ca cảnh báo ĐỎ/VÀNG/XANH kèm bộ lọc vật liệu, `Passenger TV`, `HistoryDialog` kiểm chứng `SHA-256` & dữ liệu thật trong `securescan.db`) + phân tích 1–2 ca lỗi sót/báo nhầm thực tế.

---

## CHƯƠNG 4: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN *(CHAPTER 4: CONCLUSION)* — `[ ]` *(chưa viết)*
- **4.1. TỔNG KẾT KẾT QUẢ ĐẠT ĐƯỢC** *(4.1. SUMMARY OF ACHIEVEMENTS – Đối chiếu mục tiêu 1.2 & **Bảng 4.1** Khuyến nghị chọn mô hình theo cấu hình phần cứng: `RT-DETR-L +5% [Fβ]` cho GPU vs `YOLOv9s/YOLO11s +5% [0,35]` cho CPU)*
- **4.2. HẠN CHẾ HIỆN TẠI** *(4.2. LIMITATIONS – Trần ảnh 2D nén JPEG đơn góc nhìn ở lớp `Knife`, báo nhầm `Scissors`, chỉ đánh giá trên nguồn `SIXray`, đa số chạy 1 seed, CSDL `SQLite` cục bộ 1 trạm)*
- **4.3. HƯỚNG PHÁT TRIỂN** *(4.3. FUTURE WORK – Tích hợp cảnh báo mật độ cao độc lập `HDA`, xuất `FP16/TensorRT` đưa `RT-DETR-L` vượt 30 FPS trên T4, thử nghiệm đa nguồn `OPIXray/PIDray` & ảnh đa góc nhìn/CT 3D, mở rộng vòng lặp `Active Learning` từ bảng `operator_decisions`)*

---

## TÀI LIỆU THAM KHẢO *(REFERENCES – CHUẨN IEEE, 19 NGUỒN ĐÃ XÁC MINH)* — `[x]` [`TAI_LIEU_THAM_KHAO_IEEE.md`](TAI_LIEU_THAM_KHAO_IEEE.md)
- `[1]`–`[5]`: Nguồn dữ liệu `SIXray` & khảo sát/nghiên cứu X-quang (2019–2026).
- `[6]`–`[12]`: 5 kiến trúc cốt lõi (`YOLOv8`, `YOLO11`, `YOLOv9`, `YOLOv10`, `RT-DETR`) & nền tảng `DETR`.
- `[13]`–`[15]`, `[19]`: Độ đo `MS COCO`, tối ưu hóa `AdamW`, `Cosine Annealing` và $F_\beta$-score (`van Rijsbergen, 1979`).
- `[16]`–`[18]`: `PyTorch`, `OpenCV` và chuẩn đặc tả `ISO/IEC/IEEE 29148:2018`.

---

## PHỤ LỤC *(APPENDICES)* — `[ ]` *(chưa viết)*
- **Phụ lục A:** Hướng dẫn cài đặt và vận hành phần mềm `SecureScan-AI` *(kèm tài khoản mẫu & cấu trúc thư mục)*.
- **Phụ lục B:** Mã nguồn `schema.sql` khởi tạo CSDL `SQLite` và bảng siêu tham số huấn luyện (`args.yaml`).
- **Phụ lục C:** Các biểu đồ huấn luyện (`results.png`), đường cong `PR/F1` và ma trận nhầm lẫn bổ sung.
