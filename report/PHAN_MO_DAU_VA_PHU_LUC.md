# PHẦN MỞ ĐẦU VÀ PHỤ LỤC BÁO CÁO NIÊN LUẬN CHUYÊN NGÀNH (`CT250H`)

---

## TRANG BÌA

Đơn vị chủ quản: CAN THO UNIVERSITY — COLLEGE OF INFORMATION AND COMMUNICATION TECHNOLOGY — DEPARTMENT OF SOFTWARE ENGINEERING.

Học phần: SOFTWARE DEVELOPMENT PROJECT (`CT250H`).

Tên đề tài tiếng Việt: TÌM HIỂU VÀ XÂY DỰNG ỨNG DỤNG HỖ TRỢ PHÁT HIỆN VẬT PHẨM CẤM TRONG ẢNH X-QUANG AN NINH HÀNG KHÔNG SỬ DỤNG HỌC SÂU.

Tên đề tài tiếng Anh: BUILDING A DEEP LEARNING-BASED ASSISTANT APPLICATION FOR PROHIBITED ITEM DETECTION IN AVIATION SECURITY X-RAY IMAGERY (SECURESCAN AI).

Giảng viên hướng dẫn: Dr. Hồ Quang Thái.

Sinh viên thực hiện khóa `K49`: Nguyễn Thị Ngọc Trân (`B2303900`), Nguyễn Thị Ngọc Quý (`B2303898`), Trần Thị Thảo Nguyên (`B2303886`).

Địa điểm và thời gian: Cần Thơ, năm 2026.

---

## TÓM TẮT

Soi chiếu hành lý bằng tia X tại sân bay được dùng để kiểm tra vật phẩm cấm trước khi lên tàu bay. Tuy nhiên, các tập dữ liệu công khai phổ biến thường thiếu ảnh hành lý sạch, khiến mô hình học sâu dễ báo động giả, đồng thời khó phát hiện vật mảnh như dao và ít được gắn với phần mềm chạy thử. Đề tài nhằm so sánh, tinh chỉnh năm mô hình phát hiện đối tượng có sẵn và xây dựng ứng dụng desktop mô phỏng hỗ trợ nhân viên soi chiếu mang tên `SecureScan-AI`. Thực nghiệm gồm bốn giai đoạn cho `YOLOv8s`, `YOLO11s`, `YOLOv9s`, `RT-DETR-L` và `YOLOv10x` trên bộ `SIXray` gồm `8.312` ảnh có nhãn năm lớp và `2.000` ảnh hành lý sạch, bao gồm dò học suất, đối chứng huấn luyện giữa tập gốc với tập có `5%` ảnh sạch và hiệu chuẩn ngưỡng theo lớp bằng $F_\beta$, sau đó tích hợp vào ứng dụng desktop có sáu bộ lọc màu và cơ sở dữ liệu `SQLite`. Trên `1.500` ảnh hành lý sạch, tỷ lệ báo động giả tổng của năm mô hình ở mức `5,20%` đến `8,53%` khi huấn luyện trên tập dương tính gốc và còn `3,27%` đến `4,67%` khi có `5%` ảnh sạch, với báo động giả súng và dao dưới `1%`. Sau hiệu chuẩn ngưỡng, `RT-DETR-L` đạt độ chính xác trung bình `95,45%` theo `mAP@0.5` và `75,14%` theo `mAP@50-95`, phát hiện `92,84%` tổng vật cấm, riêng dao đạt `87,57%`, với báo động giả tổng `2,73%` tại tốc độ `22,6` khung hình mỗi giây trên GPU tầm trung; trên CPU, `YOLOv9s` đạt `93,52%` theo `mAP@0.5` và `70,25%` theo `mAP@50-95` ở tốc độ `12,1` khung hình mỗi giây; ứng dụng đạt `12/12` ca kiểm thử. Kết quả là cơ sở tham khảo chọn mô hình theo phần cứng trong kịch bản mô phỏng 2D, đồng thời chỉ ra hạn chế còn lại ở lớp dao mảnh và báo nhầm kéo.

---

## DANH MỤC TỪ VIẾT TẮT

| Từ viết tắt | Diễn giải đầy đủ (Tiếng Anh) | Nghĩa Tiếng Việt / Vai trò trong báo cáo |
|:---|:---|:---|
| `AI` | *Artificial Intelligence* | Trí tuệ nhân tạo |
| `AMP` | *Automatic Mixed Precision* | Huấn luyện độ chính xác hỗn hợp tự động |
| `AP` / `mAP` | *(mean) Average Precision* | Độ chính xác trung bình trên các lớp |
| `APIDS` | *Automated Prohibited Item Detection System* | Hệ thống tự động phát hiện vật phẩm cấm |
| `CLAHE` | *Contrast Limited Adaptive Histogram Equalization* | Cân bằng lược đồ xám thích ứng có giới hạn tương phản |
| `CNN` | *Convolutional Neural Network* | Mạng nơ-ron tích chập |
| `CPU` / `GPU` | *Central / Graphics Processing Unit* | Bộ xử lý trung tâm / Bộ xử lý đồ họa |
| `CSV` | *Comma-Separated Values* | Định dạng tệp bảng phân cách bằng dấu phẩy |
| `CT` | *Computed Tomography* | Chụp cắt lớp vi tính 3D |
| `DETR` | *DEtection TRansformer* | Kiến trúc phát hiện đối tượng dựa trên Transformer |
| `DFL` | *Distribution Focal Loss* | Hàm mất mát phân bố tiêu điểm cho tọa độ khung bao |
| `ERD` | *Entity-Relationship Diagram* | Sơ đồ Thực thể – Liên kết |
| `FK` / `PK` | *Foreign Key / Primary Key* | Khóa ngoại / Khóa chính trong CSDL quan hệ |
| `FN` / `FNR` | *False Negative (Rate)* | Âm tính giả / Tỷ lệ bỏ sót vật phẩm cấm |
| `FP` / `FPR` | *False Positive (Rate)* | Dương tính giả / Tỷ lệ báo động giả |
| `FPS` | *Frames Per Second* | Số khung hình xử lý mỗi giây |
| `FR` / `NFR` | *(Non-)Functional Requirement* | Yêu cầu chức năng / Yêu cầu phi chức năng |
| `GELAN` | *Generalized Efficient Layer Aggregation Network* | Mạng kết hợp lớp hiệu quả tổng quát trong YOLOv9 |
| `GUI` | *Graphical User Interface* | Giao diện người dùng đồ họa |
| `HDA` | *High Density Alert* | Cảnh báo vùng cản quang mật độ cao |
| `HSV` | *Hue, Saturation, Value* | Không gian màu sắc độ – bão hòa – độ sáng |
| `IoU` | *Intersection over Union* | Chỉ số giao trên hợp giữa hai khung bao |
| `IQR` | *Interquartile Range* | Khoảng tứ phân vị $P_{75} - P_{25}$ |
| `NMS` | *Non-Maximum Suppression* | Thuật toán khử cực đại cục bộ loại bỏ khung trùng |
| `PGI` | *Programmable Gradient Information* | Thông tin gradient lập trình được trong YOLOv9 |
| `RBAC` | *Role-Based Access Control* | Kiểm soát truy cập dựa trên vai trò `TSO` / `ADMIN` |
| `ROI` | *Region of Interest* | Vùng quan tâm bên trong khung bao vật thể |
| `RT-DETR` | *Real-Time Detection Transformer* | Mô hình phát hiện Transformer thời gian thực |
| `SHA-256` | *Secure Hash Algorithm 256-bit* | Thuật toán băm mật mã 256-bit kiểm tra toàn vẹn tệp |
| `SRS` | *Software Requirement Specification* | Đặc tả yêu cầu phần mềm |
| `TIP` | *Threat Image Projection* | Kỹ thuật chèn hình ảnh mối đe dọa ảo kiểm tra nhân viên |
| `TP` | *True Positive* | Dương tính đúng, phát hiện đúng vật phẩm cấm |
| `TSO` | *Transportation Security Officer* | Nhân viên an ninh soi chiếu hàng không |
| `UC` / `UML` | *Use Case / Unified Modeling Language* | Ca sử dụng / Ngôn ngữ mô hình hóa thống nhất |
| `WAL` | *Write-Ahead Logging* | Chế độ ghi nhật ký trước của SQLite tăng độ an toàn |
| `YOLO` | *You Only Look Once* | Họ kiến trúc phát hiện đối tượng một giai đoạn |
| $Z_{\text{eff}}$ | *Effective Atomic Number* | Số nguyên tử hiệu dụng đặc trưng bản chất vật liệu |

---

## PHỤ LỤC A: HƯỚNG DẪN CÀI ĐẶT VÀ VẬN HÀNH SECURESCAN-AI

### A.1. Yêu cầu môi trường và cài đặt

Ứng dụng `SecureScan-AI` vận hành trên hệ điều hành Windows 10 hoặc Windows 11 phiên bản 64-bit với Python `3.10` trở lên. Các thư viện chính cần cài đặt gồm `torch`, `ultralytics`, `PyQt5`, `opencv-python` và `numpy`; riêng thư viện cơ sở dữ liệu `sqlite3` và hàm băm `hashlib` đã tích hợp sẵn trong Python chuẩn. Để khởi chạy ứng dụng, mở cửa sổ dòng lệnh tại thư mục `SecureScan-AI/` và thực thi lệnh `python main.py`.

### A.2. Cấu trúc thư mục chính của ứng dụng

Mã nguồn ứng dụng được tổ chức thành bốn nhóm tệp và thư mục rõ ràng. Tệp `main.py` là điểm khởi chạy chính, thực hiện nạp `torch` trước `PyQt5`, khởi tạo `DatabaseManager` và điều phối luồng mở từ `LoginDialog` sang `ConveyorWindow`. Thư mục `ui/` chứa toàn bộ giao diện và các lớp xử lý lõi gồm `config.py`, `detection_engine.py`, `material_analyzer.py`, `database.py`, `conveyor_window.py`, `conveyor_canvas.py`, `conveyor_bars.py`, `conveyor_panels.py`, `login_dialog.py`, `history_dialog.py` và `passenger_tv_window.py`. Thư mục `models/` lưu năm tệp trọng số Giai đoạn 3 tương ứng năm kiến trúc từ `ex1_yolov8_5cls_100ep/best.pt` đến `ex5_yolov10x_5cls_100ep/best.pt`. Thư mục `data/` chứa tệp lược đồ `schema.sql`, tệp cơ sở dữ liệu `securescan.db` và thư mục lưu ảnh bằng chứng theo ngày `archive/YYYY-MM-DD/`.

### A.3. Tài khoản mẫu và phím tắt thao tác nhanh

Khi khởi tạo lần đầu, bảng `operators` tự động tạo ba tài khoản mẫu phục vụ kiểm thử phân quyền. Hai tài khoản nhân viên soi chiếu `TSO` là `tso01` và `tso02` cùng dùng mật khẩu `1234`, chỉ được phép xem lịch sử các ca trực của mình. Tài khoản quản trị viên `ADMIN` là `admin` với mật khẩu `admin123`, có quyền xem toàn bộ lịch sử hệ thống và xuất báo cáo `CSV`. Trong quá trình soi chiếu, nhân viên có thể nhấn phím `Space` để chạy hoặc tạm dừng băng chuyền, và nhấn các phím số từ `1` đến `6` để chuyển trực tiếp giữa sáu chế độ lọc màu vật liệu trên ảnh X-quang đang hiển thị.

---

## PHỤ LỤC B: LƯỢC ĐỒ SCHEMA.SQL VÀ BẢNG SIÊU THAM SỐ HUẤN LUYỆN

### B.1. Tóm tắt cấu trúc khởi tạo cơ sở dữ liệu

Tệp `SecureScan-AI/data/schema.sql` gồm `142` dòng lệnh SQL, kích hoạt tường minh `PRAGMA foreign_keys = ON` và định nghĩa đầy đủ năm bảng gồm `operators`, `scan_sessions`, `scan_records`, `detections` và `operator_decisions`. Lược đồ chỉ sử dụng ba kiểu dữ liệu chuẩn của `SQLite` là `INTEGER`, `TEXT` và `REAL`, kết hợp đầy đủ ràng buộc `CHECK` miền giá trị, cơ chế `ON DELETE CASCADE` hoặc `ON DELETE RESTRICT` và tám chỉ mục gồm `idx_sessions_operator_started`, `idx_records_session_time`, `idx_records_level_time`, `idx_records_bag_tag`, `idx_detections_scan_id`, `idx_detections_class_level`, `idx_decisions_scan_id` và `idx_decisions_action_time`.

### B.2. Tổng hợp siêu tham số huấn luyện chính thức

**Bảng B.1:** Tổng hợp các siêu tham số huấn luyện chính thức của năm kiến trúc theo tệp `args.yaml` ở Giai đoạn 1 đến Giai đoạn 3.

| Tham số | `YOLOv8s` | `YOLO11s Refined` | `YOLOv9s Refined` | `RT-DETR-L` | `YOLOv10x` |
|:---|:-:|:-:|:-:|:-:|:-:|
| `optimizer` | `AdamW` tự động | `AdamW` | `AdamW` | `AdamW` | `AdamW` |
| `lr0` | `0,001111` | `0,0005` | `0,0007` | `0,0002` | `0,0005` |
| `warmup_bias_lr` | `0,0` | `0,0` | `0,0` | `0,0` | `0,0` |
| `cos_lr` | `False` | `True` | `True` | `True` | `True` |
| `warmup_epochs` | `3` | `3` | `3` | `5` | `3` |
| `weight_decay` | `5e-4` | `5e-4` | `5e-4` | `1e-4` | `5e-4` |
| `patience` | `15` | `20` | `20` | `25` | `25` |

Các tham số dùng chung cho cả năm mô hình gồm `epochs = 100`, `batch = 16`, `imgsz = 640`, khởi tạo tiền huấn luyện MS COCO, `amp = True`, `seed = 0`, `lrf = 0,01`, `momentum = 0,937`, `mosaic = 1,0` tắt ở `10` epoch cuối, `fliplr = 0,5`, `translate = 0,1`, `scale = 0,5`, `hsv_h = 0,015`, `hsv_s = 0,7`, `hsv_v = 0,4`, cùng các trọng số mất mát `box = 7,5`, `cls = 0,5` và `dfl = 1,5`.

---

## PHỤ LỤC C: DANH MỤC BIỂU ĐỒ HUẤN LUYỆN VÀ MA TRẬN NHẦM LẪN BỔ SUNG

Các biểu đồ chi tiết sinh tự động trong quá trình huấn luyện và đánh giá 100 epoch được lưu trữ đầy đủ tại từng thư mục `stage3_exp1` đến `stage3_exp5` trong kho mã nguồn dự án làm tài liệu minh chứng bổ sung kèm báo cáo.

Nhóm thứ nhất là biểu đồ hội tụ mất mát và độ chính xác theo từng epoch tại tệp `results.png`, ghi nhận diễn biến `box_loss`, `cls_loss`, `dfl_loss`, `Precision`, `Recall`, `mAP@0.5` và `mAP@0.5:0.95` trong 100 epoch cho cả năm mô hình huấn luyện kèm `5%` ảnh sạch.

Nhóm thứ hai là đường cong Precision–Recall tại tệp `BoxPR_curve.png` và đường cong Recall–Confidence tại tệp `BoxR_curve.png`, minh họa trực quan sự suy giảm nhanh của tỷ lệ phát hiện lớp `Knife` khi ngưỡng tin cậy vượt quá `0,50`, làm cơ sở trực quan cho bước hiệu chuẩn ngưỡng $F_\beta$ ở Giai đoạn 4.

Nhóm thứ ba là ma trận nhầm lẫn chuẩn hóa tại tệp `confusion_matrix_normalized.png`, cho thấy ít nhầm lẫn chéo giữa năm lớp vật cấm khi vật thể đã được phát hiện, trong khi phần lớn lỗi tập trung ở cột nền gồm lỗi bỏ sót ở lớp `Knife` và lỗi báo động giả ở lớp `Scissors`.
