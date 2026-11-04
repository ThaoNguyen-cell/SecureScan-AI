# Tóm Tắt Công Việc Đã Thực Hiện & Script Nguồn Cho NotebookLM (Báo Cáo Lần 3)

## Phần 1: Tóm Tắt Những Gì Đã Thực Hiện Trong Phiên Làm Việc

1. **Bổ sung hướng nghiên cứu Phân tích & Lọc Màu Vật liệu X-quang (`ui/material_analyzer.py`):**
   - Xây dựng thuật toán phân tách không gian màu HSV mô phỏng nguyên lý máy soi chiếu X-quang năng lượng kép (*Dual-Energy X-ray*) dựa trên nguyên tử số hiệu dụng $Z_{\text{eff}}$:
     - **Chất hữu cơ (Màu cam, $Z_{\text{eff}} \le 10$)**: Quần áo, thực phẩm, giấy, gỗ, nhựa, thuốc nổ hữu cơ.
     - **Hợp kim nhẹ / Vô cơ (Màu xanh lá, $10 < Z_{\text{eff}} \le 18$)**: Nhôm, thủy tinh, gốm, muối, linh kiện điện tử.
     - **Kim loại nặng (Màu xanh dương đậm, $Z_{\text{eff}} > 18$)**: Sắt, thép, đồng — thành phần chính của **Súng, Dao, Kìm, Kéo, Cờ lê**.
   - Tích hợp **6 chế độ lọc ảnh trực tiếp** trên giao diện (phím tắt `1`–`6`): *Ảnh gốc*, *Chất hữu cơ (Cam)*, *Hợp kim nhẹ (Xanh lá)*, *Kim loại nặng (Xanh đậm)*, *Bản đồ mật độ*, và *Làm rõ vùng tối (CLAHE)*.
   - Tự động tính tỷ lệ % 3 nhóm vật liệu trên toàn bộ túi hành lý và trong từng vùng khung bao (*bounding box*) của vật phẩm phát hiện.

2. **Thiết kế lại Giao diện Thực tế, Khoa học & Tách nhỏ Mô-đun Mã nguồn:**
   - Lược bỏ các chi tiết rườm rà, hiệu ứng màu mè kiểu AI/sci-fi và các icon/emoji không cần thiết; chuyển sang tông màu sáng chuẩn phần mềm nghiệp vụ tiếng Việt.
   - Tách mã nguồn thành **7 tệp độc lập, dễ bảo trì và có chú thích tiếng Việt rõ ràng**:
     - `ui/config.py`: Cấu hình đường dẫn, danh sách mô hình (`YOLOv8s`, `YOLO11s`, `YOLOv9s`), từ điển nhãn tiếng Việt.
     - `ui/material_analyzer.py`: Bộ xử lý 6 chế độ lọc màu và thống kê tỷ lệ vật liệu.
     - `ui/conveyor_canvas.py`: Khung hiển thị băng chuyền X-quang.
     - `ui/conveyor_bars.py`: Thanh công cụ điều khiển, thanh chọn bộ lọc màu, thanh trạng thái.
     - `ui/conveyor_panels.py`: Cột thông tin bên phải (*Thông tin thẻ hành lý*, *Trạng thái kiểm tra*, *Phân tích màu vật liệu*, *Vật phẩm phát hiện*).
     - `ui/passenger_tv_window.py`: Màn hình TV Thông báo Hành khách bên ngoài phòng soi chiếu.
     - `ui/conveyor_window.py`: Cửa sổ chính kết nối luồng quét và xử lý sự kiện.

3. **Tích hợp 2 Chế độ Hiển thị Khung bao (`Đối chiếu` & `Thực tế`):**
   - **Chế độ Đối chiếu (2 khung)**: Hiển thị đồng thời **khung Nhãn mẫu Ground Truth** (*nét đứt màu xanh lá*) và **khung Dự đoán của mô hình AI** (*nét liền màu đỏ/cam kèm % độ tin cậy và % độ khớp IoU*), phục vụ trực tiếp cho việc demo và đánh giá độ chính xác của mô hình.
   - **Chế độ Thực tế (1 khung)**: Chỉ hiển thị khung bao do mô hình máy học dự đoán như khi vận hành thực tế tại sân bay.

4. **Bổ sung Màn hình TV Thông báo Hành khách bên ngoài (`ui/passenger_tv_window.py`):**
   - Gắn thông tin định danh thẻ hành lý (*Họ tên hành khách, Số hiệu chuyến bay, Hành trình, Mã thẻ hành lý*) cho từng kiện hành lý đi qua băng chuyền.
   - Khi phát hiện vật phẩm nghi vấn hoặc nhân viên nhấn nút **Gửi lại**, thông tin hành khách tự động hiển thị liên tục lên cửa sổ **Màn hình TV Thông báo** đặt bên ngoài phòng soi chiếu để mời hành khách quay lại **Khu vực kiểm tra an ninh** (đảm bảo quy định an ninh: không hiển thị tên vũ khí nhạy cảm lên màn hình công cộng).

---

## Phần 2: Tài Liệu Nguồn (Copy Đưa Vào Google NotebookLM)

# BÁO CÁO TIẾN ĐỘ LẦN 3 - NIÊN LUẬN CHUYÊN NGÀNH
# ĐỀ TÀI: HỆ THỐNG HỖ TRỢ PHÁT HIỆN VẬT PHẨM CẤM TRONG ẢNH X-QUANG HÀNH LÝ HÀNG KHÔNG (SECURESCAN-AI)

## 1. TỔNG QUAN MỤC TIÊU BÁO CÁO LẦN 3
Trong giai đoạn Báo cáo tiến độ lần 3, đề tài tập trung giải quyết 4 mục tiêu trọng tâm nhằm nâng cao tính khoa học và tính ứng dụng thực tiễn tại sân bay:
1. Nghiên cứu và tích hợp thuật toán Phân tích & Lọc phổ màu vật liệu X-quang năng lượng kép (Dual-Energy Material Color Analysis).
2. Tái cấu trúc mã nguồn theo kiến trúc mô-đun hóa (Modular Architecture) dễ bảo trì, mở rộng và thiết kế lại giao diện người dùng (UI/UX) tối giản, trực quan cho nhân viên kiểm soát an ninh.
3. Xây dựng 2 chế độ hiển thị chuyên biệt: Chế độ Đối chiếu (so sánh trực tiếp Ground Truth của tập dữ liệu và kết quả dự đoán của mô hình) và Chế độ Thực tế (vận hành thực địa).
4. Xây dựng hệ thống Màn hình TV Thông báo Hành khách công cộng đặt bên ngoài khu vực soi chiếu để tự động thông báo cho hành khách có hành lý cần kiểm tra trực tiếp.

---

## 2. NỘI DUNG 1: NGHIÊN CỨU MÀU SẮC VẬT LIỆU TRONG ẢNH X-QUANG
### 2.1. Cơ sở lý thuyết
Máy soi chiếu X-quang an ninh sân bay sử dụng công nghệ năng lượng kép (Dual-Energy X-ray) để mã hóa màu sắc vật thể dựa trên nguyên tử số hiệu dụng (Z_eff) và mật độ quang học:
- Nhóm Chất hữu cơ (Màu Cam - Z_eff <= 10): Bao gồm quần áo, vải, giấy, thực phẩm, nhựa, gỗ và các hợp chất nổ hữu cơ.
- Nhóm Hợp kim nhẹ / Chất vô cơ (Màu Xanh lá - 10 < Z_eff <= 18): Bao gồm nhôm, thủy tinh, gốm sứ, muối, linh kiện điện tử.
- Nhóm Kim loại nặng (Màu Xanh dương đậm / Đen - Z_eff > 18): Bao gồm sắt, thép, đồng, chì. Đây là nhóm vật liệu cấu thành hầu hết các vũ khí và công cụ nguy hiểm trong bộ dữ liệu SIXray (Súng, Dao, Kìm, Kéo, Cờ lê).

### 2.2. Giải pháp kỹ thuật đã triển khai (Module `ui/material_analyzer.py`)
Hệ thống chuyển đổi ảnh X-quang từ không gian màu BGR sang HSV và LAB để phân tách mặt nạ (mask) của 3 nhóm vật liệu và cung cấp 6 chế độ lọc ảnh thời gian thực (chuyển đổi nhanh bằng phím 1-6):
1. Ảnh gốc (Original): Giữ nguyên ảnh đa năng lượng từ máy soi chiếu.
2. Lọc Chất hữu cơ (Cam): Làm mờ nền và các vật liệu khác, chỉ giữ lại vùng màu cam hữu cơ.
3. Lọc Hợp kim nhẹ / Vô cơ (Xanh lá): Chỉ làm nổi bật các vật thể hợp kim nhẹ và vô cơ.
4. Lọc Kim loại nặng (Xanh đậm): Cô lập các vật thể kim loại nặng (Súng, Dao, Kìm, Kéo, Cờ lê), loại bỏ hoàn toàn quần áo và vật dụng hữu cơ chồng lấp xung quanh.
5. Bản đồ mật độ (Density Heatmap): Ánh xạ độ suy giảm tia X sang phổ màu nhiệt (Jet colormap) để phát hiện lõi kim loại đặc hoặc vật thể có mật độ bất thường.
6. Làm rõ vùng tối (High Penetration - CLAHE): Cân bằng biểu đồ tương phản cục bộ trên kênh độ sáng L (không gian màu LAB) giúp nhìn xuyên các vùng hành lý dày bị tối đen.

Ngoài ra, hệ thống tự động tính toán tỷ lệ phần trăm (%) của 3 nhóm vật liệu trên toàn bộ vali và bên trong từng khung bao (Bounding Box) của vật phẩm bị phát hiện.

---

## 3. NỘI DUNG 2: SO SÁNH ĐA MÔ HÌNH HỌC SÂU TRÊN TẬP DỮ LIỆU SIXRAY
Hệ thống đã huấn luyện (100 epochs, kích thước ảnh 640x640) và tích hợp 3 kiến trúc YOLO hiện đại trên bộ dữ liệu SIXray (5 lớp vật phẩm cấm: Súng - Gun, Dao - Knife, Kìm - Pliers, Kéo - Scissors, Cờ lê - Wrench; tập kiểm thử gồm 831 ảnh và 831 tệp nhãn chuẩn):
- Mô hình 1: YOLOv8s (Baseline ổn định, tốc độ suy luận nhanh).
- Mô hình 2: YOLO11s (Kiến trúc mới với khối C3k2 và C2PSA tăng cường khả năng chú ý không gian cho các vật thể bị che khuất).
- Mô hình 3: YOLOv9s (Sử dụng PGI - Programmable Gradient Information và GELAN giúp giữ thông tin đặc trưng của các vật thể kim loại mảnh như lưỡi dao, kéo).
Người vận hành có thể chuyển đổi nóng (hot-swap) giữa các mô hình ngay trên thanh công cụ để đối chiếu kết quả nhận diện.

---

## 4. NỘI DUNG 3: TÁI CẤU TRÚC MÃ NGUỒN & THIẾT KẾ GIAO DIỆN NGƯỜI DÙNG
### 4.1. Kiến trúc phân tách mô-đun (Modularization)
Mã nguồn giao diện được tách từ một tệp lớn thành các mô-đun nhỏ gọn, rõ ràng:
- `ui/config.py`: Quản lý hằng số, đường dẫn tập dữ liệu, danh sách mô hình và từ điển nhãn tiếng Việt.
- `ui/material_analyzer.py`: Thuật toán phân tích và lọc màu vật liệu X-quang.
- `ui/conveyor_canvas.py`: Khung vẽ ảnh X-quang và xử lý đồ họa khung bao.
- `ui/conveyor_bars.py`: Thanh công cụ điều khiển, thanh lọc màu vật liệu và thanh trạng thái.
- `ui/conveyor_panels.py`: Các bảng thông tin nghiệp vụ bên phải (Thẻ hành lý, Mức độ cảnh báo, Tỷ lệ vật liệu, Danh sách vật phẩm).
- `ui/passenger_tv_window.py`: Giao diện Màn hình TV công cộng thông báo hành khách.

### 4.2. Hai chế độ hiển thị: Đối chiếu (Demo) và Thực tế (Real)
- Chế độ Đối chiếu (2 khung bao): Vẽ đồng thời khung Nhãn mẫu (Ground Truth từ tập dữ liệu - đường nét đứt màu xanh lá) và khung Dự đoán của mô hình AI (đường nét liền màu đỏ/cam kèm độ tin cậy % và chỉ số trùng khớp IoU %). Chế độ này giúp chứng minh trực quan độ chính xác của mô hình khi báo cáo.
- Chế độ Thực tế (1 khung bao): Chỉ hiển thị kết quả dự đoán từ mô hình máy học, tối ưu cho nhân viên an ninh quan sát nhanh trong ca trực.

---

## 5. NỘI DUNG 4: MÀN HÌNH TV THÔNG BÁO HÀNH KHÁCH BÊN NGOÀI PHÒNG SOI CHIẾU
Để mô phỏng trọn vẹn quy trình nghiệp vụ tại sân bay:
- Mỗi kiện hành lý đi qua băng chuyền được gắn thông tin định danh từ thẻ hành lý (Họ và tên hành khách, Số hiệu chuyến bay, Hành trình, Mã thẻ hành lý).
- Khi phát hiện vật phẩm nguy hiểm hoặc khi nhân viên nhấn nút "Gửi lại", hệ thống tự động đẩy thông tin hành khách ra cửa sổ "Màn hình TV — Thông báo Kiểm tra Hành lý An ninh" đặt bên ngoài phòng soi chiếu.
- Màn hình TV hiển thị liên tục danh sách gồm: Giờ thông báo, Họ và tên hành khách, Chuyến bay, Hành trình, Mã thẻ hành lý và Nơi liên hệ ("Khu vực kiểm tra an ninh").
- Điểm đặc biệt về nghiệp vụ: Màn hình công cộng tuyệt đối không hiển thị tên vũ khí nhạy cảm (như "Súng", "Dao") để tránh gây hoang mang tại nhà ga, chỉ hiển thị thông tin mời hành khách quay lại Khu vực kiểm tra an ninh để phối hợp kiểm tra trực tiếp.

---

## Phần 3: Câu Lệnh (Prompt) Để Bạn Dán Vào Khung Chat Của NotebookLM

Sau khi tải tệp `.md` này lên làm nguồn trong NotebookLM, bạn hãy copy câu lệnh dưới đây gửi cho NotebookLM để tạo nội dung Slide:

```text
Dựa trên tài liệu nguồn về tiến độ Báo cáo lần 3 của đề tài SecureScan-AI, hãy thiết kế cho tôi dàn ý chi tiết gồm 10 Slide thuyết trình chuyên nghiệp (gồm: Tiêu đề từng Slide, các ý chính ngắn gọn dạng gạch đầu dòng để đưa lên Slide, và lời dẫn thuyết trình chi tiết cho người nói ở dưới mỗi Slide). 

Yêu cầu cấu trúc 10 Slide gồm:
- Slide 1: Trang bìa & Mục tiêu Báo cáo tiến độ lần 3.
- Slide 2: Bài toán & Hạn chế của việc chỉ dùng nhận diện khung bao thông thường.
- Slide 3: Cơ sở lý thuyết về Màu sắc vật liệu trong X-quang năng lượng kép (Hữu cơ - Cam, Vô cơ - Xanh lá, Kim loại nặng - Xanh đậm).
- Slide 4: Giải pháp tích hợp 6 Chế độ lọc màu vật liệu và Phân tích tỷ lệ chất liệu (Module material_analyzer).
- Slide 5: Kiến trúc phần mềm sau khi tái cấu trúc mô-đun hóa.
- Slide 6: Thiết kế giao diện hướng người dùng & 2 Chế độ hiển thị: Chế độ Đối chiếu (2 khung Ground Truth + AI) và Chế độ Thực tế (1 khung).
- Slide 7: Quy trình xử lý hành lý nghi vấn & Màn hình TV Thông báo Hành khách bên ngoài phòng soi chiếu.
- Slide 8: Thực nghiệm và so sánh các mô hình YOLOv8s, YOLOv9s, YOLO11s trên tập dữ liệu SIXray.
- Slide 9: Demo thực tế hệ thống (Các kịch bản kiểm thử).
- Slide 10: Kết luận Báo cáo lần 3 & Hướng phát triển tiếp theo.
```

