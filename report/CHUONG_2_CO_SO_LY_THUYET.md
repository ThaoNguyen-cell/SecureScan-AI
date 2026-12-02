# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT

## 2.1. TỔNG QUAN NGHIÊN CỨU VÀ THỰC TIỄN LIÊN QUAN

### 2.1.1. Thực tiễn công nghệ soi chiếu an ninh hàng không

Tại các cảng hàng không quốc tế hiện đại theo chuẩn kiểm định **TSA** tại Hoa Kỳ và **ECAC C3** tại châu Âu, ngành an ninh hàng không không dựa vào một thuật toán phát hiện 2D đơn lẻ mà kết hợp nhiều lớp công nghệ để giảm đồng thời tỷ lệ bỏ sót và áp lực cho nhân viên soi chiếu [2], [3].

Lớp công nghệ đầu tiên là chụp cắt lớp vi tính 3D, viết tắt là `CT`. Hệ thống quay nguồn phát tia X 360 độ quanh kiện hành lý để tái tạo khối ảnh 3D và đo chính xác mật độ vật liệu, cho phép nhân viên xoay và cắt lớp kiểm tra vật bị che khuất. Tuy nhiên, chi phí đầu tư, kích thước thiết bị và yêu cầu tính toán cho mô hình AI 3D rất cao.

Lớp công nghệ thứ hai là X-quang đa góc nhìn kết hợp tín hiệu thô 16-bit. Máy ghi nhận đồng thời hai góc chiếu vuông góc từ trên xuống và nhìn ngang, giúp khắc phục tình trạng vật mỏng như lưỡi dao bị biến thành vệt mảnh khi nằm nghiêng cạnh.

Lớp công nghệ thứ ba là hệ thống phát hiện tự động kết hợp soi chiếu từ xa, gọi tắt là `APIDS` và `Remote Screening`. Thuật toán AI đóng vai trò đánh dấu nhanh vật thể nghi ngờ và phân luồng kiện hành lý về phòng soi chiếu tập trung yên tĩnh, giúp giảm mệt mỏi tâm lý cho nhân viên mà vẫn giữ nguyên tắc con người ra quyết định cuối cùng.

Lớp công nghệ thứ tư là công cụ lọc vật liệu tương tác và chèn ảnh mối đe dọa ảo `TIP`. Phần mềm cho phép nhân viên bật tắt tách lớp hữu cơ, vô cơ, kim loại hoặc tăng cường vùng tối nhằm quan sát các vùng chồng lấp dày đặc, đồng thời đánh giá độ tỉnh táo của nhân viên thông qua việc chèn ngẫu nhiên ảnh vật cấm ảo.

Trong bức tranh thực tiễn trên, ứng dụng `SecureScan-AI` của đề tài mô phỏng một phiên bản thu gọn cho trạm soi chiếu 2D: kết hợp lõi AI phát hiện đối tượng đa kiến trúc ở mức cơ bản, bộ lọc vật liệu tương tác 6 chế độ qua module `MaterialAnalyzer` và phân cấp cảnh báo 3 mức theo nguyên tắc hỗ trợ con người ra quyết định.

### 2.1.2. Nghiên cứu học thuật trên bộ dữ liệu SIXray và các khía cạnh đánh giá thực tế

Sự ra đời của bộ dữ liệu quy mô lớn **SIXray** do Miao và cộng sự công bố tại `CVPR 2019` [1] — gồm hơn 1 triệu ảnh X-quang với tỷ lệ mất cân bằng rất mạnh giữa hành lý sạch và hành lý có vật cấm — đã đặt nền móng chuẩn cho nghiên cứu học sâu trong soi chiếu an ninh. Các khảo sát hệ thống của Akçay và Breckon [2] cũng như Velayudhan và cộng sự [3] chỉ ra ba thách thức chính của bài toán này gồm chồng lấp và che khuất dày đặc, biến thiên mạnh về góc xoay và tỷ lệ của vật mảnh đặc biệt là dao, cùng tỷ lệ báo động giả cao khi chuyển từ tập huấn luyện giàu mẫu dương sang môi trường hành lý sạch.

Trong giai đoạn 2024–2026, nhiều nghiên cứu đã tập trung cải tiến họ `YOLO` và so sánh với họ `Transformer` trên `SIXray`. Chẳng hạn, Wang và cộng sự năm 2024 [4] đề xuất tích hợp cấu trúc `GELAN`, cơ chế chú ý đa tỷ lệ `EMA` và hàm mất mát `Inner-CIoU` trên nền `YOLOv8` để xử lý vật thể chồng lấp. Gần đây hơn, Cani và cộng sự năm 2026 [5] thực hiện đánh giá so sánh rộng giữa nhiều họ mạng phát hiện đối tượng trên ảnh X-quang an ninh.

Tuy nhiên, trong bối cảnh xây dựng phần mềm mô phỏng hỗ trợ soi chiếu, nhiều nghiên cứu học thuật vẫn còn ba khía cạnh ít được đánh giá đồng thời. Trước hết, các công bố thường chỉ báo cáo `mAP` trên tập dương tính mà ít đo trực tiếp tỷ lệ báo động giả `FPR` trên tập hành lý sạch độc lập và ít quy đổi sang độ chính xác cảnh báo thực tế trong bối cảnh mất cân bằng `1:100`. Kế đến, tốc độ suy luận thường được báo cáo ở chế độ xử lý lô lớn trên GPU cao cấp, ít đo đạc độ trễ đơn luồng `batch=1` kèm các phân vị `P50`, `P95`, `IQR` trên cả `CPU` lẫn GPU phổ thông. Cuối cùng, nhiều nghiên cứu chỉ dùng một ngưỡng tin cậy cố định chung cho mọi lớp, ít khảo sát việc hiệu chuẩn ngưỡng riêng theo mức độ rủi ro giữa nhóm vũ khí nguy hiểm gồm `Gun`, `Knife` và nhóm dụng cụ thông thường gồm `Pliers`, `Scissors`, `Wrench`. Chuỗi thực nghiệm của đề tài tập trung khảo sát bổ sung ba khía cạnh trên trong phạm vi tập dữ liệu `SIXray` và kịch bản mô phỏng 2D.

---

## 2.2. ẢNH X-QUANG NĂNG LƯỢNG KÉP VÀ CÁC KIẾN TRÚC PHÁT HIỆN ĐỐI TƯỢNG

### 2.2.1. Nguyên lý ảnh X-quang năng lượng kép

Máy soi chiếu hành lý sân bay sử dụng kỹ thuật X-quang hai mức năng lượng: chùm tia X đi qua hành lý được ghi nhận ở hai dải năng lượng thấp và cao. Tỷ số suy hao giữa hai dải năng lượng cho phép ước lượng số nguyên tử hiệu dụng $Z_{\text{eff}}$ của vật chất, từ đó mã hóa thành ảnh màu giả lập tiêu chuẩn hỗ trợ nhân viên soi chiếu nhận biết nhanh bản chất vật liệu [2].

Theo quy ước màu X-quang tiêu chuẩn, vùng màu cam hoặc nâu ứng với vật liệu hữu cơ có $Z_{\text{eff}} < 10$, bao gồm quần áo, giấy tờ, nhựa, thực phẩm, chất lỏng hoặc chất nổ hữu cơ. Vùng màu xanh lá ứng với vật liệu vô cơ và hợp kim nhẹ có $10 \le Z_{\text{eff}} < 20$ như nhôm, thủy tinh, gốm, pin và linh kiện điện tử. Vùng màu xanh lam đậm đến đen ứng với kim loại nặng có độ cản quang cao $Z_{\text{eff}} \ge 20$ như sắt, thép, đồng và chì — đây là đặc trưng phổ màu chính của súng, dao và dụng cụ kim loại.

Khác với ảnh tự nhiên chụp bằng camera RGB thông thường, ảnh X-quang là ảnh truyền qua: các vật thể không che khuất nhau theo bề mặt mờ đục đơn thuần mà cộng dồn độ hấp thụ tia X dọc theo tia chiếu. Do đó, khi một lưỡi dao mỏng nằm chồng lên khung kim loại dày hoặc quay cạnh song song với tia chiếu, biên vật thể trở nên rất mờ, đặc biệt trên các tập dữ liệu công khai đã chuyển sang định dạng JPEG 8-bit như `Sixray-4`.

### 2.2.2. Họ kiến trúc CNN một giai đoạn

Họ kiến trúc **YOLO** thực hiện dự đoán trực tiếp vị trí khung bao và xác suất lớp trong một lần truyền xuôi, giúp đạt tốc độ suy luận cao và phù hợp triển khai thời gian thực trên cả GPU lẫn CPU. Các phiên bản hiện đại sử dụng trong đề tài đều áp dụng thiết kế không dùng khung neo và đầu dự đoán tách nhánh, nhưng có những cải tiến kiến trúc khác nhau rõ rệt.

Kiến trúc **`YOLOv8s`** [6] sử dụng khối trích xuất đặc trưng `C2f` kết hợp dòng gradient phong phú hơn so với `C3` trước đó, đầu dự đoán tách nhánh kèm hàm mất mát `Distribution Focal Loss` và `CIoU`. Trong đề tài, `YOLOv8s` đóng vai trò mô hình mốc chuẩn để đối chiếu với các kiến trúc mới hơn.

Kiến trúc **`YOLOv9s`** [9] đề xuất mạng kết hợp lớp hiệu quả tổng quát `GELAN` kết hợp cơ chế thông tin gradient lập trình được `PGI` nhằm hạn chế hiện tượng thất thoát thông tin đặc trưng khi đi qua các lớp sâu. Cơ chế này có ý nghĩa rõ rệt đối với các vật thể mảnh và nhỏ như lưỡi dao trong ảnh X-quang.

Kiến trúc **`YOLOv10x`** [10] loại bỏ bước hậu xử lý khử cực đại cục bộ `NMS` nhờ chiến lược gán nhãn kép nhất quán — kết hợp nhánh một-nhiều hỗ trợ học đặc trưng lúc huấn luyện và nhánh một-một lúc suy luận — cùng các khối tích chập tách chiều và cơ chế chú ý cục bộ `PSA`. Trong đề tài, phiên bản cỡ lớn `YOLOv10x` được dùng để đối chiếu trực tiếp với `RT-DETR-L` ở cùng phân khúc dung lượng khoảng `61–63 MB`.

Kiến trúc **`YOLO11s`** [7], [8] thay khối `C2f` bằng khối `C3k2` linh hoạt kích thước nhân tích chập nhằm tối ưu tốc độ, đồng thời bổ sung khối chú ý không gian `C2PSA` sau tầng `SPPF`. Thiết kế này giúp mạng tập trung tốt hơn vào các vùng không gian chứa vật thể bị che khuất trong khi vẫn giữ số tham số gọn ở mức `9,43` triệu tham số.

### 2.2.3. Họ kiến trúc lai Transformer không NMS

Kiến trúc **DETR** do Carion và cộng sự giới thiệu tại `ECCV 2020` [12] mở ra hướng phát hiện đối tượng đầu-cuối bằng cơ chế tự chú ý toàn cục và gán cặp một-một theo thuật toán Hungary, loại bỏ hoàn toàn bước hậu xử lý `NMS`. Tuy nhiên, DETR nguyên bản có tốc độ suy luận chậm và hội tụ lâu.

Kiến trúc **`RT-DETR`** do Zhao và cộng sự công bố tại `CVPR 2024` [11] khắc phục nút thắt tốc độ đó bằng hai thành phần chính. Thành phần thứ nhất là bộ mã hóa lai hiệu quả tách rời hai phép tính: chỉ áp dụng cơ chế tự chú ý nội tỷ lệ `AIFI` trên bản đồ đặc trưng mức sâu nhất, nơi kích thước không gian nhỏ nhưng giàu ngữ nghĩa toàn cục, sau đó hợp nhất đặc trưng đa tỷ lệ bằng khối tích chập `CCFM`. Thành phần thứ hai là cơ chế chọn truy vấn nhận thức `IoU`, ưu tiên chọn các đặc trưng có cả điểm phân loại lẫn độ chính xác vị trí cao để khởi tạo truy vấn cho bộ giải mã Transformer.

Đối với bài toán X-quang an ninh, cơ chế chú ý toàn cục giúp `RT-DETR-L` liên kết các đoạn rời rạc của một vật thể bị che khuất một phần như cán và lưỡi dao nằm vắt qua vật kim loại khác, đồng thời cơ chế khớp một-một tạo ra phân bố điểm tin cậy tách bạch rõ hơn so với các mô hình dựa trên `NMS`.

### 2.2.4. So sánh tổng quan 5 kiến trúc sử dụng trong đề tài

Đặc điểm kỹ thuật, cơ chế hậu xử lý, số tham số và vai trò của 5 kiến trúc phát hiện đối tượng được đối chuẩn trong đề tài được tổng hợp tại Bảng 2.1.

**Bảng 2.1:** So sánh đặc điểm kỹ thuật của 5 kiến trúc phát hiện đối tượng được đối chuẩn trong đề tài.

| Kiến trúc | Họ mạng | Đặc trưng kỹ thuật chính | Hậu xử lý NMS | Số tham số (M) | Dung lượng trọng số (MB) | Vai trò trong đề tài |
|:---|:---|:---|:-:|:-:|:-:|:---|
| **`YOLOv8s`** [6] | CNN 1 giai đoạn | Khối `C2f`, Decoupled Head, `DFL` | Có | 11,14 | 21,46 | Mô hình mốc chuẩn |
| **`YOLO11s`** [7], [8] | CNN + Spatial Attention | Khối `C3k2`, `SPPF`, chú ý không gian `C2PSA` | Có | 9,43 | 18,27 | Đại diện nhẹ tốc độ cao trên GPU |
| **`YOLOv9s`** [9] | CNN 1 giai đoạn | `GELAN` + `PGI` chống mất thông tin gradient | Có | **7,29** | **14,51** | Đại diện siêu nhẹ tối ưu cho CPU |
| **`YOLOv10x`** [10] | CNN 1 giai đoạn cỡ lớn | Gán nhãn kép, `PSA` | **Không** | 31,66 | 61,12 | Đối trọng CNN cỡ lớn không NMS |
| **`RT-DETR-L`** [11] | Lai CNN – Transformer | Hybrid Encoder `AIFI` + `CCFM`, khớp Hungary | **Không** | 32,82 | 63,17 | Đại diện Transformer giàu ngữ cảnh toàn cục |

### 2.2.5. Tối ưu hóa huấn luyện với AdamW và Cosine Annealing

Trong quá trình huấn luyện mạng học sâu, đề tài sử dụng bộ tối ưu `AdamW` với tách biệt suy giảm trọng số [14] kết hợp lịch giảm học suất theo hàm cô-sin `cos_lr=True` [15]. Việc tách biệt suy giảm trọng số khỏi bước cập nhật gradient thích ứng giúp cải thiện khả năng tổng quát hóa so với `Adam` cổ điển. Tuy nhiên, `AdamW` rất nhạy với học suất khởi tạo `lr0` ở các lớp đầu vào và hệ số `warmup_bias_lr`; nếu giữ học suất mặc định của `SGD` ở mức `0,01`, trọng số tiền huấn luyện dễ bị phá vỡ trong các epoch đầu. Vì vậy, đề tài áp dụng giao thức dò học suất ngắn hạn 12 epoch với `warmup_bias_lr = 0,0` trước khi huấn luyện toàn phần 100 epoch.

---

## 2.3. HỆ THỐNG ĐỘ ĐO ĐÁNH GIÁ VÀ CƠ SỞ HIỆU CHUẨN NGƯỠNG

### 2.3.1. Các độ đo phát hiện đối tượng và tỷ lệ bỏ sót

Chất lượng dự đoán khung bao được xác định dựa trên chỉ số giao trên hợp `IoU` giữa khung dự đoán $B_p$ và khung nhãn chuẩn $B_{gt}$:

$$\text{IoU} = \frac{|B_p \cap B_{gt}|}{|B_p \cup B_{gt}|}$$

Tại ngưỡng khớp chuẩn $\text{IoU} \ge 0,50$, mỗi dự đoán được phân thành Đúng dương tính $TP$, Báo động giả $FP$, và mỗi vật thể thật bị bỏ sót là Âm tính giả $FN$. Từ đó xác định các độ đo chuẩn theo MS COCO [13]. Độ chính xác dự đoán `Precision`, ký hiệu $P = TP / (TP + FP)$, đo tỷ lệ dự đoán đúng trong tổng số cảnh báo phát ra. Tỷ lệ phát hiện `Recall`, ký hiệu $R = TP / (TP + FN)$, đo tỷ lệ vật phẩm cấm được phát hiện trong tổng số vật phẩm cấm thực tế. Phần bù của `Recall` là tỷ lệ bỏ sót `FNR`, chỉ số an ninh quan trọng nhất đối với nhóm ĐỎ gồm súng và dao:

$$\text{FNR} = 1 - R = \frac{FN}{TP + FN}$$

Để đánh giá tổng hợp chất lượng khung bao và phân loại trên toàn dải ngưỡng tin cậy, đề tài sử dụng `mAP@0.5` và `mAP@50-95`. Chỉ số `mAP@0.5` tính trung bình diện tích dưới đường cong Precision–Recall trên cả 5 lớp tại ngưỡng $\text{IoU} = 0,50$, phản ánh khả năng phát hiện đúng loại vật phẩm. Chỉ số `mAP@50-95` tính trung bình chặt hơn trên 10 ngưỡng $\text{IoU}$ từ `0,50` đến `0,95` bước `0,05`, đánh giá đồng thời khả năng phát hiện và độ sát của khung bao.

Cần phân biệt rõ rằng `mAP` đo năng lực tổng quát của mô hình trên toàn dải ngưỡng tin cậy, trong khi `Precision`, `Recall`, `FNR` và `FPR` phụ thuộc trực tiếp vào ngưỡng vận hành `conf` được chọn khi triển khai.

### 2.3.2. Tỷ lệ báo động giả và quy đổi độ chính xác thực tế

Để đánh giá sát môi trường sân bay — nơi đại đa số hành lý là hành lý sạch — đề tài đo tỷ lệ báo động giả mức ảnh `FPR` trên tập kiểm thử sạch độc lập $N_{\text{neg}} = 1.500$ ảnh không chứa vật cấm:

$$\text{FPR}_{\text{all}} = \frac{N_{\text{FP\_img}}}{N_{\text{neg}}} \times 100\%, \qquad \text{FPR}_{\text{RED}} = \frac{N_{\text{FP\_RED\_img}}}{N_{\text{neg}}} \times 100\%$$

Trong đó $\text{FPR}_{\text{RED}}$ chỉ tính các ảnh sạch bị báo nhầm vào nhóm nguy hiểm cao là `Gun` hoặc `Knife`, vốn buộc phải dừng băng chuyền ngay lập tức.

Khi triển khai thực tế với tỷ lệ 1 kiện hành lý có vật cấm trên $k$ kiện hành lý sạch, chẳng hạn $k = 10$ hoặc $k = 100$, độ chính xác thực tế của mỗi lần chuông báo động reo được ước lượng theo định lý Bayes:

$$\text{Precision}_{1:k} = \frac{R}{R + k \cdot \text{FPR}}$$

Công thức (2.4) cho thấy ở tỷ lệ `1:100`, khi giảm `FPR` đi một nửa thì tỷ lệ cảnh báo có giá trị thực tế tăng mạnh, trực tiếp hạn chế tình trạng nhờn cảnh báo cho nhân viên soi chiếu.

### 2.3.3. Độ đo hiệu năng triển khai đơn luồng

Trên dây chuyền soi chiếu, từng kiện hành lý đi qua máy quét nối tiếp nhau nên ứng dụng phải xử lý theo chế độ đơn luồng `batch = 1`. Do thời gian suy luận thực tế chịu biến động bởi hệ điều hành và hàng đợi thiết bị, đề tài không chỉ báo cáo giá trị trung bình kèm độ lệch chuẩn mà đo đầy đủ phân bố độ trễ trên toàn bộ `831` ảnh thật.

Trong phân bố đó, trung vị `P50` và khoảng tứ phân vị `IQR` bằng $P_{75} - P_{25}$ phản ánh tốc độ điển hình và độ ổn định, ít bị méo bởi các điểm ngoại lai. Các phân vị đuôi `P95` và `P99` phản ánh độ trễ ở nhóm ảnh chậm nhất nhằm kiểm soát hiện tượng giật cục trên băng chuyền. Tốc độ khung hình `FPS` được tính bằng thương số của `1000` chia cho độ trễ trung bình tính bằng mili-giây.

### 2.3.4. Cơ sở toán học cho hiệu chuẩn ngưỡng tin cậy theo mức độ rủi ro

Thay vì chọn ngưỡng vận hành cố định `0,35` theo cảm tính cho tất cả các lớp, đề tài áp dụng cơ sở toán học của độ đo $F_\beta$-score theo van Rijsbergen năm 1979 [19] để hiệu chuẩn bộ ngưỡng riêng $\tau^* = \{\tau_1^*, \dots, \tau_5^*\}$ hoàn toàn trên tập hiệu chuẩn `Validation`, độc lập với tập kiểm thử để tránh rò rỉ dữ liệu:

$$F_\beta(c, \tau) = (1 + \beta^2) \cdot \frac{P_c(\tau) \cdot R_c(\tau)}{\beta^2 P_c(\tau) + R_c(\tau)}$$

Với mỗi lớp $c$, ngưỡng tối ưu được chọn bằng quét lưới $\tau \in [0,05; 0,95]$ với bước nhảy `0,01` theo nguyên tắc bất đối xứng rủi ro an ninh. Đối với nhóm cảnh báo ĐỎ gồm `Gun` và `Knife`, hệ số được đặt là $\beta = 2$, tức ưu tiên trọng số cho `Recall` gấp 4 lần `Precision` nhằm giảm tối đa nguy cơ bỏ sót vũ khí nguy hiểm. Đối với nhóm cảnh báo VÀNG gồm `Pliers`, `Scissors` và `Wrench`, đề tài khảo sát hai cấu hình là $\beta = 1$ cân bằng giữa độ chính xác và độ bao phủ, cùng $\beta = 0,5$ ưu tiên `Precision` nhằm hạn chế báo động giả gây ùn tắc băng chuyền, đặc biệt từ lớp `Scissors`.

---

## 2.4. CÔNG CỤ VÀ CÔNG NGHỆ SỬ DỤNG

Các công cụ và thư viện được lựa chọn trong đề tài nhằm cân bằng giữa hiệu năng xử lý học sâu, tính ổn định khi triển khai ứng dụng desktop trên Windows, khả năng lưu trữ lịch sử soi chiếu và khả năng tái lập thực nghiệm (Bảng 2.2).

**Bảng 2.2:** Danh sách công cụ, thư viện và lý do lựa chọn trong dự án `SecureScan-AI`.

| Nhóm | Công cụ / Thư viện | Vai trò trong dự án | Lý do lựa chọn |
|:---|:---|:---|:---|
| **Lõi học sâu** | `Python 3.10+`, `PyTorch` [16] | Xây dựng, huấn luyện và suy luận mạng nơ-ron. | Hỗ trợ tốt cả CPU đa luồng lẫn GPU CUDA, hệ sinh thái nghiên cứu chuẩn mực. |
| **Framework phát hiện** | `Ultralytics` [6], [7] | Giao diện thống nhất huấn luyện và đối chuẩn cả 5 kiến trúc `YOLO` và `RT-DETR`. | Cho phép kiểm soát đồng nhất siêu tham số, pipeline tiền xử lý và đánh giá giữa 5 họ mạng. |
| **Xử lý ảnh** | `OpenCV` [17], `NumPy` | Đọc ảnh X-quang, phân tách mặt nạ màu `HSV`, lọc `LAB/CLAHE`, đo mật độ cản quang `MaterialAnalyzer`. | Tốc độ xử lý nhanh ở mức mili-giây, phù hợp chạy song song với luồng băng chuyền. |
| **Giao diện Desktop** | `PyQt5` | Xây dựng ứng dụng `SecureScan-AI` gồm `ConveyorWindow`, `XRayCanvas`, `PassengerTVWindow`, `LoginDialog`, `HistoryDialog`. | Nhẹ, chạy độc lập trên Windows không cần trình duyệt, hỗ trợ tốt vẽ đồ họa 2D và đa luồng `QThread`. |
| **Cơ sở dữ liệu** | `SQLite 3` (`sqlite3`) | Lưu trữ 5 bảng chuẩn hóa gồm tài khoản ca trực, lịch sử soi chiếu, chi tiết khung bao, quyết định nhân viên kèm đường dẫn kho ảnh và `SHA-256`. | Nhúng sẵn trong Python, không cần cài server ngoài, hỗ trợ đầy đủ khóa ngoại `FK`, ràng buộc `CHECK`, tốc độ ghi dưới `2 ms/lượt`. |
| **Dữ liệu & Huấn luyện** | `Roboflow`, `OpenDataLab`, `Google Colab`, `Kaggle` | Quản lý phiên bản tập `Sixray-4`, tải gói ảnh sạch gốc `SIXray` và huấn luyện trên GPU đám mây `T4`, `L4`, `A100`. | Đảm bảo khả năng tải dữ liệu minh bạch, tái lập thực nghiệm và tận dụng GPU đám mây cho 100 epoch. |

---

### Tài liệu tham khảo được trích dẫn trong Chương 2 *(đối chiếu danh mục đầy đủ tại [`TAI_LIEU_THAM_KHAO_IEEE.md`](TAI_LIEU_THAM_KHAO_IEEE.md))*
- `[1]` C. Miao *et al.*, "SIXray: A Large-scale Security Inspection X-ray Benchmark for Prohibited Item Discovery in Overlapping Images," *CVPR*, 2019, pp. 2119–2128. doi: [10.1109/CVPR.2019.00222](https://doi.org/10.1109/CVPR.2019.00222).
- `[2]` S. Akçay and T. P. Breckon, "Towards automatic threat detection: A survey of advances of deep learning within X-ray security imaging," *Pattern Recognit.*, vol. 122, Art. no. 108245, 2022. doi: [10.1016/j.patcog.2021.108245](https://doi.org/10.1016/j.patcog.2021.108245).
- `[3]` D. Velayudhan *et al.*, "Recent Advances in Baggage Threat Detection: A Comprehensive and Systematic Survey," *ACM Comput. Surv.*, vol. 55, no. 8, Art. no. 165, Jan. 2023. doi: [10.1145/3549932](https://doi.org/10.1145/3549932).
- `[4]` A. Wang *et al.*, "Improved YOLOv8 for Dangerous Goods Detection in X-ray Security Images," *Electronics*, vol. 13, no. 16, Art. no. 3238, Aug. 2024. doi: [10.3390/electronics13163238](https://doi.org/10.3390/electronics13163238).
- `[5]` J. Cani *et al.*, "Illicit Object Detection in X-Ray Imaging Using Deep Learning Techniques: A Comparative Evaluation," *IEEE Access*, vol. 14, pp. 27171–27208, 2026. doi: [10.1109/ACCESS.2026.3663982](https://doi.org/10.1109/ACCESS.2026.3663982).
- `[6]` G. Jocher, A. Chaurasia, and J. Qiu, *Ultralytics YOLOv8*, v8.0.0, 2023. Available: https://github.com/ultralytics/ultralytics
- `[7]` G. Jocher and J. Qiu, *Ultralytics YOLO11*, v11.0.0, 2024. Available: https://github.com/ultralytics/ultralytics
- `[8]` R. Khanam and M. Hussain, "YOLOv11: An Overview of the Key Architectural Enhancements," *arXiv:2410.17725*, Oct. 2024. doi: [10.48550/arXiv.2410.17725](https://doi.org/10.48550/arXiv.2410.17725).
- `[9]` C.-Y. Wang, I.-H. Yeh, and H.-Y. M. Liao, "YOLOv9: Learning What You Want to Learn Using Programmable Gradient Information," *ECCV*, 2024. doi: [10.1007/978-3-031-72751-1_1](https://doi.org/10.1007/978-3-031-72751-1_1).
- `[10]` A. Wang *et al.*, "YOLOv10: Real-Time End-to-End Object Detection," *NeurIPS*, vol. 37, pp. 107984–108011, 2024. doi: [10.52202/079017-3429](https://doi.org/10.52202/079017-3429).
- `[11]` Y. Zhao *et al.*, "DETRs Beat YOLOs on Real-time Object Detection," *CVPR*, 2024, pp. 16965–16974. doi: [10.1109/CVPR52733.2024.01605](https://doi.org/10.1109/CVPR52733.2024.01605).
- `[12]` N. Carion *et al.*, "End-to-End Object Detection with Transformers," *ECCV*, 2020, pp. 213–229. doi: [10.1007/978-3-030-58452-8_13](https://doi.org/10.1007/978-3-030-58452-8_13).
- `[13]` T.-Y. Lin *et al.*, "Microsoft COCO: Common Objects in Context," *ECCV*, 2014, pp. 740–755. doi: [10.1007/978-3-319-10602-1_48](https://doi.org/10.1007/978-3-319-10602-1_48).
- `[14]` I. Loshchilov and F. Hutter, "Decoupled Weight Decay Regularization," *ICLR*, 2019. Available: https://openreview.net/forum?id=Bkg6RiCqY7
- `[15]` I. Loshchilov and F. Hutter, "SGDR: Stochastic Gradient Descent with Warm Restarts," *ICLR*, 2017. Available: https://openreview.net/forum?id=Skq89Scxx
- `[16]` A. Paszke *et al.*, "PyTorch: An Imperative Style, High-Performance Deep Learning Library," *NeurIPS*, vol. 32, pp. 8024–8035, 2019. Available: https://proceedings.neurips.cc/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html
- `[17]` G. Bradski, "The OpenCV Library," *Dr. Dobb's Journal of Software Tools*, vol. 25, no. 11, pp. 120–123, 2000. Available: https://opencv.org/
- `[19]` C. J. van Rijsbergen, *Information Retrieval*, 2nd ed. Newton, MA, USA: Butterworth-Heinemann, 1979, ISBN: `0-408-70929-4`.
