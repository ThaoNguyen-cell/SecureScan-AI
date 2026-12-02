# CHƯƠNG 3: KẾT QUẢ ỨNG DỤNG VÀ THỰC NGHIỆM

## 3.1. ĐẶC TẢ YÊU CẦU PHẦN MỀM

### 3.1.1. Mô tả tổng quan hệ thống

Ứng dụng `SecureScan-AI` là phần mềm desktop chạy cục bộ trên hệ điều hành Windows, mô phỏng một trạm soi chiếu hành lý bằng tia X năng lượng kép 2D có tích hợp lõi học sâu hỗ trợ phát hiện vật phẩm cấm. Khác với các hệ thống tự động hóa hoàn toàn, ứng dụng được định vị theo nguyên tắc có con người trong vòng lặp: mô hình AI đảm nhiệm việc khoanh vùng nhanh vật thể nghi ngờ, phân cấp rủi ro sơ bộ và ghi nhận nhật ký, còn nhân viên an ninh soi chiếu giữ toàn quyền kiểm tra lại bằng các bộ lọc vật liệu và quyết định giữ hành lý hay cho qua.

Hệ thống tương tác với ba nhóm tác nhân chính gồm nhân viên soi chiếu, quản trị viên an ninh và hành khách. Tác nhân vận hành chính tại làn soi chiếu là nhân viên soi chiếu `TSO`. Nhân viên đăng nhập vào ca làm việc gắn với một mã làn cụ thể từ `T1-L01` đến `T2-L02`, nạp thư mục ảnh X-quang đầu vào, điều khiển băng chuyền mô phỏng, lựa chọn mô hình AI, sử dụng 6 chế độ lọc vật liệu để kiểm tra vùng nghi ngờ, thực hiện quyết định gửi lại kiểm tra thủ công hoặc cho qua, đồng thời tra cứu và cập nhật kết quả xử lý trong phạm vi các ca trực của chính mình.

Tác nhân thứ hai là quản trị viên an ninh `ADMIN`. Tài khoản quản trị kế thừa toàn bộ thao tác soi chiếu của nhân viên `TSO`, đồng thời có quyền giám sát toàn hệ thống trong cửa sổ lịch sử `HistoryDialog`, bao gồm xem nhật ký soi chiếu của tất cả nhân viên trên mọi làn, kiểm tra tính toàn vẹn `SHA-256` của tệp ảnh bằng chứng và xuất báo cáo `CSV` tổng hợp.

Tác nhân thứ ba là hành khách, đóng vai trò quan sát thụ động màn hình phụ `PassengerTVWindow` đặt bên ngoài khu vực soi chiếu. Hành khách chỉ nhìn thấy thông tin gọi kiểm tra tối thiểu gồm giờ thông báo, họ tên, số hiệu chuyến bay, hành trình, mã thẻ hành lý và nơi liên hệ khi nhân viên chủ động nhấn nút *Gửi lại*. Màn hình này không hiển thị ảnh X-quang hay nhãn vật phẩm nghi ngờ nhằm bảo vệ quyền riêng tư và quy trình nghiệp vụ.

Ở phiên bản hiện tại, ứng dụng mô phỏng nguồn ảnh đầu vào từ thư mục ảnh X-quang cục bộ thay vì kết nối trực tiếp cảm biến phần cứng máy soi vật lý, sinh thông tin thẻ hành lý và chuyến bay mô phỏng một cách xác định theo tên tệp ảnh thông qua hàm băm `MD5`, và sử dụng cơ sở dữ liệu quan hệ `SQLite` cục bộ tại trạm.

---

### 3.1.2. Yêu cầu cụ thể và quy tắc nghiệp vụ

Để đảm bảo tính nhất quán giữa lõi thuật toán AI, giao diện vận hành và tầng lưu trữ dữ liệu, hệ thống tuân thủ năm nhóm quy tắc nghiệp vụ cốt lõi về định dạng đầu vào, phân cấp cảnh báo, ngưỡng tin cậy, lưu trữ ảnh bằng chứng và phân quyền truy cập.

Về quy tắc định dạng đầu vào và chế độ hiển thị, hệ thống hỗ trợ đọc các định dạng ảnh phổ biến gồm `.jpg`, `.jpeg`, `.png`, `.bmp`, `.tif`, `.tiff` và `.webp` khai báo trong `ui/config.py`. Trên khung hiển thị `XRayCanvas`, phần mềm hỗ trợ song song hai chế độ quan sát. Chế độ *Đối chiếu* tự động đọc tệp nhãn mẫu chuẩn YOLO cùng tên trong thư mục `labels/` nếu tồn tại để vẽ khung mẫu nét đứt xanh kèm chỉ số trùng khớp `IoU` bên cạnh khung dự đoán của AI. Chế độ *Thực tế* chỉ hiển thị khung dự đoán của AI giống quy trình vận hành tại sân bay.

Về quy tắc phân cấp cảnh báo ba mức và nguyên tắc con người ra quyết định, mức ĐỎ áp dụng khi phát hiện `Gun` hoặc `Knife`. Lúc này hệ thống tự động dừng khẩn cấp băng chuyền, bật đèn báo đỏ, phát 3 tiếng bíp cảnh báo tần số `1200 Hz` kéo dài `180 ms` mỗi lần và đánh dấu khóa lưu dài hạn `is_retained = 1` trong cơ sở dữ liệu. Mức VÀNG áp dụng khi chỉ phát hiện các vật dụng nhóm `Pliers`, `Scissors` hoặc `Wrench` mà không có vật phẩm mức ĐỎ; hệ thống bật đèn vàng, phát 1 tiếng bíp `800 Hz` kéo dài `300 ms`, giữ hình ảnh theo tốc độ băng chuyền rồi tự động chuyển kiện tiếp theo, trong khi nhân viên vẫn có thể bấm tạm dừng hoặc phím `Space` bất kỳ lúc nào để soi kỹ hơn. Mức XANH ứng với trường hợp không có vật thể nào vượt ngưỡng tin cậy, hệ thống bật đèn xanh và tự động chạy tiếp băng chuyền. Theo nguyên tắc hỗ trợ con người, phần mềm không tự động đẩy thông tin hành lý ra màn hình `PassengerTVWindow` ngay cả khi gặp mức ĐỎ; kiện hành lý chỉ xuất hiện trên màn hình hành khách khi nhân viên chủ động bấm nút *Gửi lại*.

Về quy tắc áp dụng ngưỡng tin cậy hiệu chuẩn theo rủi ro, mỗi trong năm mô hình AI dùng trọng số huấn luyện kèm `5%` ảnh sạch được ánh xạ với chiến lược ngưỡng phù hợp nhất trong `PER_CLASS_THRESHOLDS`. Mô hình `RT-DETR-L` áp dụng bộ ngưỡng hiệu chuẩn theo lớp `PP1a` với `Gun = 0,34`, `Knife = 0,24`, `Pliers = 0,53`, `Scissors = 0,72` và `Wrench = 0,66`. Mô hình `YOLOv10x` áp dụng bộ ngưỡng hiệu chuẩn theo lớp `PP1b` với `Gun = 0,09`, `Knife = 0,11`, `Pliers = 0,71`, `Scissors = 0,67` và `Wrench = 0,70`. Ba mô hình `YOLO11s`, `YOLOv9s` và `YOLOv8s` giữ ngưỡng đồng nhất `0,35` để bảo toàn tỷ lệ báo động giả mức ĐỎ dưới `1%`, lý do định lượng sẽ được phân tích tại Mục `3.3.2.4`. Thanh trạng thái `InfoBar` luôn hiển thị rõ ký hiệu chế độ ngưỡng `Fβ` hoặc `0.35` bên cạnh tên mô hình đang chạy để nhân viên nắm rõ cấu hình hiện hành.

Về quy tắc lưu trữ ảnh bằng chứng không dùng `BLOB` và kiểm chứng toàn vẹn `SHA-256`, tệp ảnh X-quang không lưu trực tiếp dưới dạng nhị phân trong cơ sở dữ liệu `SQLite` nhằm tránh phình kích thước tệp `.db` và làm chậm truy vấn. Chỉ các kiện hành lý có mức cảnh báo ĐỎ, VÀNG hoặc kiện XANH được nhân viên chủ động bấm *Gửi lại* mới được sao lưu sang thư mục phân theo ngày `data/archive/YYYY-MM-DD/`; cơ sở dữ liệu chỉ lưu đường dẫn tương đối `image_path` cùng mã băm toàn vẹn `image_sha256` tính theo từng khối `64 KB`. Các kiện hành lý sạch mức XANH được cho qua chỉ lưu siêu dữ liệu trong bảng `scan_records` với `image_path` và `image_sha256` mang giá trị `NULL`. Khi mở lại bản ghi trong `HistoryDialog`, phần mềm tự động tính lại mã băm `SHA-256` của tệp ảnh trên ổ đĩa và đối chiếu trực tiếp với giá trị trong cơ sở dữ liệu để phát hiện mọi thay đổi trái phép.

Về quy tắc xác thực ca trực và phân quyền truy cập `RBAC`, trước khi vào màn hình chính, nhân viên bắt buộc đăng nhập qua `LoginDialog` và chọn làn soi chiếu. Mật khẩu được lưu dưới dạng băm `SHA-256` kèm chuỗi muối ngẫu nhiên 8 byte và so sánh theo thời gian hằng qua `hmac.compare_digest`. Mỗi lần đăng nhập hoặc đổi ca sẽ tự động đóng phiên cũ bằng mốc thời gian `ended_at` và mở một bản ghi phiên mới trong bảng `scan_sessions`. Tài khoản `TSO` chỉ truy vấn được lịch sử thuộc mã nhân viên của mình, còn tài khoản `ADMIN` xem và xuất được toàn bộ dữ liệu của mọi nhân viên.

---

### 3.1.3. Yêu cầu chức năng và đặc tả Use Case

Phạm vi chức năng của ứng dụng `SecureScan-AI` được khái quát qua Hình 3.1 gồm tám ca sử dụng trọng tâm từ `UC-01` đến `UC-08`, ánh xạ chi tiết sang mười yêu cầu chức năng từ `FR-01` đến `FR-10` tại Bảng 3.1, và đặc tả luồng tương tác đầy đủ tại Bảng 3.2.

![Hình 3.1: Sơ đồ Use Case tổng quát hệ thống SecureScan-AI](figures/Use Case.drawio.png)

**Hình 3.1:** Sơ đồ Use Case tổng quát của hệ thống `SecureScan-AI` gồm các ca sử dụng từ `UC-01` đến `UC-08`.

**Bảng 3.1:** Bảng đặc tả danh sách yêu cầu chức năng của hệ thống từ `FR-01` đến `FR-10`.

| Mã FR | Tên yêu cầu chức năng | Mô tả yêu cầu chi tiết | Tác nhân | Liên kết UC | Mức ưu tiên |
|:-:|:---|:---|:---:|:-:|:-:|
| `FR-01` | Xác thực ca trực và đổi ca nhanh | Xác thực tài khoản `TSO`/`ADMIN` bằng mật khẩu băm `SHA-256` kèm salt, chọn làn soi chiếu từ `T1-L01` đến `T2-L02`, mở phiên `scan_sessions` mới và cho phép đổi ca nhanh không cần tắt ứng dụng. | `TSO`, `ADMIN` | `UC-01` | Cao |
| `FR-02` | Nạp kho ảnh X-quang đầu vào | Tự động kiểm tra thư mục mặc định `sixray_test/test/images` hoặc `assets/images` và cho phép chọn thư mục bất kỳ chứa ảnh hợp lệ để đưa vào hàng đợi quét. | `TSO`, `ADMIN` | `UC-02` | Cao |
| `FR-03` | Mô phỏng và điều khiển băng chuyền | Cho phép chạy tiếp, lùi xem kiện trước, dừng hoặc chạy nhanh bằng phím `Space` và điều chỉnh ba mức tốc độ `0.5x`, `1x`, `2x`. | `TSO`, `ADMIN` | `UC-03` | Cao |
| `FR-04` | Chuyển đổi đa kiến trúc AI trực tiếp | Tích hợp cả 5 bộ trọng số Giai đoạn 3 gồm `YOLO11s`, `RT-DETR-L`, `YOLOv9s`, `YOLOv8s`, `YOLOv10x`; tự áp dụng ngưỡng $F_\beta$ hoặc `0,35` tương ứng và tự động suy luận lại ngay trên kiện ảnh đang hiển thị. | `TSO`, `ADMIN` | `UC-04` | Cao |
| `FR-05` | Phát hiện vật phẩm cấm và phân cấp cảnh báo | Chạy suy luận trên luồng nền `QThread`, vẽ khung bao kèm nhãn tiếng Việt và độ tin cậy, phân cấp ba mức `RED`, `YELLOW`, `GREEN`, phát tín hiệu âm thanh và tự động dừng khẩn cấp khi gặp mức `RED`. | `TSO`, `ADMIN` | `UC-05` | Cao |
| `FR-06` | Lọc màu vật liệu 6 chế độ và chế độ xem | Cho phép chuyển trực tiếp giữa 6 chế độ lọc gồm *Ảnh gốc*, *Chất hữu cơ*, *Hợp kim nhẹ*, *Kim loại nặng*, *Bản đồ mật độ*, *Làm rõ vùng tối* qua thanh công cụ hoặc phím `1`–`6`; chuyển chế độ xem *Đối chiếu* kèm `IoU` và *Thực tế*. | `TSO`, `ADMIN` | `UC-06` | Cao |
| `FR-07` | Hiển thị thông số vật liệu và thẻ hành lý | Tính và hiển thị tỷ lệ phần trăm hữu cơ, vô cơ, kim loại nặng trên `SpectrumBar`, chất liệu chủ đạo từng vật thể phát hiện và thông tin thẻ hành lý, chuyến bay đang soi. | `TSO`, `ADMIN` | `UC-05`, `UC-06` | Trung bình |
| `FR-08` | Giữ lại hành lý và đồng bộ `Passenger TV` | Cho phép nhân viên bấm *Gửi lại* để ghi quyết định `MANUAL_INSPECT` và đẩy thông tin hành khách ẩn ảnh X-quang sang cửa sổ `PassengerTVWindow`, hoặc bấm *Cho qua* để ghi `CLEARED` và tiếp tục băng chuyền. | `TSO`, `ADMIN`, `Passenger` | `UC-07` | Cao |
| `FR-09` | Tự động ghi nhận lịch sử và sao lưu bằng chứng | Tự động ghi bản ghi lượt quét vào `scan_records`, chi tiết vật thể vào `detections`, cập nhật thống kê `scan_sessions`; chỉ sao lưu tệp ảnh ra `data/archive/YYYY-MM-DD/` kèm mã `SHA-256` với ca `RED`, `YELLOW` hoặc ca bị giữ lại. | Hệ thống | `UC-05`, `UC-07` | Cao |
| `FR-10` | Tra cứu lịch sử, kiểm chứng toàn vẹn và xuất `CSV` | Cung cấp cửa sổ `HistoryDialog` cho phép lọc theo mức cảnh báo, tìm theo mã thẻ, chuyến bay hoặc tên tệp, xem lại ảnh đã vẽ khung bao, kiểm tra khớp `SHA-256`, cập nhật quyết định xử lý kèm ghi chú và xuất tệp `CSV` chuẩn `UTF-8 BOM` theo đúng quyền `TSO`/`ADMIN`. | `TSO`, `ADMIN` | `UC-08` | Cao |

**Bảng 3.2:** Đặc tả chi tiết tám Use Case trọng tâm của hệ thống `SecureScan-AI`.

| Mã UC | Thông số đặc tả | Nội dung chi tiết |
|:-:|:---|:---|
| **`UC-01`** | **Tên / Tác nhân** | **Đăng nhập ca trực & Đổi ca nhanh** — `TSO`, `ADMIN`. |
| | **Tiền điều kiện** | Cơ sở dữ liệu `securescan.db` đã được khởi tạo và có ít nhất một tài khoản đang hoạt động với `is_active = 1`. |
| | **Luồng chính** | Ứng dụng mở `LoginDialog` khi khởi động hoặc khi nhân viên nhấn *Đổi ca* trên `ControlBar`. Nhân viên nhập mã nhân viên, mật khẩu và chọn mã làn từ `T1-L01` đến `T2-L02`, nhấn *Đăng nhập*. Hệ thống gọi `db.authenticate()` đối chiếu `SHA-256` kèm salt. Nếu hợp lệ, hệ thống đóng phiên cũ nếu đang đổi ca, gọi `db.start_session()` tạo `session_id` mới, mở `ConveyorWindow` và hiển thị thông tin ca trên `InfoBar`. |
| | **Luồng ngoại lệ** | Sai mã nhân viên, sai mật khẩu hoặc tài khoản bị khóa: hiển thị thông báo lỗi màu đỏ tại hộp thoại, giữ nguyên trạng thái và đặt con trỏ về ô mật khẩu; nhấn *Hủy* lúc khởi động sẽ thoát ứng dụng an toàn. |
| | **Hậu điều kiện** | Một bản ghi phiên mới được lưu trong bảng `scan_sessions` với thời điểm `started_at`. |
| **`UC-02`** | **Tên / Tác nhân** | **Tải thư mục ảnh X-quang đầu vào** — `TSO`, `ADMIN`. |
| | **Tiền điều kiện** | Đã đăng nhập thành công vào `ConveyorWindow`; băng chuyền đang ở trạng thái dừng. |
| | **Luồng chính** | Nhân viên nhấn nút *Chọn thư mục* trên `ControlBar` hoặc hệ thống tự nạp thư mục mặc định khi mở. Nhân viên chọn thư mục chứa ảnh qua `QFileDialog`. Hệ thống lọc tệp theo `SUPPORTED_EXTS`, sắp xếp theo tên, đưa vào hàng đợi `_queue` và cập nhật tổng số ảnh trên `InfoBar`. |
| | **Luồng ngoại lệ** | Thư mục không chứa tệp ảnh hợp lệ: hiển thị hộp thoại thông báo `QMessageBox` và giữ nguyên hàng đợi cũ. |
| | **Hậu điều kiện** | Hàng đợi ảnh sẵn sàng để bắt đầu chạy băng chuyền. |
| **`UC-03`** | **Tên / Tác nhân** | **Điều khiển băng chuyền mô phỏng** — `TSO`, `ADMIN`. |
| | **Tiền điều kiện** | Hàng đợi ảnh đã có ít nhất một ảnh hợp lệ. |
| | **Luồng chính** | Nhân viên nhấn *Bắt đầu* hoặc phím `Space` để chạy tuần tự từng kiện ảnh qua `XRayCanvas` với hiệu ứng tia quét. Nhân viên có thể đổi tốc độ `0.5x`, `1x`, `2x` trực tiếp, nhấn *Tạm dừng* để quan sát hoặc nhấn *Lùi lại* để quay về kiện ảnh trước đó. |
| | **Luồng ngoại lệ** | Nhấn *Bắt đầu* khi chưa chọn thư mục ảnh: hệ thống thông báo nhắc chọn thư mục trước. |
| | **Hậu điều kiện** | Mỗi kiện ảnh chạy qua sẽ tự động kích hoạt `UC-05`. |
| **`UC-04`** | **Tên / Tác nhân** | **Chuyển đổi mô hình AI trực tiếp & Tự suy luận lại** — `TSO`, `ADMIN`. |
| | **Tiền điều kiện** | Các tệp trọng số `.pt` tồn tại tại thư mục `models/ex1..5_*/best.pt`. |
| | **Luồng chính** | Nhân viên chọn một trong 5 mô hình trên hộp chọn *Mô hình* ở `ControlBar`. `ConveyorWindow` gọi `engine.load_model()` tự phân biệt `YOLO` hoặc `RTDETR` và gọi `engine.set_class_thresholds()` theo `PER_CLASS_THRESHOLDS`. `InfoBar` cập nhật tên mô hình kèm nhãn `Fβ` hoặc `0.35`. Nếu màn hình đang hiển thị một kiện ảnh, hệ thống tự động suy luận lại kiện ảnh đó bằng mô hình mới, cập nhật khung bao, bảng đèn, danh sách vật phẩm và ghi nhận lượt quét mới vào cơ sở dữ liệu. |
| | **Luồng ngoại lệ** | Thiếu tệp trọng số `.pt`: hiển thị cảnh báo `QMessageBox.warning`; nếu thiếu thư viện `ultralytics`, `DetectionEngine` phát tín hiệu lỗi và chuyển sang chế độ mô phỏng an toàn. |
| | **Hậu điều kiện** | Mô hình mới cùng bộ ngưỡng tương ứng được áp dụng ngay cho các lượt quét tiếp theo. |
| **`UC-05`** | **Tên / Tác nhân** | **Phát hiện vật cấm, Phân cấp cảnh báo & Ghi nhận CSDL** — Hệ thống, kích hoạt từ `UC-03` và `UC-04`. |
| | **Tiền điều kiện** | Ảnh đầu vào đọc được qua `OpenCV` và `DetectionEngine` sẵn sàng. |
| | **Luồng chính** | Hệ thống sinh thông tin thẻ hành lý, hiển thị trên `BaggageTagPanel` và khởi chạy tia quét trên `XRayCanvas`. Luồng nền `SingleInferenceWorker` chạy `engine.infer()` để suy luận AI, lọc ngưỡng theo lớp và phân tích vật liệu cho toàn kiện cùng từng khung bao. Khi tia quét hoàn tất và nhận `ScanResult`, giao diện vẽ khung bao, cập nhật đèn cảnh báo, thông số vật liệu, danh sách vật phẩm và phát âm thanh. Hệ thống gọi `db.save_scan()` ghi vào `scan_records`, `detections`, cập nhật `scan_sessions`; nếu mức `RED` hoặc `YELLOW`, ảnh được sao lưu vào `data/archive/YYYY-MM-DD/` kèm mã `SHA-256`. Nếu mức `RED`, băng chuyền tự động dừng khẩn cấp; ngược lại hẹn giờ chuyển kiện kế tiếp. |
| | **Luồng ngoại lệ** | Lỗi đọc tệp ảnh hoặc lỗi ngoại lệ suy luận: phát tín hiệu `error_occurred`, trả về `ScanResult` rỗng ở mức `GREEN` để không làm treo giao diện. |
| | **Hậu điều kiện** | Kết quả hiển thị trực quan và bản ghi lượt quét `scan_id` được lưu vào `securescan.db`. |
| **`UC-06`** | **Tên / Tác nhân** | **Lọc màu vật liệu 6 chế độ & Đối chiếu ảnh X-quang** — `TSO`, `ADMIN`. |
| | **Tiền điều kiện** | Đang có ảnh X-quang hiển thị trên `XRayCanvas`. |
| | **Luồng chính** | Nhân viên nhấn một trong 6 nút trên `MaterialFilterBar` hoặc bấm phím tắt `1`–`6`. `XRayCanvas` gọi `MaterialAnalyzer.apply_filter()` và vẽ lại ảnh ngay tại vị trí quét hiện tại mà không cần suy luận lại AI. Nhân viên có thể chuyển qua lại giữa chế độ xem *Đối chiếu* vẽ thêm khung nhãn chuẩn nét đứt xanh kèm `IoU` và chế độ *Thực tế*. |
| | **Luồng ngoại lệ** | Chưa có ảnh nạp trên `XRayCanvas`: lưu trạng thái bộ lọc để áp dụng ngay cho kiện ảnh kế tiếp. |
| | **Hậu điều kiện** | Ảnh hiển thị theo chế độ lọc đã chọn giúp nhân viên phân tách rõ vùng hữu cơ, hợp kim nhẹ, kim loại nặng hoặc vùng tối chồng lấp. |
| **`UC-07`** | **Tên / Tác nhân** | **Giữ lại hành lý & Đồng bộ `Passenger TV`** — `TSO`, `ADMIN`, `Passenger`. |
| | **Tiền điều kiện** | Đã hoàn tất suy luận ít nhất một kiện hành lý. |
| | **Luồng chính** | Nhân viên mở cửa sổ phụ bằng nút *Màn hình TV*. Nếu phát hiện nghi vấn, nhân viên nhấn *Gửi lại*: hệ thống đẩy `HeldBaggageItem` lên đầu bảng `PassengerTVWindow`, cập nhật số lượng trên nút *Màn hình TV*, đảm bảo ảnh đã sao lưu với `is_retained = 1`, ghi quyết định `MANUAL_INSPECT` vào `operator_decisions` và cho băng chuyền chạy tiếp. Nếu xác nhận an toàn, nhân viên nhấn *Cho qua* để ghi quyết định `CLEARED` và tiếp tục băng chuyền. |
| | **Luồng ngoại lệ** | Kiện hành lý cùng `bag_tag` đã tồn tại trên bảng TV: hệ thống cập nhật lại giờ gọi và đưa lên đầu danh sách, tránh trùng dòng. |
| | **Hậu điều kiện** | Màn hình hành khách cập nhật thông tin không lộ ảnh X-quang và quyết định của nhân viên được lưu vết trong `operator_decisions`. |
| **`UC-08`** | **Tên / Tác nhân** | **Tra cứu lịch sử, Kiểm tra `SHA-256`, Cập nhật xử lý & Xuất `CSV`** — `TSO`, `ADMIN`. |
| | **Tiền điều kiện** | Nhân viên đã đăng nhập vào hệ thống. |
| | **Luồng chính** | Nhân viên nhấn nút *Lịch sử* trên `ControlBar`; băng chuyền tự tạm dừng và `HistoryDialog` mở ra với phạm vi dữ liệu theo vai trò `TSO` hoặc `ADMIN`. Nhân viên lọc theo mức độ hoặc tìm kiếm theo mã thẻ, chuyến bay, tên tệp, mã nhân viên. Khi chọn một dòng, phần mềm đọc ảnh lưu trữ, vẽ lại khung bao từ `detections` và tính lại `SHA-256` đối chiếu với cơ sở dữ liệu. Nhân viên có thể chọn quyết định xử lý cuối, nhập ghi chú và nhấn *Lưu quyết định xử lý*, hoặc nhấn *Xuất CSV* lưu danh sách đang lọc theo chuẩn `UTF-8 BOM`. |
| | **Luồng ngoại lệ** | Bản ghi mức `GREEN` không có ảnh lưu trữ: khung xem trước hiển thị giải thích chính sách chỉ lưu siêu dữ liệu; tệp ảnh bị sửa hoặc xóa ngoài ứng dụng: hiển thị cảnh báo màu đỏ không khớp `SHA-256`. |
| | **Hậu điều kiện** | Dữ liệu kiểm toán được cập nhật đầy đủ hoặc xuất tệp báo cáo thành công. |

---

### 3.1.4. Yêu cầu phi chức năng

Các yêu cầu chất lượng vận hành `NFR` được xác định cụ thể theo bối cảnh triển khai phần mềm desktop trên Windows, gồm năm nhóm tiêu chí từ `NFR-01` đến `NFR-05`.

Về `NFR-01` liên quan đến hiệu năng suy luận đơn luồng `batch=1` và tính phản hồi giao diện, vòng lặp vẽ băng chuyền `30 ms` mỗi nhịp không được giật hoặc treo khi mô hình AI đang tính toán; mọi lượt suy luận phải chạy bất đồng bộ trên luồng nền `QThread` qua `SingleInferenceWorker`. Trên máy trạm có GPU tầm trung như `Tesla T4`, độ trễ trung bình cần đạt không quá `50 ms/ảnh` với nhóm mô hình lớn và không quá `25 ms/ảnh` với nhóm mô hình nhẹ. Trên máy trạm chỉ có CPU đa nhân, nhóm mô hình nhẹ cần đạt không quá `100 ms/ảnh`, tương đương ít nhất `10 FPS`. Thao tác ghi nhật ký `SQLite` cần giữ dưới `5 ms` mỗi lượt để không ảnh hưởng nhịp băng chuyền.

Về `NFR-02` liên quan đến toàn vẹn dữ liệu và độ tin cậy, mọi kết nối cơ sở dữ liệu đều bật `PRAGMA foreign_keys = ON` và chế độ ghi nhật ký `WAL` với thời gian chờ khóa `10` giây, kết hợp đầy đủ ràng buộc `CHECK` miền giá trị ở mức lược đồ `schema.sql`. Mọi tệp ảnh bằng chứng lưu trữ phải có mã băm `SHA-256` đối chứng được khi xem lại lịch sử, đồng thời ứng dụng không bị văng khi thiếu tệp trọng số hoặc gặp ảnh hỏng nhờ cơ chế bắt ngoại lệ và dự phòng mô phỏng.

Về `NFR-03` liên quan đến bảo mật và riêng tư tối thiểu, mật khẩu nhân viên không lưu dạng văn bản thuần mà chỉ lưu mã băm `SHA-256` kèm chuỗi muối ngẫu nhiên và kiểm chứng bằng `hmac.compare_digest`. Phân quyền `RBAC` giữa `TSO` và `ADMIN` được cưỡng chế ngay ở mức câu truy vấn SQL, còn màn hình công cộng `PassengerTVWindow` không hiển thị ảnh X-quang, không hiển thị tên vật phẩm cấm và không có nút tương tác cho người ngoài.

Về `NFR-04` liên quan đến tính khả dụng, giao diện sử dụng tiếng Việt rõ ràng, màu sắc tương phản cao theo mã chuẩn an ninh Đỏ, Vàng, Xanh, hỗ trợ tự co giãn trên màn hình độ phân giải cao và cố định kích thước chữ theo pixel. Hệ thống cung cấp phím tắt thao tác nhanh gồm các phím số `1` đến `6` để chuyển trực tiếp giữa 6 bộ lọc vật liệu và phím `Space` để chạy hoặc dừng băng chuyền.

Về `NFR-05` liên quan đến khả năng tương thích và bảo trì, ứng dụng chạy ổn định trên Windows 10 và Windows 11 với Python `3.10+`, xử lý được lỗi thứ tự nạp thư viện động giữa `PyTorch` và `PyQt5`. Kiến trúc tách module rõ ràng giữa giao diện, suy luận AI, xử lý ảnh, cơ sở dữ liệu và cấu hình giúp thay thế trọng số `.pt` mới hoặc điều chỉnh bảng `PER_CLASS_THRESHOLDS` trong `ui/config.py` mà không phải sửa mã nguồn giao diện.

---

## 3.2. THIẾT KẾ HỆ THỐNG VÀ THUẬT TOÁN

### 3.2.1. Kiến trúc ứng dụng

Ứng dụng `SecureScan-AI` được thiết kế theo kiến trúc phân lớp ba tầng nhằm tách biệt rõ ràng giữa giao diện người dùng `PyQt5`, khối xử lý nghiệp vụ và trí tuệ nhân tạo, cùng tầng lưu trữ tệp và cơ sở dữ liệu (Hình 3.2).

Tầng thứ nhất là Tầng Trình diễn xây dựng trên `PyQt5`, chịu trách nhiệm hiển thị và tiếp nhận thao tác từ nhân viên soi chiếu cũng như xuất tín hiệu sang màn hình phụ. Tầng này bao gồm hộp thoại đăng nhập `LoginDialog`, cửa sổ soi chiếu chính `ConveyorWindow` tích hợp các thành phần con `ControlBar`, `MaterialFilterBar`, `XRayCanvas`, `BaggageTagPanel`, `AlertLevelWidget`, `MaterialTelemetryPanel`, `ItemsPanel`, `InfoBar`, cửa sổ tra cứu lịch sử `HistoryDialog` và cửa sổ công cộng tách rời `PassengerTVWindow`.

Tầng thứ hai là Tầng Nghiệp vụ và Xử lý lõi, không phụ thuộc trực tiếp vào bố cục giao diện, gồm bốn thành phần chính. Lớp `SingleInferenceWorker` kế thừa `QThread` điều phối suy luận bất đồng bộ để tránh chặn luồng giao diện chính. Lớp `DetectionEngine` đóng vai trò bao bọc thống nhất cho cả hai họ kiến trúc `YOLO` và `RT-DETR`, thực thi lọc ngưỡng tin cậy riêng theo lớp và tính mức cảnh báo tổng. Lớp `MaterialAnalyzer` thực hiện phân tích phổ màu `HSV`, ước lượng $Z_{\text{eff}}$ và áp dụng 6 bộ lọc trực quan hóa ảnh X-quang. Lớp `DatabaseManager` quản lý xác thực mật khẩu, mở và đóng phiên, ghi giao dịch vào các bảng nghiệp vụ, sao lưu tệp ảnh kèm mã `SHA-256`, truy vấn phân quyền và xuất báo cáo `CSV`.

Tầng thứ ba là Tầng Lưu trữ và Mô hình, quản lý tệp cơ sở dữ liệu quan hệ cục bộ `data/securescan.db` khởi tạo từ `data/schema.sql`, kho ảnh bằng chứng phân thư mục theo ngày `data/archive/YYYY-MM-DD/`, năm tệp trọng số học sâu Giai đoạn 3 tại `models/ex1..5_*/best.pt` và thư mục ảnh X-quang đầu vào.

![Hình 3.2: Sơ đồ kiến trúc phân lớp ba tầng ứng dụng SecureScan-AI](figures/Kiến trúc 3 tầng.drawio.png)

**Hình 3.2:** Sơ đồ kiến trúc phân lớp ba tầng của ứng dụng desktop `SecureScan-AI`.

---

### 3.2.2. Thiết kế dữ liệu và Cơ sở dữ liệu

#### 3.2.2.1. Thiết kế dữ liệu huấn luyện và kiểm thử

Để đánh giá đồng thời độ nhạy phát hiện vật phẩm cấm và tỷ lệ báo động giả trên hành lý sạch, dữ liệu thực nghiệm của đề tài kết hợp hai nguồn có cùng phân phối hình ảnh: bộ dữ liệu có nhãn 5 lớp `Sixray-4` phân phối qua Roboflow và bộ `2.000` ảnh hành lý sạch `sixray_negative` trích lọc, chuẩn hóa từ gói âm tính gốc `raw/SIXray/10.zip` dung lượng `1,84 GB` thuộc bộ `OpenDataLab/SIXray` [1].

Quy trình chuẩn hóa tập ảnh hành lý sạch đồng nhất phân phối với `Sixray-4` được thực hiện qua ba bước. Trước hết, hệ thống lọc duy nhất các tệp mang tiền tố `N*.jpg`, là những ảnh hành lý sạch đã xác nhận không chứa vật phẩm cấm trong `SIXray` gốc. Tiếp theo, từng ảnh được phóng hoặc thu giữ nguyên tỷ lệ khung hình sao cho cạnh dài nhất bằng `640` pixel bằng phép nội suy `cv2.INTER_AREA` khi thu nhỏ và `cv2.INTER_LINEAR` khi phóng to, sau đó nén lại dưới định dạng `.jpg` với tham số `JPEG_QUALITY = 85` để khớp dung lượng trung vị khoảng `49 KB/ảnh` với `Sixray-4`. Bước này hạn chế nguy cơ mô hình phân biệt hai nguồn ảnh dựa trên sự khác biệt độ phân giải hay mức nén. Cuối cùng, hệ thống tạo tệp nhãn `.txt` rỗng tương ứng cho từng ảnh sạch và xáo trộn ngẫu nhiên với hạt giống cố định `seed = 42` để chia không giao nhau thành hai tập độc lập.

Trong hai tập sạch đó, tập `test_negative` gồm `1.500` ảnh được khóa cố định dành riêng cho việc đo tỷ lệ báo động giả ở Giai đoạn 2, 3 và 4, tuyệt đối không tham gia huấn luyện hay hiệu chuẩn ngưỡng. Tập `train_val_pool` gồm `500` ảnh đóng vai trò nguồn dự phòng phục vụ Giai đoạn 3 và Giai đoạn 4: Giai đoạn 3 trích `290` ảnh đầu tiên tương đương `5%` của `5.819` ảnh huấn luyện và `85` ảnh tương đương `5%` của `1.662` ảnh kiểm định; Giai đoạn 4 lấy riêng `210` ảnh còn lại từ chỉ số `290` trở đi, hoàn toàn tách biệt với `290` ảnh huấn luyện và `1.500` ảnh kiểm thử sạch, ghép cùng `1.662` ảnh kiểm định tạo thành Tập Hiệu chuẩn gồm `1.872` ảnh cho thuật toán tìm ngưỡng $F_\beta$. Cấu trúc và quy mô toàn bộ dữ liệu thực nghiệm được tổng hợp tại Bảng 3.3.

**Bảng 3.3:** Tổng hợp cấu trúc, quy mô và phân bố các tập dữ liệu sử dụng trong bốn giai đoạn thực nghiệm.

| Tập dữ liệu | Nguồn gốc | Số ảnh | Tổng số đối tượng | Phân bố đối tượng theo 5 lớp (`Gun` / `Knife` / `Pliers` / `Scissors` / `Wrench`) | Vai trò trong thực nghiệm |
|:---|:---|:-:|:-:|:-:|:---|
| `Sixray-4 Train` | Roboflow `SIXray` | `5.819` | — | 5 lớp có nhãn, gần như `0` ảnh sạch | Huấn luyện Giai đoạn 1–2 ở mốc `0%` ảnh sạch |
| `Sixray-4 Val` | Roboflow `SIXray` | `1.662` | `3.176` | `888` / `442` / `1.110` / `206` / `530` | Dò `lr0`, chọn `best.pt`, hiệu chuẩn ngưỡng $F_\beta$ |
| `Sixray-4 Test` | Roboflow `SIXray` | `831` | `1.593` | `474` / `169` / `524` / `120` / `306` | Đánh giá độc lập Giai đoạn 2–4 & đo độ trễ `batch=1` |
| `train_val_pool` `0:290` | `OpenDataLab/SIXray` | `290` | `0` | `0` / `0` / `0` / `0` / `0` | Bổ sung `5%` ảnh sạch vào tập huấn luyện Giai đoạn 3 |
| `train_val_pool` `290:375` | `OpenDataLab/SIXray` | `85` | `0` | `0` / `0` / `0` / `0` / `0` | Bổ sung `5%` ảnh sạch vào tập kiểm định Giai đoạn 3 |
| `train_val_pool` `290:500` | `OpenDataLab/SIXray` | `210` | `0` | `0` / `0` / `0` / `0` / `0` | Ghép cùng `Val` làm Tập Hiệu chuẩn $F_\beta$ Giai đoạn 4 |
| `test_negative` | `OpenDataLab/SIXray` | `1.500` | `0` | `0` / `0` / `0` / `0` / `0` | Đo `FPR` tổng, `FPR` ĐỎ & `Prec 1:100` độc lập |

Số liệu phân bố cho thấy sự mất cân bằng nội tại rõ rệt giữa năm lớp: trên cả tập kiểm định và tập kiểm thử, hai lớp `Pliers` chiếm `32,89%` và `Gun` chiếm `29,76%` số đối tượng kiểm thử, trong khi lớp nguy hiểm cao `Knife` chỉ chiếm `10,61%` với `169` đối tượng trên `111` ảnh kiểm thử và lớp dễ gây báo động giả `Scissors` chỉ chiếm `7,53%` với `120` đối tượng. Đây là nguyên nhân trực tiếp khiến lớp `Knife` nhạy cảm hơn trước sự suy giảm tỷ lệ phát hiện khi chuyển từ tập kiểm định sang tập kiểm thử.

---

#### 3.2.2.2. Thiết kế Cơ sở dữ liệu quan hệ SQLite

Để đáp ứng yêu cầu lưu vết vận hành, phân quyền ca trực và vòng phản hồi có con người xác nhận trên ứng dụng desktop chạy độc lập không cần máy chủ ngoài, hệ thống sử dụng cơ sở dữ liệu quan hệ nhúng `SQLite 3` tại `SecureScan-AI/data/securescan.db`, chuẩn hóa tới dạng chuẩn ba `3NF` gồm năm bảng liên kết bằng khóa ngoại (Hình 3.3). Lược đồ sử dụng ba kiểu dữ liệu cơ bản của `SQLite` gồm `INTEGER`, `TEXT` và `REAL`, trong đó mốc thời gian lưu chuỗi chuẩn `ISO-8601`, cờ logic lưu `0` hoặc `1`, và tệp ảnh được lưu tách biệt ngoài ổ đĩa kèm đường dẫn `image_path` cùng mã băm `image_sha256`.

![Hình 3.3: Sơ đồ Thực thể – Liên kết cơ sở dữ liệu SQLite năm bảng](figures/CSDL SQLite ERD.drawio.png)

**Hình 3.3:** Sơ đồ Thực thể – Liên kết `ERD` của cơ sở dữ liệu quan hệ `SQLite` gồm năm bảng trong ứng dụng `SecureScan-AI`.

Chi tiết vai trò nghiệp vụ, khóa chính, khóa ngoại, ràng buộc miền giá trị và tám chỉ mục tối ưu truy vấn của năm bảng trong `SecureScan-AI/data/schema.sql` được tổng hợp tại Bảng 3.4.

**Bảng 3.4:** Chi tiết lược đồ năm bảng, khóa ngoại, ràng buộc toàn vẹn và chỉ mục tối ưu trong `SecureScan-AI/data/schema.sql`.

| Tên bảng | Vai trò nghiệp vụ | Khóa chính & Khóa ngoại | Ràng buộc toàn vẹn `CHECK` chính | Chỉ mục tối ưu truy vấn |
|:---|:---|:---|:---|:---|
| `operators` | Quản lý danh sách nhân viên soi chiếu và phân quyền `TSO`/`ADMIN`, tự khởi tạo 3 tài khoản mẫu `tso01`, `tso02`, `admin` nếu bảng trống. | `PK`: `operator_id` | `role IN ('TSO', 'ADMIN')`; `is_active IN (0, 1)`. | Khóa chính `operator_id` tự lập chỉ mục tra cứu xác thực. |
| `scan_sessions` | Lưu thông tin từng ca trực theo làn và tổng hợp nhanh số kiện quét `total_bags`, `red_count`, `yellow_count`. | `PK`: `session_id`; `FK`: `operator_id → operators` (`ON DELETE RESTRICT`, `ON UPDATE CASCADE`). | `total_bags >= 0`, `red_count >= 0`, `yellow_count >= 0`. | `idx_sessions_operator_started(operator_id, started_at DESC)` |
| `scan_records` | Nhật ký cốt lõi của mỗi lượt soi chiếu, gắn thông số vật liệu, độ trễ suy luận và tham chiếu tệp ảnh lưu trữ kèm mã `SHA-256`. | `PK`: `scan_id`; `FK`: `session_id → scan_sessions` (`ON DELETE CASCADE`). | `overall_level IN ('GREEN','YELLOW','RED')`; `inference_ms >= 0`; `organic/inorganic/metal_pct ∈ [0, 100]`; `density_level` thuộc 4 mức chuẩn; `is_retained IN (0, 1)`. | `idx_records_session_time`, `idx_records_level_time`, `idx_records_bag_tag` |
| `detections` | Tách riêng từng khung bao AI dự đoán theo quan hệ `1–N` với `scan_records` để tái hiện chính xác khung màu và độ tin cậy khi mở lại lịch sử. | `PK`: `det_id`; `FK`: `scan_id → scan_records` (`ON DELETE CASCADE`). | `alert_level IN ('YELLOW', 'RED')`; `confidence ∈ [0.0, 1.0]`; `x1 >= 0`, `y1 >= 0`, `x2 >= x1`, `y2 >= y1`. | `idx_detections_scan_id`, `idx_detections_class_level` |
| `operator_decisions` | Ghi nhận chuỗi quyết định xác nhận của con người theo dòng thời gian mà không ghi đè lịch sử cũ. | `PK`: `decision_id`; `FK`: `scan_id → scan_records` (`ON DELETE CASCADE`), `operator_id → operators` (`ON DELETE RESTRICT`). | `action IN ('CLEARED', 'MANUAL_INSPECT', 'CONFISCATED', 'FALSE_ALARM')`. | `idx_decisions_scan_id`, `idx_decisions_action_time` |

Về chính sách sao lưu và bảo toàn bằng chứng, khi `overall_level` là `RED` hoặc `YELLOW`, phương thức `_archive_image` sao chép tệp ảnh sang `data/archive/YYYY-MM-DD/` kèm tính mã `SHA-256`, riêng ca `RED` tự động bật `is_retained = 1`. Nếu một kiện hành lý ban đầu ở mức `GREEN` không lưu ảnh nhưng nhân viên nghi ngờ qua mắt thường hoặc bộ lọc vật liệu rồi bấm *Gửi lại*, phương thức `ensure_image_archived` tự động sao lưu bổ sung tệp ảnh, tính `image_sha256` và khóa `is_retained = 1` trước khi ghi quyết định `MANUAL_INSPECT`. Về mặt thiết kế quan niệm, hai bảng `detections` và `operator_decisions` mang bản chất thực thể yếu vì phụ thuộc tồn tại vào `scan_records`; khi triển khai vật lý trên `SQLite`, nhóm dùng khóa đại diện tự tăng kết hợp `ON DELETE CASCADE` thay cho khóa chính phức hợp để đơn giản hóa thao tác truy vấn từ giao diện `PyQt5`.

---

### 3.2.3. Thiết kế chi tiết Thuật toán và Phần mềm

#### 3.2.3.1. Thiết kế quy trình thực nghiệm 4 giai đoạn đồng bộ

Khác với cách huấn luyện đơn lẻ một mô hình ở cấu hình mặc định, phần thực nghiệm AI của đề tài được tổ chức theo quy trình đối chứng bốn giai đoạn. Toàn bộ thí nghiệm giữ cố định các siêu tham số nền gồm `100` epoch, kích thước lô `batch = 16`, độ phân giải `640` pixel, khởi tạo tiền huấn luyện từ MS COCO, độ chính xác hỗn hợp `amp = True`, hạt giống `seed = 0`, trọng số mất mát `box = 7,5`, `cls = 0,5`, `dfl = 1,5`, cùng các phép tăng cường dữ liệu gồm `mosaic = 1,0` tắt ở `10` epoch cuối, lật ngang `0,5`, dịch chuyển `0,1`, co giãn `0,5` và biến đổi màu `HSV` ở mức `0,015`, `0,7` và `0,4`.

Ở Giai đoạn 1 về dò học suất ngắn hạn và khảo sát độ phân giải, mô hình `YOLOv8s` được giữ làm mốc chuẩn theo cấu hình tự động của Ultralytics là `AdamW` với `lr0 = 0,001111` và `warmup_bias_lr = 0,0`. Với bốn kiến trúc mới gồm `YOLO11s`, `YOLOv9s`, `RT-DETR-L` và `YOLOv10x`, nhóm áp dụng giao thức `Pilot Probe` trong 12 epoch trên `Sixray-4`, khóa `warmup_bias_lr = 0,0` và bật lịch giảm cô-sin `cos_lr = True` nhằm loại trừ hiện tượng sốc học suất khi dùng `AdamW` với mức `lr0 = 0,01` vốn thiết kế cho `SGD`. Học suất cho `val/cls_loss` tại epoch 1 thấp nhất và `mAP@50-95` tại epoch 12 cao nhất được chọn để huấn luyện đủ 100 epoch, tương ứng `0,0005` cho `YOLO11s`, `0,0007` cho `YOLOv9s`, `0,0002` cho `RT-DETR-L` và `0,0005` cho `YOLOv10x`. Nhóm đồng thời thực hiện thí nghiệm phụ với `YOLO11s` ở độ phân giải `1024` pixel nhằm kiểm chứng xem việc phóng nội suy ảnh đầu vào gấp `2,56` lần diện tích điểm ảnh có cải thiện khả năng phát hiện lưỡi dao mỏng trên ảnh JPEG hay không.

Ở Giai đoạn 2 về đối chuẩn độc lập trên tập kiểm thử và đo hiệu năng triển khai, toàn bộ sáu phiên bản mô hình được đánh giá trên `831` ảnh `Sixray-4 Test` chứa `1.593` đối tượng chưa từng tham gia huấn luyện hay chọn trọng số. Độ trễ suy luận đơn luồng tại `batch = 1` và ngưỡng `0,35` được đo trên đủ `831` ảnh thật nạp sẵn vào RAM ở hai môi trường đối chứng là GPU đám mây `Tesla T4` với `20` bước làm nóng cùng đồng bộ CUDA trước và sau mỗi khung hình, và CPU cục bộ Intel 20 luồng với `10` bước làm nóng cùng `10` giây hạ nhiệt giữa các mô hình. Đồng thời, năm mô hình chính được đo tỷ lệ báo động giả tổng, báo động giả mức ĐỎ và độ chính xác quy đổi `1:10`, `1:100` trên `1.500` ảnh sạch `test_negative` tại bốn ngưỡng cố định `0,25`, `0,35`, `0,50` và `0,65`.

Ở Giai đoạn 3 về thí nghiệm đối chứng bổ sung `5%` ảnh sạch, nhóm ghép cố định `290` ảnh sạch vào tập huấn luyện và `85` ảnh sạch vào tập kiểm định, giữ nguyên các siêu tham số của Giai đoạn 1–2 và huấn luyện lại cả năm kiến trúc trong 100 epoch. Các mô hình được đối chiếu trực tiếp giữa hai điều kiện không dùng ảnh sạch và có `5%` ảnh sạch trên cùng `831` ảnh kiểm thử và `1.500` ảnh sạch `test_negative`. Riêng tệp trọng số `RT-DETR-L` sau huấn luyện được loại bỏ trạng thái bộ tối ưu theo thao tác lưu trọng số suy luận chuẩn của Ultralytics để giảm dung lượng tệp từ `314,08 MB` xuống `63,17 MB` mà không thay đổi kết quả suy luận.

Ở Giai đoạn 4 về hiệu chuẩn ngưỡng tin cậy theo rủi ro bằng $F_\beta$-score, mô hình không được huấn luyện lại mà chạy suy luận ở ngưỡng thấp `0,05` trên Tập Hiệu chuẩn gồm `1.662` ảnh kiểm định và `210` ảnh sạch rời rạc. Khung bao dự đoán được đối khớp với nhãn chuẩn theo $\text{IoU} \ge 0,50$ rồi quét lưới ngưỡng từ `0,05` đến `0,95` bước `0,01` độc lập cho từng lớp theo hai cấu hình bất đối xứng rủi ro. Cấu hình `PP1a` dùng $F_2$ cho nhóm ĐỎ và $F_1$ cho nhóm VÀNG nhằm ưu tiên tối đa giảm bỏ sót súng và dao trong khi cân bằng nhóm dụng cụ. Cấu hình `PP1b` dùng $F_2$ cho nhóm ĐỎ và $F_{0.5}$ cho nhóm VÀNG nhằm siết mạnh ngưỡng nhóm dụng cụ `Pliers`, `Scissors`, `Wrench` để giảm sâu báo động giả. Bộ năm ngưỡng tối ưu tìm được trên tập Hiệu chuẩn chỉ được đánh giá kiểm chứng duy nhất một lần trên `831` ảnh kiểm thử cùng `1.500` ảnh sạch, sau đó tích hợp có chọn lọc vào ứng dụng `SecureScan-AI`.

---

#### 3.2.3.2. Sơ đồ lớp và Sơ đồ hoạt động

Các lớp chính và mối quan hệ phụ thuộc trong mã nguồn `SecureScan-AI` được mô hình hóa ở Hình 3.4. Luồng vận hành từ lúc nhân viên đăng nhập, chọn mô hình AI, suy luận trên luồng nền `QThread`, phân cấp cảnh báo, lưu cơ sở dữ liệu `SQLite` kèm mã `SHA-256` đến bước xác nhận quyết định và đồng bộ `Passenger TV` được biểu diễn bằng sơ đồ hoạt động ba làn tại Hình 3.5.

![Hình 3.4: Sơ đồ lớp các thành phần lõi SecureScan-AI](figures/Sơ đồ Lớp.drawio.png)

**Hình 3.4:** Sơ đồ lớp của các thành phần chính trong ứng dụng `SecureScan-AI`.

![Hình 3.5: Sơ đồ Hoạt động luồng soi chiếu hành lý và xác nhận Human-in-the-loop](figures/activity.png)

**Hình 3.5:** Sơ đồ Hoạt động ba làn mô tả luồng soi chiếu một kiện hành lý, lưu cơ sở dữ liệu `SQLite` và xác nhận quyết định của nhân viên.

---

#### 3.2.3.3. Thiết kế DetectionEngine và cơ chế ngưỡng tin cậy theo lớp

Lớp `DetectionEngine` trong tệp `ui/detection_engine.py` đóng vai trò cầu nối trừu tượng hóa giữa năm kiến trúc học sâu khác nhau và giao diện `PyQt5`. Về cơ chế nạp đa kiến trúc, phương thức `load_model` tự động phân nhánh khởi tạo `ultralytics.RTDETR` nếu đường dẫn chứa chuỗi `rtdetr` và khởi tạo `ultralytics.YOLO` đối với bốn kiến trúc CNN còn lại gồm `YOLOv8s`, `YOLOv9s`, `YOLOv10x` và `YOLO11s`. Nếu thiếu thư viện hoặc tệp trọng số, lõi suy luận tự chuyển sang chế độ mô phỏng an toàn thay vì làm treo ứng dụng.

Do hàm gọi suy luận của `Ultralytics` chỉ nhận một giá trị ngưỡng vô hướng `conf`, phương thức `_real_inference` triển khai cơ chế lọc ngưỡng hai bước để hỗ trợ `PER_CLASS_THRESHOLDS`. Ở bước một, hệ thống lấy giá trị nhỏ nhất trong từ điển ngưỡng các lớp làm `query_conf` khi chế độ ngưỡng riêng được bật, hoặc lấy `0,35` khi dùng ngưỡng đồng nhất, rồi truyền vào `self.model()` với `iou = 0,45`. Ở bước hai, hệ thống duyệt từng khung bao trả về, đối chiếu độ tin cậy với ngưỡng riêng của lớp tương ứng và loại bỏ mọi dự đoán thấp hơn ngưỡng đó.

Trong cấu hình triển khai thực tế tại `ui/config.py`, `RT-DETR-L` dùng bộ ngưỡng `PP1a` gồm `Gun = 0,34`, `Knife = 0,24`, `Pliers = 0,53`, `Scissors = 0,72` và `Wrench = 0,66`; `YOLOv10x` dùng bộ ngưỡng `PP1b` gồm `Gun = 0,09`, `Knife = 0,11`, `Pliers = 0,71`, `Scissors = 0,67` và `Wrench = 0,70`; còn ba mô hình `YOLO11s`, `YOLOv9s` và `YOLOv8s` giữ ngưỡng đồng nhất `0,35`. Sau khi lọc xong danh sách khung bao, phương thức `_compute_overall_level` tổng hợp mức cảnh báo của toàn kiện hành lý theo thứ tự ưu tiên nghiêm trọng cao nhất từ `RED` đến `YELLOW` rồi `GREEN`.

---

#### 3.2.3.4. Thiết kế MaterialAnalyzer với sáu chế độ lọc màu và ước lượng mật độ

Lớp `MaterialAnalyzer` trong tệp `ui/material_analyzer.py` mô phỏng nhóm công cụ lọc vật liệu trên các máy soi chiếu thương mại dựa trên mã hóa màu ảnh X-quang năng lượng kép. Trước hết, phương thức `_create_material_masks` loại bỏ nền trắng sáng không chứa hành lý bằng mặt nạ tiền cảnh `fg_mask = ~((V > 232) & (S < 28))` trong không gian màu `HSV`. Từ vùng tiền cảnh đó, kim loại nặng `metal_mask` được xác định bởi hợp của vùng cản quang tối `V < 90` và dải màu xanh lam đậm đến tím `H ∈ [62, 164], S ≥ 22, V ≥ 40` cùng vùng lục đậm tối `H ∈ [34, 62), S ≥ 110, V < 145`. Vật liệu hữu cơ `organic_mask` tương ứng dải màu cam đến nâu vàng `H ∈ [0, 28] ∪ [165, 179], S ≥ 28, V ≥ 50`, còn vật liệu vô cơ và hợp kim nhẹ `inorganic_mask` tương ứng dải xanh lá sáng `H ∈ [29, 61], S ≥ 22, V ≥ 45`, cả hai đều loại trừ vùng kim loại nặng. Các điểm ảnh trung tính màu xám còn lại được phân bổ theo mức độ tối: `V < 115` quy về kim loại, `115 ≤ V < 175` quy về vô cơ và `V ≥ 175` quy về hữu cơ.

Từ tỷ lệ phần trăm ba nhóm vật liệu là $P_{\text{org}}$, $P_{\text{inorg}}$ và $P_{\text{metal}}$, phương thức `analyze_region` ước lượng số nguyên tử hiệu dụng trung bình có trọng số theo biểu thức (3.1):

$$\hat{Z}_{\text{eff}} = \frac{7,5 \cdot P_{\text{org}} + 13,5 \cdot P_{\text{inorg}} + 26,5 \cdot P_{\text{metal}}}{100}$$

Kết hợp với cường độ xám trung bình trên vùng tiền cảnh, hệ thống quy đổi độ suy hao tia X thành bốn mức cản quang là *THẤP*, *TRUNG BÌNH*, *CAO* và *RẤT CAO*, phục vụ hiển thị trên giao diện và lưu vào cột `density_level` của bảng `scan_records`.

Phương thức `apply_filter` cung cấp sáu chế độ lọc trực quan gắn với phím tắt từ `1` đến `6`. Chế độ 1 `original` giữ nguyên ảnh X-quang gốc. Chế độ 2 `organic_strip` tăng độ bão hòa vùng hữu cơ lên `1,35` lần và làm mờ phần còn lại về nền xám nhạt. Chế độ 3 `inorganic_strip` tăng độ bão hòa vùng hợp kim nhẹ lên `1,4` lần với cơ chế làm mờ nền tương tự. Chế độ 4 `metal_strip` tô ánh xanh lam tại `H = 112` cho các vùng kim loại quá tối có `V < 85`, tăng bão hòa thêm `80` và nâng sáng thêm `35` nhằm làm nổi hình dáng súng hoặc dao. Chế độ 5 `zeff_heatmap` đảo cường độ xám, cân bằng cục bộ bằng `CLAHE` với `clipLimit = 2,5` trên lưới `8×8` và ánh xạ sang bảng màu nhiệt `COLORMAP_JET`. Chế độ 6 `high_pen` chuyển ảnh sang không gian `CIELAB`, áp hiệu chỉnh `Gamma = 0,72` trên kênh sáng $L$ để kéo chi tiết vùng tối, chạy `CLAHE` với `clipLimit = 3,2`, chuyển ngược về `BGR` và tăng sắc nét cạnh bằng bộ lọc làm nét với hệ số `1,35` và làm mờ Gauss bán kính `2,0`.

Cần lưu ý khách quan rằng do ảnh đầu vào của tập `Sixray-4` là ảnh màu giả lập 8-bit đã nén JPEG thay vì cặp tín hiệu thô 16-bit năng lượng cao và thấp trực tiếp từ đầu dò máy soi, các chỉ số tỷ lệ vật liệu và $\hat{Z}_{\text{eff}}$ của `MaterialAnalyzer` chỉ mang tính ước lượng trực quan hỗ trợ mắt thường, không thay thế phép đo vật lý chuẩn công nghiệp.

---

#### 3.2.3.5. Thiết kế giao diện và xử lý kỹ thuật trên môi trường Windows

Giao diện `SecureScan-AI` được thiết kế theo tông sáng tối giản để giảm mỏi mắt cho nhân viên soi chiếu khi vận hành kéo dài. Cửa sổ chính `ConveyorWindow` có kích thước mặc định `1380×820` pixel và tối thiểu `1120×680` pixel, gồm thanh điều khiển trên cùng `ControlBar` cao `48` pixel, thanh sáu bộ lọc `MaterialFilterBar` cao `40` pixel, khu vực trung tâm chia hai phần giữa khung ảnh băng chuyền `XRayCanvas` cuộn theo chu kỳ `30 ms` với tốc độ tia quét `8` pixel mỗi nhịp và cột thông tin bên phải rộng cố định `330` pixel chứa thẻ hành lý, đèn cảnh báo, thông số vật liệu, danh sách vật phẩm cùng hai nút *Gửi lại* và *Cho qua*. Dưới cùng là thanh trạng thái `InfoBar` cao `32` pixel tự động rút gọn tên tệp vượt quá `24` ký tự kèm chú thích đầy đủ khi di chuột để tránh tràn bố cục.

Ba cửa sổ nghiệp vụ phụ trợ được tối ưu theo đúng chức năng riêng. Hộp thoại đăng nhập `LoginDialog` kích thước `420×415` pixel theo phong cách phẳng hiện đại với các ô nhập cao `38` pixel và nút hiện ẩn mật khẩu tích hợp trong khung. Cửa sổ lịch sử `HistoryDialog` kích thước `1200×700` pixel bố trí hai cột gồm bảng lịch sử tám cột bên trái và vùng xem lại ảnh bằng chứng, trạng thái kiểm tra `SHA-256` cùng biểu mẫu cập nhật quyết định rộng `380` pixel bên phải. Cửa sổ phụ hành khách `PassengerTVWindow` kích thước `1080×580` pixel dùng nền tối `#0F172A` tương phản cao giống bảng điện tử sân bay, có đồng hồ thời gian thực, chỉ hiển thị sáu cột thông tin hành khách cần thiết và loại bỏ toàn bộ nút tương tác.

Trong quá trình triển khai trên Windows, nhóm xử lý ba vấn đề kỹ thuật đặc thù. Thứ nhất, để khắc phục lỗi xung đột thư viện động `WinError 1114` ở tệp `c10.dll` khi nạp `PyQt5` trước `PyTorch`, ứng dụng bắt buộc nạp `torch` ngay đầu tệp khởi chạy `main.py` và `ui/conveyor_window.py` trước khi nạp bất kỳ module `PyQt5` nào. Thứ hai, để tránh lỗi `PermissionError` khi thư viện `Ultralytics` dò ngược thư mục `.git` trên Windows có phân quyền chặt, phương thức `load_model` tạm thời bọc `pathlib.Path.exists` trong khối `try...finally` nhằm bỏ qua đường dẫn chứa `.git` rồi khôi phục lại ngay sau khi nạp xong trọng số. Thứ ba, ứng dụng bật cờ tương thích màn hình độ phân giải cao, cố định kích thước chữ theo pixel qua `px_font` và phát âm thanh `winsound.Beep` trong một luồng nền riêng nhằm tránh làm khựng vòng vẽ băng chuyền.

---

## 3.3. KIỂM THỬ VÀ ĐÁNH GIÁ THỰC NGHIỆM

### 3.3.1. Kế hoạch và kịch bản kiểm thử

Công tác kiểm thử và đánh giá được triển khai theo hai mảng song song nhằm kiểm chứng đồng thời độ tin cậy của phần mềm, cơ sở dữ liệu và chất lượng định lượng của lõi AI.

Đối với ứng dụng `SecureScan-AI` và cơ sở dữ liệu `SQLite`, bộ `12` kịch bản kiểm thử từ `TC-01` đến `TC-12` bao phủ ba nhóm hạng mục. Nhóm kiểm thử lược đồ và toàn vẹn cơ sở dữ liệu kiểm tra đủ năm bảng, tám chỉ mục, cưỡng chế khóa ngoại `PRAGMA foreign_keys = ON`, chặn dữ liệu sai miền giá trị bằng ràng buộc `CHECK` như độ tin cậy lớn hơn `1,0`, tọa độ `x2 < x1` hoặc vai trò không hợp lệ, đồng thời kiểm tra xóa dây chuyền `ON DELETE CASCADE`. Nhóm kiểm thử nạp đa mô hình xác minh cả năm tệp trọng số Giai đoạn 3 nạp thành công ở chế độ thật, tự áp đúng bảng ngưỡng `PER_CLASS_THRESHOLDS` và tự suy luận lại khi đổi mô hình trên ảnh đang dừng. Nhóm kiểm thử luồng nghiệp vụ kiểm tra đăng nhập và đổi ca phân quyền `TSO` so với `ADMIN`, sáu bộ lọc vật liệu, phân cấp cảnh báo ba mức kèm âm thanh, đồng bộ ẩn ảnh trên `PassengerTVWindow`, phát hiện sai lệch `SHA-256` khi tệp ảnh bị chỉnh sửa và xuất tệp `CSV` hiển thị đúng tiếng Việt trên Excel.

Đối với lõi AI xuyên suốt bốn giai đoạn trên cả năm kiến trúc, toàn bộ đánh giá độ chính xác cuối được chạy trên tập `Sixray-4 Test` độc lập gồm `831` ảnh và `1.593` đối tượng. Mọi đánh giá báo động giả tổng, báo động giả mức ĐỎ và độ chính xác quy đổi `1:100` được chạy trên `1.500` ảnh hành lý sạch `test_negative` tách biệt hoàn toàn với tập huấn luyện và tập hiệu chuẩn. Mọi phép đo tốc độ triển khai được thực hiện đồng nhất ở chế độ `batch = 1`, ngưỡng `0,35`, ảnh nạp sẵn vào RAM trên đủ `831` ảnh thật ở cả `Tesla T4 GPU` và `CPU Intel 20 luồng`. Bước hiệu chuẩn ngưỡng $F_\beta$ ở Giai đoạn 4 chỉ sử dụng Tập Hiệu chuẩn gồm `1.662` ảnh kiểm định và `210` ảnh sạch tách riêng, không sử dụng tập kiểm thử trong bước tìm ngưỡng.

---

### 3.3.2. Kết quả thực nghiệm AI và Phân tích

#### 3.3.2.1. Giai đoạn 1 – Tối ưu học suất bằng Pilot Probe 12 epoch

Trong các thử nghiệm khởi đầu, khi chuyển bộ tối ưu sang `AdamW` nhưng vẫn giữ học suất mặc định của `SGD` là `lr0 = 0,01` cùng `warmup_bias_lr = 0,1`, hai mô hình `YOLO11s` và `YOLOv9s` gặp hiện tượng sốc học suất ở những epoch đầu, làm giảm mạnh độ chính xác với `mAP@50-95` trên tập kiểm định chỉ đạt `60,86%` và `64,13%`. Áp dụng giao thức `Pilot Probe` trong 12 epoch với `warmup_bias_lr = 0,0` và `cos_lr = True` cho cả bốn kiến trúc mới giúp xác định nhanh học suất phù hợp trước khi huấn luyện toàn phần 100 epoch (Bảng 3.5).

**Bảng 3.5:** Kết quả dò học suất ngắn hạn trong 12 epoch và mức cải thiện sau khi tinh chỉnh 100 epoch trên tập kiểm định `Val`.

| Kiến trúc | Không gian dò thử 12 epoch | `ep1 val/cls_loss` | `mAP@0.5` @ ep12 (%) | `mAP@0.5:0.95` @ ep12 (%) | Cấu hình chọn cho 100 epoch | Cải thiện so với `lr0=0,01` trên `Val` |
|:---|:---|:-:|:-:|:-:|:---|:---|
| **`YOLOv8s`** | `optimizer='auto'` | — | — | — | `AdamW, lr0 = 0,001111` | Mốc chuẩn `mAP@50-95 = 67,97%` |
| **`YOLO11s`** | `AdamW`: `0,0005` / `0,0008` / `0,0012` | **1,6519** / 1,7678 / 1,8907 | **87,20** / 85,96 / 83,18 | **57,74** / 56,38 / 52,41 | **`AdamW, lr0 = 0,0005`** | `mAP@50-95`: `60,86 → 68,78%` (**+7,92**); `Knife R`: `73,76 → 85,29%` (**+11,53**) |
| **`YOLOv9s`** | `SGD 0,01` / `AdamW 0,001` / `AdamW 0,0007` | 1,9074 / 1,6731 / **1,5810** | 85,89 / 85,51 / **87,23** | 56,94 / 56,47 / **58,36** | **`AdamW, lr0 = 0,0007`** | `mAP@50-95`: `64,13 → 69,39%` (**+5,26**); `Knife R`: `76,05 → 82,35%` (**+6,30**) |
| **`RT-DETR-L`** | `AdamW`: `0,0001` / `0,0002` | 1,0386 / **0,8260** | 91,40 / **93,17** | 63,10 / **67,27** | **`AdamW, lr0 = 0,0002`** | Áp dụng trực tiếp từ đầu `mAP@50-95 = 74,22%` |
| **`YOLOv10x`** | `AdamW`: `0,0005` / `0,0010` | **1,9028** / 2,8238 | **90,19** / 86,75 | **61,55** / 56,44 | **`AdamW, lr0 = 0,0005`** | Áp dụng trực tiếp từ đầu `mAP@50-95 = 71,73%` |

Kết quả cho thấy việc điều chỉnh đúng học suất `AdamW` trong khoảng `2×10⁻⁴` đến `7×10⁻⁴` giúp tăng thêm `5,26` đến `7,92` điểm phần trăm `mAP@50-95` mà không cần thay đổi kiến trúc mạng. Khoảng học suất tối ưu này cũng đồng thuận độc lập với cấu hình thực nghiệm của Cani và cộng sự năm 2026 [5], vốn sử dụng `AdamW` với `lr = 0,000714` cho cả `YOLOv8` và `RT-DETR` trên `SIXray`.

---

#### 3.3.2.2. Giai đoạn 2 – Đối chuẩn 5 kiến trúc trên tập Test và Hiệu năng batch=1

Toàn bộ năm kiến trúc chính cùng phiên bản khảo sát phụ `YOLO11s` ở độ phân giải `1024` được đánh giá trên tập `Sixray-4 Test` độc lập gồm `831` ảnh và `1.593` đối tượng. Kết quả độ chính xác tổng thể và tỷ lệ phát hiện chi tiết năm lớp trình bày tại Bảng 3.6, còn hiệu năng độ trễ đơn luồng `batch=1` trên `Tesla T4 GPU` và `CPU Intel 20 luồng` trình bày tại Bảng 3.7 và Bảng 3.8.

**Bảng 3.6:** Kết quả đối chuẩn sáu phiên bản mô hình trên tập `Sixray-4 Test` độc lập gồm `831` ảnh và `1.593` đối tượng.

| Mô hình | `imgsz` | Test P (%) | Test R (%) | Test `mAP@0.5` (%) | Test `mAP@50-95` (%) | Chênh `Val → Test` (`mAP@50-95`) | `Gun` R (%) | **`Knife` R (%)** | `Pliers` R (%) | `Scissors` R (%) | `Wrench` R (%) |
|:---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `YOLOv8s` | 640 | 95,49 | 87,10 | 92,66 | 68,41 | +0,44 | 96,41 | 76,95 | 88,74 | 88,76 | 84,64 |
| `YOLO11s Refined` | 640 | 93,72 | 88,33 | 92,80 | 69,07 | +0,29 | 96,56 | 80,73 | 90,21 | 89,17 | 84,97 |
| `YOLO11s 1024` | 1024 | 94,45 | 87,94 | 93,03 | 70,36 | -0,58 | 96,41 | 78,70 | 91,78 | 87,16 | 85,67 |
| `YOLOv9s Refined` | 640 | 92,28 | 86,72 | 92,83 | 69,39 | 0,00 | 96,77 | 75,15 | 89,89 | 87,50 | 84,31 |
| **`RT-DETR-L`** | 640 | **97,08** | **91,76** | **95,61** | **75,31** | +1,09 | **97,07** | **86,45** | **92,18** | **94,17** | 88,95 |
| `YOLOv10x` | 640 | 94,20 | 89,87 | 93,56 | 71,99 | +0,26 | 97,05 | 82,16 | 90,84 | 88,80 | **90,53** |

Phân tích Bảng 3.6 ghi nhận ba nhận xét chính. Trước hết, không xảy ra hiện tượng quá khớp toàn cục vì ở cả năm mô hình độ phân giải `640`, chỉ số `mAP@50-95` trên tập kiểm thử duy trì ngang bằng hoặc cao hơn nhẹ từ `0,00` đến `+1,09` điểm phần trăm so với tập kiểm định. Tiếp theo, ở cùng phân khúc dung lượng khoảng `32` triệu tham số, kiến trúc lai Transformer `RT-DETR-L` đạt `Test mAP@50-95 = 75,31%` và `Knife Recall = 86,45%`, cao hơn `YOLOv10x` ở mức `71,99%` và `82,16%` lần lượt `+3,32` và `+4,29` điểm phần trăm, cho thấy lợi thế của cơ chế tự chú ý toàn cục khi xử lý lưỡi dao mỏng bị che khuất một phần. Cuối cùng, trong khi lớp `Gun` đạt tỷ lệ phát hiện trên `96,4%` ở mọi mô hình, lớp `Knife` giảm từ `3,81` đến `7,27` điểm phần trăm khi chuyển từ tập kiểm định sang tập kiểm thử. Thí nghiệm phụ phóng độ phân giải `YOLO11s` lên `1024` giúp khung bao khít hơn với `mAP@50-95` tăng `+1,29` điểm phần trăm trên tập kiểm thử, nhưng `Knife Recall` lại giảm từ `80,73%` xuống `78,70%` trong khi thời gian suy luận chậm hơn gần hai lần. Điều này cho thấy phép nội suy phóng to ảnh nguồn đã nén JPEG `640` pixel không khôi phục được chi tiết cạnh vật lý của lưỡi dao mỏng, nên nhóm giữ `imgsz = 640` cho các giai đoạn sau.

**Bảng 3.7:** Độ trễ suy luận đơn luồng tại `batch=1`, `conf=0,35` trên `Tesla T4 GPU` đo trên đủ `831` ảnh thật.

| Mô hình | `imgsz` | Tham số (M) | Dung lượng (MB) | Suy luận lõi (ms) | `Mean ± Std` (ms) | `P50` (ms) | `IQR` (ms) | `P95` (ms) | `P99` (ms) | `FPS` `Mean` / `P50` |
|:---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **`YOLO11s Refined`** | 640 | 9,43 | 18,27 | **9,95** | **12,30 ± 2,35** | 11,46 | **2,59** | **17,35** | **19,94** | **81,30** / 87,30 |
| `YOLOv8s` | 640 | 11,14 | 21,46 | 13,09 | 16,63 ± 13,18 | **11,33** | 4,15 | 46,07 | 69,43 | 60,14 / **88,25** |
| `YOLOv9s Refined` | 640 | **7,29** | **14,51** | 18,03 | 20,39 ± 6,17 | 18,08 | 4,60 | 29,65 | 42,91 | 49,05 / 55,31 |
| `YOLO11s 1024` | 1024 | 9,43 | 18,31 | 18,18 | 22,79 ± 3,32 | 22,99 | 4,20 | 27,76 | 29,92 | 43,87 / 43,49 |
| **`RT-DETR-L`** | 640 | 32,82 | 63,17 | 41,55 | **44,31 ± 2,60** | **43,52** | **2,81** | **50,25** | **52,62** | **22,57** / **22,98** |
| `YOLOv10x` | 640 | 31,66 | 61,12 | 44,92 | 47,58 ± 7,27 | 47,26 | 9,03 | 58,22 | 59,84 | 21,02 / 21,16 |

**Bảng 3.8:** Độ trễ suy luận đơn luồng tại `batch=1`, `conf=0,35` trên `CPU Intel 20 luồng` đo trên đủ `831` ảnh thật.

| Mô hình | `imgsz` | Suy luận lõi (ms) | `Mean ± Std` (ms) | `P50` (ms) | `IQR` (ms) | `P95` (ms) | `P99` (ms) | `FPS` `Mean` / `P50` |
|:---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **`YOLOv9s Refined`** | 640 | **80,53** | **82,52 ± 13,38** | 82,41 | **20,45** | **102,08** | **113,10** | **12,12** / 12,13 |
| `YOLOv8s` | 640 | 80,98 | 83,11 ± 30,22 | **76,01** | 22,64 | 156,94 | 194,71 | 12,03 / **13,16** |
| `YOLO11s Refined` | 640 | 83,47 | 85,75 ± 30,25 | 76,19 | 28,58 | 149,52 | 180,45 | 11,66 / 13,12 |
| `YOLO11s 1024` | 1024 | 170,50 | 175,80 ± 35,25 | 174,06 | 54,87 | 232,30 | 255,55 | 5,69 / 5,75 |
| **`RT-DETR-L`** | 640 | 370,20 | **373,07 ± 16,75** | **371,21** | **18,28** | **404,56** | **422,35** | **2,68** / **2,69** |
| `YOLOv10x` | 640 | 394,84 | 397,32 ± 72,46 | 399,25 | 111,77 | 505,32 | 517,13 | 2,52 / 2,50 |

Đối chiếu hiệu năng triển khai trên Bảng 3.7 và Bảng 3.8 cho thấy sự phân hóa rõ theo phần cứng. Trên `Tesla T4 GPU`, `YOLO11s` nhanh và ổn định nhất với độ trễ trung bình `12,30 ± 2,35 ms`, tương đương `81,3 FPS` và `P99 = 19,94 ms`. Ở phân khúc mô hình lớn, `RT-DETR-L` vừa nhanh hơn vừa ổn định hơn đáng kể so với `YOLOv10x`, đạt `44,31 ± 2,60 ms`, khoảng tứ phân vị `2,81 ms` và `22,6 FPS` so với `47,58 ± 7,27 ms` và `IQR = 9,03 ms` của `YOLOv10x`. Trên máy trạm chỉ có `CPU`, nhóm mô hình nhẹ gồm `YOLOv9s`, `YOLOv8s` và `YOLO11s` đạt `11,7` đến `12,1 FPS`, tương đương khoảng `83 ms/ảnh`, đáp ứng tốt nhịp băng chuyền soi chiếu tĩnh từ `1` đến `3` giây mỗi kiện; trong đó `YOLOv9s` có độ trễ đuôi ổn định nhất với `P95 = 102,08 ms`. Hai mô hình lớn mất khoảng `373` đến `397 ms/ảnh` trên `CPU`, vẫn chạy được ở chế độ từng kiện nhờ luồng nền `SingleInferenceWorker`, nhưng `RT-DETR-L` có độ lệch chuẩn thấp hơn nhiều ở mức `16,75 ms` so với `72,46 ms` của `YOLOv10x`.

---

#### 3.3.2.3. Giai đoạn 3 – Đối chứng huấn luyện với 5% ảnh sạch

Thí nghiệm Giai đoạn 3 đối chứng trực tiếp hai cách chuẩn bị dữ liệu trên cả năm kiến trúc: huấn luyện trên tập dương tính gốc `Sixray-4` và huấn luyện khi ghép thêm `5%` ảnh hành lý sạch gồm `290` ảnh vào tập huấn luyện cùng `85` ảnh vào tập kiểm định, giữ nguyên 100 epoch và các siêu tham số đã chọn. Khi kiểm thử trên `1.500` ảnh hành lý sạch `test_negative` tại ngưỡng `0,35`, cấu hình gốc ghi nhận tỷ lệ báo động giả tổng từ `5,20%` đến `8,53%`, tương ứng `78` đến `128` kiện hành lý sạch bị báo nhầm; báo động giả mức ĐỎ dao động từ `0,87%` đến `1,80%`, khiến độ chính xác quy đổi ở tỷ lệ `1:100` đạt `9,71%` đến `14,74%`. Kết quả đối chiếu giữa hai cấu hình dữ liệu được tổng hợp tại Bảng 3.9 và minh họa trên Hình 3.6.

**Bảng 3.9:** Đối chứng hiệu năng giữa cấu hình `0%` ảnh sạch và cấu hình bổ sung `5%` ảnh sạch trên `831` ảnh `Test` cùng `1.500` ảnh sạch `test_negative` tại ngưỡng `0,35`.

| Mô hình | Test P (%) | Test R (%) | `Knife` R (%) | `mAP@50-95` (%) | **`FPR` tổng @0,35 (%)** | **`FPR` ĐỎ @0,35 (%)** | **`Prec 1:100` @0,35 (%)** | Lớp báo nhầm #1 |
|:---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `YOLOv8s` | 95,49 → 95,24 | 87,10 → 85,89 | 76,95 → **78,11** | 68,41 → 68,42 | 7,00 → **4,27** | 1,53 → **0,67** | 11,07 → **16,76** | `Scissors` |
| `YOLO11s Refined` | 93,72 → **95,74** | 88,33 → 86,49 | 80,73 → 78,11* | 69,07 → 68,94 | 6,80 → **4,33** | 1,13 → **0,67** | 11,50 → **16,64** | `Scissors` |
| `YOLOv9s Refined` | 92,28 → **94,92** | 86,72 → **88,55** | 75,15 → **80,40** | 69,39 → **70,25** | 6,93 → **4,67** | 1,80 → **0,93** | 11,12 → **15,95** | `Scissors` |
| **`RT-DETR-L`** | 97,08 → **98,06** | 91,76 → **91,18** | 86,45 → **86,98** | 75,31 → **75,14** | 8,53 → **4,27** | 0,87 → **0,40** | 9,71 → **17,61** | `Scissors` |
| `YOLOv10x` | 94,20 → **95,62** | 89,87 → 89,28 | 82,16 → 79,88 | 71,99 → 71,50 | 5,20 → **3,27** | 0,87 → **0,47** | 14,74 → **21,46** | `Scissors` |

Cần làm rõ hai điểm đo đạc ở Bảng 3.9. Thứ nhất, các cột `Test R` và `Knife R` trong bảng xuất mặc định của Ultralytics được đo tại ngưỡng cực đại `F1` riêng của từng mô hình thay vì cố định tại `0,35`, nên phép đánh giá đồng nhất đúng ở ngưỡng `0,35` được tách riêng tại Bảng 3.10; ở đó vẫn ghi nhận sự đánh đổi thực tế khi thêm ảnh sạch làm giảm nhẹ `Knife Recall` ở một số mô hình như `YOLO11s` và `YOLOv10x`. Thứ hai, với `YOLOv9s` bản `+5%`, lần chạy trên `NVIDIA A100` đạt `mAP@50-95 = 70,25%`, chênh `0,77` điểm phần trăm so với một lần chạy độc lập trên `Tesla T4`; do mỗi cấu hình chỉ chạy một hạt giống, các chênh lệch dưới `1` điểm phần trăm giữa ba mô hình YOLO nhẹ cần được nhìn nhận thận trọng.

![Hình 3.6: So sánh FPR tổng và FPR mức ĐỎ giữa hai cấu hình 0% và +5% ảnh sạch](figures/fig3_7_stage3_fpr.png)

**Hình 3.6:** So sánh tỷ lệ báo động giả tổng và báo động giả mức ĐỎ giữa cấu hình `0%` và cấu hình `+5%` ảnh sạch trên `1.500` ảnh hành lý sạch tại `conf = 0,35`.

Kết quả đối chứng cho thấy việc đưa `5%` ảnh hành lý sạch vào tập huấn luyện có ảnh hưởng đồng nhất trên cả năm kiến trúc: tỷ lệ báo động giả tổng nằm ở mức `3,27%` đến `4,67%`, còn báo động giả mức ĐỎ ở mức `0,40%` đến `0,93%`, dưới ngưỡng `1%` ở cả năm mô hình. Độ chính xác quy đổi ở tỷ lệ `1:100` tăng từ `4,8` đến `7,9` điểm phần trăm trong khi `mAP@50-95` gần như giữ nguyên. Tuy nhiên, lớp `Scissors` vẫn là nguồn gây báo động giả lớn nhất ở cả năm mô hình, là cơ sở để khảo sát tách ngưỡng tin cậy theo lớp ở Giai đoạn 4.

---

#### 3.3.2.4. Giai đoạn 4 – Hiệu chuẩn ngưỡng theo rủi ro bằng F-beta trên cả năm mô hình

Dựa trên năm bộ trọng số Giai đoạn 3, nhóm hiệu chuẩn bộ năm ngưỡng tin cậy riêng theo lớp trên Tập Hiệu chuẩn gồm `1.662` ảnh kiểm định và `210` ảnh sạch rời rạc bằng độ đo $F_\beta$-score [19] theo hai cấu hình `PP1a` và `PP1b`, sau đó đánh giá độc lập duy nhất một lần trên `831` ảnh kiểm thử cùng `1.500` ảnh sạch `test_negative`. Toàn bộ kết quả của cả năm mô hình được trình bày tại Bảng 3.10 và Hình 3.7.

**Bảng 3.10:** Kết quả hiệu chuẩn ngưỡng theo lớp bằng $F_\beta$-score từ tập hiệu chuẩn sang tập kiểm thử của cả năm mô hình Giai đoạn 3.

| Mô hình `+5%` | Phương pháp ngưỡng | Bộ 5 ngưỡng `Gun / Knife / Pliers / Scissors / Wrench` | Test R micro (%) | `Gun` FNR (%) | **`Knife` FNR (%)** | `Knife` R (%) | **`FPR` tổng (%)** | **`FPR` ĐỎ (%)** | **`Prec 1:100` (%)** |
|:---|:---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `YOLOv8s` | `Baseline 0,35` | `0,35 / 0,35 / 0,35 / 0,35 / 0,35` | 87,76 | 4,43 | 26,63 | 73,37 | 4,27 | **0,67** | 17,06 |
| `YOLOv8s` | `PP1a F2/F1` | `0,14 / 0,07 / 0,31 / 0,52 / 0,30` | 88,14 | 3,59 | 24,85 | 75,15 | 4,87 | 2,07 | 15,33 |
| `YOLOv8s` | `PP1b F2/F0.5` | `0,14 / 0,07 / 0,63 / 0,65 / 0,66` | 84,75 | 3,59 | 24,85 | 75,15 | 3,87 | 2,07 | 17,98 |
| `YOLO11s` | `Baseline 0,35` | `0,35 / 0,35 / 0,35 / 0,35 / 0,35` | 87,76 | 3,59 | 24,26 | 75,74 | 4,33 | **0,67** | 16,84 |
| `YOLO11s` | `PP1a F2/F1` | `0,16 / 0,14 / 0,28 / 0,47 / 0,20` | 88,51 | 3,38 | 20,71 | 79,29 | 4,93 | 1,53 | 15,21 |
| `YOLO11s` | `PP1b F2/F0.5` | `0,16 / 0,14 / 0,64 / 0,55 / 0,48` | 85,69 | 3,38 | 20,71 | 79,29 | 3,87 | 1,53 | 18,14 |
| `YOLOv9s` | `Baseline 0,35` | `0,35 / 0,35 / 0,35 / 0,35 / 0,35` | 88,89 | 3,80 | 24,26 | 75,74 | 4,73 | **0,93** | 15,81 |
| `YOLOv9s` | `PP1a F2/F1` | `0,06 / 0,23 / 0,24 / 0,56 / 0,28` | 89,33 | 3,16 | 23,08 | 76,92 | 5,13 | 1,53 | 14,82 |
| `YOLOv9s` | `PP1b F2/F0.5` | `0,06 / 0,23 / 0,49 / 0,71 / 0,65` | 86,32 | 3,16 | 23,08 | 76,92 | 3,47 | 1,53 | 19,94 |
| **`RT-DETR-L`** | `Baseline 0,35` | `0,35 / 0,35 / 0,35 / 0,35 / 0,35` | 93,22 | 1,90 | 14,20 | 85,80 | 4,27 | **0,40** | 17,93 |
| **`RT-DETR-L`** | **`PP1a F2/F1`** | **`0,34 / 0,24 / 0,53 / 0,72 / 0,66`** | **92,84** | **1,90** | **12,43** | **87,57** | **2,73** | **0,53** | **25,35** |
| **`RT-DETR-L`** | `PP1b F2/F0.5` | `0,34 / 0,24 / 0,83 / 0,86 / 0,82` | 90,33 | 1,90 | **12,43** | **87,57** | **1,93** | **0,53** | **31,84** |
| `YOLOv10x` | `Baseline 0,35` | `0,35 / 0,35 / 0,35 / 0,35 / 0,35` | 89,52 | 2,74 | 25,44 | 74,56 | 3,27 | **0,47** | 21,51 |
| `YOLOv10x` | `PP1a F2/F1` | `0,09 / 0,11 / 0,35 / 0,41 / 0,28` | 89,70 | 2,53 | 24,26 | 75,74 | 3,40 | 0,73 | 20,88 |
| **`YOLOv10x`** | **`PP1b F2/F0.5`** | **`0,09 / 0,11 / 0,71 / 0,67 / 0,70`** | 87,88 | 2,53 | 24,26 | 75,74 | **2,07** | **0,73** | **29,84** |

![Hình 3.7: Đánh đổi Knife FNR so với FPR tổng và biến động FPR mức ĐỎ ở Giai đoạn 4](figures/fig3_8_stage4_fbeta.png)

**Hình 3.7:** Đánh đổi giữa tỷ lệ bỏ sót Dao và tỷ lệ báo động giả tổng ở biểu đồ bên trái, cùng biến động tỷ lệ báo động giả mức ĐỎ theo họ kiến trúc ở biểu đồ bên phải khi áp dụng hiệu chuẩn ngưỡng $F_\beta$ trên cả năm mô hình.

Số liệu tại Bảng 3.10 và Hình 3.7 làm rõ hai nhận xét chính. Thứ nhất, trên `RT-DETR-L`, cấu hình `PP1a` với ngưỡng `Gun = 0,34`, `Knife = 0,24` và nhóm VÀNG nâng lên `0,53–0,72` giúp giảm đồng thời tỷ lệ bỏ sót Dao từ `14,20%` xuống `12,43%`, tương đương `Knife Recall = 87,57%`, giảm báo động giả tổng từ `4,27%` xuống `2,73%`, giữ báo động giả mức ĐỎ ở `0,53%` và nâng độ chính xác quy đổi `1:100` từ `17,93%` lên `25,35%`. Khi chuyển sang `PP1b`, báo động giả tổng giảm tiếp xuống `1,93%` và độ chính xác `1:100` đạt `31,84%` nhưng đánh đổi bằng việc tăng bỏ sót ở nhóm dụng cụ VÀNG. So với mô hình YOLO cao nhất ở cùng cấu hình `PP1a`, `RT-DETR-L` đạt `Knife Recall` cao hơn `+8,28` điểm phần trăm so với `79,29%` của `YOLO11s` và `Test Recall` cao hơn `+3,14` điểm phần trăm so với `89,70%` của `YOLOv10x`.

Thứ hai, thực nghiệm chỉ ra sự khác biệt rõ rệt về độ hiệu chuẩn xác suất vùng đuôi thấp giữa nhóm kiến trúc không dùng `NMS` và nhóm kiến trúc dùng `NMS`. Trên cả ba mẫu YOLO có `NMS` gồm `YOLOv8s`, `YOLO11s` và `YOLOv9s`, phân bố điểm tin cậy ở đuôi thấp bị chồng lấp giữa vật thể thật bị che khuất và nền nhiễu, nên thuật toán $F_2$ kéo ngưỡng súng và dao xuống rất sâu từ `0,06` đến `0,23`, khiến báo động giả mức ĐỎ tăng lên `1,53%–2,07%`, vượt giới hạn `1%`. Ngược lại, ở hai kiến trúc không `NMS` là `RT-DETR-L` dùng khớp Hungary và `YOLOv10x` dùng gán nhãn kép, báo động giả mức ĐỎ vẫn duy trì dưới `1%` ở mức `0,53%` và `0,73%`. Phát hiện này là căn cứ kỹ thuật trực tiếp để ứng dụng `SecureScan-AI` chỉ kích hoạt `PER_CLASS_THRESHOLDS` cho `RT-DETR-L` và `YOLOv10x`, đồng thời giữ ngưỡng đồng nhất `0,35` cho `YOLOv8s`, `YOLO11s` và `YOLOv9s`.

---

#### 3.3.2.5. Đối chiếu tham khảo các nghiên cứu gần đây và thảo luận

Để đặt kết quả thực nghiệm vào bối cảnh chung của lĩnh vực, Bảng 3.11 đối chiếu các thông số đã xác minh trực tiếp từ toàn văn hai công trình gần đây trên bộ dữ liệu `SIXray` là Wang và cộng sự năm 2024 [4] cùng Cani và cộng sự năm 2026 [5].

**Bảng 3.11:** Đối chiếu tham khảo kết quả thực nghiệm với các nghiên cứu gần đây trên bộ dữ liệu `SIXray`.

| Công trình tham chiếu | Tập dữ liệu & Cách chia | Số epoch | Kết quả đại diện trên `SIXray` (`mAP@0.5` / `mAP@50-95`) | Tốc độ & Phần cứng đo | Đánh giá `FPR` hành lý sạch & Hiệu chuẩn ngưỡng |
|:---|:---|:-:|:---|:---|:---|
| Wang *et al.* 2024 [4] | `SIXray` dương tính 5 lớp | 300 | `YOLOv8n`: `90,8% / 65,2%`; `YOLOv8s`: `94,0% / —`; `RT-DETR`: `93,8% / —`; `YOLOv8n-GEMA`: `94,4% / 72,4%` | RTX 4070 đạt `91,9–377,7 FPS` | Không đo `FPR` trên tập âm tính độc lập; dùng ngưỡng cố định |
| Cani *et al.* 2026 [5] | `SIXray-D` `11.401` ảnh, tỷ lệ 90/10 | 100 | `YOLOv8l`: `90,1% / 79,4%`; `RT-DETR-L`: `90,1% / 78,9%`; `YOLOv8l+Next-ViT-S`: `90,6% / 79,3%`; `Co-DETR`: `89,3% / 73,5%` | RTX 4070 Ti / i9-13900K: `RT-DETR-L` `9,3 ms` GPU, `158,4 ms` CPU; `Co-DETR` `7.143,5 ms` CPU | Không đo `FPR` trên tập âm tính độc lập; không tách ngưỡng ĐỎ/VÀNG |
| **Đề tài `SecureScan-AI`** | `Sixray-4` 70/20/10, `831` Test + `2.000` ảnh sạch `SIXray` | 100 | `YOLOv9s +5%`: `93,52% / 70,25%`; `YOLOv10x +5%`: `93,07% / 71,50%`; **`RT-DETR-L +5%`**: **`95,45% / 75,14%`** | `Tesla T4` / CPU 20 luồng ở `batch=1`: `RT-DETR-L` `44,3 ms` GPU; `YOLOv9s` `82,5 ms` CPU | Có: đo `FPR` trên `1.500` ảnh sạch, huấn luyện kèm `5%` ảnh sạch & hiệu chuẩn $F_\beta$ đạt `FPR` tổng `2,73%`, ĐỎ `0,53%` |

Như Cani và cộng sự [5] đã chỉ rõ, không thể so sánh trực tiếp giá trị `mAP` thô giữa các công trình khác nhau do khác phiên bản tập con, tỷ lệ chia dữ liệu, chất lượng nén ảnh nguồn và số epoch huấn luyện. Dù vậy, ba nhận xét thực nghiệm của đề tài phù hợp với các công trình trên: lớp `Knife` là nút thắt chung do hình dáng phẳng, mảnh và dễ bị chồng lấp [4]; cấu hình `AdamW` với học suất thấp trong khoảng `2×10⁻⁴` đến `7×10⁻⁴` phù hợp hơn `SGD` trên `SIXray` [5]; và kiến trúc lai CNN–Transformer thời gian thực như `RT-DETR-L` đạt cân bằng hợp lý giữa khả năng nắm ngữ cảnh toàn cục và tốc độ triển khai, trong khi các mô hình Transformer nặng như `Co-DETR` tiêu tốn hơn `7` giây mỗi ảnh trên CPU [5]. Trong phạm vi học phần, đề tài bổ sung phần đánh giá báo động giả trên `1.500` ảnh sạch, thử nghiệm hiệu chuẩn ngưỡng $F_\beta$ và tích hợp các mô hình vào ứng dụng mô phỏng có lưu lịch sử `SQLite`.

---

### 3.3.3. Kết quả kiểm thử tích hợp ứng dụng SecureScan-AI và CSDL SQLite

Ứng dụng `SecureScan-AI` đã được kiểm thử tích hợp theo `12` kịch bản trên môi trường Windows, kết hợp kiểm tra tự động cho `schema.sql`, `DatabaseManager`, nạp và suy luận đủ năm trọng số Giai đoạn 3 cùng chạy thực tế qua `python main.py`. Kết quả `12/12` ca kiểm thử được tổng hợp tại Bảng 3.12.

**Bảng 3.12:** Kết quả thực thi bộ ca kiểm thử tích hợp ứng dụng `SecureScan-AI` và cơ sở dữ liệu `SQLite` từ `TC-01` đến `TC-12`.

| Mã TC | Hạng mục kiểm thử | Kịch bản & Dữ liệu đầu vào | Kết quả kỳ vọng | Kết quả thực tế | Đánh giá |
|:-:|:---|:---|:---|:---|:-:|
| `TC-01` | Khởi tạo CSDL & Ràng buộc toàn vẹn | Chạy `schema.sql` tạo `securescan.db`; thử chèn sai `FK`, `confidence=1,5`, `x2 < x1`, `role='GUEST'`. | Tạo đủ 5 bảng, 8 `INDEX`; SQLite ném `IntegrityError` chặn mọi dữ liệu sai. | Đủ 5 bảng, 8 `INDEX`, khóa ngoại và ràng buộc `CHECK` đều thực thi, `0` lỗi toàn vẹn. | **Đạt** |
| `TC-02` | Đăng nhập & Đổi ca nhanh | Đăng nhập sai mật khẩu `tso01/0000`, sau đó đúng `tso01/1234` ở làn `T1-L01`; bấm *Đổi ca* sang `admin/admin123`. | Từ chối mật khẩu sai; đăng nhập đúng mở `session_id` mới; đổi ca đóng `ended_at` ca cũ và mở ca mới. | Xác thực `SHA-256` kèm salt hoạt động chính xác; `InfoBar` cập nhật đúng nhân viên và làn. | **Đạt** |
| `TC-03` | Nạp kho ảnh & Điều khiển băng chuyền | Mở thư mục `sixray_test/test/images` gồm `831` ảnh, chạy *Bắt đầu*, đổi tốc độ `0.5x`/`2x`, bấm `Space` tạm dừng và *Lùi lại*. | Băng chuyền chạy ổn định ở nhịp `30 ms`, không treo giao diện khi AI chạy trên `QThread`. | Hoạt ảnh tia quét và nút điều khiển phản hồi ổn định, không ghi nhận treo giao diện. | **Đạt** |
| `TC-04` | Nạp & Chuyển đổi đủ 5 trọng số `+5%` | Lần lượt chọn `YOLO11s`, `RT-DETR-L`, `YOLOv9s`, `YOLOv8s`, `YOLOv10x` khi ảnh đang tạm dừng. | Cả 5 mô hình nạp thật; `InfoBar` hiển thị `Fβ` với `RT-DETR-L`, `YOLOv10x` và `0.35` với 3 mẫu còn lại rồi tự suy luận lại. | Đủ 5/5 mô hình nạp đúng trọng số `+5%` đã xác minh MD5 và vẽ lại khung bao trên giao diện. | **Đạt** |
| `TC-05` | Cảnh báo mức `RED` & Tự động dừng | Cho ảnh chứa `Knife` hoặc `Gun` chạy qua máy soi. | Đèn chuyển ĐỎ, phát 3 tiếng bíp `1200 Hz`, băng chuyền tự dừng khẩn cấp, ảnh sao lưu vào `data/archive/YYYY-MM-DD/` kèm `SHA-256`, `is_retained=1`. | Đã xác minh trên bản ghi thật trong `securescan.db` với ảnh lưu kèm mã `SHA-256`. | **Đạt** |
| `TC-06` | Cảnh báo mức `YELLOW` & `GREEN` | Cho ảnh chứa `Pliers`, `Scissors` và ảnh hành lý sạch chạy qua máy soi. | Mức `YELLOW` phát 1 tiếng bíp `800 Hz` và sao lưu ảnh; mức `GREEN` báo xanh, tự chạy tiếp và không sao lưu ảnh. | Chính sách lưu ảnh theo mức độ thực thi đúng, tiết kiệm dung lượng ổ đĩa. | **Đạt** |
| `TC-07` | 6 chế độ lọc vật liệu & Đối chiếu | Nhấn lần lượt phím `1`–`6` trên cùng một kiện ảnh; chuyển qua lại chế độ *Đối chiếu* và *Thực tế*. | Chuyển trực tiếp 6 bộ lọc mà không cần chạy lại AI; hiển thị khung mẫu kèm `% IoU` ở chế độ *Đối chiếu*. | Cả 6 bộ lọc và thông số tỷ lệ phần trăm vật liệu cập nhật đúng, không lệch tọa độ khung bao. | **Đạt** |
| `TC-08` | Giữ lại hành lý & `Passenger TV` | Nhấn nút *Gửi lại* trên kiện cảnh báo và mở cửa sổ *Màn hình TV*; kiểm tra kiện khác nhấn *Cho qua*. | Thông tin hành khách, chuyến bay, mã thẻ xuất hiện trên `PassengerTVWindow` không lộ ảnh X-quang hay tên vật cấm; ghi `MANUAL_INSPECT` hoặc `CLEARED` vào `operator_decisions`. | Màn hình TV cập nhật đúng dòng mới, bộ đếm tăng đúng và bản ghi lưu đủ trong CSDL. | **Đạt** |
| `TC-09` | Tra cứu lịch sử & Phân quyền `RBAC` | Mở `HistoryDialog` bằng tài khoản `tso01` và so sánh khi mở bằng `admin`. | `tso01` chỉ thấy bản ghi các ca của mình; `admin` thấy toàn bộ bản ghi mọi ca trực. | Truy vấn SQL lọc theo `operator_id` hoạt động chính xác theo vai trò. | **Đạt** |
| `TC-10` | Kiểm chứng `SHA-256` & Cập nhật xử lý | Chọn 1 dòng `RED` trong `HistoryDialog`, kiểm tra mã băm; thử sửa 1 byte tệp ảnh lưu trữ rồi mở lại; cập nhật quyết định `CONFISCATED` hoặc `FALSE_ALARM`. | Ảnh nguyên vẹn báo xanh hợp lệ; ảnh bị sửa báo đỏ không khớp `SHA-256`; quyết định mới được ghi thêm vào `operator_decisions`. | Phát hiện đúng sai lệch `SHA-256` khi tệp thay đổi; lưu vết đủ lịch sử quyết định. | **Đạt** |
| `TC-11` | Xuất báo cáo `CSV` | Nhấn *Xuất CSV* trong `HistoryDialog` và mở tệp kết quả bằng Microsoft Excel. | Tệp xuất đủ 19 cột siêu dữ liệu kèm `image_sha256`, mã hóa `UTF-8 BOM` không lỗi font tiếng Việt. | Tệp `securescan_history.csv` mở trực tiếp trên Excel hiển thị đúng dấu tiếng Việt. | **Đạt** |
| `TC-12` | Độ ổn định môi trường Windows | Khởi chạy trực tiếp `python main.py` trên Windows có `PyTorch` và `PyQt5`; thử mở ảnh lỗi hoặc thư mục rỗng. | Không phát sinh lỗi `WinError 1114` hay `PermissionError .git`; hiển thị hộp thoại thông báo thân thiện, không văng ứng dụng. | Ứng dụng khởi chạy và đóng phiên sạch sẽ, không rò rỉ tiến trình. | **Đạt** |

#### Minh họa giao diện thực tế và phân tích tình huống lỗi điển hình

Các ảnh chụp từ Hình 3.8 đến Hình 3.11 dưới đây minh họa bốn màn hình chức năng chính của ứng dụng `SecureScan-AI` trong quá trình chạy thực tế trên Windows.

![Hình 3.8: Giao diện đăng nhập ca trực LoginDialog](figures/1.login.png)

**Hình 3.8:** Giao diện đăng nhập ca trực tối giản `LoginDialog` và chọn làn soi chiếu từ `T1-L01` đến `T2-L02`.

![Hình 3.9: Cửa sổ soi chiếu chính ConveyorWindow ở tình huống cảnh báo ĐỎ](figures/2.quét.png)

**Hình 3.9:** Cửa sổ soi chiếu chính `ConveyorWindow` ở tình huống cảnh báo ĐỎ phát hiện hai súng và một dao, chế độ Đối chiếu kèm tỷ lệ khớp khung `IoU`, bảng phân tích thành phần vật liệu và mô hình `YOLO11s` tại ngưỡng `0,35`.

![Hình 3.10: Cửa sổ phụ dành cho hành khách PassengerTVWindow](figures/3.TV.png)

**Hình 3.10:** Cửa sổ phụ dành cho hành khách `PassengerTVWindow` đồng bộ thông tin gọi kiểm tra, không hiển thị ảnh X-quang và nhãn vật cấm nội bộ.

![Hình 3.11: Cửa sổ tra cứu lịch sử HistoryDialog](figures/4.history.png)

**Hình 3.11:** Cửa sổ tra cứu lịch sử `HistoryDialog` tái hiện khung bao từ bảng `detections`, xác thực toàn vẹn `SHA-256` màu xanh và cập nhật quyết định của nhân viên vào `securescan.db`.

Khi quan sát trực tiếp kết quả dự đoán trên tập ảnh kiểm thử và tập hành lý sạch, hệ thống vẫn bộc lộ hai dạng lỗi thực tế đáng chú ý. Dạng thứ nhất là lỗi bỏ sót ở lớp `Knife`, chủ yếu xảy ra khi lưỡi dao mỏng nằm quay cạnh gần song song với trục tia X hoặc chồng khít lên khung thép vali và linh kiện kim loại tối màu; trên ảnh 2D nén JPEG 8-bit, tín hiệu lưỡi dao gần như hòa vào vùng nền tối, ngay cả bộ lọc `high_pen` cũng chỉ cải thiện một phần tương phản cục bộ. Dạng thứ hai là lỗi báo động giả ở lớp `Scissors`, xuất hiện trên các kiện hành lý sạch chứa vật dụng đời thường có hình học hai thanh cắt chéo hoặc vòng tròn kép tương tự tay cầm kéo như gọng kính kim loại, móc khóa, bản lề vali hoặc đầu phích cắm chồng nhau. Việc kết hợp `5%` ảnh sạch và nâng ngưỡng riêng lớp `Scissors` lên `0,72` ở `RT-DETR-L` giúp giảm đáng kể nhóm báo nhầm này, đồng thời bảng `operator_decisions` cho phép nhân viên đánh dấu `FALSE_ALARM` để gom mẫu khó phục vụ huấn luyện cải tiến về sau.

---

### Tài liệu tham khảo được trích dẫn trong Chương 3 *(đối chiếu [`TAI_LIEU_THAM_KHAO_IEEE.md`](TAI_LIEU_THAM_KHAO_IEEE.md))*
- `[1]` C. Miao *et al.*, "SIXray: A Large-scale Security Inspection X-ray Benchmark for Prohibited Item Discovery in Overlapping Images," *CVPR*, 2019, pp. 2119–2128. doi: [10.1109/CVPR.2019.00222](https://doi.org/10.1109/CVPR.2019.00222).
- `[4]` A. Wang *et al.*, "Improved YOLOv8 for Dangerous Goods Detection in X-ray Security Images," *Electronics*, vol. 13, no. 16, Art. no. 3238, Aug. 2024. doi: [10.3390/electronics13163238](https://doi.org/10.3390/electronics13163238).
- `[5]` J. Cani *et al.*, "Illicit Object Detection in X-Ray Imaging Using Deep Learning Techniques: A Comparative Evaluation," *IEEE Access*, vol. 14, pp. 27171–27208, 2026. doi: [10.1109/ACCESS.2026.3663982](https://doi.org/10.1109/ACCESS.2026.3663982).
- `[18]` *ISO/IEC/IEEE 29148:2018(E)*, Systems and software engineering — Life cycle processes — Requirements engineering, Nov. 2018. doi: [10.1109/IEEESTD.2018.8559686](https://doi.org/10.1109/IEEESTD.2018.8559686).
- `[19]` C. J. van Rijsbergen, *Information Retrieval*, 2nd ed. Newton, MA, USA: Butterworth-Heinemann, 1979, ISBN: `0-408-70929-4`.
