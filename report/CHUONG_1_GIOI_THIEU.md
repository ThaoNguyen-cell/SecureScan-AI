# CHƯƠNG 1: GIỚI THIỆU

## 1.1. ĐẶT VẤN ĐỀ

Trong hoạt động vận tải hàng không và an ninh công cộng, kiểm tra hành lý bằng máy soi chiếu tia X là tuyến phòng thủ bắt buộc nhằm ngăn chặn các vật phẩm nguy hiểm như súng, dao hoặc dụng cụ gây sát thương bị mang lên tàu bay. Tại các trạm kiểm soát có lưu lượng hành khách lớn, mỗi nhân viên an ninh soi chiếu, viết tắt là TSO, thường chỉ có vài giây để quan sát từng ảnh X-quang chạy liên tục trên băng chuyền. Khi cường độ làm việc kéo dài, yếu tố mệt mỏi thị giác, áp lực thời gian và đặc thù chồng lấp dày đặc giữa các vật dụng bên trong hành lý dễ dẫn đến hai rủi ro trái ngược là bỏ sót vật phẩm cấm gây mất an toàn bay, hoặc báo động giả làm ùn tắc dây chuyền kiểm tra thủ công [1], [2].

Trong vài năm gần đây, các mô hình học sâu cho bài toán phát hiện đối tượng đã đạt được nhiều tiến bộ đáng kể trên các bộ dữ liệu ảnh X-quang công khai như `SIXray` [1], `OPIXray` hay `PIDray` [3]. Tuy nhiên, khoảng cách từ một mô hình có độ chính xác cao trên tập dữ liệu học thuật đến một ứng dụng hỗ trợ soi chiếu có thể vận hành ổn định trong thực tế vẫn còn khá lớn, thể hiện qua ba vấn đề kỹ thuật chính.

Vấn đề thứ nhất nằm ở độ nhạy siêu tham số và sự khác biệt giữa các họ kiến trúc. Các họ mạng phát hiện đối tượng hiện đại như `YOLO` thuộc nhóm mạng tích chập một giai đoạn và `RT-DETR` thuộc nhóm kiến trúc lai Transformer không dùng hậu xử lý khử cực đại cục bộ `NMS` có đặc tính tối ưu hóa khác nhau rõ rệt. Việc huấn luyện theo cấu hình mặc định dễ gây bất ổn độ dốc hoặc suy giảm độ chính xác trên dữ liệu X-quang có độ tương phản đặc thù.

Vấn đề thứ hai là thiên lệch dữ liệu dương tính và bài toán báo động giả. Nhiều tập dữ liệu huấn luyện phổ biến, bao gồm bản trích xuất `Sixray-4`, chứa tỷ lệ rất lớn ảnh có vật phẩm cấm nhưng lại gần như thiếu ảnh hành lý sạch. Trong khi đó, tại sân bay thực tế, đại đa số hành lý là hành lý sạch. Nếu không đánh giá và kiểm soát tỷ lệ báo động giả, gọi tắt là `FPR`, trên tập hành lý sạch độc lập, hệ thống sẽ phát cảnh báo nhầm liên tục và khó sử dụng trên thực tế [1], [3].

Vấn đề thứ ba là thiếu cầu nối giữa lõi thuật toán và giao diện vận hành. Phần lớn các nghiên cứu dừng lại ở việc báo cáo độ chính xác trên tập kiểm định mà chưa đánh giá đồng thời độ trễ suy luận đơn luồng trên cả phần cứng chỉ dùng `CPU` lẫn `GPU` tầm trung, cũng như chưa tích hợp hoàn chỉnh vào một ứng dụng trực quan mô phỏng quy trình soi chiếu băng chuyền.

Xuất phát từ những yêu cầu thực tiễn đó, nhóm thực hiện đề tài **"Tìm hiểu và xây dựng ứng dụng hỗ trợ phát hiện vật phẩm cấm trong ảnh X-quang an ninh hàng không sử dụng học sâu"** mang tên `SecureScan-AI`. Đề tài định vị rõ hệ thống ở vai trò công cụ hỗ trợ ra quyết định có con người trong vòng lặp, giúp khoanh vùng nhanh vật thể nghi ngờ, phân cấp mức độ cảnh báo và cung cấp thông tin bổ trợ về mật độ vật liệu, không thay thế vai trò phán đoán và kiểm tra cuối cùng của nhân viên an ninh.

---

## 1.2. MỤC TIÊU VÀ PHẠM VI NGHIÊN CỨU

### 1.2.1. Mục tiêu chung

Nghiên cứu, đối chuẩn và điều chỉnh năm kiến trúc học sâu có sẵn cho bài toán phát hiện vật phẩm cấm trong ảnh X-quang an ninh hàng không, đồng thời thiết kế và xây dựng ứng dụng desktop `SecureScan-AI` mô phỏng quy trình soi chiếu hành lý hỗ trợ nhân viên kiểm tra.

### 1.2.2. Mục tiêu cụ thể

Để giải quyết đồng thời cả khía cạnh thực nghiệm mô hình lẫn phần mềm ứng dụng, đề tài tập trung vào ba nhóm mục tiêu cụ thể về dữ liệu, lõi thuật toán và phần mềm desktop.

Về dữ liệu và chuẩn hóa thực nghiệm, nhóm khai thác và phân tích phân bố 5 lớp vật phẩm cấm của tập dữ liệu `Sixray-4` gồm `5.819` ảnh huấn luyện, `1.662` ảnh kiểm định và `831` ảnh kiểm thử độc lập. Song song đó, nhóm thu thập và chuẩn hóa tập ảnh hành lý sạch từ nguồn gốc `OpenDataLab/SIXray` [1] có cùng phân phối kích thước và chất lượng nén JPEG với `Sixray-4`, tách biệt hoàn toàn `1.500` ảnh kiểm thử báo động giả `test_negative` và `500` ảnh dự phòng huấn luyện `train_val_pool` nhằm đánh giá trung thực tỷ lệ báo động giả.

Về lõi thuật toán AI và đối chuẩn đa chiều, đề tài triển khai quy trình thực nghiệm thống nhất trên 5 kiến trúc đại diện cho cả họ CNN và họ lai Transformer gồm `YOLOv8s` [6], `YOLO11s` [7], `YOLOv9s` [9], `RT-DETR-L` [11] và `YOLOv10x` [10]. Nhóm áp dụng giao thức dò học suất ngắn hạn `Pilot Probe` trong 12 epoch để xử lý hiện tượng bất ổn học suất khi tối ưu với `AdamW`, kết hợp khảo sát ảnh hưởng của độ phân giải đầu vào `640` so với `1024` pixel và hiệu chuẩn ngưỡng tin cậy vận hành. Cả 5 kiến trúc được đánh giá đồng bộ trên tập kiểm thử độc lập `831` ảnh, đo độ trễ suy luận đơn luồng ở `batch=1` trên cả `CPU` và `Tesla T4 GPU`, đồng thời kiểm chứng tác động của việc bổ sung cố định `5%` ảnh hành lý sạch vào tập huấn luyện đối với tỷ lệ báo động giả và khả năng phát hiện vật phẩm cấm.

Về phát triển ứng dụng desktop `SecureScan-AI`, nhóm thiết kế và lập trình phần mềm đa luồng bằng `Python` và `PyQt5`, tích hợp trực tiếp cả 5 bộ trọng số AI đã huấn luyện, cho phép người dùng chuyển đổi mô hình trực tiếp trong quá trình vận hành và tự động suy luận lại trên ảnh đang tạm dừng. Ứng dụng cung cấp các chức năng bám sát quy trình soi chiếu mô phỏng gồm tải ảnh đơn hoặc thư mục ảnh, điều khiển băng chuyền chạy, tạm dừng và chỉnh tốc độ, phân cấp cảnh báo 3 mức là ĐỎ nguy hiểm cao, VÀNG cần kiểm tra và XANH an toàn kèm cảnh báo âm thanh, phân tích ước lượng thành phần vật liệu từ phổ màu X-quang qua module `MaterialAnalyzer`, phóng to chi tiết ảnh X-quang, lưu lịch sử soi chiếu vào cơ sở dữ liệu và đồng bộ trạng thái sang màn hình phụ dành cho hành khách `Passenger TV`.

### 1.2.3. Phạm vi nghiên cứu

Để đảm bảo tính tập trung và khả thi trong khuôn khổ học phần `CT250H`, đề tài xác định rõ các giới hạn phạm vi về đối tượng nhận diện, đặc thù ảnh đầu vào và môi trường triển khai.

Về đối tượng nhận diện, hệ thống giới hạn trong 5 lớp vật phẩm cấm cốt lõi của tập `Sixray-4`. Nhóm mức cảnh báo ĐỎ có nguy hiểm cao gồm `Gun` là súng và `Knife` là dao. Nhóm mức cảnh báo VÀNG là vật dụng cần kiểm tra thủ công gồm `Pliers` là kìm, `Scissors` là kéo và `Wrench` là cờ lê. Các nhóm vật phẩm khác như chất lỏng, pin lithium, chất nổ hoặc ma túy không nằm trong phạm vi nhãn của tập dữ liệu này.

Về đặc thù ảnh đầu vào, nghiên cứu sử dụng ảnh X-quang 2D đơn góc nhìn, màu giả lập năng lượng kép đã qua nén JPEG định dạng RGB 8-bit từ nguồn công khai `SIXray`. Đề tài không sử dụng dữ liệu thô 16-bit hay ảnh chụp cắt lớp vi tính 3D từ máy soi chiếu thương mại tại sân bay.

Về môi trường triển khai và kiểm thử, ứng dụng `SecureScan-AI` được phát triển và kiểm thử trên hệ điều hành Windows dưới dạng mô phỏng băng chuyền bằng kho ảnh X-quang đầu vào. Phần mềm chưa kết nối trực tiếp với phần cứng cảm biến băng chuyền hoặc giao thức truyền ảnh thời gian thực của máy soi chiếu vật lý.

---

## 1.3. PHƯƠNG PHÁP NGHIÊN CỨU

Để đảm bảo kết quả thực nghiệm khách quan và ứng dụng đáp ứng đúng quy trình kỹ thuật phần mềm, đề tài kết hợp bốn phương pháp nghiên cứu chính xuyên suốt dự án.

Phương pháp thứ nhất là nghiên cứu lý thuyết và tổng quan tài liệu. Nhóm khảo sát các công trình nền tảng về soi chiếu an ninh X-quang [1]–[3], nguyên lý tạo ảnh năng lượng kép, cơ chế hoạt động của 5 họ kiến trúc phát hiện đối tượng gồm `YOLOv8`, `YOLOv9`, `YOLOv10`, `YOLO11` và `RT-DETR` [6], [7], [9]–[11], cùng chuẩn kỹ thuật yêu cầu phần mềm `ISO/IEC/IEEE 29148:2018` [18].

Phương pháp thứ hai là thực nghiệm đối chứng có kiểm soát biến. Nhóm khóa cố định các biến môi trường và dữ liệu gồm tập `Sixray-4` và phép chọn ngẫu nhiên cố định `seed=42` cho `5%` ảnh sạch khi đối chuẩn cả 5 kiến trúc. Trước khi huấn luyện 100 epoch, mỗi kiến trúc mới đều trải qua bước dò học suất ngắn hạn 12 epoch. Kết quả được đối chiếu trực tiếp giữa hai điều kiện không dùng ảnh sạch và có bổ sung `5%` ảnh sạch trên tập kiểm thử độc lập `831` ảnh và tập hành lý sạch độc lập `1.500` ảnh `test_negative`. Độ trễ suy luận đơn luồng tại `batch=1` được đo đồng nhất trên cùng tập ảnh thật ở cả `CPU` và `Tesla T4 GPU`, còn việc hiệu chuẩn ngưỡng tin cậy theo mức độ rủi ro bằng độ đo `F-beta` được thực hiện hoàn toàn trên tập kiểm định `Validation` để tránh rò rỉ dữ liệu từ tập kiểm thử.

Phương pháp thứ ba là phân tích, thiết kế và kỹ thuật phần mềm. Nhóm lập tài liệu đặc tả yêu cầu phần mềm `SRS` kèm sơ đồ Use Case và bảng yêu cầu chức năng, phi chức năng, thiết kế kiến trúc phân lớp tách biệt giao diện `PyQt5`, lõi suy luận `DetectionEngine`, bộ lọc vật liệu `MaterialAnalyzer` và tầng mô hình trọng số, kết hợp kiểm thử chức năng theo bộ kịch bản xác định trước.

Phương pháp thứ tư là phân tích định lượng đa tiêu chí. Các mô hình được đánh giá đồng thời trên ba trục gồm độ chính xác phát hiện qua `mAP@0.5`, `mAP@50-95`, tỷ lệ phát hiện `Recall` và tỷ lệ bỏ sót `FNR` đặc biệt trên lớp `Knife`, độ an toàn vận hành qua `FPR` tổng, `FPR` mức ĐỎ và độ chính xác cảnh báo quy đổi `1:100`, cùng chi phí triển khai qua số tham số, dung lượng trọng số và phân bố độ trễ `Mean`, `P50`, `P95`, `IQR` kèm tốc độ khung hình `FPS`. Các trục đo này làm căn cứ khuyến nghị chọn mô hình phù hợp với từng cấu hình phần cứng thực tế.

---

## 1.4. QUẢN LÝ DỰ ÁN VÀ TỔ CHỨC NHÓM

### 1.4.1. Quy trình phát triển

Do đề tài kết hợp đồng thời hai nhánh công việc có đặc thù khác nhau — thực nghiệm học sâu có kết quả phụ thuộc mạnh vào dữ liệu và độ nhạy siêu tham số nên khó dự báo toàn bộ từ đầu, còn phát triển phần mềm desktop cần sớm có giao diện chạy thử để tích hợp trọng số và phản hồi nghiệp vụ — mô hình thác nước truyền thống không phù hợp. Thay vào đó, nhóm áp dụng mô hình phát triển lặp và tăng trưởng theo các chu kỳ ngắn gắn với tiêu chuẩn đặc tả yêu cầu phần mềm [18].

Mỗi vòng lặp vận hành theo chu trình bốn bước lặp lại. Mở đầu vòng lặp, nhóm xác định mục tiêu và thiết kế phạm vi thay đổi nhỏ như chuẩn hóa nguồn ảnh mới, điều chỉnh một nhóm siêu tham số hoặc bổ sung một module giao diện. Tiếp theo, hai nhánh công việc được thực thi song song: nhánh AI huấn luyện và đánh giá trên môi trường đám mây trong khi nhánh phần mềm phát triển và tích hợp các thành phần `PyQt5` theo giao ước đầu vào, đầu ra thống nhất tại `config.py` và định dạng trọng số `best.pt`. Sau khi hoàn thành triển khai, kết quả được đánh giá định lượng và kiểm thử bằng các bộ đo cố định gồm tập kiểm thử độc lập `831` ảnh, độ trễ `batch=1`, tỷ lệ báo động giả trên `1.500` ảnh sạch và bộ ca kiểm thử giao diện thay vì đánh giá cảm tính. Cuối cùng, nhóm phân tích các lỗi phát sinh trong vòng hiện tại như hiện tượng sốc học suất `AdamW`, báo động giả cao ở lớp `Scissors` hay xung đột thư viện trên Windows để đưa trực tiếp thành đầu vào điều chỉnh cho vòng tiếp theo.

### 1.4.2. Phân công công việc và vai trò thành viên

Dự án được thực hiện bởi nhóm gồm 03 sinh viên khóa `K49` thuộc lớp `DI2396F1` và lớp `DI2396F2`, trong đó Nguyễn Thị Ngọc Trân và Trần Thị Thảo Nguyên thuộc lớp `DI2396F1`, còn Nguyễn Thị Ngọc Quý thuộc lớp `DI2396F2`. Nhóm phân chia trách nhiệm rõ ràng theo 3 mảng chuyên môn chính nhưng có sự phối hợp chéo trong quá trình huấn luyện đám mây, kiểm thử và rà soát báo cáo (Bảng 1.1).

**Bảng 1.1:** Phân công vai trò và trách nhiệm các thành viên trong nhóm.

| STT | Họ và Tên | MSSV | Vai trò chính | Hạng mục phụ trách cụ thể | Sản phẩm bàn giao chính |
|:-:|:---|:---:|:---|:---|:---|
| 1 | **Nguyễn Thị Ngọc Trân** | `B2303900` | Trưởng nhóm & Dữ liệu | Lập kế hoạch tiến độ, điều phối họp nhóm và quản lý rủi ro; khảo sát nguồn dữ liệu `Sixray-4`, `OpenDataLab/SIXray`; kiểm tra và chuẩn hóa tập dữ liệu; hỗ trợ huấn luyện thực nghiệm `YOLOv8s`, `YOLOv9s`; tổng hợp và rà soát báo cáo. | Kế hoạch dự án; Bộ dữ liệu chuẩn hóa; Trọng số thực nghiệm hỗ trợ; Chương 1 & bản tổng hợp báo cáo. |
| 2 | **Nguyễn Thị Ngọc Quý** | `B2303898` | Lõi AI & Thực nghiệm | Nghiên cứu lý thuyết 5 kiến trúc `YOLOv8/v9/v10/v11`, `RT-DETR`; thiết kế và chạy giao thức dò học suất `Pilot Probe`; huấn luyện và đối chuẩn 5/5 mô hình trên tập Test `831` ảnh, đo độ trễ `batch=1` trên CPU và T4 GPU, đo `FPR` trên `1.500` ảnh sạch và thực nghiệm bổ sung `5%` ảnh sạch, hiệu chuẩn ngưỡng. | Bộ notebook huấn luyện/đánh giá; Các bảng số liệu CSV kiểm chứng; 5 bộ trọng số đã tinh chỉnh; Chương 2 & Mục 3.3 phần AI. |
| 3 | **Trần Thị Thảo Nguyên** | `B2303886` | Phát triển Ứng dụng | Đặc tả yêu cầu `SRS`, thiết kế kiến trúc và lập trình ứng dụng desktop `SecureScan-AI` bằng `PyQt5`; xây dựng `DetectionEngine`, `MaterialAnalyzer`, giao diện băng chuyền và `Passenger TV`; tích hợp 5 bộ trọng số AI, khắc phục lỗi môi trường Windows và lập kịch bản kiểm thử hệ thống. | Mã nguồn ứng dụng `SecureScan-AI`; Sơ đồ UML và Use Case; Bộ ca kiểm thử; Mục 3.1, 3.2 & 3.3 phần mềm. |

Trong suốt quá trình thực hiện, nhóm duy trì trao đổi định kỳ hằng tuần để đồng bộ giao ước đầu vào, đầu ra giữa lõi AI và ứng dụng, bao gồm quy ước thứ tự ánh xạ 5 lớp nhãn trong `config.py`, định dạng tệp trọng số `best.pt`, cũng như chia sẻ tài nguyên GPU trên Google Colab và Kaggle khi huấn luyện đồng bộ 5 mô hình ở giai đoạn bổ sung ảnh sạch.

### 1.4.3. Tiến độ thực hiện và quản lý rủi ro

Kế hoạch tiến độ thực hiện dự án được triển khai trong khung thời gian 14 tuần của học phần `CT250H`, trực quan hóa theo 4 mảng công việc trên Hình 1.1 và mô tả chi tiết từng gói việc từ `T1` đến `T12` tại Bảng 1.2. Trong cột Thành viên thực hiện của Bảng 1.2, tên ghi trước là thành viên phụ trách chính hạng mục đó.

![Hình 1.1: Biểu đồ Gantt kế hoạch thực hiện dự án SecureScan-AI trong 14 tuần](figures/fig1_1_gantt_14w.png)

**Hình 1.1:** Biểu đồ Gantt kế hoạch thực hiện dự án `SecureScan-AI` trong 14 tuần.

**Bảng 1.2:** Mô tả chi tiết kế hoạch tiến độ thực hiện dự án trong 14 tuần, ánh xạ từ `T1` đến `T12` với Hình 1.1.

| Mã | Thời gian | Hạng mục công việc | Thành viên thực hiện | Kết quả đầu ra |
|:-:|:---:|:---|:---|:---|
| `T1` | Tuần 1 – 2 | Khảo sát bài toán X-quang, chốt phạm vi đề tài và lập kế hoạch nhóm. | Trân, Quý, Nguyên | Đề cương đề tài và kế hoạch thực hiện nhóm. |
| `T2` | Tuần 3 – 4 | Kiểm tra chất lượng nhãn, thống kê phân bố 5 lớp `Sixray-4` và chuẩn bị tập dữ liệu huấn luyện. | Trân, Quý | Bộ dữ liệu `Sixray-4` sạch nhãn và thống kê phân bố. |
| `T3` | Tuần 3 – 5 | Huấn luyện thử nghiệm đợt đầu `YOLOv8s`, `YOLO11s`, `YOLOv9s` và phân tích lỗi sốc học suất `AdamW`. | Quý, Trân | 3 bộ trọng số đợt đầu và kết quả phân tích lỗi. |
| `T4` | Tuần 4 – 5 | Đặc tả yêu cầu `SRS`, xây dựng sơ đồ Use Case và thiết kế kiến trúc ứng dụng `SecureScan-AI`. | Nguyên, Trân | Tài liệu `SRS`, sơ đồ Use Case & kiến trúc phân lớp. |
| `T5` | Tuần 6 – 8 | Lập trình ứng dụng desktop `SecureScan-AI` gồm `PyQt5`, băng chuyền, `MaterialAnalyzer` và `Passenger TV`. | Nguyên, Quý | Mã nguồn ứng dụng `SecureScan-AI` và sơ đồ UML. |
| `T6` | Tuần 6 – 9 | Chạy `Pilot Probe`, tinh chỉnh `YOLO11s` và `YOLOv9s`, khảo sát độ phân giải `1024`, huấn luyện `RT-DETR-L` & `YOLOv10x`. | Quý, Trân | 5 bộ trọng số đợt `0%` hoàn chỉnh và trọng số `1024`. |
| `T7` | Tuần 9 – 10 | Đánh giá tập kiểm thử độc lập `831` ảnh và đo độ trễ đơn luồng `batch=1` trên `CPU` và `Tesla T4 GPU`. | Quý, Nguyên | Bảng số liệu kiểm thử và độ trễ CPU/GPU. |
| `T8` | Tuần 10 | Tích hợp 5 bộ trọng số vào `DetectionEngine`, khắc phục lỗi xung đột DLL trên Windows và kiểm thử chức năng ứng dụng. | Nguyên, Quý | Ứng dụng `SecureScan-AI` chạy đủ 5/5 mô hình và bảng ca kiểm thử. |
| `T9` | Tuần 11 | Thu thập, chuẩn hóa `2.000` ảnh sạch từ `OpenDataLab/SIXray`, đo `FPR` mốc `0%` và chia tải GPU huấn luyện Giai đoạn 3 với `5%` ảnh sạch. | Trân, Quý | Tập `sixray_negative`, bảng số liệu `FPR` và 5 bộ trọng số `+5%`. |
| `T10` | Tuần 12 | Hiệu chuẩn ngưỡng tin cậy theo rủi ro bằng độ đo `F-beta` trên tập kiểm định và đối chiếu trên tập kiểm thử. | Quý, Trân | Bảng hiệu chuẩn ngưỡng và bảng đối chiếu tập kiểm thử. |
| `T11` | Tuần 12 – 13 | Hoàn thiện bản cuối `SecureScan-AI`, cập nhật trọng số `+5%`, kiểm thử tích hợp toàn hệ thống và chụp ảnh minh họa. | Nguyên, Trân, Quý | Ứng dụng `SecureScan-AI` bản hoàn chỉnh và ảnh kiểm thử. |
| `T12` | Tuần 13 – 14 | Biên soạn, rà soát chéo báo cáo cuối kỳ `CT250H`, hoàn thiện slide và chuẩn bị trình diễn sản phẩm. | Trân, Quý, Nguyên | Báo cáo cuối kỳ `CT250H`, slide và kịch bản trình diễn. |

Trong quá trình triển khai thực tế, nhóm đã gặp và xử lý 04 rủi ro kỹ thuật có ảnh hưởng trực tiếp đến chất lượng mô hình cũng như độ ổn định của phần mềm (Bảng 1.3).

**Bảng 1.3:** Tổng hợp các rủi ro thực tế và biện pháp xử lý trong dự án.

| Mã rủi ro | Mô tả rủi ro gặp phải | Mức độ ảnh hưởng | Nguyên nhân chính | Biện pháp khắc phục đã áp dụng |
|:-:|:---|:-:|:---|:---|
| `R-01` | Sụt giảm `5%–8%` chỉ số `mAP@50-95` ở các lần chạy đầu của `YOLO11s` và `YOLOv9s`. | Cao | Dùng `optimizer=AdamW` với học suất mặc định quá lớn `lr0=0,01`, gây sốc trọng số ở giai đoạn khởi động. | Áp dụng giao thức dò học suất `Pilot Probe` trong 12 epoch cho cả 4 kiến trúc mới, khóa `warmup_bias_lr=0,0` và lịch giảm `cos_lr=True`. |
| `R-02` | Tỷ lệ báo động giả đạt `5,20%–8,53%` khi huấn luyện chỉ bằng tập dương tính `Sixray-4` và kiểm thử trên hành lý sạch. | Cao | Tập `Sixray-4` gần như không có ảnh hành lý sạch, nên mô hình dễ dự đoán nhầm trên nền nhiễu. | Thu thập ảnh sạch từ `OpenDataLab/SIXray`, chuẩn hóa cùng phân phối nén JPEG và thực hiện đối chứng huấn luyện kèm `5%` ảnh sạch trên 5/5 mô hình; `FPR` tổng ở mức `3,27%–4,67%` và `FPR` mức ĐỎ ở mức `0,40%–0,93%`. |
| `R-03` | Gián đoạn phiên huấn luyện đám mây do giới hạn 12 giờ trên Kaggle và ngắt kết nối Colab. | Trung bình | Các kiến trúc nặng như `RT-DETR-L` và `YOLOv10x` cần nhiều giờ huấn luyện cho 100 epoch trên GPU T4. | Lưu checkpoint định kỳ `last.pt`, cấu hình tự động khôi phục `resume=True`, ánh xạ đường dẫn dữ liệu và phân tải huấn luyện song song giữa các thành viên. |
| `R-04` | Lỗi nạp thư viện `PyTorch` trên Windows do xung đột DLL với `PyQt5` và lỗi quyền truy cập `.git` khi khởi chạy ứng dụng. | Trung bình | Thứ tự nạp thư viện động giữa `PyQt5` và `PyTorch` trên Windows; thư viện `Ultralytics` kiểm tra thư mục `.git` cấp hệ thống. | Nạp `torch` trước `PyQt5` tại điểm khởi chạy chính `main.py`, cách ly thư mục cấu hình tạm và bổ sung lớp bảo vệ xử lý đường dẫn an toàn khi nạp trọng số. |

---

## 1.5. BỐ CỤC BÁO CÁO

Phần còn lại của báo cáo được tổ chức thành ba chương chính tiếp nối nhau từ nền tảng lý thuyết đến kết quả triển khai và tổng kết đánh giá.

Chương 2 với chủ đề Cơ sở lý thuyết trình bày tổng quan các nghiên cứu liên quan về soi chiếu an ninh X-quang, nguyên lý ảnh X-quang năng lượng kép, đặc điểm kiến trúc của 5 mô hình phát hiện đối tượng sử dụng trong đề tài, hệ thống độ đo đánh giá gồm độ chính xác, tỷ lệ báo động giả và độ trễ đơn luồng, cùng các công cụ công nghệ được lựa chọn.

Chương 3 với chủ đề Kết quả ứng dụng và thực nghiệm trình bày đặc tả yêu cầu phần mềm `SRS` kèm sơ đồ và đặc tả Use Case, thiết kế kiến trúc ứng dụng `SecureScan-AI` gồm sơ đồ kiến trúc ba tầng, sơ đồ cơ sở dữ liệu, sơ đồ lớp và sơ đồ hoạt động, thiết kế chuẩn hóa dữ liệu và quy trình thực nghiệm nhiều giai đoạn, kế hoạch kiểm thử và phân tích kết quả thực nghiệm cùng kết quả chạy ứng dụng thực tế.

Chương 4 với chủ đề Kết luận và hướng phát triển tổng kết các kết quả đạt được đối chiếu với mục tiêu ban đầu, đưa ra khuyến nghị lựa chọn mô hình theo cấu hình phần cứng triển khai, phân tích thẳng thắn các hạn chế kỹ thuật còn tồn tại và đề xuất hướng cải tiến trong tương lai.

---

### Tài liệu tham khảo được trích dẫn trong Chương 1 *(đối chiếu danh mục đầy đủ tại [`TAI_LIEU_THAM_KHAO_IEEE.md`](TAI_LIEU_THAM_KHAO_IEEE.md))*
- `[1]` C. Miao *et al.*, "SIXray: A Large-scale Security Inspection X-ray Benchmark for Prohibited Item Discovery in Overlapping Images," *CVPR*, 2019, pp. 2119–2128. doi: [10.1109/CVPR.2019.00222](https://doi.org/10.1109/CVPR.2019.00222).
- `[2]` S. Akçay and T. P. Breckon, "Towards automatic threat detection: A survey of advances of deep learning within X-ray security imaging," *Pattern Recognit.*, vol. 122, Art. no. 108245, 2022. doi: [10.1016/j.patcog.2021.108245](https://doi.org/10.1016/j.patcog.2021.108245).
- `[3]` D. Velayudhan *et al.*, "Recent Advances in Baggage Threat Detection: A Comprehensive and Systematic Survey," *ACM Comput. Surv.*, vol. 55, no. 8, Art. no. 165, Jan. 2023. doi: [10.1145/3549932](https://doi.org/10.1145/3549932).
- `[6]` G. Jocher, A. Chaurasia, and J. Qiu, *Ultralytics YOLOv8*, v8.0.0, 2023. Available: https://github.com/ultralytics/ultralytics
- `[7]` G. Jocher and J. Qiu, *Ultralytics YOLO11*, v11.0.0, 2024. Available: https://github.com/ultralytics/ultralytics
- `[9]` C.-Y. Wang, I.-H. Yeh, and H.-Y. M. Liao, "YOLOv9: Learning What You Want to Learn Using Programmable Gradient Information," *ECCV*, 2024. doi: [10.1007/978-3-031-72751-1_1](https://doi.org/10.1007/978-3-031-72751-1_1).
- `[10]` A. Wang *et al.*, "YOLOv10: Real-Time End-to-End Object Detection," *NeurIPS*, vol. 37, pp. 107984–108011, 2024. doi: [10.52202/079017-3429](https://doi.org/10.52202/079017-3429).
- `[11]` Y. Zhao *et al.*, "DETRs Beat YOLOs on Real-time Object Detection," *CVPR*, 2024, pp. 16965–16974. doi: [10.1109/CVPR52733.2024.01605](https://doi.org/10.1109/CVPR52733.2024.01605).
- `[18]` *ISO/IEC/IEEE 29148:2018(E)*, Systems and software engineering — Life cycle processes — Requirements engineering, Nov. 2018. doi: [10.1109/IEEESTD.2018.8559686](https://doi.org/10.1109/IEEESTD.2018.8559686).
