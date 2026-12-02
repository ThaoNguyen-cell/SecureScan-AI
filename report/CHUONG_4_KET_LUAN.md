# CHƯƠNG 4: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 4.1. TỔNG KẾT KẾT QUẢ ĐẠT ĐƯỢC

Đối chiếu với ba nhóm mục tiêu đặt ra tại Mục `1.2.2`, đề tài đã thực hiện đầy đủ các hạng mục thực nghiệm mô hình và xây dựng ứng dụng mô phỏng trong phạm vi đã xác định.

Về dữ liệu và chuẩn hóa thực nghiệm, nhóm đã khai thác và phân tích sự mất cân bằng năm lớp vật phẩm cấm của tập `Sixray-4` gồm `5.819` ảnh huấn luyện, `1.662` ảnh kiểm định và `831` ảnh kiểm thử độc lập. Đồng thời, nhóm thu thập và chuẩn hóa `2.000` ảnh hành lý sạch từ nguồn `OpenDataLab/SIXray` [1] có cùng độ phân giải cạnh dài `640` pixel và chất lượng nén JPEG mức `85` với `Sixray-4`, tách riêng `1.500` ảnh `test_negative` để đo tỷ lệ báo động giả và `500` ảnh `train_val_pool` phục vụ Giai đoạn 3 và 4 nhằm tránh rò rỉ dữ liệu tập kiểm thử.

Về lõi thuật toán AI và chuỗi thực nghiệm đối chứng bốn giai đoạn trên cả năm kiến trúc, Giai đoạn 1 với bước dò học suất 12 epoch đã xử lý hiện tượng sốc học suất `AdamW`, nâng `mAP@50-95` trên tập kiểm định thêm `+7,92` điểm phần trăm ở `YOLO11s` và `+5,26` điểm phần trăm ở `YOLOv9s` trong khoảng học suất `2×10⁻⁴` đến `7×10⁻⁴`, tương đồng với cấu hình trong nghiên cứu năm 2026 [5], đồng thời cho thấy việc phóng nội suy `imgsz = 1024` không cải thiện `Knife Recall` trên tập kiểm thử ảnh JPEG. Giai đoạn 2 hoàn tất đối chuẩn năm kiến trúc trên `831` ảnh kiểm thử và đo phân bố độ trễ đơn luồng `batch=1` trên `Tesla T4 GPU` lẫn `CPU Intel 20 luồng`. Giai đoạn 3 đối chứng hai cấu hình dữ liệu cho thấy tỷ lệ báo động giả tổng ở mức `5,20%` đến `8,53%` khi huấn luyện chỉ bằng tập dương tính gốc và còn `3,27%` đến `4,67%` khi có `5%` ảnh sạch, với báo động giả mức ĐỎ dưới `1%` ở cả năm mô hình và `mAP@50-95` giữ ổn định. Giai đoạn 4 ghi nhận bằng số liệu sự khác biệt về độ hiệu chuẩn xác suất vùng đuôi thấp giữa nhóm YOLO có `NMS` và hai kiến trúc không `NMS`. Trên `RT-DETR-L`, cấu hình `PP1a` đưa tỷ lệ bỏ sót Dao về `12,43%`, tương đương `Knife Recall = 87,57%`, đưa `FPR` tổng xuống `2,73%`, giữ `FPR` ĐỎ ở `0,53%` và nâng độ chính xác quy đổi `1:100` lên `25,35%`, hoặc `31,84%` với `PP1b` tại `FPR` tổng `1,93%`.

Về ứng dụng desktop `SecureScan-AI` và cơ sở dữ liệu `SQLite`, nhóm đã xây dựng phần mềm đa luồng bằng `Python` và `PyQt5` theo kiến trúc ba tầng, tích hợp đủ năm bộ trọng số Giai đoạn 3, áp dụng có chọn lọc bộ ngưỡng theo lớp `Fβ` cho `RT-DETR-L`, `YOLOv10x` và `0,35` cho ba mẫu YOLO còn lại, cùng sáu chế độ lọc vật liệu qua `MaterialAnalyzer`. Cơ sở dữ liệu `SQLite` năm bảng chuẩn `3NF` với tám chỉ mục, khóa ngoại và ràng buộc `CHECK` hỗ trợ đăng nhập và đổi ca băm `SHA-256` kèm muối, phân quyền `TSO`/`ADMIN`, lưu ảnh bằng chứng ngoài ổ đĩa kèm kiểm tra `SHA-256`, đồng bộ ẩn thông tin nhạy cảm sang `PassengerTVWindow` và xuất báo cáo `CSV`. Cả `12/12` kịch bản kiểm thử tích hợp từ `TC-01` đến `TC-12` đều đạt yêu cầu.

Từ kết quả thực nghiệm đa tiêu chí, Bảng 4.1 tóm tắt khuyến nghị lựa chọn mô hình theo cấu hình phần cứng thực tế của trạm soi chiếu.

**Bảng 4.1:** Khuyến nghị lựa chọn mô hình và chế độ ngưỡng theo phần cứng triển khai thực tế.

| Kịch bản phần cứng trạm soi | Mô hình & Ngưỡng khuyến nghị | Độ chính xác & An ninh | Tốc độ `batch=1` | Lý do lựa chọn |
|:---|:---|:---|:---|:---|
| **Trạm có GPU tầm trung** (`Tesla T4` trở lên) — ưu tiên an ninh cao nhất | **`RT-DETR-L +5%`**, cấu hình `PP1a` | `mAP@0.5 = 95,45%`; `mAP@50-95 = 75,14%`; `Knife R = 87,57%`; `FPR tổng = 2,73%`; `FPR ĐỎ = 0,53%`; `Prec 1:100 = 25,35%` | `44,3 ms`, `22,6 FPS`, `IQR = 2,8 ms` | Đạt tỷ lệ phát hiện dao cao nhất trong năm mô hình thử nghiệm, độ trễ ổn định và `FPR` ĐỎ ở mức `0,53%`. |
| **Trạm có GPU tầm trung** — ưu tiên giảm báo động giả tổng | **`RT-DETR-L +5%`** hoặc **`YOLOv10x +5%`**, cấu hình `PP1b` | `RT-DETR-L`: `FPR = 1,93%`, `Prec 1:100 = 31,84%`; `YOLOv10x`: `FPR = 2,07%`, `Prec 1:100 = 29,84%` | `44,3 – 47,6 ms`, `21 – 23 FPS` | Nâng ngưỡng nhóm dụng cụ VÀNG, giảm lưu lượng kiểm tra thủ công khi chấp nhận đánh đổi nhẹ Recall nhóm VÀNG. |
| **Trạm chỉ có CPU đa nhân** — ưu tiên độ chính xác | **`YOLOv9s +5%`**, ngưỡng `0,35` | `mAP@0.5 = 93,52%`; `mAP@50-95 = 70,25%`; `Test R = 88,55%`; `FPR tổng = 4,67%`; `FPR ĐỎ = 0,93%` | `82,5 ms`, `12,1 FPS`, `P95 = 102,1 ms` | Trọng số gọn nhất `14,51 MB`, `mAP@50-95` cao nhất và độ trễ đuôi ổn định nhất nhóm nhẹ trên CPU. |
| **Trạm biên tốc độ cao / GPU hạn chế VRAM** | **`YOLO11s +5%`**, ngưỡng `0,35` | `mAP@50-95 = 68,94%`; `FPR tổng = 4,33%`; `FPR ĐỎ = 0,67%` | `12,3 ms` GPU, `81,3 FPS`; `85,8 ms` CPU | Nhanh nhất trên GPU với `P99 < 20 ms`, `FPR` mức ĐỎ thấp nhất nhóm nhẹ ở mức `0,67%`. |

---

## 4.2. HẠN CHẾ HIỆN TẠI

Bên cạnh các kết quả định lượng đạt được, hệ thống và nghiên cứu vẫn còn năm hạn chế kỹ thuật cần nhìn nhận thẳng thắn.

Hạn chế thứ nhất là trần giới hạn của ảnh 2D nén JPEG đơn góc nhìn ở lớp `Knife`. Ngay cả ở mô hình đạt kết quả cao nhất trong thử nghiệm là `RT-DETR-L` cấu hình `PP1a`, tỷ lệ bỏ sót Dao trên tập kiểm thử vẫn ở mức `12,43%`, chủ yếu khi lưỡi dao xoay cạnh song song tia X hoặc chồng lên vùng kim loại cản quang mạnh. Đây là giới hạn vật lý của nguồn dữ liệu 2D 8-bit đã nén, khó xử lý hết chỉ bằng điều chỉnh thuật toán trên ảnh đơn góc nhìn.

Hạn chế thứ hai là báo động giả dai dẳng từ lớp `Scissors`. Dù đã giảm rõ sau Giai đoạn 3 và 4, lớp `Scissors` vẫn là nguồn báo nhầm hàng đầu trên hành lý sạch do cấu trúc hình học tương đồng với gọng kính, móc khóa và bản lề kim loại.

Hạn chế thứ ba là phạm vi dữ liệu đơn nguồn trên `SIXray` với năm lớp cơ bản. Các mô hình mới được huấn luyện và đánh giá trên cùng một nguồn dữ liệu, chưa bao gồm các nhóm vật phẩm cấm khác như chất nổ, chất lỏng hay pin lithium, đồng thời chưa kiểm thử chéo sang các bộ dữ liệu khác máy soi như `OPIXray`, `PIDray` hay `EDS` [5].

Hạn chế thứ tư là chưa thống kê lặp lại nhiều hạt giống ngẫu nhiên. Do giới hạn tài nguyên GPU đám mây cho mười lần huấn luyện 100 epoch, đa số cấu hình chạy với một hạt giống cố định `seed = 0`. Hai lần chạy độc lập của `YOLOv9s` trên `A100` và `T4` cho thấy biên độ dao động khoảng `±0,77` điểm phần trăm `mAP@50-95`.

Hạn chế thứ năm nằm ở môi trường mô phỏng của phần mềm. Ứng dụng hiện đọc ảnh từ thư mục cục bộ thay vì nhận luồng ảnh thô 16-bit trực tiếp từ phần cứng máy soi; chỉ số ước lượng vật liệu của `MaterialAnalyzer` chỉ mang tính hỗ trợ trực quan trên ảnh màu 8-bit; và cơ sở dữ liệu `SQLite` phù hợp vận hành đơn trạm, chưa thiết kế cho đồng bộ đa làn theo thời gian thực.

---

## 4.3. HƯỚNG PHÁT TRIỂN

Để thu hẹp khoảng cách từ nguyên mẫu nghiên cứu sang môi trường khai thác thực tế, đề tài có thể mở rộng theo bốn hướng kỹ thuật cụ thể.

Hướng thứ nhất là tích hợp cảnh báo vùng cản quang cực cao độc lập `HDA`. Hệ thống có thể bổ sung mô-đun phát hiện riêng các vùng tối đặc bất thường trên ảnh X-quang — nơi tia X không xuyên qua được và mạng phát hiện đối tượng thường không nhìn thấy vật thể bên trong — để yêu cầu nhân viên kiểm tra thủ công thay vì chỉ dựa vào kết quả của mô hình học sâu.

Hướng thứ hai là tối ưu hóa triển khai thời gian thực bằng `ONNX Runtime` và `TensorRT FP16`. Việc chuyển đổi trọng số `RT-DETR-L` sang định dạng `FP16` trên `TensorRT` có thể giảm độ trễ suy luận xuống dưới `25–30 ms` trên GPU tầm trung, đồng thời thử nghiệm lượng tử hóa `INT8` có kiểm soát sai số để tăng tốc trên máy trạm chỉ có CPU.

Hướng thứ ba là kiểm thử chéo đa miền và mở rộng dữ liệu đa góc nhìn. Mô hình cần được đánh giá độ bền trước sự dịch chuyển miền trên các tập công khai khác như `OPIXray`, `PIDray` và `EDS`, mở rộng thêm các lớp vật phẩm cấm phổ biến như bật lửa, sạc dự phòng, chất lỏng, và hướng tới xử lý đồng thời ảnh hai góc nhìn khi tiếp cận được bộ dữ liệu phù hợp.

Hướng thứ tư là khép kín vòng lặp học chủ động và mở rộng kiến trúc đa làn. Dữ liệu phản hồi có nhãn thật trong bảng `operator_decisions` gồm `FALSE_ALARM` và `CONFISCATED` của `SecureScan-AI` có thể được thu thập định kỳ làm tập mẫu khó phục vụ tinh chỉnh lại mô hình theo đặc thù từng điểm soi chiếu, kết hợp tách tầng lưu trữ sang `PostgreSQL` và dịch vụ API nội bộ khi cần quản lý tập trung nhiều làn soi chiếu.
