# HƯỚNG DẪN SỬ DỤNG ỨNG DỤNG SECURESCAN-AI
### (Hệ thống Hỗ trợ Phát hiện Vật phẩm cấm & Thông báo An ninh Sân bay)

---

## 1. Khởi động Ứng dụng

Mở Terminal / PowerShell tại thư mục dự án và gõ lệnh:
```bash
python main.py
```
Ứng dụng sẽ hiển thị **Cửa sổ Soi chiếu An ninh chính** (`ConveyorWindow`) với giao diện tiếng Việt hoàn toàn.

---

## 2. Các Khu vực Chức năng trên Màn hình Chính

### 2.1. Thanh Điều khiển Trên cùng (`ControlBar`)
* **`Chọn thư mục ảnh`**: Chọn thư mục ảnh X-quang cần kiểm tra (Mặc định đã nạp sẵn 831 ảnh test tại `sixray_test/test/images`).
* **`Bắt đầu quét`**: Bật băng chuyền tự động chạy lần lượt từng kiện hành lý qua máy soi.
* **`Tạm dừng` / `Lùi lại`**: Dừng băng chuyền khi cần soi kỹ một kiện, hoặc lùi lại kiện hành lý vừa đi qua.
* **`Chế độ xem`**:
  * **`Đối chiếu (2 khung)`**: Dành cho lúc demo / báo cáo. Hiển thị song song **khung nhãn mẫu Ground Truth** (nét đứt xanh lá) và **khung AI dự đoán** (nét liền đỏ/cam kèm % độ tin cậy và % độ khớp IoU).
  * **`Thực tế (1 khung)`**: Dành cho ca trực thực tế. Chỉ hiển thị khung bao do AI phát hiện.
* **`Mô hình`**: Hộp chọn chuyển đổi nhanh giữa 3 mô hình đã huấn luyện:
  * `Mô hình YOLOv8s`
  * `Mô hình YOLO11s`
  * `Mô hình YOLOv9s`
* **`Tốc độ`**: Chọn tốc độ băng chuyền `0.5x`, `1x`, hoặc `2x`.
* **`Màn hình TV (N)`**: Bật/tắt cửa sổ Màn hình TV công cộng đặt bên ngoài phòng soi chiếu (số hiển thị trong ngoặc là số lượng hành lý đang bị giữ lại).

---

### 2.2. Thanh Bộ lọc Màu Vật liệu X-quang (Phím tắt `1` - `6`)
Giúp nhân viên phân tích lớp vật chất theo công nghệ **X-quang Năng lượng kép (Dual-Energy)**:
* Phím **`1` - `Ảnh gốc`**: Trở về ảnh màu X-quang nguyên bản.
* Phím **`2` - `Chất hữu cơ (Cam)`**: Lọc mờ kim loại, chỉ giữ lại quần áo, thực phẩm, nhựa, chất nổ hữu cơ.
* Phím **`3` - `Hợp kim nhẹ (Xanh lá)`**: Làm nổi bật nhôm, thủy tinh, gốm sứ, linh kiện điện tử.
* Phím **`4` - `Kim loại nặng (Xanh đậm)`**: **Quan trọng nhất** — loại bỏ toàn bộ quần áo hữu cơ dày đặc bên ngoài, làm lộ rõ lưỡi dao, khẩu súng, kìm, kéo bằng sắt/thép.
* Phím **`5` - `Bản đồ mật độ`**: Chuyển sang phổ màu nhiệt (Jet) để phát hiện khối kim loại đặc hoặc vùng cản tia bất thường.
* Phím **`6` - `Làm rõ vùng tối`**: Tương đương nút **Hi-Pen** trên máy soi sân bay thực tế, dùng thuật toán CLAHE để nhìn xuyên qua các góc vali bị tối đen do đồ đạc xếp quá dày.

---

### 2.3. Cột Thông tin Nghiệp vụ Bên phải
1. **Thông tin thẻ hành lý**: Hiển thị họ tên hành khách, số hiệu chuyến bay, chặng bay và mã thẻ hành lý của kiện đang soi trên màn hình.
2. **Trạng thái kiểm tra**:
   * **🔴 Nguy hiểm (Báo động đỏ)**: Phát hiện vũ khí nghiêm trọng (Súng, Dao...). Hệ thống tự phát âm thanh cảnh báo và tự động dừng băng chuyền khẩn cấp.
   * **🟠 Cảnh báo (Màu vàng)**: Phát hiện công cụ nguy hiểm (Kéo, Kìm, Cờ lê...).
   * **🟢 An toàn (Màu xanh)**: Hành lý an toàn, cho phép qua cửa.
3. **Phân tích màu vật liệu**: Thanh màu quang phổ và biểu đồ % hiển thị tỷ lệ chính xác của 3 nhóm: *Chất hữu cơ (Cam)*, *Vô cơ/Hợp kim nhẹ (Xanh lá)* và *Kim loại nặng (Xanh đậm)* trong kiện hành lý.
4. **Vật phẩm phát hiện**: Danh sách thẻ chi tiết từng vật phẩm cấm (Tên tiếng Việt, % độ tin cậy và chất liệu của vật phẩm).
5. **Nút xử lý nghiệp vụ**:
   * **`Gửi lại`**: Giữ kiện hành lý lại để kiểm tra trực tiếp. Thông tin hành khách sẽ tự động xuất hiện ra **Màn hình TV bên ngoài**.
   * **`Cho qua`**: Xác nhận an toàn và tiếp tục cho băng chuyền chạy tiếp kiện kế tiếp.

---

## 3. Màn hình TV Thông báo Hành khách Bên ngoài (`PassengerTVWindow`)

* **Vị trí lắp đặt trong thực tế**: Treo bên ngoài phòng soi chiếu an ninh hoặc tại sảnh chờ nhà ga.
* **Chức năng**:
  * Khi nhân viên nhấn nút **`Gửi lại`** hoặc khi AI phát hiện vật cấm, danh sách trên màn hình TV sẽ tự động hiển thị liên tục:
    * Giờ thông báo
    * Họ và tên hành khách
    * Chuyến bay (VD: `VN214`, `VJ128`...)
    * Hành trình (VD: `TP.HCM -> Hà Nội`...)
    * Mã thẻ hành lý (VD: `VN-849490`...)
    * Nơi liên hệ: **Mời đến Khu vực kiểm tra an ninh**
* **Nguyên tắc an ninh**: Màn hình công cộng **tuyệt đối không hiển thị tên vũ khí nhạy cảm (Súng, Dao)** ra ngoài để tránh gây hoang mang trong nhà ga, chỉ thông báo định danh để mời hành khách quay lại khu vực an ninh phối hợp mở vali kiểm tra.

---

## 4. Bảng Phím tắt Nhanh khi Thuyết trình / Demo

| Phím bấm | Chức năng |
| :---: | :--- |
| **`Phím cách (Space)`** | Bắt đầu quét / Tạm dừng băng chuyền |
| **`1`** | Bật chế độ Ảnh gốc |
| **`2`** | Bật lọc Chất hữu cơ (Cam) |
| **`3`** | Bật lọc Hợp kim nhẹ / Vô cơ (Xanh lá) |
| **`4`** | Bật lọc Kim loại nặng (Xanh đậm - Xem Súng/Dao) |
| **`5`** | Bật Bản đồ mật độ tia X |
| **`6`** | Bật Làm rõ vùng tối (Hi-Pen) |

