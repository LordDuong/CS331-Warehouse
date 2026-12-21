# Ôn tập bảo vệ — TV1 đến TV4

> Cập nhật 16/12/2026. Bản này trùng nội dung với trang Docs "Ôn tập bảo vệ — TV1 đến TV4" (5 tab: Phần chung, TV1, TV2, TV3, TV4); ở đây mọi chỗ `file.py:dòng` là link bấm được. Số dòng ứng với code ở commit hiện tại; sửa code thì kiểm lại.

Tài liệu này giúp TV1–TV4 hiểu đủ để giảng module của mình và giải thích đúng chỗ trên trang demo. Tab này là phần chung cả bốn người phải nắm; mỗi người học thêm tab riêng của mình. Mọi con số đã được chạy lại trên code hiện tại, phương pháp `bt_mrv_fc`, bảng chặng A\*.

## Mục lục

- [Phần chung — cả bốn người](#phần-chung--cả-bốn-người)
- [TV1 — Đường đi](#tv1--đường-đi-m1-tìm-đường-m2-tìm-đường-có-pin)
- [TV2 — Bộ giải CSP](#tv2--bộ-giải-csp-m3-bộ-giải-m4-lịch-base)
- [TV3 — Mô hình pin](#tv3--mô-hình-pin-m5-lịch-có-pin-bộ-vét-cạn)
- [TV4 — Tích hợp và thí nghiệm](#tv4--tích-hợp-và-thí-nghiệm-m0-kiểu-dữ-liệu-m6-tích-hợp-m7-thí-nghiệm)

---

## Phần chung — cả bốn người

### Cách dùng tài liệu

Mỗi người đọc tab Phần chung trước, rồi đọc tab của mình. Tab của mỗi người có cùng các mục dưới đây.

| Mục | Có gì | Dùng để |
| --- | --- | --- |
| Bạn phụ trách gì | module, file code, khu vực trên trang demo | biết phạm vi phải nắm |
| Kiến thức | giảng lại từ đầu, kèm ví dụ chạy tay trên kho demo | hiểu bản chất, không học vẹt |
| Đọc code | các hàm theo thứ tự đọc, giải thích từng đoạn | giảng được code khi bị hỏi |
| Trên trang demo | bấm gì, màn hình hiện gì, nói câu gì | trình bày trơn tru |
| Thí nghiệm | thí nghiệm làm gì, đọc con số thế nào | trả lời phần kết quả |
| Câu hỏi | câu hỏi hay gặp, kèm câu trả lời mẫu | tập trả lời thành tiếng |
| Tự kiểm | bài tập nhỏ có đáp án | biết mình đã hiểu chưa |

Thứ tự học gợi ý, khoảng 4 buổi:

1. Buổi 1: đọc hết tab này, nhất là Từ điển và phần tự tính bảng chặng. Vẽ lại kho demo ra giấy.
2. Buổi 2: đọc mục Kiến thức trong tab của mình. Tự làm lại mọi ví dụ bằng tay trước khi nhìn kết quả.
3. Buổi 3: mở code theo mục Đọc code, đọc song song với lời giải thích. Chạy các lệnh test được nêu.
4. Buổi 4: mở app, bấm theo mục Trên trang demo. Làm hết Tự kiểm, rồi tập hỏi chéo theo cặp.

Cách đọc chỗ code: [`warehouse/search.py:78`](../warehouse/search.py#L78) nghĩa là file [`warehouse/search.py`](../warehouse/search.py), dòng 78, tính từ thư mục gốc của repo. Trong file này mỗi chỗ như vậy là một link, bấm vào là mở đúng dòng. Ký hiệu § là số mục trong đặc tả [`docs/spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md).

Khi bảo vệ, nhóm demo bằng **trang web** [`web/`](../web/) (giao diện chính từ 16/12/2026, đặc tả §1 và §15). App Streamlit (`uv run streamlit run app.py`) là bản dự phòng, và là nơi duy nhất chạy lại được thí nghiệm bản nhanh. Hai giao diện gọi chung một code Python nên mọi con số giống hệt nhau. Mục "Trên trang demo" trong tab của mỗi người ghi cả hai: phần trang web trước, phần Streamlit sau.

### Từ điển ký hiệu và thuật ngữ

Gặp ký hiệu lạ ở bất kỳ tab nào thì tra bảng này. Ví dụ đều lấy từ kho demo ở mục ngay sau.

#### Kho, ô và đường đi

| Ký hiệu, từ | Nghĩa bằng lời thường | Ví dụ trên kho demo |
| --- | --- | --- |
| ô (hàng, cột) | Một vị trí trên lưới. Hàng 0 ở trên cùng, cột 0 ở bên trái, đếm từ 0. | (3, 4) là hàng 3, cột 4: chỗ depot |
| `#` | Kệ hàng, robot không đi qua được | cả hàng 0 là kệ |
| `.` | Ô thường, đi vào mất 1 phút | (4, 4) |
| `~` | Ô chậm, đi vào mất 5 phút | (5, 4) và (6, 4) |
| ô kề | 4 ô trên, dưới, trái, phải; không đi chéo. Code luôn xét theo thứ tự lên, xuống, trái, phải. | ô kề đi được của (4, 4): (3, 4), (5, 4), (4, 5) |
| τ (đọc là "tau") | Thời gian đi **vào** một ô. Ô xuất phát không tính. | τ(ô thường) = 1, τ(ô chậm) = 5 |
| e | Pin tốn khi đi vào một ô. Ở đề này e = τ: đi 1 phút tốn 1 đơn vị pin. | depot → A mất 8 phút, tốn 8 pin |
| depot | Chỗ robot xuất phát và quay về trong mỗi slot | (3, 4) |
| task | Một đơn lấy hàng: robot đi từ depot tới ô lấy hàng rồi về depot | A, B, C, D |
| chặng | Đường đi giữa hai điểm. T(u, v) là thời gian, E(u, v) là pin của chặng đó. | T(depot, A) = 8 |
| đi-về | T(depot, p) + T(p, depot): thời gian một chuyến làm task | A: 8 + 8 = 16 phút |
| bảng chặng (`LegTable`) | Bảng thời gian, pin và đường đi của mọi cặp điểm (depot, các ô lấy hàng, các trạm sạc) | xem mục "Tự tính bảng chặng" |

#### Lịch làm việc

| Ký hiệu, từ | Nghĩa bằng lời thường | Ví dụ trên kho demo |
| --- | --- | --- |
| slot | Một khung thời gian. Mỗi robot làm tối đa 1 việc trong một slot và phải về depot trước khi slot hết. | 3 slot |
| m | Số slot | m = 3 |
| L_j | Độ dài slot j, tính bằng phút | L_1 = 16, L_2 = 12, L_3 = 16 |
| T_j | Phút bắt đầu slot j | T_1 = 0, T_2 = 16, T_3 = 28 |
| cửa sổ [e_t, l_t] | Task t chỉ được làm trong các slot từ e_t tới l_t | A có [1, 1]: chỉ Slot 1 |
| eligible | Robot nào được phép làm task đó | C chỉ R2 làm được |
| available | Robot làm việc ở những slot nào | R1, R2 làm cả 3 slot |
| after | Thứ tự: "B after A" nghĩa là slot của B phải lớn hơn slot của A | B phải sau A |

#### Pin

| Ký hiệu, từ | Nghĩa bằng lời thường | Ví dụ trên kho demo |
| --- | --- | --- |
| B_max | Dung lượng pin tối đa | 26 |
| b0 | Pin lúc bắt đầu ngày | 26 |
| b, b′ | Pin đầu slot và pin cuối slot | R1 ở Slot 1: b = 26, b′ = 10 |
| ρ (đọc là "rô") | Tốc độ sạc: số đơn vị pin nạp được mỗi phút | ρ = 1 |
| μ (đọc là "muy") | Pin dự trữ: pin không bao giờ được thấp hơn mức này | μ = 0 |
| trạm sạc | Ô robot đứng để sạc. Mỗi trạm bật hoặc tắt được. | K (1, 4) bật, L (3, 2) tắt |
| refill | Công tắc giả định: đầu mỗi slot pin tự đầy lại | mặc định tắt |
| 5 hoạt động | Việc robot làm trong một slot: `direct` (làm task, không sạc), `pre` (sạc trước rồi làm task), `post` (làm task rồi sạc), `charge` (chỉ đi sạc), `idle` (nghỉ) | R1 ở Slot 2, tab 2 bước 2: `charge` tại K |
| F_a | Hàm chuyển pin: biết pin đầu slot và hoạt động a thì tính ra pin cuối slot | `charge(K)` ở Slot 2: 10 → 14 |

#### Bài toán thỏa ràng buộc (CSP)

| Ký hiệu, từ | Nghĩa bằng lời thường | Ví dụ trên kho demo |
| --- | --- | --- |
| CSP | Bài toán gồm biến, miền và ràng buộc. Giải là chọn cho mỗi biến một giá trị sao cho mọi ràng buộc đều đúng. | xếp 4 task vào (robot, slot) |
| biến | Thứ cần quyết định. Bản Base: mỗi task là một biến. | biến A |
| miền | Các giá trị một biến còn có thể nhận | miền A = {(R1, 1), (R2, 1)} |
| ràng buộc | Điều kiện các giá trị phải thỏa | hai task không cùng (robot, slot) |
| U1–U4 | Lọc đơn: xóa giá trị sai trước khi giải, mỗi lần chỉ nhìn một biến | U2: chuyến dài hơn slot thì xóa |
| C1–C5 | Ràng buộc giữa nhiều biến, kiểm trong lúc giải | C1: mỗi robot tối đa 1 task mỗi slot |
| `bt`, `bt_mrv`, `bt_mrv_fc` | Ba cách giải: backtracking thuần; thêm MRV; thêm MRV và forward checking | mặc định `bt_mrv_fc` |
| `calls` (lời gọi) | Số lần vào hàm đệ quy của bộ giải | Base demo: 5 |
| `backtracks` | Số lần một lời gọi (không phải gốc) thất bại và quay lui | Base demo: 0 |
| `solved` | Tìm được lịch | tab 1 mặc định |
| `infeasible` | Đã xét hết mọi khả năng: chứng minh không có lịch | Slot 1 = 15 phút |
| `timeout` | Hết giờ trước khi xét hết, nên chưa kết luận |  |

#### Tìm kiếm

| Ký hiệu, từ | Nghĩa bằng lời thường | Ví dụ trên kho demo |
| --- | --- | --- |
| frontier | Danh sách ô đã thấy nhưng chưa mở rộng |  |
| mở rộng (`expanded`) | Lấy một ô ra khỏi frontier để xét các ô kề. Đếm cả lần lấy ô đích. | A\* từ depot tới A: 14 |
| g(c) | Thời gian đã đi từ ô xuất phát tới ô c |  |
| h(c) | Ước lượng thời gian còn lại từ c tới đích (heuristic) | từ depot tới A: h = 4 |
| f(c) | g(c) + h(c), dùng trong A\* |  |
| Manhattan | Chênh lệch hàng cộng chênh lệch cột (lấy giá trị dương): số bước ít nhất nếu không có kệ | depot (3, 4) tới A (7, 4): 4 |

### Bài toán và kho demo

Kho có 2 robot và 4 đơn lấy hàng (task); một ngày chia thành 3 slot. Trong mỗi slot, mỗi robot làm tối đa một việc: đi từ depot tới ô lấy hàng rồi quay về depot trước khi slot hết. Hệ thống phải trả lời ba câu:

1. Đi đường nào nhanh nhất? Đây là phần tìm đường, của TV1.
2. Task nào giao cho robot nào, làm ở slot nào? Đây là phần xếp lịch bằng CSP, của TV2.
3. Nếu robot có pin giới hạn và có trạm sạc thì xếp lịch thế nào; không xếp được thì vì sao? Đây là phần pin của TV3 và phần chẩn đoán của TV4.

#### Kho demo (đặc tả §12.1)

Thuộc lòng hình này: hầu hết câu hỏi đều quay về nó.

```text
cột     0 1 2 3 4 5 6 7 8
hàng 0  # # # # # # # # #
hàng 1  # # # # K # # # #
hàng 2  # # # # . # # # #
hàng 3  # # L . 0 # # # #
hàng 4  # # # # . . . C .
hàng 5  . . . # ~ # . . B
hàng 6  . . . # ~ # . . .
hàng 7  . . . . A . . . D
```

- `0` là depot (3, 4). A (7, 4), B (5, 8), C (4, 7), D (7, 8) là các ô lấy hàng.
- K (1, 4) và L (3, 2) là trạm sạc, chỉ có ở tab 2 "Base + pin". Trong file JSON, hai ô này là ô thường; trạm được khai báo riêng ở phần `energy`.
- Hai ô chậm `~` ở (5, 4) và (6, 4) nằm ngay trên đường thẳng từ depot xuống A.

| Task | Ô lấy hàng | Robot được làm | Cửa sổ slot | Phải sau |
| --- | --- | --- | --- | --- |
| A | (7, 4) | R1, R2 | [1, 1] | — |
| B | (5, 8) | R1, R2 | [1, 3] | A |
| C | (4, 7) | chỉ R2 | [1, 3] | — |
| D | (7, 8) | R1, R2 | [1, 2] | — |

Hai robot R1, R2 làm cả 3 slot. Slot dài 16, 12, 16 phút, bắt đầu ở phút 0, 16, 28. Tab 2 thêm pin: B_max = b0 = 26 cho cả hai robot, ρ = 1 pin/phút, μ = 0, trạm K bật, trạm L tắt.

#### Tự tính bảng chặng bằng tay

Ví dụ depot → A có hai cách đi:

| Cách đi | Các ô đi vào | Thời gian |
| --- | --- | --- |
| Thẳng xuống | (4,4) 1 phút + (5,4) 5 + (6,4) 5 + (7,4) 1 | 4 bước, 12 phút |
| Vòng bên phải | (4,4), (4,5), (4,6), (5,6), (6,6), (7,6), (7,5), (7,4), mỗi ô 1 phút | 8 bước, 8 phút |

Đường nhanh nhất là đường vòng, 8 phút. Chiều về cũng 8 phút, nên đi-về A = 16 phút. Làm tương tự cho các điểm khác:

| Từ depot tới | Một đường ngắn nhất | Thời gian = pin | Đi-về |
| --- | --- | --- | --- |
| A (7, 4) | vòng phải qua (4,6) và (7,6) | 8 | 16 |
| B (5, 8) | (4,4) sang phải tới (4,8), xuống (5,8) | 6 | 12 |
| C (4, 7) | (4,4) sang phải tới (4,7) | 4 | 8 |
| D (7, 8) | (4,4) sang (4,8), xuống tới (7,8) | 8 | 16 |
| K (1, 4) | (2,4), (1,4) | 2 | 4 |
| L (3, 2) | (3,3), (3,2) | 2 | 4 |

K và L nằm trong ngõ cụt cạnh depot. Đường từ trạm tới bất kỳ đâu đều phải qua depot, nên T(K, p) = T(depot, p) + 2; ví dụ K → A = 10 phút. Hệ quả: ghé trạm trong một chuyến luôn tốn thêm đúng 4 phút (2 phút vào, 2 phút ra).

#### So đi-về với độ dài slot

Một task chỉ nằm được trong slot đủ dài và nằm trong cửa sổ của nó:

| Task | Đi-về | Slot đủ dài (16, 12, 16) | Cửa sổ, thứ tự | Còn lại |
| --- | --- | --- | --- | --- |
| A | 16 | 1, 3 | [1, 1] | chỉ Slot 1 |
| B | 12 | 1, 2, 3 | [1, 3], sau A | Slot 2 hoặc 3 |
| C | 8 | 1, 2, 3 | [1, 3] | 1, 2, 3 (chỉ R2) |
| D | 16 | 1, 3 | [1, 2] | chỉ Slot 1 |

Từ bảng này đã đoán được lịch Base. A và D đều phải ở Slot 1, nên phải do hai robot khác nhau làm. B làm ở Slot 2 hoặc 3; C do R2 làm ở slot nào R2 còn rảnh. Lịch thật chương trình ra: Slot 1 R1 làm A, R2 làm D; Slot 2 R1 làm B, R2 làm C; Slot 3 cả hai nghỉ.

### Chương trình chạy thế nào

Câu cần thuộc: *bộ tìm đường tính thời gian và pin của mọi chặng; CSP chỉ đọc bảng chặng đó để gán task vào (robot, slot); planner ghép lại thành thời gian biểu, hoặc chứng minh vô nghiệm và nói vì sao.*

| Bước | File | Làm gì | Ra gì trên kho demo | Ai giảng |
| --- | --- | --- | --- | --- |
| 1. Đọc dữ liệu | [`warehouse/instance_io.py`](../warehouse/instance_io.py) | đọc file JSON, kiểm lỗi, tạo đối tượng `Instance` | [`data/assignment_instance.json`](../data/assignment_instance.json) thành `Instance` có 2 robot, 4 task | TV4 |
| 2. Lưới | [`warehouse/grid.py`](../warehouse/grid.py) | biết ô nào đi được, đi vào mất bao lâu, ô kề là ô nào | τ(5, 4) = 5 | TV1 |
| 3. Bảng chặng | [`warehouse/search.py`](../warehouse/search.py) | chạy A\* (hoặc thuật toán được chọn) cho mọi cặp điểm | T(depot, A) = 8, đi-về A = 16 | TV1 |
| 4. Dựng CSP | [`warehouse/scheduling.py`](../warehouse/scheduling.py) (Base); [`warehouse/scheduling_energy.py`](../warehouse/scheduling_energy.py) và [`warehouse/battery.py`](../warehouse/battery.py) (có pin) | tạo biến, lọc miền, liệt kê ràng buộc; chỉ đọc bảng chặng | miền A = {(R1, 1), (R2, 1)} | TV2 (Base), TV3 (pin) |
| 5. Giải CSP | [`warehouse/csp.py`](../warehouse/csp.py) | backtracking, có thể thêm MRV và forward checking | `solved`, 5 lời gọi, 0 backtrack | TV2 |
| 6. Ghép kết quả | [`warehouse/planner.py`](../warehouse/planner.py) | từ phép gán ra thời gian biểu và lộ trình; vô nghiệm thì chẩn đoán | Slot 1: R1 làm A, R2 làm D | TV4 |
| 7. Hiển thị, thí nghiệm | `app.py`, [`ui/`](../ui/), [`experiments/`](../experiments/) | vẽ bản đồ, Gantt, biểu đồ pin; chạy 6 thí nghiệm ra [`results/`](../results/) | trang demo | TV5 (giao diện), TV4 (thí nghiệm) |

Có một nhánh riêng nằm ngoài đường ống trên: [`warehouse/energy.py`](../warehouse/energy.py) và [`warehouse/search_energy.py`](../warehouse/search_energy.py), tức tìm đường có pin (TV1). Nhánh này dùng cho form "Tìm đường có pin" ở tab 2, và cho lớp energy map. Planner **không** gọi nhánh này; lý do nằm ở tab TV1.

Ba điều rút ra từ bảng:

1. CSP không tự tìm đường; nó chỉ đọc bảng chặng.
2. Đổi bản đồ thì bảng chặng đổi, nên lịch đổi theo. Không có con số nào viết cứng.
3. Mỗi bước có một người phụ trách. Bị hỏi về bước nào thì người của bước đó trả lời.

### Năm câu ai cũng phải trả lời

Ai đứng trên bục cũng có thể bị hỏi các câu này. Học ý, rồi nói bằng lời của mình.

**1. Có viết cứng đường đi hay thời gian vào code không?**

Không. Bộ xếp lịch chỉ đọc thời gian từ bảng chặng, mà bảng chặng do thuật toán tìm đường tính từ bản đồ. Đặt thêm một kệ ở (6, 6) là đường vòng tới A bị chặn: đi-về A tăng từ 16 lên 20 phút và lịch thành vô nghiệm. Test chứng minh: [`tests/test_planner_base.py:129`](../tests/test_planner_base.py#L129) (`test_durations_come_from_legs_not_hardcoded`).

**2. Các thuật toán có tự cài không?**

Có. Code trong [`warehouse/`](../warehouse/) chỉ được import thư viện chuẩn của Python và các module của chính nó. Cấm networkx, python-constraint, ortools và mọi thư viện tìm kiếm, CSP, đồ thị. Có test đọc mã nguồn (phân tích AST) để bắt import sai: [`tests/test_architecture.py`](../tests/test_architecture.py).

**3. "Vô nghiệm" và "hết thời gian" khác nhau thế nào?**

`infeasible` nghĩa là bộ giải đã xét hết cây tìm kiếm mà không thấy lịch nào: đây là chứng minh. `timeout` nghĩa là hết giờ khi chưa xét xong, nên chưa kết luận gì. Chương trình không bao giờ gộp hai trường hợp này. Trên trang, vô nghiệm hiện khung đỏ "Vô nghiệm (đã chứng minh)", hết giờ hiện khung vàng "Hết thời gian — chưa kết luận".

**4. Bản Base liên quan bản có pin thế nào?**

Base là trường hợp riêng của Base + pin (§3). Cho pin vô hạn và không có trạm: mọi ràng buộc pin luôn đúng, không có trạm để sạc, nên chỉ còn chế độ `direct`. Khi đó bản có pin ra đúng kết quả của Base. Test: [`tests/test_scheduling_energy.py:307`](../tests/test_scheduling_energy.py#L307). Trên trang: tab 2 bước 1 (B_max = 30) ra đúng lịch của tab 1.

**5. Làm sao biết kết quả đúng?**

Có ba bộ kiểm độc lập, viết lại từ đặc tả và không gọi code được kiểm:

- [`tests/brute_force.py`](../tests/brute_force.py): thử mọi khả năng (vét cạn) trên instance nhỏ, so kết luận với CSP. Khớp 320 seed × 3 phương pháp.
- [`tests/schedule_validator.py`](../tests/schedule_validator.py): đi lại từng ô của lịch, kiểm thời gian, pin không dưới μ, sạc đúng trạm.
- [`ui/validation.py`](../ui/validation.py): 6 điều kiện của đề, hiện ở khung "Kiểm tra lịch" trên tab 1.

**Câu phụ hay gặp: "Code viết có AI hỗ trợ, em có tự hiểu không?"** (điểm còn mở §22)

Cách trả lời an toàn nhất là giảng được từng dòng code của module mình. Vì vậy mục "Đọc code" trong tab của mỗi người là bắt buộc, không phải đọc thêm.

**Câu phụ 2: "Trang web có viết lại thuật toán bằng JavaScript không?"**

Không. Trình duyệt chạy chính các file Python trong [`warehouse/`](../warehouse/) nhờ Pyodide (Python được dịch sang WebAssembly). JavaScript chỉ sửa dữ liệu, gửi sang Python qua [`web/bridge.py`](../web/bridge.py), rồi vẽ và phát lại kết quả Python trả về. Có test kiểm trang chỉ được gọi 8 hàm của `bridge.py`. Vì vậy số trên trang web và trên Streamlit luôn giống nhau. Câu này thuộc TV5, nhưng ai đứng demo cũng có thể bị hỏi.

**Câu phụ 3: "Sao thời gian (ms) trên trang khác bảng thí nghiệm?"**

Trên trang, Python chạy trong WebAssembly nên chậm hơn, và trình duyệt chỉ đo chính xác tới 0,1 ms (dưới mức đó trang ghi "< 0,1 ms"). Số tốc độ chính thức là của Exp 1 và Exp 2, chạy bằng Python thường trên máy. Các số khác (bước, phút, ô mở rộng, lời gọi, quay lui) thì trùng khớp tuyệt đối.

### Trang demo: bố cục và ai nói phần nào

Có hai giao diện. Cả hai gọi chung một code Python, nên cùng một dữ liệu thì ra cùng một con số.

| Giao diện | Vai trò khi bảo vệ | Mở bằng |
| --- | --- | --- |
| Trang web [`web/`](../web/) | **giao diện chính**: vẽ kho bằng chuột, robot chạy có hoạt hình, phát lại thuật toán từng bước, 114 câu hỏi đáp | hai lệnh ở mục ngay dưới |
| App Streamlit `app.py` | **dự phòng** khi trang web lỗi; nơi duy nhất chạy lại thí nghiệm bản nhanh | `uv run streamlit run app.py` |

#### Mở trang web

Trong thư mục repo, chạy lệnh đóng gói (gom code Python của nhóm thành một file cho trình duyệt):

```bash
uv run python web/build.py
```

Rồi chạy máy chủ file tĩnh:

```bash
uv run python -m http.server 8600 --directory web
```

Mở `http://localhost:8600` bằng Chrome, Edge hoặc Firefox bản mới. Đợi tới khi góc phải trên cùng hiện chấm xanh "Pyodide 314.0.8" (khoảng 1–2 giây). Pyodide là Python đã được dịch sang WebAssembly: trình duyệt chạy chính các file trong [`warehouse/`](../warehouse/), còn JavaScript chỉ vẽ.

Lần đầu mở cần mạng để tải Pyodide. Để không phụ thuộc mạng phòng bảo vệ, làm trước một lần theo [`docs/milestones/MS15-web-interactive-demo.md`](milestones/MS15-web-interactive-demo.md) mục 10: tải `pyodide-core-314.0.8.tar.bz2` và giải nén vào `web/vendor/pyodide/`. Khi đó góc phải ghi "bản offline".

#### Năm màn hình của trang web

Ngay dưới thanh tiêu đề có năm nút, mỗi nút mở một màn hình:

| Màn hình | Có gì | Ai nói chính |
| --- | --- | --- |
| 1. Kho & lịch Base | bản đồ vẽ được bằng chuột, 5 nút bước demo Base, bảng slot / robot / task, nút "Lập lịch", kết quả, Gantt, kiểm tra lịch, robot chạy theo phút | TV2 (kết quả, số lời gọi), TV4 (chẩn đoán, sửa dữ liệu), TV1 (bảng chuyến đi-về) |
| 2. Base + pin | như màn hình 1, thêm 7 nút bước pin, thông số pin và trạm, biểu đồ pin, bảng chế độ hoạt động, ma trận chặng, lớp energy map, form "Tìm đường có pin" | TV3 (pin từng bước), TV4 (chẩn đoán), TV1 (energy map, tìm đường có pin) |
| 3. Tìm đường từng bước | phát lại thuật toán từng ô một, hai thuật toán đặt cạnh nhau, bảng so sánh 5 thuật toán | TV1 |
| 4. Thí nghiệm | 4 thẻ thí nghiệm, mỗi thẻ có câu "nên nhìn gì", bảng tóm tắt và biểu đồ | người phụ trách: Exp 1 là TV1; Exp 2, 2+ là TV2; Exp 3+ phần A, C là TV3; phần B, D, E là TV4 (cột DFS của phần E: TV5) |
| 5. Hỏi đáp bảo vệ | 124 câu hỏi kèm gợi ý trả lời, lọc theo người, ô tìm kiếm | ai bị hỏi thì mở |

#### Những thứ dùng chung ở mọi màn hình

- **Thanh trên cùng** thay cho thanh bên của Streamlit: ô "Tìm đường" (A\*, UCS, BFS, DFS, Greedy), ô "Phương pháp CSP" (Backtracking + MRV + FC, Backtracking + MRV, Backtracking), thanh "Giới hạn CSP" (1–60 giây, mặc định 10) và nút "⏹ Dừng" để huỷ phép tính đang chạy.
- **Thuật ngữ:** rê chuột lên tên một thuật ngữ (chữ có gạch chân, ví dụ "Lời gọi CSP", "Cửa sổ [e, l]") thì hiện một câu giải thích; bấm vào thì mở ngăn bên phải, có ví dụ bằng số trên kho demo. Trang có 51 thuật ngữ như vậy. Bí từ khi bị hỏi thì dùng chỗ này.
- **"Vì sao có kết quả này?"** nằm ngay dưới kết quả: Python viết ra từng lý do, ví dụ "A: đi-về 20 phút, nhưng Slot 1 chỉ dài 16 phút".
- **Nút "Thuyết minh"** ở màn hình 1 và 2 dẫn đi qua từng bước demo (5 bước Base, 7 bước pin). Mỗi bước có một câu "chỉ vào đâu trên màn hình" để người trình bày đọc theo.
- **Dòng "Kỳ vọng / Thực tế ✓"** hiện sau mỗi lần bấm nút bước: so kết quả vừa tính với kết quả ghi sẵn trong [`warehouse/demo.py`](../warehouse/demo.py).
- **Màn hình 5 lọc theo người:** TV1 29 câu, TV2 21, TV3 17, TV4 29. Mỗi người đọc hết câu của mình trước buổi bảo vệ. Câu nào có nút "Xem trên trang" thì bấm sẽ nhảy tới đúng màn hình, đúng bước.

#### Màn hình 1 "Kho & lịch Base", từ trên xuống

| Khu vực | Có gì | Người nói chính | Người hỗ trợ |
| --- | --- | --- | --- |
| Hàng nút bước demo | 5 nút: "Nạp kho mẫu, tính đường cho mọi task", "Xếp lịch khả thi, vẽ từng chuyến trong slot", "Đổi Slot 1 từ 16 xuống 15 phút", "Khôi phục Slot 1; R1 nghỉ Slot 2", "Khôi phục Slot 1; đặt kệ tại (6, 6)"; thêm nút "Thuyết minh" và "Khôi phục mặc định" | TV2 (vì sao ra kết quả đó) | TV4 (cơ chế nút) |
| "Bản đồ kho & công cụ vẽ" | công cụ Kệ, Ô thường, Ô chậm (kéo chuột để tô), Depot, Task, Xoá điểm; đổi số hàng, cột; Hoàn tác / Làm lại; "Kho mới trống", "Sinh kho ngẫu nhiên" | TV4 | TV1 |
| Thanh chạy dưới bản đồ | "▶ Chạy", lùi / tiến 1 phút, về phút 0, tốc độ, thanh kéo "t = … / 44 phút · Slot …"; robot đi theo lịch, dấu ✓ khi lấy xong hàng | TV2 |  |
| Cột bên phải | "Độ dài các slot"; "Danh sách robot" (ô S1, S2, S3 là slot sẵn sàng); "Danh sách task" (ô lấy, robot được phép, cửa sổ [e, l], làm sau) | TV4 |  |
| Dưới bản đồ | dòng "Dữ liệu kho hợp lệ" hoặc câu báo lỗi; nút "Lập lịch", ô "Tự tính lại", "Hiện lộ trình"; "Tải JSON", "Nạp JSON" | TV4 |  |
| "Kết quả lập lịch" | nhãn Khả thi / Vô nghiệm / Hết thời gian; 4 số: lời gọi CSP, số lần quay lui, thời gian giải CSP, thời gian bảng chặng; "Vì sao có kết quả này?"; chẩn đoán, task liên quan khoanh đỏ trên bản đồ | TV2 (các số) | TV4 (chẩn đoán) |
| Bảng và biểu đồ | "Biểu đồ Gantt", "Kiểm tra lịch độc lập (6 điều kiện Base)", "Thời gian biểu (robot × slot)", "Bảng chuyến đi-về (round trip)" có cột "Slot khả thi" | TV2 (Gantt, kiểm tra lịch), TV1 (bảng chuyến đi-về) |  |

#### Màn hình 2 "Base + pin": thêm gì so với màn hình 1

| Khu vực | Có gì | Người nói chính |
| --- | --- | --- |
| Hàng nút bước demo | 7 nút, từ "Bước 1: B_max = 30 (lịch Base vẫn đúng)" tới "Bước 6b: b0(R2) = 22, bật thêm trạm L" | TV3 (vì sao), TV4 (chẩn đoán) |
| "Danh sách robot" | thêm cột B_max và b₀; ô "Đặt B_max chung (và b₀)" với nút "Áp dụng cho mọi robot" | TV3 |
| "Thông số pin & trạm sạc" | tốc độ sạc ρ, dự trữ μ, ô "Refill" (đầy pin đầu mỗi slot), bảng trạm K, L với ô "Bật" | TV3 |
| Bản đồ | trạm có ⚡ khi bật, xám nét đứt khi tắt; ô "Lớp energy map"; mỗi robot có thanh pin, chuyển màu cam khi đang sạc, đỏ khi gần cạn | TV1 (energy map), TV3 (thanh pin) |
| "Kết quả lập lịch" | như màn hình 1, thêm dòng "Biến CSP: 10 (4 X + 6 Y)"; khung chẩn đoán ghi "Bước k/5" | TV2 (các số), TV4 (chẩn đoán) |
| Bảng và biểu đồ | Gantt có đoạn sạc gạch chéo, "Biểu đồ pin theo robot", thời gian biểu có pin đầu và cuối, "Ma trận chặng (thời gian / pin)", "Bảng chế độ hoạt động (mode_table)" | TV3; TV1 (ma trận chặng) |
| "Tìm đường có pin (truy vấn độc lập M2)" | chọn điểm đầu, điểm cuối, pin đầu, thuật toán, hai ô cắt tỉa, nút "🔍 Tìm đường có pin" | TV1 |

Ở màn hình 2, nếu thanh trên đang chọn BFS, DFS hay Greedy, trang tự dùng A\* để dựng bảng chặng (quy tắc C12), vì lịch có pin cần chặng tối ưu.

#### Màn hình 3, 4, 5

| Màn hình | Bấm gì | Thấy gì | Người nói |
| --- | --- | --- | --- |
| 3. Tìm đường từng bước | chọn nguồn "Kho hiện tại (Tab 1)" hoặc "Kho ngẫu nhiên (Exp 1)"; tick "So sánh 2 thuật toán song song", chọn Thuật toán 1 và 2; "▶ Chạy", "−1 bước", "+1 bước", "⏮ Đầu", "⏭ Cuối" | ô xanh nhạt là frontier (đã đẩy vào hàng chờ), xanh đậm là đã mở, viền cam là ô vừa mở; xong thì vẽ đường đi; bộ đếm "Mở rộng", "Frontier"; dưới cùng là "Bảng so sánh đủ 5 thuật toán" | TV1 |
| 4. Thí nghiệm | bấm thẻ thí nghiệm, bấm ảnh để phóng to, bấm tên cột để sắp xếp bảng | bảng tóm tắt và biểu đồ đọc từ [`results/`](../results/) (số chính thức). Trang web không chạy lại thí nghiệm; muốn chạy lại thì dùng Streamlit | người phụ trách thí nghiệm |
| 5. Hỏi đáp bảo vệ | nút lọc "TV1 (29)", "TV2 (21)"…; ô tìm kiếm (gõ không dấu cũng được); "Mở tất cả" | câu hỏi, gợi ý trả lời, nguồn trích; nút "Xem trên trang" | ai bị hỏi |

#### Thứ tự trình bày gợi ý (trên trang web)

1. TV4 mở trang, chờ chấm xanh "Pyodide", nói câu tóm tắt luồng chương trình (mục "Chương trình chạy thế nào") và giới thiệu kho demo ở màn hình 1.
2. TV1 sang màn hình 3: kho hiện tại, depot → A, BFS cạnh A\*, bấm "⏭ Cuối". Giải thích vì sao A\* đi 8 phút còn BFS 12 phút. Quay lại màn hình 1, chỉ bảng chuyến đi-về.
3. TV2 ở màn hình 1 bấm lần lượt 5 nút bước (hoặc bấm "Thuyết minh"), đọc nhãn kết quả, số lời gọi và 6 dòng kiểm tra lịch. Ở bước "Đổi Slot 1 từ 16 xuống 15 phút", TV4 đọc chẩn đoán.
4. Một người dùng công cụ Kệ vẽ thêm một kệ bằng chuột, để người xem thấy lịch tính lại ngay.
5. TV3 sang màn hình 2, bấm 7 nút bước. Ở bước 2 bấm "▶ Chạy" để thấy R1 đi sạc ở K, thanh pin lên xuống, vạch thời gian chạy trên Gantt và biểu đồ pin.
6. TV4 đọc chẩn đoán ở bước 3, 4, 6a, rồi mở màn hình 4 tóm tắt thí nghiệm.
7. Khi bị hỏi: mở màn hình 5, gõ từ khoá, bấm "Xem trên trang" nếu câu đó có nút này.

#### Trang Streamlit (dự phòng)

Nếu trang web không chạy (máy không có trình duyệt mới, Pyodide không tải được), mở Streamlit và đi đúng thứ tự trên: tab 1 thay cho màn hình 1 và 3 (phần so sánh 5 thuật toán nằm trong tab 1), tab 2 thay cho màn hình 2. Streamlit cũng là nơi bấm "Chạy bản nhanh" để chạy lại thí nghiệm. Các bảng dưới mô tả bố cục Streamlit.

Mở app: chạy `uv run streamlit run app.py` trong thư mục repo, rồi mở `http://localhost:8501`. Trang có thanh bên trái và hai tab: "Base — đề bài" và "Base + pin". Ảnh chụp tham khảo nằm trong [`docs/milestones/img/`](milestones/img/).

##### Thanh bên "Cấu hình chung"

| Ô điều khiển | Mặc định | Đổi thì phía sau làm gì | Ai giải thích |
| --- | --- | --- | --- |
| Thuật toán tìm đường | A\* | dựng lại bảng chặng bằng thuật toán khác; BFS, DFS, Greedy hiện cảnh báo vì có thể ra đường dài hơn | TV1 |
| Phương pháp giải CSP | `bt_mrv_fc` | giải lại bằng `bt` hoặc `bt_mrv`; kết luận không đổi, chỉ số lời gọi đổi | TV2 |
| Giới hạn thời gian CSP (giây) | 10 | hết giờ thì hiện "Hết thời gian — chưa kết luận" | TV2 |

##### Tab "Base — đề bài", từ trên xuống

| Khu vực | Có gì | Người nói chính | Người hỗ trợ |
| --- | --- | --- | --- |
| Kịch bản demo | 5 nút bước 1 tới 4b, nút "Khôi phục mặc định" | TV2 (vì sao ra kết quả đó) | TV4 (cơ chế nút) |
| Banner "Đang chạy" | mô tả bước, so kết quả kỳ vọng với kết quả thật | TV4 |  |
| Chỉnh dữ liệu | độ dài slot, robot sẵn sàng, đổi loại ô, bảng sửa task | TV4 |  |
| Kết quả | nhãn Khả thi / Vô nghiệm / Hết thời gian, thông điệp chẩn đoán, 4 số đo | TV2 (lời gọi, backtrack) | TV4 (chẩn đoán) |
| Bản đồ kho và lộ trình | đường đi từng robot; "Vị trí robot theo thời gian" | TV1 |  |
| Bảng chặng đi-về | đi, về, tổng, slot khả thi của từng task | TV1 | TV2 |
| Thời gian biểu, Kiểm tra lịch, Biểu đồ Gantt | lịch Robot × Slot, 6 dòng kiểm tra, Gantt | TV2 |  |
| Tìm đường — so sánh 5 thuật toán | bảng 5 thuật toán trên kho hiện tại hoặc kho ngẫu nhiên | TV1 |  |
| Thí nghiệm (Exp 1, Exp 2) | bảng và hình đọc từ [`results/`](../results/) | TV1 (Exp 1), TV2 (Exp 2) | TV4 |

##### Tab "Base + pin", từ trên xuống

| Khu vực | Có gì | Người nói chính | Người hỗ trợ |
| --- | --- | --- | --- |
| Kịch bản demo | 7 nút bước 1 tới 6b | TV3 (vì sao) | TV4 (chẩn đoán) |
| Thông số pin | B_max, ρ, μ, b0 từng robot, bật/tắt trạm, refill | TV3 (ý nghĩa) | TV4 (cơ chế) |
| Chỉnh trạm và dữ liệu | dời trạm, nhập/xuất JSON | TV4 |  |
| Kết quả lịch | nhãn, chẩn đoán "Bước x/5", 4 số đo, số biến X và Y | TV4 (chẩn đoán), TV2 (số đo) | TV3 |
| Thời gian biểu chi tiết | chế độ, trạm, phút sạc, pin đầu/cuối từng slot | TV3 |  |
| Bản đồ, ô tick "Lớp energy map" | đường đi; pin ít nhất từ mỗi ô tới trạm gần nhất | TV1 |  |
| Biểu đồ Gantt (có đoạn sạc), Biểu đồ pin theo robot | đoạn sạc trên Gantt, pin theo thời gian | TV3 |  |
| Bảng chặng: Ma trận chặng, Bảng chế độ hoạt động | thời gian/pin giữa mọi điểm; chế độ nào khả thi cho mỗi task | TV1 (ma trận), TV3 (chế độ) |  |
| Tìm đường có pin (truy vấn độc lập M2) | chọn điểm đầu, điểm cuối, pin, thuật toán, hai cắt tỉa | TV1 |  |
| Thí nghiệm (Exp 2+, Exp 3+) | bảng và hình đọc từ [`results/`](../results/) | TV2 (2+), TV3 (3+ phần A, C), TV4 (3+ phần B, D, E) |  |

### Câu hỏi chéo giữa các thành viên

Mỗi cặp tập hỏi nhau các câu này (§19.1). Người trả lời là người đứng sau trong cột "Cặp".

| Cặp | Người kia có thể hỏi | Câu trả lời |
| --- | --- | --- |
| TV3 hỏi TV2 | Ràng buộc pin cắm vào bộ giải CSP thế nào? | Mỗi robot có một ràng buộc nhiều biến dạng (scope, hàm). Scope gồm mọi biến Y của robot đó và mọi biến X có thể giao cho robot đó. Bộ giải gọi hàm sau mỗi phép gán chạm vào scope; hàm chạy BATTERY_OK. |
| TV3 hỏi TV2 | Forward checking xử lý ràng buộc pin ra sao? | Với mỗi biến chưa gán trong scope, thử gán tạm từng giá trị còn lại rồi gọi BATTERY_OK. Giá trị làm hỏng chuỗi pin bị xóa khỏi miền. Miền rỗng thì quay lui ngay. |
| TV3 hỏi TV1 | Bảng chặng có pin không? Trạm có trong bảng chặng không? | Có. Mỗi chặng lưu riêng thời gian và pin, dù ở đề này hai số bằng nhau. Điểm trong bảng gồm depot, mọi ô lấy hàng và mọi trạm, kể cả trạm đang tắt. |
| TV2 hỏi TV1 | Chọn BFS ở thanh bên thì lịch thay đổi thế nào? | BFS chọn đường ít bước nhất, đi qua 2 ô chậm. Đi-về A và D thành 24 phút, dài hơn Slot 1 (16), nên lịch vô nghiệm với task A, D. |
| TV4 hỏi TV3 | Trường `energy` trong JSON có gì? Exp 3+ đặt pin thế nào? | `energy` có `enabled`, `rho`, `mu`, `refill` và danh sách trạm (id, ô, `active`). Pin từng robot nằm trong phần robot (`B_max`, `b0`). Exp 3+ đặt B_max = b0 = round(α × đi-về trung bình), α từ 0,5 tới 4,0. |
| TV4 hỏi TV2 | Cột lời gọi, backtrack, trạng thái trong CSV đếm thế nào? | Theo §14.4 và C7: `calls` là mỗi lần vào hàm đệ quy; `backtracks` là lời gọi không phải gốc trả về thất bại; `status` là `solved`, `infeasible` hoặc `timeout`. |
| TV4 hỏi TV1 | Kho ngẫu nhiên ở phần so sánh 5 thuật toán có giống kho của Exp 1 không? | Giống. Cả hai gọi cùng `generator.search_case` hoặc `walled_case` với cùng seed, kích thước, mật độ kệ, nên ra cùng một kho. |
| TV1 hỏi TV4 | Vì sao planner không gọi tìm đường có pin để chẩn đoán? | Tìm đường có pin không giới hạn theo slot và được ghé nhiều trạm, nên trả lời câu hỏi khác (§9). Chẩn đoán chỉ dùng bảng chặng và các CSP nới lỏng. |

### Checklist trước buổi bảo vệ

- [ ] Vẽ lại kho demo ra giấy, có tọa độ, không nhìn tài liệu.
- [ ] Nói được đi-về A 16, B 12, C 8, D 16 và vì sao A, D chỉ vào được Slot 1.
- [ ] Nói được câu tóm tắt luồng chương trình và 7 bước.
- [ ] Trả lời thành tiếng 5 câu chung, mỗi câu dưới 1 phút; đọc thêm 3 câu phụ.
- [ ] Mỗi người giảng module của mình 10 phút cho cả nhóm; người khác hỏi bằng mục "Câu hỏi" của tab đó.
- [ ] Mỗi người làm hết mục "Tự kiểm" và đoán đúng trước khi xem đáp án.
- [ ] Chuẩn bị Pyodide offline trên máy demo (MS15 mục 10); tắt mạng, mở lại trang web, góc phải ghi "bản offline".
- [ ] Trên trang web, bấm đủ 5 bước màn hình 1 và 7 bước màn hình 2, thấy dấu ✓ ở dòng "Kỳ vọng / Thực tế" mọi bước; mỗi người đứng đúng khu vực của mình.
- [ ] Mỗi người đọc hết câu của mình ở màn hình 5 "Hỏi đáp bảo vệ".
- [ ] Mở thử Streamlit (`uv run streamlit run app.py`) trên cùng máy để có sẵn đường lui.
- [ ] Chạy `uv run pytest` trên máy dùng để demo, thấy toàn bộ xanh.

---

## TV1 — Đường đi (M1 Tìm đường, M2 Tìm đường có pin)

TV1 giải thích robot tìm đường thế nào: 5 thuật toán trên lưới có ô chậm, bảng chặng mà cả hệ thống dùng, và tìm đường khi robot có pin. Thí nghiệm của TV1 là Exp 1. Đọc tab Phần chung trước tab này.

### Bạn phụ trách gì

| Mục | Nội dung |
| --- | --- |
| Module | M1 Tìm đường, M2 Tìm đường có pin |
| File code | [`warehouse/grid.py`](../warehouse/grid.py), [`warehouse/search.py`](../warehouse/search.py), [`warehouse/energy.py`](../warehouse/energy.py), [`warehouse/search_energy.py`](../warehouse/search_energy.py); phần so sánh 5 thuật toán ở [`ui/route_panel.py`](../ui/route_panel.py) |
| Đặc tả | §6 (tìm đường), §7 (tìm đường có pin) |
| Trên trang demo | thanh bên "Thuật toán tìm đường"; bản đồ; "Bảng chặng đi-về"; "Tìm đường — so sánh 5 thuật toán"; tab 2: "Ma trận chặng", "Lớp energy map", form "Tìm đường có pin" |
| Thí nghiệm | Exp 1 (5 thuật toán trên kho ngẫu nhiên) |
| Học chung với | TV3 (bảng chặng có trường pin), TV2 (chọn BFS thì lịch đổi) |

Khi bị hỏi, bạn phải làm được ba việc: chạy tay 5 thuật toán trên kho demo; giải thích vì sao UCS và A\* cho đường tốt nhất; giải thích hai cách cắt tỉa không làm mất lời giải.

### Kiến thức 1: bài toán tìm đường và 5 thuật toán

#### Bài toán tìm đường (§6)

Một bài toán tìm kiếm có 4 phần. Với kho của nhóm:

| Phần | Nghĩa | Trong kho |
| --- | --- | --- |
| Trạng thái | robot đang ở đâu | một ô (hàng, cột) |
| Hành động | robot có thể làm gì | đi sang 1 trong 4 ô kề không phải kệ |
| Chi phí bước | mỗi hành động tốn bao nhiêu | τ của ô **đi vào**: 1 hoặc 5 phút |
| Kiểm tra đích | khi nào dừng | ô hiện tại là ô đích |

Cả 5 thuật toán chạy cùng một vòng lặp. Chúng chỉ khác nhau ở chỗ lấy ô nào ra khỏi frontier trước:

1. Bỏ ô xuất phát vào frontier.
2. Lấy một ô ra khỏi frontier (pop) và đếm `expanded` thêm 1.
3. Nếu ô đó là đích: dừng, truy ngược đường đi qua bảng "cha".
4. Nếu không: thêm các ô kề vào frontier, ghi "cha" của chúng là ô vừa lấy, rồi quay lại bước 2.

| Thuật toán | Frontier là | Lấy ra trước | Đường tìm được |
| --- | --- | --- | --- |
| BFS | hàng đợi: vào trước ra trước | ô vào sớm nhất, tức ô ít bước nhất | ít **bước** nhất, chưa chắc ít **phút** nhất |
| DFS | ngăn xếp: vào sau ra trước | ô vào muộn nhất, đi sâu theo một hướng | đường nào gặp trước |
| UCS | hàng đợi ưu tiên theo g | ô có g (thời gian đã đi) nhỏ nhất | ít phút nhất (tối ưu) |
| Greedy | hàng đợi ưu tiên theo h | ô trông gần đích nhất | tìm thấy nhanh, chưa chắc tối ưu |
| A\* | hàng đợi ưu tiên theo f = g + h | ô có tổng "đã đi + ước lượng còn lại" nhỏ nhất | ít phút nhất (tối ưu), mở ít ô hơn UCS |

Cả 5 đều đầy đủ trên lưới hữu hạn: có đường thì chắc chắn tìm thấy. Chỉ UCS và A\* bảo đảm đường ít phút nhất.

#### Chạy tay trên kho demo: depot (3, 4) → A (7, 4)

Kết quả thật của chương trình, cũng là bảng trên trang demo:

| Thuật toán | Số bước | Phút | Ô mở rộng | Đường đi |
| --- | --- | --- | --- | --- |
| BFS | 4 | 12 | 11 | thẳng xuống, qua 2 ô chậm |
| DFS | 4 | 12 | 7 | thẳng xuống, sau khi lỡ đi lên K trước |
| UCS | 8 | 8 | 21 | vòng phải |
| Greedy | 4 | 12 | 5 | thẳng xuống |
| A\* | 8 | 8 | 14 | vòng phải |

**BFS** mở các ô theo số bước từ depot. Thứ tự mở: (3,4); rồi (2,4), (4,4), (3,3); rồi (1,4), (5,4), (4,5), (3,2); rồi (6,4), (4,6); rồi (7,4). Ô A cách depot 4 bước theo đường thẳng, nên BFS gặp nó ở "lớp" thứ 4, trước khi thấy đường vòng 8 bước. BFS không nhìn thời gian, nên chọn đường qua 2 ô chậm: 1 + 5 + 5 + 1 = 12 phút.

**DFS** luôn đi tiếp theo hướng đầu tiên (lên). Thứ tự mở: (3,4), (2,4), (1,4); ô (1,4) là ngõ cụt nên DFS quay ra (4,4), (5,4), (6,4), (7,4). Chỉ 7 ô mở rộng, nhưng gặp đường nào đi đường đó: 12 phút. DFS nhanh ở đây là nhờ may, không nhờ thông minh.

**UCS** luôn mở ô có g nhỏ nhất. Các ô có g = 1, 2, 3… quanh depot được mở trước. Ô chậm (5,4) có g = 1 + 5 = 6 nên bị để sau; ô (6,4) có g = 11 nên không bao giờ được mở. UCS mở 21 ô và tới A với g = 8 qua đường vòng. Lúc lấy A ra, mọi ô có g < 8 đều đã được mở, nên chắc chắn không còn đường nào rẻ hơn 8.

**Greedy** chỉ nhìn h, tức khoảng cách Manhattan tới A. Đi thẳng xuống thì h giảm 4, 3, 2, 1, 0, nên Greedy lao thẳng qua 2 ô chậm. Chỉ mở 5 ô, nhưng tốn 12 phút: nó không biết ô chậm đắt vì bỏ qua g.

**A**\* dùng f = g + h. Thứ tự A\* mở ô:

| Thứ tự | Ô | g | h | f = g + h |
| --- | --- | --- | --- | --- |
| 1 | (3,4) depot | 0 | 4 | 4 |
| 2 | (4,4) | 1 | 3 | 4 |
| 3 | (2,4) | 1 | 5 | 6 |
| 4 | (3,3) | 1 | 5 | 6 |
| 5 | (4,5) | 2 | 4 | 6 |
| 6 | (5,4) ô chậm | 6 | 2 | 8 |
| 7 | (1,4) | 2 | 6 | 8 |
| 8 | (3,2) | 2 | 6 | 8 |
| 9 | (4,6) | 3 | 5 | 8 |
| 10 | (5,6) | 4 | 4 | 8 |
| 11 | (6,6) | 5 | 3 | 8 |
| 12 | (7,6) | 6 | 2 | 8 |
| 13 | (7,5) | 7 | 1 | 8 |
| 14 | (7,4) = A | 8 | 0 | 8 |

Đọc bảng: ô chậm (5,4) có f = 8 nên vẫn được mở. Nhưng đi tiếp xuống (6,4) thì g = 11, f = 12 > 8, nên A\* không đi hướng đó mà đi hết đường vòng với f = 8. Khi f bằng nhau, ô nào vào frontier trước thì ra trước. A\* mở 14 ô, ít hơn UCS (21): h kéo A\* về phía A nên nó không mở các ô lệch hướng như (4,7), (4,8), (5,7).

**Câu chốt:** BFS tối thiểu số bước; UCS tối thiểu thời gian; A\* tối thiểu thời gian mà mở ít ô hơn nhờ heuristic; Greedy mở ít ô nhất nhưng không tối ưu; DFS chỉ bảo đảm tìm thấy.

### Kiến thức 2: heuristic, quy ước đếm và bảng chặng

#### Heuristic h(c) = Manhattan(c, đích) × min τ

`min τ` là thời gian nhỏ nhất để đi vào một ô; ở kho demo min τ = 1. Ví dụ h(depot) khi đích là A: Manhattan((3,4), (7,4)) = 4, nhân 1 là 4 phút.

- **Admissible (không bao giờ ước lượng lố):** muốn tới đích phải đi ít nhất "Manhattan" bước, mỗi bước tốn ít nhất min τ. Vậy thời gian thật luôn ≥ h. Ví dụ: h(depot) = 4, thời gian thật = 8.
- **Consistent (nhất quán):** đi một bước từ c sang n thì h giảm tối đa min τ, mà bước đó tốn τ(n) ≥ min τ. Nhờ vậy, khi A\* lấy một ô ra lần đầu, g của ô đó đã nhỏ nhất. Code không cần mở lại ô đã đóng.
- **Nếu nhân với 5 thay vì min τ:** h(depot) = 20 > 8, tức ước lượng lố. A\* có thể bỏ qua đường tốt và mất tính tối ưu. Vì vậy phải nhân với min τ, không phải τ của ô chậm.

#### Quy ước của nhóm (C9, §14.4)

| Quy ước | Nghĩa | Vì sao |
| --- | --- | --- |
| Kiểm tra đích khi **pop**, cho cả 5 thuật toán | chỉ dừng khi lấy ô đích ra khỏi frontier, không dừng lúc vừa thấy nó | với UCS và A\*, lúc mới thấy đích thì đường chưa chắc rẻ nhất; áp dụng cho cả 5 để số ô mở rộng so sánh được |
| `expanded` | đếm mỗi lần pop không bị bỏ qua, tính cả ô đích | ô bị pop lần hai (đã đóng) thì bỏ qua, không đếm |
| Xuất phát trùng đích | `expanded = 1`, đường đi chỉ có 1 ô | pop ô xuất phát là thấy ngay đích |
| Thứ tự ô kề | lên, xuống, trái, phải (`NEIGHBOR_ORDER`) | kết quả giống nhau mỗi lần chạy |
| Hòa ưu tiên | phá bằng bộ đếm chèn: vào trước ra trước | không phụ thuộc thứ tự ngẫu nhiên của bộ nhớ |
| Không tìm thấy | `found=False`, đường rỗng, số bước và chi phí là `None` | quy ước C6 |

#### Bảng chặng (`LegTable`)

Bảng chặng lưu thời gian, pin và đường đi giữa **mọi cặp** điểm có thứ tự: depot, mọi ô lấy hàng, mọi trạm (kể cả trạm tắt). Kho demo ở tab 2 có 7 điểm nên bảng có 7 × 7 = 49 ô.

- Tính bằng thuật toán chọn ở thanh bên, mặc định A\*. Phải dùng UCS hoặc A\* vì cần đường **rẻ nhất**.
- Không giả định đối xứng: tính riêng chiều đi và chiều về. Vì chi phí tính theo ô đi vào, hai chiều có thể khác nhau khi ô đầu và ô cuối có τ khác nhau.
- Pin lưu thành trường riêng (`energy`), dù ở đề này pin bằng thời gian. Muốn đổi mô hình pin thì chỉ sửa một chỗ.
- Chặng không đi được ghi là `Leg(None, None, ())`. Bộ xếp lịch thấy `None` thì loại task đó.
- **Bất đẳng thức tam giác:** T(u, k) + T(k, v) ≥ T(u, v). Đi vòng qua trạm k không bao giờ nhanh hơn đi thẳng. Ví dụ: depot → K → A = 2 + 10 = 12 ≥ 8.

#### Vì sao bảng chặng phải tối ưu

Chọn BFS ở thanh bên: đi-về A và D thành 24 phút (12 + 12), dài hơn Slot 1 (16). Lịch thành vô nghiệm với task A, D, dù lịch thật vẫn tồn tại. DFS còn tệ hơn: đi-về B 36 phút, C 28 phút, cả 4 task đều không xếp được. Vì vậy tab 2 tự chuyển về A\* khi người dùng chọn thuật toán không tối ưu (quy tắc C12, hàm `resolve_energy_algo` ở [`ui/state.py:123`](../ui/state.py#L123)). Test: [`tests/test_planner_base.py:163`](../tests/test_planner_base.py#L163).

### Kiến thức 3: tìm đường có pin (§7)

#### Khác gì tìm đường thường

Khi robot có pin, chỉ biết ô là chưa đủ: cùng một ô, còn 3 pin và còn 20 pin là hai tình huống khác nhau. Vì vậy trạng thái thành **(ô, pin)**.

| Phần | Tìm đường thường | Tìm đường có pin |
| --- | --- | --- |
| Trạng thái | ô | (ô, pin) |
| Hành động "đi" | sang ô kề | sang ô kề, chỉ khi pin còn lại b − e(ô mới) ≥ μ |
| Hành động "sạc" | không có | chỉ ở trạm đang bật và khi b < B_max: pin thành min(B_max, b + ρ), tốn 1 phút |
| Đích | ô đích | ô đích với mức pin bất kỳ |
| Kích thước | số ô | tối đa số ô × (B_max − μ + 1) |

Cả 5 thuật toán chạy được trên không gian mới này. Heuristic giữ nguyên h = Manhattan × min τ. Nó vẫn admissible vì bỏ qua pin và thời gian sạc chỉ làm ước lượng thấp hơn. Nó vẫn consistent vì sạc tốn 1 phút mà không đổi h.

#### Ví dụ trên trang: depot, pin 5 → A, trạm K bật

Đi thẳng tới A cần ít nhất 8 pin, robot chỉ có 5. Đường tìm được:

| Đoạn | Pin | Phút |
| --- | --- | --- |
| depot → (2,4) → K (1,4) | 5 → 3 | 2 |
| sạc 7 phút tại K | 3 → 10 | 7 |
| K → depot → đường vòng → A (10 ô thường) | 10 → 0 | 10 |
| Tổng | tới A còn 0 = μ | 19 |

Kết luận: `with_charge`, 19 phút, 7 phút sạc. Chú ý: robot chỉ sạc **vừa đủ** (7 phút), không sạc đầy, vì mỗi phút sạc cộng vào thời gian cần tối thiểu. Điều này khác với lịch có pin của TV3, nơi robot luôn sạc tối đa.

#### Energy map: pin ít nhất để tới đích hoặc tới trạm

- e_g(c): pin ít nhất để đi từ ô c tới đích.
- e_K(c): pin ít nhất để đi từ ô c tới trạm đang bật gần nhất.

Ví dụ với đích A và trạm K: e_g(depot) = 8, e_K(depot) = 2; e_g(4,4) = 7, e_K(4,4) = 3.

Cách tính: chạy Dijkstra **một lần**, xuất phát từ đích (hoặc từ mọi trạm cùng lúc), trên **đồ thị ngược**. Ta cần khoảng cách từ mọi ô tới một chỗ, nên chạy ngược từ chỗ đó rẻ hơn chạy từ từng ô. Vì chi phí tính theo ô đi vào, cạnh ngược v → u mang chi phí e(v) của ô v.

#### Hai cách cắt tỉa, và vì sao không mất lời giải

**Cắt tỉa energy map.** Bỏ trạng thái (c, b) nếu b − μ < min(e_g(c), e_K(c)). Nghĩa là từ c, với pin b, không tới được đích và cũng không tới được trạm nào để sạc. Trạng thái đó chắc chắn là ngõ cụt, nên bỏ nó không mất lời giải.

Ví dụ: depot, pin 5, đích A, **tắt K**. Đi xuống (4,4) còn 4 pin, nhưng e_g(4,4) = 7 > 4 và không có trạm. Đi lên (2,4) hay sang (3,3) cũng vậy. Mọi bước đi đều bị cắt, nên chỉ có 1 ô mở rộng và kết luận là `insufficient_battery`.

**Cắt tỉa trội (dominance).** Với UCS và A\*: bỏ trạng thái (c, b, g) nếu đã có (c, b′, g′) với b′ ≥ b **và** g′ ≤ g. Trạng thái cũ có pin không ít hơn và tới không muộn hơn, nên làm được mọi thứ trạng thái mới làm được, không tốn hơn. Bỏ trạng thái mới vẫn giữ đường tối ưu. Mỗi ô giữ một "biên Pareto": danh sách các cặp (pin, thời gian) mà không cặp nào trội hơn cặp nào.

Ví dụ: robot đi depot → K → depot mà không sạc, về depot lúc g = 4 còn 1 pin. Trạng thái đầu (depot, 5 pin, g = 0) trội hơn hẳn: nhiều pin hơn và sớm hơn. Trạng thái mới bị bỏ.

Với BFS, DFS, Greedy: bỏ (c, b) nếu đã thăm (c, b′) với b′ ≥ b. Các thuật toán này vốn không tối ưu, nên cắt tỉa chỉ cần giữ được việc "tìm thấy".

Số đo thật, depot pin 5 → A bằng A\*:

| Cắt tỉa energy map | Cắt tỉa trội | Ô mở rộng | Kết quả |
| --- | --- | --- | --- |
| bật | bật | 58 | 19 phút |
| bật | tắt | 69 | 19 phút |
| tắt | bật | 81 | 19 phút |
| tắt | tắt | 111 | 19 phút |

Kết quả không đổi, chỉ số ô phải mở giảm. Đó là bằng chứng cắt tỉa không làm mất lời giải.

#### Bốn kết luận

| Kết luận | Nghĩa | Ví dụ trên trang |
| --- | --- | --- |
| `no_charge` | tới được, không cần sạc | depot, pin 26 → A: 8 phút |
| `with_charge` | tới được, có ghé sạc | depot, pin 5 → A: 19 phút |
| `no_path` | lưới không nối: pin vô hạn cũng không tới | đích bị kệ bao kín |
| `insufficient_battery` | lưới có đường, nhưng pin không đủ | depot, pin 5 → A, tắt K |

Phân biệt hai loại cuối: khi không tìm thấy, code chạy thêm một lần BFS thường, bỏ qua pin. BFS tìm thấy đường thì là thiếu pin; không thấy thì là không có đường.

#### Vì sao planner không dùng tìm đường có pin

Tìm đường có pin trả lời câu "một robot có tới được không". Lịch có pin hỏi câu khác:

- Tìm đường có pin không giới hạn thời gian theo slot, và được ghé nhiều trạm.
- Lịch giới hạn mỗi hoạt động trong một slot, ghé tối đa một trạm, phải về depot.

Vì vậy "tới được nhờ sạc" ở tìm đường có pin không có nghĩa là xếp được vào lịch. Chẩn đoán vô nghiệm (§9) chỉ dùng bảng chặng. Luật R7 cấm [`warehouse/planner.py`](../warehouse/planner.py) import `warehouse.search_energy`, và có test kiểm: [`tests/test_architecture.py:117`](../tests/test_architecture.py#L117).

### Đọc code theo thứ tự

Đọc đúng thứ tự dưới đây, vì mỗi file dựa vào file trước. Mở file ở dòng được ghi và đọc song song với lời giải thích.

#### 1. Lưới: [`warehouse/grid.py`](../warehouse/grid.py)

| Chỗ | Đọc để thấy |
| --- | --- |
| [`warehouse/grid.py:11`](../warehouse/grid.py#L11) `NEIGHBOR_ORDER` | thứ tự ô kề: (−1, 0) lên, (1, 0) xuống, (0, −1) trái, (0, 1) phải |
| [`warehouse/grid.py:100`](../warehouse/grid.py#L100) `passable` | ô nằm trong lưới và không phải kệ |
| [`warehouse/grid.py:107`](../warehouse/grid.py#L107) `tau`, [`warehouse/grid.py:114`](../warehouse/grid.py#L114) `energy` | thời gian và pin khi đi vào ô; ở đề này hai số bằng nhau |
| [`warehouse/grid.py:119`](../warehouse/grid.py#L119) `neighbors` | sinh các ô kề đi được, đúng thứ tự trên |
| [`warehouse/grid.py:130`](../warehouse/grid.py#L130) `min_tau` | τ nhỏ nhất, dùng cho heuristic |

#### 2. Năm thuật toán: [`warehouse/search.py`](../warehouse/search.py)

**`heuristic` ([`warehouse/search.py:20`](../warehouse/search.py#L20)):** một dòng, `manhattan(cell, goal) * grid.min_tau`.

**`bfs` ([`warehouse/search.py:78`](../warehouse/search.py#L78)).** Khi giảng, chỉ ra:

- Frontier là `deque`, lấy ra bằng `popleft()`: vào trước ra trước.
- Bảng `parent` vừa là "cha" vừa là "đã thấy". Một ô được ghi vào `parent` ngay khi **đẩy** vào hàng đợi, nên mỗi ô chỉ vào hàng đợi một lần.
- `expanded += 1` ngay sau khi pop, rồi mới so với đích: đó là quy ước kiểm tra đích khi pop.

**`dfs` ([`warehouse/search.py:114`](../warehouse/search.py#L114)).**

- Frontier là `list` dùng như ngăn xếp, lấy bằng `pop()`.
- Ngăn xếp lưu cặp (ô, cha). Ô chỉ được đánh dấu `visited` khi được lấy ra, nên một ô có thể nằm trên ngăn xếp nhiều lần; lần sau bị bỏ qua (`continue`) và không đếm.
- Ô kề được đẩy theo thứ tự **ngược** (`reversed`) để ô "lên" nằm trên cùng và được lấy ra trước.

**`ucs` ([`warehouse/search.py:157`](../warehouse/search.py#L157)).**

- `heap` là hàng đợi ưu tiên chứa bộ ba (g, số đếm, ô). Số đếm `tie` phá hòa: cùng g thì ô vào trước ra trước.
- `best_g` lưu g tốt nhất đã biết của mỗi ô. Tìm được đường rẻ hơn thì đẩy thêm một bản mới vào heap; bản cũ vẫn nằm đó.
- `closed` là tập ô đã mở. Bản cũ bị pop sau sẽ bị bỏ (`continue`) và không đếm.

**`greedy` ([`warehouse/search.py:205`](../warehouse/search.py#L205)).** Giống UCS nhưng khóa ưu tiên là h. "Cha" của ô được chốt ngay lần đầu thấy ô đó (`if nxt in closed or nxt in parent: continue`), không cập nhật lại.

**`astar` ([`warehouse/search.py:249`](../warehouse/search.py#L249)).** Giống hệt UCS, chỉ khác khóa ưu tiên là `ng + heuristic(...)`. Đặt `ucs` và `astar` cạnh nhau để thấy chỉ khác đúng chỗ đó.

**`search` ([`warehouse/search.py:308`](../warehouse/search.py#L308)):** chọn hàm theo tên (`"bfs"`, `"astar"`…); tên sai thì báo lỗi tiếng Việt.

**`build_leg_table` ([`warehouse/search.py:335`](../warehouse/search.py#L335)).**

- `leg_points` ([`warehouse/search.py:324`](../warehouse/search.py#L324)) liệt kê điểm: depot, các task, mọi trạm.
- Hai vòng lặp lồng nhau duyệt mọi cặp có thứ tự (u, v). Cùng một ô thì chặng có thời gian 0.
- `cache` theo cặp ô có hướng: hai điểm trùng ô thì không tính lại, nhưng chiều ngược lại vẫn tính riêng.
- Pin tính riêng bằng `grid.energy` trên từng ô của đường đi.

Tham số `trace=` trong các hàm này do MS15 thêm để trang web phát lại thuật toán từng bước (màn hình 3). Khi `trace=None`, kết quả giữ nguyên như cũ.

#### 3. Energy map: [`warehouse/energy.py`](../warehouse/energy.py)

**`reverse_dijkstra` ([`warehouse/energy.py:17`](../warehouse/energy.py#L17)).** Mọi ô đích bắt đầu với khoảng cách 0. Lấy ô v có khoảng cách nhỏ nhất, rồi cập nhật ô kề u bằng `d(v) + e(v)`, vì đi xuôi từ u vào v phải trả e(v). `energy_to_goal` ([`warehouse/energy.py:61`](../warehouse/energy.py#L61)) và `energy_to_stations` ([`warehouse/energy.py:66`](../warehouse/energy.py#L66)) gọi hàm này với một đích hoặc với nhiều trạm.

#### 4. Tìm đường có pin: [`warehouse/search_energy.py`](../warehouse/search_energy.py)

| Chỗ | Đọc để thấy |
| --- | --- |
| [`warehouse/search_energy.py:87`](../warehouse/search_energy.py#L87) `_build_min_energy_map` | gộp e_g và e_K thành số nhỏ hơn cho từng ô |
| [`warehouse/search_energy.py:107`](../warehouse/search_energy.py#L107) `_successors` | trạng thái kế tiếp: 4 hướng đi trước (kiểm pin ≥ μ, rồi cắt tỉa energy map), sau đó hành động sạc nếu đang ở trạm bật và chưa đầy |
| [`warehouse/search_energy.py:140`](../warehouse/search_energy.py#L140) `_is_dominated_cost`, [`warehouse/search_energy.py:145`](../warehouse/search_energy.py#L145) `_insert_pareto_cost` | kiểm tra trội và giữ biên Pareto của mỗi ô |
| [`warehouse/search_energy.py:155`](../warehouse/search_energy.py#L155) `_run_bfs`, [`warehouse/search_energy.py:218`](../warehouse/search_energy.py#L218) `_run_dfs`, [`warehouse/search_energy.py:273`](../warehouse/search_energy.py#L273) `_run_greedy` | dạng trội "đã thăm với pin không ít hơn" |
| [`warehouse/search_energy.py:337`](../warehouse/search_energy.py#L337) `_run_weighted` | UCS và A\* dùng chung, dạng trội (pin, thời gian) |
| [`warehouse/search_energy.py:413`](../warehouse/search_energy.py#L413) `_reconstruct_found` | dựng lại đường, đếm phút sạc, phân loại `no_charge` / `with_charge` |
| [`warehouse/search_energy.py:457`](../warehouse/search_energy.py#L457) `_not_found_result` | không tìm thấy: chạy BFS thường để chọn `no_path` hay `insufficient_battery` |
| [`warehouse/search_energy.py:491`](../warehouse/search_energy.py#L491) `energy_search` | hàm công khai; hai cờ `prune_energy_map`, `prune_dominance` để bật/tắt cắt tỉa |

#### 5. Giao diện: [`ui/route_panel.py:134`](../ui/route_panel.py#L134) `run_all_algorithms`

Chạy `search` 5 lần trên cùng một kho để điền bảng "so sánh 5 thuật toán". Giao diện không viết lại thuật toán nào.

#### Test nên đọc

| Test | Kiểm điều gì |
| --- | --- |
| [`tests/test_search.py:150`](../tests/test_search.py#L150) | có ô chậm: BFS ít bước hơn nhưng đắt hơn UCS và A\* |
| [`tests/test_search.py:173`](../tests/test_search.py#L173) | 60 bản đồ ngẫu nhiên: UCS và A\* luôn cùng chi phí |
| [`tests/test_search.py:216`](../tests/test_search.py#L216) | số của kho demo: BFS 4 bước/12 phút, UCS và A\* 8 bước/8 phút |
| [`tests/test_energy_map.py:24`](../tests/test_energy_map.py#L24) | energy map khớp UCS chạy từ từng ô |
| [`tests/test_search_energy.py:202`](../tests/test_search_energy.py#L202) | demo pin 5 → A: 19 phút, sạc 7 phút |

Chạy cả nhóm test của TV1:

```bash
uv run pytest tests/test_grid.py tests/test_search.py tests/test_leg_table.py tests/test_energy_map.py tests/test_search_energy.py -q
```

### Trên trang demo: bấm gì, thấy gì, nói gì

#### Trên trang web (giao diện chính)

| Cảnh | Bấm gì | Thấy gì | Nói gì |
| --- | --- | --- | --- |
| Phát lại depot → A | màn hình 3, nguồn "Kho hiện tại (Tab 1)", S = depot, G = A; tick "So sánh 2 thuật toán song song", BFS cạnh A\*; bấm "⏭ Cuối" | BFS mở 11 ô, 12 phút; A\* mở 14 ô, 8 phút. A\* đẩy 19 lần, mở 14, bỏ qua 0, nên frontier còn 19 − 14 − 0 = 5 | "Mở ít hơn chưa chắc tối ưu: BFS mở ít nhưng tốn 12 phút vì không nhìn thời gian" |
| Kho ngẫu nhiên | màn hình 3, "Kho ngẫu nhiên (Exp 1)", 20 × 20, seed 201200, BFS cạnh A\*, "▶ Chạy" | BFS loang đều quanh S, A\* kéo dài về phía G; cùng 27 phút nhưng BFS mở 287 ô, A\* 119 | "Heuristic kéo A\* về đích nên mở ít ô hơn mà vẫn tối ưu" |
| Đích bị vây kín | tick "Đích bị vây kín", seed 105000, DFS | không tìm thấy; 101 lần đẩy = 68 lần mở + 33 lần bỏ qua, frontier về 0 | "Không có đường thì trả found = False, đã duyệt hết" |
| Đổi thuật toán | màn hình 1, ô "Tìm đường" ở thanh trên chọn BFS | vô nghiệm; "Vì sao?": A và D cần 24 phút đi-về | như Cảnh 2 dưới đây |
| Tìm đường có pin | màn hình 2, khung "Tìm đường có pin (truy vấn độc lập M2)", mặc định depot → A, pin 5, A\*, "🔍 Tìm đường có pin" | "Tới được nhờ sạc", 19 phút, sạc 7 phút; bỏ từng ô cắt tỉa: ô mở 58 / 69 / 81 / 111, kết quả không đổi | như Cảnh 5 dưới đây |

Các cảnh dưới đây ghi theo Streamlit (dự phòng); lời nói giữ nguyên trên trang web.

#### Cảnh 1 — So sánh 5 thuật toán (tab 1)

**Bấm:** cuộn xuống "Tìm đường — so sánh 5 thuật toán (Module 1)". Chọn "Kho hiện tại (tab 1)", điểm đầu `depot`, điểm cuối `A`.

**Thấy:** bảng 5 dòng như ở mục Kiến thức 1 (BFS 4 bước, 12 phút, 11 ô; UCS 8, 8, 21; A\* 8, 8, 14…) và bản đồ đường đi.

**Nói:** "BFS, DFS và Greedy đi thẳng xuống qua hai ô chậm, mất 1 + 5 + 5 + 1 = 12 phút. UCS và A\* đi vòng 8 ô thường, chỉ 8 phút. A\* mở 14 ô so với 21 của UCS vì heuristic kéo A\* về phía A. Greedy mở ít nhất, 5 ô, nhưng không tối ưu vì bỏ qua thời gian đã đi."

Có thể thêm: chọn "Kho ngẫu nhiên (bộ sinh Exp 1)", nhập seed, kích thước, mật độ từ một dòng của Exp 1, bấm "Sinh kho ngẫu nhiên". Bảng ra đúng số của dòng đó trong file CSV.

#### Cảnh 2 — Đổi thuật toán ở thanh bên (tab 1)

**Bấm:** thanh bên, "Thuật toán tìm đường", chọn BFS.

**Thấy:** cảnh báo vàng ở thanh bên; kết quả thành "Vô nghiệm (đã chứng minh)", task A và D cần 24 phút đi-về. Ảnh: [`docs/milestones/img/MS04-bfs-warning.jpg`](milestones/img/MS04-bfs-warning.jpg).

**Nói:** "Bảng chặng phải dùng đường rẻ nhất. BFS cho đi-về A và D là 24 phút, dài hơn Slot 1 (16 phút), nên lịch vô nghiệm dù lịch thật vẫn có. Vì vậy tab 2 luôn tự dùng A\* khi chọn thuật toán không tối ưu." Nhớ đổi lại A\* sau cảnh này.

#### Cảnh 3 — Bảng chặng đi-về (tab 1)

**Thấy:** mỗi task có cột đi, về, tổng, slot khả thi: A 8 + 8 = 16, slot [1]; B 6 + 6 = 12, slot [2, 3]; C 4 + 4 = 8, slot [1, 2, 3]; D 8 + 8 = 16, slot [1].

**Nói:** "Đây là đầu ra của module tìm đường. Bộ xếp lịch chỉ đọc bảng này. B chỉ còn Slot 2, 3 vì phải sau A, mà A chỉ ở Slot 1."

#### Cảnh 4 — Ma trận chặng và lớp energy map (tab 2)

**Thấy:** "Ma trận chặng (thời gian / năng lượng)": hàng K bằng hàng depot cộng 2 (K → A = 10). Tick "Lớp energy map": mỗi ô ghi pin ít nhất để tới trạm bật gần nhất; depot ghi 2. Tắt hết trạm thì mọi ô thành ∞. Ảnh: [`docs/milestones/img/MS10-step6a-energy-layer.jpg`](milestones/img/MS10-step6a-energy-layer.jpg).

**Nói:** "Energy map tính một lần bằng Dijkstra ngược từ các trạm. Tìm đường có pin dùng nó để bỏ ngay những trạng thái không còn đủ pin tới đích hay tới trạm."

#### Cảnh 5 — Form "Tìm đường có pin (truy vấn độc lập M2)" (tab 2)

Với B_max = 26, ρ = 1, μ = 0. Bật/tắt K ở "Thông số pin".

| Nhập | Kết luận | Phút | Phút sạc | Nói |
| --- | --- | --- | --- | --- |
| depot, pin 26 → A | `no_charge` | 8 | 0 | đủ pin, đi đường vòng như A\* thường |
| depot, pin 5 → A, K bật | `with_charge` | 19 | 7 | lên K còn 3, sạc 7 phút lên 10, đi 10 ô tới A còn 0 |
| depot, pin 7 → A, K bật | `with_charge` | 17 | 5 | 2 + 5 + 10; nhiều pin hơn nên sạc ít hơn |
| depot, pin 5 → A, tắt K | `insufficient_battery` | — | — | có đường, nhưng 5 < 8 pin và không có trạm |

Bỏ tick từng cắt tỉa: số ô mở rộng tăng (58, 69, 81, 111), còn kết luận và 19 phút không đổi. Ảnh: [`docs/milestones/img/MS10-path-query.jpg`](milestones/img/MS10-path-query.jpg).

### Thí nghiệm Exp 1

#### Exp 1 — so sánh 5 thuật toán ([`experiments/exp1_search.py:82`](../experiments/exp1_search.py#L82))

**Làm gì:** sinh kho ngẫu nhiên kích thước 10, 20, 50; mật độ kệ 0,1, 0,2, 0,3; chi phí đều (mọi ô 1 phút) và không đều (có ô chậm); 30 seed mỗi cấu hình; thêm các ca đích bị bọc kín. Chạy cả 5 thuật toán trên mỗi kho.

**Đọc kết quả** ([`results/README.md`](../results/README.md)):

| Câu hỏi | Số liệu | Nói thế nào |
| --- | --- | --- |
| UCS và A\* có cùng chi phí không? | lệch 0 lần | cả hai đều tối ưu |
| Có nhận ra ca không có đường không? | 100% | cả 5 đều đầy đủ |
| A\* tiết kiệm bao nhiêu? (50×50, có ô chậm) | A\* mở trung bình 333,6 ô, UCS 1234,7 | A\* mở ít hơn 3,7 lần nhờ heuristic |
| BFS đắt hơn bao nhiêu? | BFS 45,4 bước / 72,1 phút; UCS 48,4 bước / 53,2 phút | BFS ít bước hơn nhưng tốn thời gian gấp 1,38 lần |
| Greedy thì sao? | mở 68,9 ô nhưng đắt gấp 1,52 lần | nhanh mà không tối ưu |
| DFS thì sao? | đắt gấp 17,3 lần | chỉ bảo đảm tìm thấy |

### Câu hỏi có thể bị hỏi

**Vì sao BFS ít bước hơn mà tốn thời gian hơn UCS?**

BFS coi mọi bước như nhau nên tìm đường ít bước nhất. Ở kho demo, đường ít bước nhất đi qua 2 ô chậm 5 phút: 4 bước mà 12 phút. UCS xét thời gian nên chọn đường vòng 8 bước, 8 phút. Exp 1 cũng thấy vậy: BFS 45,4 bước / 72,1 phút, UCS 48,4 bước / 53,2 phút.

**Vì sao A\* tối ưu?**

Vì heuristic admissible (không ước lượng lố) và consistent. Khi A\* lấy đích ra, mọi ô còn trong frontier có f ≥ chi phí của đích. f không lố, nên không đường nào qua các ô đó rẻ hơn. Exp 1 kiểm trên hàng nghìn kho: A\* và UCS lệch 0 lần.

**Vì sao Greedy mở ít ô mà không tối ưu?**

Greedy chỉ nhìn h, tức khoảng cách còn lại, và bỏ qua thời gian đã đi. Nó lao thẳng qua ô chậm vì ô chậm vẫn "gần đích".

**Vì sao kiểm tra đích khi pop chứ không phải khi đẩy?**

Với UCS và A\*, lúc mới thấy đích thì đường tới đích chưa chắc rẻ nhất; có thể còn đường rẻ hơn chưa được xét. Chỉ khi lấy đích ra khỏi hàng đợi ưu tiên mới chắc. Nhóm áp dụng cho cả 5 thuật toán để số ô mở rộng so sánh được với nhau.

**Thêm pin vào trạng thái thì không gian lớn bao nhiêu? Cắt tỉa có làm mất lời giải không?**

Tối đa số ô × (B_max − μ + 1). Đo được chỉ gấp 1,78 lần nhờ cắt tỉa. Không mất lời giải: energy map chỉ bỏ trạng thái chắc chắn không tới được đích hay trạm; trội chỉ bỏ trạng thái kém hơn một trạng thái đã có về cả pin lẫn thời gian.

**Heuristic còn đúng khi có pin và sạc không?**

Còn. h bỏ qua pin và thời gian sạc, nên chỉ thấp hơn chi phí thật: vẫn admissible. Sạc tốn 1 phút và không đổi vị trí, nên h không đổi: vẫn consistent.

**Vì sao energy map dùng Dijkstra ngược?**

Cần pin ít nhất từ **mọi** ô tới **một** đích. Chạy một lần từ đích trên đồ thị ngược thay vì chạy từ từng ô. Vì chi phí tính theo ô đi vào, cạnh ngược v → u mang e(v).

**Ghé trạm có làm chuyến ngắn hơn không?**

Không. Theo bất đẳng thức tam giác, T(u, k) + T(k, v) ≥ T(u, v), vì T là đường ngắn nhất.

**Tìm đường có pin báo tới được nhờ sạc, mà lịch vẫn vô nghiệm. Có mâu thuẫn không?**

Không. Tìm đường có pin không giới hạn theo slot và được ghé nhiều trạm. Lịch bắt mỗi hoạt động nằm trong một slot, ghé tối đa một trạm. Hai câu hỏi khác nhau, nên planner không dùng tìm đường có pin để chẩn đoán.

**Tìm đường có pin chỉ sạc 7 phút, còn lịch thì sạc tối đa. Sao khác nhau?**

Trong tìm đường, mỗi phút sạc cộng vào thời gian cần tối thiểu, nên sạc vừa đủ là tốt nhất. Trong lịch, trạm đã bị giữ trọn slot, sạc thêm không làm muộn việc gì, nên sạc tối đa luôn tốt nhất (Tính chất 2, tab TV3).

### Bài tự kiểm có đáp án

Tự làm ra giấy trước, rồi mới đọc đáp án.

**Bài 1.** Trên tab 1, sửa ô (6, 6) thành kệ. Đi-về A thành bao nhiêu? Lịch còn khả thi không?

Đáp án: đường vòng qua (6, 6) bị chặn. Đường tốt nhất mới đi (4,4) → (4,7) → (5,7) → (6,7) → (7,7) → (7,4): 10 phút. Đi-về A = 20 > 16 = Slot 1, nên lịch vô nghiệm với task A. Đây là bước 4b của tab 1.

**Bài 2.** A\* từ depot tới A: vì sao ô (6, 4) không bao giờ được mở?

Đáp án: tới (6, 4) qua (5, 4) có g = 1 + 5 + 5 = 11, h = 1, f = 12. A\* gặp đích với f = 8 trước, nên dừng trước khi tới lượt (6, 4).

**Bài 3.** Tính h(4, 7) khi đích là A, và e_g(4, 7).

Đáp án: h = 3 + 3 = 6 (chênh 3 hàng, 3 cột), nhân min τ = 1 là 6. e_g(4, 7) = 6: đi (4,6), (5,6), (6,6), (7,6), (7,5), (7,4), toàn ô thường. Ở đây h đúng bằng chi phí thật vì có đường không vướng kệ hay ô chậm.

**Bài 4.** Depot, pin 7 → A, K bật. Đoán số phút sạc và tổng thời gian.

Đáp án: lên K còn 5. Cần 10 pin để đi K → A, nên sạc 5 phút lên 10. Tổng 2 + 5 + 10 = 17 phút.

**Bài 5.** Trong form tìm đường có pin, bỏ tick cả hai cắt tỉa. Số ô mở rộng và kết quả thay đổi thế nào? Vì sao?

Đáp án: số ô mở rộng tăng từ 58 lên 111. Kết luận vẫn `with_charge`, vẫn 19 phút. Cắt tỉa chỉ bỏ trạng thái ngõ cụt hoặc bị trội, không bỏ đường tối ưu.

**Bài 6.** Chạy test của TV1, đọc tên từng test, rồi giải thích một test bất kỳ cho bạn cùng nhóm.

```bash
uv run pytest tests/test_grid.py tests/test_search.py tests/test_leg_table.py tests/test_energy_map.py tests/test_search_energy.py -q
```

---

## TV2 — Bộ giải CSP (M3 Bộ giải, M4 Lịch Base)

TV2 giải thích cách gán task vào (robot, slot): mô hình CSP, backtracking, MRV, forward checking và cách đếm lời gọi. Thí nghiệm của TV2 là Exp 2 và Exp 2+. TV2 cũng phải hiểu ràng buộc pin cắm vào bộ giải thế nào, nên học chung phần đó với TV3.

### Bạn phụ trách gì

| Mục | Nội dung |
| --- | --- |
| Module | M3 Bộ giải CSP, M4 Lịch Base |
| File code | [`warehouse/csp.py`](../warehouse/csp.py), [`warehouse/scheduling.py`](../warehouse/scheduling.py); phần biến và ràng buộc của [`warehouse/scheduling_energy.py`](../warehouse/scheduling_energy.py) (học với TV3); [`ui/validation.py`](../ui/validation.py) (khung "Kiểm tra lịch") |
| Đặc tả | §8.5–§8.6, §14.3–§14.4; các điểm làm rõ C7, C8 trong [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) |
| Trên trang demo | thanh bên "Phương pháp giải CSP" và "Giới hạn thời gian CSP"; tab 1: 5 bước kịch bản, "Kết quả" (lời gọi, backtrack), "Thời gian biểu", "Kiểm tra lịch", Gantt |
| Thí nghiệm | Exp 2 (3 phương pháp trên CSP Base), Exp 2+ (trên CSP có pin) |
| Học chung với | TV3 (ràng buộc pin C5 cắm vào bộ giải), TV1 (bảng chặng là đầu vào) |

Khi bị hỏi, bạn phải: chạy tay bộ giải trên kho demo và đếm đúng lời gọi, backtrack; giải thích vì sao 3 phương pháp luôn cùng kết luận; giải thích vì sao kiểm tra pin trên phép gán chưa đầy đủ không làm mất lời giải.

### Kiến thức 1: CSP và CSP Base của kho demo

#### CSP là gì

Bài toán thỏa ràng buộc (CSP) có ba phần:

- **Biến:** những thứ cần quyết định.
- **Miền:** các giá trị mỗi biến có thể nhận.
- **Ràng buộc:** điều kiện các giá trị phải thỏa. Ràng buộc **đơn** chỉ nhìn một biến; ràng buộc **đôi** nhìn hai biến; ràng buộc **nhiều biến** nhìn nhiều biến cùng lúc.

Giải CSP là chọn cho mỗi biến một giá trị trong miền sao cho mọi ràng buộc đều đúng.

#### CSP Base ([`warehouse/scheduling.py:32`](../warehouse/scheduling.py#L32))

| Phần | Trong bài toán kho |
| --- | --- |
| Biến | mỗi task là một biến: A, B, C, D |
| Giá trị | một cặp (robot, slot): "task này do robot nào làm, ở slot nào" |
| U1 (đơn) | robot phải được phép làm task, phải sẵn sàng ở slot đó, slot phải nằm trong cửa sổ [e_t, l_t] |
| U2 (đơn) | đi-về của task ≤ độ dài slot |
| C1 (đôi) | hai task khác nhau không được cùng (robot, slot): mỗi robot tối đa 1 task mỗi slot |
| C2 (đôi) | nếu t phải sau u thì slot(u) < slot(t) |

U1 và U2 được áp dụng **trước khi giải**: giá trị sai bị xóa khỏi miền luôn. C1 và C2 được kiểm **trong lúc giải**.

#### Miền của kho demo sau khi lọc U1, U2

Đi-về: A 16, B 12, C 8, D 16. Slot: 16, 12, 16.

| Biến | Lọc thế nào | Miền còn lại | Số giá trị |
| --- | --- | --- | --- |
| A | cửa sổ [1, 1]; 16 ≤ 16 | (R1, 1), (R2, 1) | 2 |
| B | cửa sổ [1, 3]; 12 vừa mọi slot | (R1, 1), (R1, 2), (R1, 3), (R2, 1), (R2, 2), (R2, 3) | 6 |
| C | chỉ R2; 8 vừa mọi slot | (R2, 1), (R2, 2), (R2, 3) | 3 |
| D | cửa sổ [1, 2]; Slot 2 chỉ 12 < 16 | (R1, 1), (R2, 1) | 2 |

Miền B vẫn còn Slot 1, vì "B sau A" là C2, kiểm khi giải chứ không lọc trước. Tổng cộng 13 giá trị.

Ràng buộc đôi được tạo: C1 cho mọi cặp task có miền giao nhau (A–B, A–C, A–D, B–C, B–D, C–D) và C2 cho cặp A → B, tổng 7 ràng buộc. Code chỉ thêm C1 khi hai miền có phần tử chung, vì không chung thì không bao giờ xung đột.

### Kiến thức 2: backtracking, MRV, forward checking

#### Backtracking (`bt`)

Ý tưởng: gán từng biến một. Mỗi lần gán, chỉ nhận giá trị không mâu thuẫn với các biến đã gán. Hết giá trị thì quay lui: bỏ phép gán gần nhất, thử giá trị tiếp theo.

1. Nếu mọi biến đã gán: trả về lời giải.
2. Chọn một biến chưa gán. `bt` chọn biến đầu tiên theo thứ tự khai báo.
3. Với từng giá trị trong miền: nếu không mâu thuẫn với các biến đã gán thì gán, rồi gọi đệ quy.
4. Lời gọi con thành công thì trả về luôn. Thất bại thì gỡ phép gán, thử giá trị tiếp.
5. Hết giá trị: trả thất bại cho lời gọi cha.

Backtracking **đầy đủ**: nó thử hết mọi khả năng trước khi nói thất bại. Vì vậy "không tìm thấy" là **chứng minh** vô nghiệm.

**Chạy tay `bt` trên kho demo**, thứ tự biến A, B, C, D. Kết quả thật: 6 lời gọi, 1 backtrack.

| Lời gọi | Biến | Thử | Kết quả |
| --- | --- | --- | --- |
| 1 (gốc) | A | (R1, 1) | được, gọi tiếp |
| 2 | B | (R1, 1) trùng A theo C1; (R1, 2) được | gọi tiếp |
| 3 | C | (R2, 1) | được, gọi tiếp |
| 4 | D | (R1, 1) trùng A; (R2, 1) trùng C | hết giá trị, thất bại: **backtrack thứ 1** |
| quay về lời gọi 3 | C | (R2, 2) | được, gọi tiếp |
| 5 | D | (R1, 1) trùng A; (R2, 1) được | gọi tiếp |
| 6 | — | mọi biến đã gán | lời giải |

Lời giải của `bt`: A (R1, 1), B (R1, 2), C (R2, 2), D (R2, 1). Backtrack xảy ra vì C lấy mất (R2, 1), mà D cần đúng giá trị đó.

#### MRV: chọn biến ít lựa chọn nhất (`bt_mrv`)

MRV (Minimum Remaining Values) chọn biến còn **ít giá trị hợp lệ nhất**. Ý tưởng "thất bại sớm": biến khó nhất nên xử lý trước, kẻo để sau thì hết chỗ.

- `bt_mrv` đếm số giá trị **hợp lệ với phép gán hiện tại** của mỗi biến chưa gán (C8), không chỉ đếm kích thước miền ban đầu.
- Hòa thì chọn biến có **bậc** lớn hơn, tức có nhiều ràng buộc nối tới biến chưa gán hơn. Vẫn hòa thì theo thứ tự khai báo.

Trên kho demo: lúc đầu A và D đều có 2 giá trị. A có bậc lớn hơn (nối tới B hai lần: C1 và C2), nên chọn A. Sau khi A = (R1, 1), D chỉ còn 1 giá trị hợp lệ nên được chọn ngay. Lỗi của `bt` (C lấy mất chỗ của D) không xảy ra: 5 lời gọi, 0 backtrack.

#### Forward checking (`bt_mrv_fc`)

Sau mỗi phép gán, forward checking (FC) **xóa ngay** khỏi miền của các biến chưa gán những giá trị mâu thuẫn với phép gán vừa làm. Nếu một miền thành rỗng thì quay lui ngay, **không cần gọi đệ quy**. MRV khi đó chỉ cần đếm kích thước miền đã lọc.

**Chạy tay `bt_mrv_fc` trên kho demo.** Kết quả thật: 5 lời gọi, 0 backtrack.

| Lời gọi | Kích thước miền các biến chưa gán | Chọn | Gán | FC lọc |
| --- | --- | --- | --- | --- |
| 1 (gốc) | A 2, B 6, C 3, D 2 | A (hòa với D, bậc lớn hơn) | (R1, 1) | B bỏ (R1, 1) theo C1 và mọi giá trị Slot 1 theo C2, còn (R1, 2), (R1, 3), (R2, 2), (R2, 3). D bỏ (R1, 1), còn (R2, 1). C không đổi. |
| 2 | B 4, C 3, D 1 | D | (R2, 1) | C bỏ (R2, 1), còn (R2, 2), (R2, 3) |
| 3 | B 4, C 2 | C | (R2, 2) | B bỏ (R2, 2), còn (R1, 2), (R1, 3), (R2, 3) |
| 4 | B 3 | B | (R1, 2) | không còn biến nào |
| 5 | — | — | — | mọi biến đã gán: lời giải |

Lời giải: Slot 1 R1 làm A, R2 làm D; Slot 2 R1 làm B, R2 làm C; Slot 3 cả hai nghỉ. Đây chính là thời gian biểu trên tab 1.

#### Ví dụ nhỏ để thấy FC cắt lời gọi: tô 2 màu cho tam giác

Ba biến X, Y, Z, mỗi biến có 2 màu (đỏ, xanh); mọi cặp phải khác màu. Bài này vô nghiệm, vì tam giác cần 3 màu. Test [`tests/test_csp.py:127`](../tests/test_csp.py#L127) ghi số đếm tay:

| Phương pháp | Lời gọi | Backtrack | Diễn biến |
| --- | --- | --- | --- |
| `bt` | 5 | 4 | X đỏ → Y xanh → Z hết màu (backtrack 1) → Y hết giá trị (2). X xanh → Y đỏ → Z hết màu (3) → Y hết (4). Gốc hết giá trị, không tính. |
| `bt_mrv` | 5 | 4 | mọi biến cùng cỡ miền và cùng bậc, nên đi giống hệt `bt` |
| `bt_mrv_fc` | 3 | 2 | X đỏ: FC để Y, Z chỉ còn xanh. Gán Y xanh: FC làm miền Z rỗng, quay lui tại chỗ, không gọi con. Y hết giá trị (1). Tương tự với X xanh (2). |

### Kiến thức 3: quy ước đếm, hết giờ, ràng buộc nhiều biến, CSP có pin

#### Quy ước đếm (§14.4, C7)

| Số đo | Đếm thế nào | Trên kho demo với `bt` |
| --- | --- | --- |
| `calls` | mỗi lần vào hàm đệ quy, kể cả lời gọi gốc | 6 |
| `backtracks` | mỗi lời gọi **không phải gốc** trả về thất bại | 1 |
| miền rỗng từ đầu | trả `infeasible` ngay, `calls = 0`, `backtracks = 0` | Slot 1 = 15 phút |
| thời gian | `time.perf_counter()` chỉ quanh phần giải, không tính dựng CSP |  |

Vì sao thất bại ở gốc không tính là backtrack? Gốc không có lời gọi cha để quay về. Quy ước này phải thống nhất thì các thí nghiệm mới so sánh được.

#### Hết giờ khác vô nghiệm

Bộ giải nhận giới hạn thời gian (thanh bên: 1–60 giây, mặc định 10). Mỗi lần vào hàm đệ quy, nó xem đồng hồ; hết giờ thì dừng và trả `timeout`, nghĩa là "chưa kết luận". Code không bao giờ đổi `timeout` thành `infeasible`, vì chưa xét hết cây thì chưa chứng minh được gì.

#### Ràng buộc nhiều biến (global check)

Có ràng buộc không viết được thành cặp, ví dụ "chuỗi pin của một robot qua cả ngày". Bộ giải nhận chúng ở dạng `(scope, hàm)`:

- `scope`: tập biến mà ràng buộc nhìn tới.
- `hàm(phép gán, miền)`: trả `True` nếu phép gán hiện tại, có thể chưa đầy đủ, vẫn còn hy vọng.

Bộ giải gọi hàm sau mỗi phép gán chạm vào scope. FC làm thêm một việc: với mỗi biến chưa gán trong scope, thử gán tạm từng giá trị còn lại rồi gọi hàm; giá trị nào làm hàm trả `False` thì bị xóa khỏi miền.

#### CSP có pin (học chung với TV3)

| Phần | CSP Base | CSP có pin |
| --- | --- | --- |
| Biến task | X_t = (robot, slot) | X_t = (robot, slot, chế độ), chế độ là `direct`, `pre` hoặc `post` |
| Biến sạc | không có | Y_(r, j) ∈ {không sạc, trạm k}: robot r có dành slot j chỉ để đi sạc không |
| Ràng buộc đôi | C1, C2 | C1, C2, thêm C3 (slot dành để sạc thì không nhận task) và C4 (một trạm, một slot, tối đa một robot) |
| Ràng buộc nhiều biến | không có | C5: chuỗi pin của từng robot, kiểm bằng BATTERY_OK |

Ví dụ tab 2 bước 2 (B_max 26): miền A có 2 giá trị, B có 14, C có 9, D có 2; mỗi biến Y có 2 giá trị (không sạc, hoặc K). Tổng 10 biến: 4 biến X và 6 biến Y.

**Vì sao kiểm pin trên phép gán chưa đầy đủ vẫn không mất lời giải.** BATTERY_OK phát lại pin qua từng slot. Slot nào chưa biết robot làm gì thì dùng mức pin **lạc quan nhất**: min(B_max, b + ρ × L_j), tức sạc kín cả slot (Tính chất 3). F_a lại đơn điệu: pin đầu slot nhiều hơn thì pin cuối slot không ít hơn (Tính chất 1). Vậy nếu ngay cả giả định lạc quan nhất cũng làm hỏng chuỗi pin, thì mọi cách gán tiếp đều hỏng, và cắt nhánh lúc đó là an toàn.

**Lỗi v1, phải nhớ:** không được coi Y_(r, j) = "không sạc" là robot nghỉ khi còn task chưa gán có thể rơi vào (r, j). Task đó có thể được gán sau ở chế độ `pre` hoặc `post`, có sạc, làm pin cuối slot **cao hơn** lúc đầu slot. Ví dụ bằng số nằm ở tab TV3.

**MAC/AC-3 (MS13) chưa làm.** Đây là phần tùy chọn, bị cắt đầu tiên theo §17. Nếu bị hỏi: AC-3 chỉ chạy được trên ràng buộc đôi C1–C4; C5 là ràng buộc nhiều biến nên không đưa vào hàng đợi cung.

### Đọc code theo thứ tự

#### 1. Hợp đồng dữ liệu: [`warehouse/models.py:188`](../warehouse/models.py#L188) `CSP` và [`warehouse/models.py:198`](../warehouse/models.py#L198) `SolveResult`

`CSP` có 4 trường: `variables`, `domains`, `binary_constraints` (bộ ba: biến x, biến y, hàm), `global_checks` (cặp: scope, hàm). `SolveResult` có `status`, `assignment`, `calls`, `backtracks`, `time_ms`. Module M4 và M5 dựng `CSP`; M3 chỉ giải và không biết gì về kho.

#### 2. [`warehouse/csp.py:83`](../warehouse/csp.py#L83) `solve`: phần chuẩn bị

- Miền nào rỗng ngay từ đầu: trả `infeasible` với `calls = 0` (C7).
- Mỗi ràng buộc đôi (x, y, hàm) được đăng ký hai chiều: ở x với hàm gốc, ở y với hàm lật `_flip` ([`warehouse/csp.py:44`](../warehouse/csp.py#L44)). Nhờ vậy gán biến nào trước cũng kiểm được.
- `global_checks_by_var`: mỗi biến biết những ràng buộc nhiều biến nào chứa nó.
- `deadline` tính từ `time_limit_s`; `None` là không giới hạn.

#### 3. [`warehouse/csp.py:159`](../warehouse/csp.py#L159) `_is_consistent`

Kiểm một giá trị cho một biến: (1) với mọi biến đã gán có ràng buộc đôi với nó; (2) với mọi ràng buộc nhiều biến chứa nó, trên phép gán thử `{**assignment, var: val}`.

#### 4. [`warehouse/csp.py:182`](../warehouse/csp.py#L182) `_select_variable`

Ba nhánh, đúng ba phương pháp:

- `bt`: `unassigned[0]`, biến đầu tiên.
- `bt_mrv`: khóa `(số giá trị hợp lệ, −bậc, thứ tự khai báo)`. Số giá trị hợp lệ gọi `_is_consistent` cho từng giá trị.
- `bt_mrv_fc`: khóa `(len(miền), −bậc, thứ tự)`, vì miền đã được FC lọc sẵn.

Dấu trừ ở bậc là để `min` chọn được biến có bậc **lớn** nhất.

#### 5. [`warehouse/csp.py:203`](../warehouse/csp.py#L203) `_forward_check`

- Sao chép cạn dict miền (copy-on-write): chỉ thay danh sách của biến bị lọc, không sửa miền của nhánh cha.
- Lọc theo ràng buộc đôi, rồi theo ràng buộc nhiều biến (thử từng giá trị còn lại).
- Miền nào rỗng: trả `None`, nhánh bị bỏ.

#### 6. [`warehouse/csp.py:229`](../warehouse/csp.py#L229) `_recurse`: trái tim bộ giải

- `calls += 1` ở dòng đầu: mỗi lần vào hàm là một lời gọi.
- Xem đồng hồ: quá `deadline` thì ném `_Timeout`; `solve` bắt và trả `timeout`.
- Đủ biến: trả lời giải.
- Vòng lặp giá trị: không nhất quán thì bỏ qua. Có FC mà miền rỗng thì gỡ gán và `continue`, **không gọi con**; vì vậy FC tiết kiệm lời gọi.
- Hết giá trị: `if depth > 0: backtracks += 1`. Gốc thất bại không tính (C7).

#### 7. CSP Base: [`warehouse/scheduling.py`](../warehouse/scheduling.py)

- [`warehouse/scheduling.py:20`](../warehouse/scheduling.py#L20) `round_trip`: đi-về = T(depot, t) + T(t, depot), đọc từ bảng chặng; chặng đứt thì trả `None`.
- [`warehouse/scheduling.py:32`](../warehouse/scheduling.py#L32) `build_base_csp`: vòng lặp robot × slot áp U1 (eligible, available, cửa sổ) và U2 (đi-về ≤ L_j). Sau đó thêm C1 cho cặp có miền giao nhau, C2 cho mỗi quan hệ `after`.

#### 8. [`warehouse/planner.py:188`](../warehouse/planner.py#L188) `plan_base` và [`warehouse/planner.py:128`](../warehouse/planner.py#L128) `explain_base_infeasibility`

`plan_base` dựng bảng chặng, dựng CSP, giải, rồi biến phép gán thành thời gian biểu: mỗi robot mỗi slot một dòng, kể cả dòng nghỉ. Vô nghiệm thì `explain_base_infeasibility` nói lý do: có task miền rỗng (`task_domain_empty`, liệt kê đủ), hoặc mọi task có ứng viên nhưng C1, C2 không thỏa cùng lúc (`pairwise_conflict`).

#### 9. Phần có pin (học với TV3)

- [`warehouse/scheduling_energy.py:424`](../warehouse/scheduling_energy.py#L424) `build_energy_csp`: biến X rồi biến Y; C1–C4 chỉ thêm khi hai miền có thể xung đột; mỗi robot một ràng buộc nhiều biến C5.
- [`warehouse/scheduling_energy.py:246`](../warehouse/scheduling_energy.py#L246) `_activity_for_robot_slot`: quy tắc xác định một slot đã biết hay chưa biết; bước 3 là chỗ sửa lỗi v1.
- [`warehouse/scheduling_energy.py:371`](../warehouse/scheduling_energy.py#L371) `_make_battery_check`: hàm C5 cắm vào bộ giải.

#### 10. [`ui/validation.py:19`](../ui/validation.py#L19) `base_checks`

6 điều kiện của đề cho khung "Kiểm tra lịch". Code này viết độc lập, không gọi CSP hay planner, nên nếu bộ giải sai thì khung này bắt được.

#### Test nên đọc

| Test | Kiểm điều gì |
| --- | --- |
| [`tests/test_csp.py:127`](../tests/test_csp.py#L127) | tam giác 2 màu, số lời gọi đếm tay |
| [`tests/test_csp.py:185`](../tests/test_csp.py#L185) | n quân hậu với n từ 1 tới 8: 3 phương pháp cùng kết luận |
| [`tests/test_csp.py:224`](../tests/test_csp.py#L224) | miền rỗng từ đầu: 0 lời gọi |
| [`tests/test_csp.py:246`](../tests/test_csp.py#L246) | bài chuồng bồ câu: vô nghiệm khác hết giờ |
| [`tests/test_csp.py:484`](../tests/test_csp.py#L484) | `bt_mrv` đếm giá trị hợp lệ, không đếm cỡ miền |
| [`tests/test_csp.py:528`](../tests/test_csp.py#L528) | ràng buộc nhiều biến trong FC |
| [`tests/test_scheduling_energy.py:203`](../tests/test_scheduling_energy.py#L203) | lỗi v1 |

```bash
uv run pytest tests/test_csp.py tests/test_scheduling_base.py tests/test_planner_base.py tests/test_scheduling_energy.py -q
```

### Trên trang demo: bấm gì, thấy gì, nói gì

#### Trên trang web (giao diện chính)

Ở màn hình 1 "Kho & lịch Base", bấm lần lượt 5 nút bước (hoặc nút "Thuyết minh"). Sau mỗi bước, đọc nhãn kết quả, ô "Lời gọi CSP", "Số lần quay lui", 6 dòng "Kiểm tra lịch độc lập" và dòng "Kỳ vọng / Thực tế ✓". Số giống hệt bảng dưới: bước 2 ra 5 lời gọi, 0 quay lui; bước "Đổi Slot 1 từ 16 xuống 15 phút" ra Vô nghiệm, 0 lời gọi, A và D khoanh đỏ trên bản đồ.

- Đổi ô "Phương pháp CSP" ở thanh trên sang Backtracking rồi bấm lại bước 2: 6 lời gọi, 1 quay lui, cùng lịch.
- Bấm "▶ Chạy" dưới bản đồ để robot đi theo lịch; vạch đỏ chạy đồng bộ trên Gantt.
- Màn hình 2, "Bước 2": 15 lời gọi, 4 quay lui, dòng "Biến CSP: 10 (4 X + 6 Y)".
- Thanh "Giới hạn CSP" và nút "⏹ Dừng": dùng khi được hỏi về hết thời gian.
- Màn hình 5, lọc "TV2 (21)": đọc hết trước buổi bảo vệ.

Các cảnh dưới đây ghi theo Streamlit (dự phòng); lời nói giữ nguyên trên trang web.

Để thanh bên ở mặc định (A\*, `bt_mrv_fc`, 10 giây). Bấm lần lượt các nút ở "Kịch bản demo" của tab 1.

| Bước (nút) | Thấy | Lời gọi / backtrack | Nói |
| --- | --- | --- | --- |
| 1 và 2 (mặc định) | Khả thi. Slot 1: R1 làm A, R2 làm D. Slot 2: R1 làm B, R2 làm C. Slot 3 nghỉ. | 5 / 0 | "4 biến nên có lời gọi gốc cộng 4 tầng. MRV chọn A rồi D trước, FC lọc miền nên không phải quay lui." |
| 3 (Slot 1 = 15) | Vô nghiệm, task A và D | 0 / 0 | "A cần 16 phút mà Slot 1 chỉ còn 15. D cần 16, Slot 1 = 15, Slot 2 = 12. Miền A, D rỗng sau U2, nên chứng minh vô nghiệm trước khi tìm kiếm." |
| 4a (R1 nghỉ Slot 2) | Khả thi. Slot 2: R1 nghỉ, R2 làm C. Slot 3: R1 làm B. | 5 / 0 | "R1 không làm Slot 2 thì B dời sang Slot 3, vẫn sau A." |
| 4b (kệ tại (6, 6)) | Vô nghiệm, chỉ task A | 0 / 0 | "Kệ chặn đường vòng, đi-về A thành 20 > 16. D vẫn 16 vì có đường khác." |

Ảnh: [`docs/milestones/img/MS04-step3-result.jpg`](milestones/img/MS04-step3-result.jpg), [`docs/milestones/img/MS04-step4a-timetable.jpg`](milestones/img/MS04-step4a-timetable.jpg).

#### Khung "Kiểm tra lịch"

Ở bước khả thi, khung hiện 6 dòng đạt: mỗi task được làm đúng một lần; không robot nào làm 2 task trong một slot; task nằm trong cửa sổ và robot được phép làm; robot chỉ làm slot mình sẵn sàng; đúng thứ tự trước–sau; đi-về vừa slot. **Nói:** "Khung này kiểm lại lịch bằng code độc lập, không dùng bộ giải."

#### Đổi phương pháp để thấy khác biệt

Ở tab 1 bài quá dễ nên khác biệt nhỏ (`bt`: 6 lời gọi, 1 backtrack). Sang tab 2, đổi "Phương pháp giải CSP" ở từng bước (số ghi là lời gọi / backtrack):

| Bước tab 2 | `bt` | `bt_mrv` | `bt_mrv_fc` |
| --- | --- | --- | --- |
| 2 (B_max 26) | 14 / 3 | 20 / 9 | 15 / 4 |
| 4 (tắt K) | 28 / 27 | 13 / 12 | 11 / 10 |
| 6a (b0 của R2 = 22) | 106 / 105 | 45 / 44 | 19 / 18 |
| 6b (thêm trạm L) | 21 / 10 | 32 / 21 | 13 / 2 |

**Nói:** "Kết luận luôn giống nhau, chỉ số lời gọi khác. Bài khó như 6a, `bt_mrv_fc` gọi 19 lần so với 106. Nhưng bước 2 và 6b cho thấy MRV có lúc tệ hơn backtracking thuần."

#### Giới hạn thời gian

Kéo "Giới hạn thời gian CSP (giây)" ở thanh bên. Các bài demo giải trong vài mili giây nên không hết giờ. **Nói:** "Nếu hết giờ, trang hiện khung vàng 'Hết thời gian — chưa kết luận', không bao giờ báo vô nghiệm."

### Thí nghiệm Exp 2 và Exp 2+

#### Exp 2 — 3 phương pháp trên CSP Base ([`experiments/exp2_csp.py:127`](../experiments/exp2_csp.py#L127))

**Làm gì:** sinh instance Base với 4 tới 12 task, 2 tới 4 robot, hai mức ràng buộc (`low`, `high`), 30 instance mỗi điểm, tổng 480 instance. Giải mỗi instance bằng cả 3 phương pháp.

**Đọc kết quả:**

- Mâu thuẫn kết luận giữa 3 phương pháp: **0**, vì cả ba đều đầy đủ.
- 2 lượt hết giờ. Mỗi điểm dữ liệu có ít nhất 23,3% instance khả thi, tức có cả bài khả thi lẫn vô nghiệm.
- 12 task, mức `high`: trung vị lời gọi của `bt` là 1671,5, của `bt_mrv_fc` là 4,5.
- Lời gọi lớn nhất: `bt` 1.719.325, `bt_mrv_fc` 991.564.
- Bài dễ: thời gian trung vị của `bt_mrv` cao hơn `bt` ở 10/16 điểm, vì MRV tốn công đếm.

**Vì sao báo cả trung vị, trung bình và lớn nhất:** phân bố "đuôi nặng". Đa số bài rất dễ, vài bài cực khó kéo trung bình lên. Trung vị cho biết bài điển hình; lớn nhất cho biết trường hợp xấu nhất.

#### Exp 2+ — 3 phương pháp trên CSP có pin ([`experiments/exp2p_energy_csp.py:162`](../experiments/exp2p_energy_csp.py#L162))

**Làm gì:** tăng dần số task, robot, slot, trạm; 1080 dòng kết quả.

**Đọc kết quả:**

- Mâu thuẫn 0; 6 lượt hết giờ.
- Trung vị lời gọi: `bt` 27, `bt_mrv_fc` 14. Trung bình: 10.223,4 so với 105,7. Khác biệt lớn nằm ở các bài khó.
- Chẩn đoán vô nghiệm với `bt_mrv_fc`: bước 1 có 1 ca; bước 2 có 4; bước 3 (do Base) có 45; bước 5 (thiếu pin theo chuỗi) có 28.

**Câu chốt:** "Ba phương pháp luôn cùng kết luận. Forward checking cắt mạnh nhất ở bài khó; ở bài dễ, MRV có thể chậm hơn vì mỗi nút tốn công đếm."

### Câu hỏi có thể bị hỏi

**Vì sao Slot 1 = 15 phút thì vô nghiệm?**

A có cửa sổ [1, 1] và cần 16 phút > 15. D có cửa sổ [1, 2] và cần 16 phút, nhưng Slot 1 = 15 và Slot 2 = 12. Miền A và D rỗng sau lọc U2, nên bộ giải chứng minh vô nghiệm với 0 lời gọi.

**Vì sao 3 phương pháp luôn ra cùng kết luận?**

Cả ba đều đầy đủ: thử hết mọi khả năng trước khi nói thất bại. Chúng chỉ khác thứ tự thử và cách cắt nhánh, mà cắt nhánh chỉ bỏ những nhánh chắc chắn sai. Exp 2 và Exp 2+ mâu thuẫn 0 lần; kết luận khớp bộ vét cạn trên 320 seed.

**Vì sao MRV có lúc chậm hơn backtracking thuần?**

Ở mỗi nút, `bt_mrv` phải đếm giá trị hợp lệ của **mọi** biến chưa gán, kể cả gọi ràng buộc pin, nên mỗi nút đắt hơn. Ở bài dễ, `bt` gặp lời giải ngay. Tiêu chí MRV và bậc cũng có thể dẫn vào nhánh tệ: tab 2 bước 2, `bt` gọi 14 lần, `bt_mrv` gọi 20 lần.

**Forward checking làm gì với ràng buộc pin nhiều biến?**

Với mỗi biến chưa gán cùng robot, thử gán tạm từng giá trị còn lại và gọi BATTERY_OK. Giá trị làm chuỗi pin sai bị xóa khỏi miền. Miền rỗng thì quay lui ngay.

**Khi chưa gán hết, dựa vào đâu để cắt nhánh mà không bỏ sót lời giải?**

Slot chưa biết được giả định sạc kín cả slot: pin cuối = min(B_max, b + ρ × L_j), mức cao nhất có thể (Tính chất 3). F_a đơn điệu (Tính chất 1). Nên nếu cả giả định lạc quan nhất cũng hỏng chuỗi pin, thì mọi cách gán tiếp đều hỏng.

**Vì sao biến sạc bằng "không sạc" chưa chắc là robot nghỉ?**

Vì slot đó vẫn có thể nhận một task ở chế độ `pre` hoặc `post`, có sạc, làm pin cuối slot cao hơn. Coi là nghỉ quá sớm sẽ cắt mất lời giải đúng. Đó là lỗi v1, có test hồi quy [`tests/test_scheduling_energy.py:203`](../tests/test_scheduling_energy.py#L203).

**Vì sao thất bại ở gốc không tính là backtrack?**

Không có lời gọi cha để quay về. Quy ước C7 thống nhất cách đếm cho mọi thí nghiệm.

**Hết giờ thì sao?**

Trả `timeout`, nghĩa là chưa kết luận. Không bao giờ gộp vào `infeasible`, vì chưa xét hết cây thì chưa chứng minh được gì.

### Bài tự kiểm có đáp án

Tự làm ra giấy trước, rồi mới đọc đáp án.

**Bài 1.** Chạy tay `bt_mrv_fc` cho bài tô 2 màu tam giác (X, Y, Z; 2 màu; mọi cặp khác màu). Đếm lời gọi và backtrack.

Đáp án: 3 lời gọi, 2 backtrack. Gốc gán X đỏ, FC để Y, Z chỉ còn xanh. Lời gọi 2 chọn Y, gán xanh, FC làm Z rỗng nên không gọi con; Y hết giá trị: backtrack 1. Gốc thử X xanh, lời gọi 3 diễn ra tương tự: backtrack 2. Gốc hết giá trị, không tính. Đối chiếu [`tests/test_csp.py:127`](../tests/test_csp.py#L127).

**Bài 2.** Chạy tay `bt` trên kho demo với thứ tự biến A, B, C, D. Vì sao có đúng 1 backtrack?

Đáp án: C nhận (R2, 1) trước, nên D không còn chỗ: (R1, 1) trùng A, (R2, 1) trùng C. Lời gọi của D thất bại (backtrack 1). C đổi sang (R2, 2), D nhận (R2, 1). Tổng 6 lời gọi.

**Bài 3.** Tab 1: cho R1 chỉ sẵn sàng Slot 1 (bỏ Slot 2, 3). Đoán kết quả trước khi bấm.

Đáp án: vẫn khả thi. A và D ở Slot 1 trên hai robot. B và C phải do R2 làm ở Slot 2 và 3: R2 làm B ở Slot 2, C ở Slot 3.

**Bài 4.** Đổi phương pháp sang `bt` ở tab 2 bước 6a. Số lời gọi bao nhiêu? Kết luận có đổi không?

Đáp án: 106 lời gọi, 105 backtrack, vẫn vô nghiệm. Kết luận không đổi vì cả ba phương pháp đều đầy đủ.

**Bài 5.** Tab 1: đặt Slot 2 = 11 phút (Slot 1, 3 giữ nguyên). Đoán kết quả.

Đáp án: vẫn khả thi. B cần 12 > 11 nên chỉ còn Slot 3 (vẫn sau A). C cần 8 ≤ 11 nên vẫn vào Slot 2. Lịch thật: Slot 2 R1 nghỉ, R2 làm C; Slot 3 R1 làm B.

**Bài 6.** Chạy test:

```bash
uv run pytest tests/test_csp.py tests/test_scheduling_base.py tests/test_planner_base.py tests/test_scheduling_energy.py -q
```

---

## TV3 — Mô hình pin (M5 Lịch có pin, bộ vét cạn)

TV3 giải thích robot dùng pin và sạc thế nào: 5 hoạt động, hàm chuyển pin F_a, ba tính chất, ràng buộc pin theo chuỗi slot và lỗi v1. Tab 2 "Base + pin" của trang demo là phần chính của TV3. Thí nghiệm của TV3 là Exp 3+.

### Bạn phụ trách gì

| Mục | Nội dung |
| --- | --- |
| Module | M5 Lịch có pin; bộ duyệt vét cạn |
| File code | [`warehouse/battery.py`](../warehouse/battery.py), [`warehouse/scheduling_energy.py`](../warehouse/scheduling_energy.py); phần pin của [`warehouse/planner.py`](../warehouse/planner.py) (`plan_energy`, `mode_table`, `activity_segments`); 7 bước tab 2 trong [`warehouse/demo.py`](../warehouse/demo.py); [`tests/brute_force.py`](../tests/brute_force.py) |
| Đặc tả | §5 (giả định), §8 (mô hình pin), §10 (BATTERY_OK), §11 (hạn chế), §12 (7 tình huống) |
| Trên trang demo | cả tab "Base + pin": 7 bước, "Thông số pin", "Thời gian biểu chi tiết", Gantt có đoạn sạc, biểu đồ pin, "Bảng chế độ hoạt động" |
| Thí nghiệm | Exp 3+ (ngưỡng pin) |
| Học chung với | TV2 (C5 cắm vào bộ giải), TV4 (chẩn đoán 5 bước) |

Khi bị hỏi, bạn phải: tính tay F_a cho mọi hoạt động trên kho demo; giải thích từng bước của tab 2 bằng số; giải thích vì sao không cần biến "sạc bao nhiêu" và vì sao lỗi v1 nguy hiểm.

### Kiến thức 1: giả định và 5 hoạt động

#### Giả định của mô hình (§5)

| Giả định | Nghĩa |
| --- | --- |
| A2 | Pin chỉ tốn khi đi; đứng yên không tốn. e = τ. |
| A3 | Mỗi slot robot xuất phát từ depot và về depot. |
| A4 | Mỗi slot một hoạt động; mỗi hoạt động ghé tối đa 1 trạm. |
| A5 | Sạc tuyến tính ρ pin mỗi phút, không vượt B_max. |
| A6 | Mỗi trạm phục vụ tối đa 1 robot mỗi slot. Tính theo cả slot, không theo phút, nên thiên về an toàn. |
| A7 | Pin không bao giờ dưới μ ở bất kỳ ô nào. |

#### Năm hoạt động (§8.1)

Gọi d là depot, p là ô lấy hàng, k là trạm. Mỗi hoạt động có ba con số:

- τ_a: tổng thời gian **di chuyển**, chưa tính phút sạc.
- E₁: pin tốn từ depot tới trạm (chỉ có khi ghé trạm).
- E₂: pin tốn từ trạm về depot; với `direct` là pin của cả chuyến.

| Hoạt động | Lộ trình | τ_a | E₁ | E₂ |
| --- | --- | --- | --- | --- |
| `direct(t)` | d → p → d | T(d,p) + T(p,d) | — | E(d,p) + E(p,d) |
| `pre(t, k)`: sạc trước | d → k → sạc → p → d | T(d,k) + T(k,p) + T(p,d) | E(d,k) | E(k,p) + E(p,d) |
| `post(t, k)`: sạc sau | d → p → k → sạc → d | T(d,p) + T(p,k) + T(k,d) | E(d,p) + E(p,k) | E(k,d) |
| `charge(k)`: chỉ sạc | d → k → sạc → d | T(d,k) + T(k,d) | E(d,k) | E(k,d) |
| `idle`: nghỉ | ở depot | 0 | — | 0 |

#### Số của kho demo (trạm K)

Từ bảng chặng: depot tới A và D là 8, tới B là 6, tới C là 4, tới K là 2; từ K tới ô p bằng depot tới p cộng 2.

| Task | `direct`: τ, E₂ | `pre(K)`: τ, E₁, E₂ | `post(K)`: τ, E₁, E₂ | Slot vừa thời gian (và cửa sổ) |
| --- | --- | --- | --- | --- |
| A | 16, 16 | 20, 2, 18 | 20, 18, 2 | `direct`: Slot 1; `pre`, `post`: không slot nào (20 > 16) |
| B | 12, 12 | 16, 2, 14 | 16, 14, 2 | `direct`: 1, 2, 3; `pre`, `post`: 1, 3 |
| C | 8, 8 | 12, 2, 10 | 12, 10, 2 | mọi chế độ: 1, 2, 3 |
| D | 16, 16 | 20, 2, 18 | 20, 18, 2 | `direct`: Slot 1; `pre`, `post`: không slot nào |
| `charge(K)` | τ 4, E₁ 2, E₂ 2 |  |  | mọi slot |

Đây đúng là "Bảng chế độ hoạt động" trên tab 2. Ghé K luôn tốn thêm 4 phút di chuyển so với `direct`, vì K nằm trong ngõ cụt sau depot.

### Kiến thức 2: hàm chuyển pin F_a (§8.2)

F_a nhận pin đầu slot b, hoạt động a, độ dài slot L, và trả pin cuối slot b′. Có 4 bước:

1. Nếu τ_a > L: không khả thi, vì đi không kịp.
2. `idle`: b′ = b. `direct`: b′ = b − E₂, khả thi khi b′ ≥ μ.
3. Hoạt động có trạm (`pre`, `post`, `charge`):
   - Tới trạm còn b₁ = b − E₁; cần b₁ ≥ μ.
   - Số phút sạc Δ = min(⌈(B_max − b₁) / ρ⌉, L − τ_a): sạc tới đầy, nhưng không quá số phút còn dư trong slot.
   - Sau sạc b₂ = min(B_max, b₁ + ρ × Δ).
   - Về depot còn b′ = b₂ − E₂; cần b′ ≥ μ.
4. Robot về depot lúc T_j + τ_a + Δ.

Chỉ cần kiểm pin ở hai điểm: lúc tới trạm và lúc về depot. Pin chỉ giảm khi đi, nên chỗ thấp nhất trên mỗi đoạn đi luôn nằm ở cuối đoạn.

#### Tính tay các ví dụ (B_max = 26, ρ = 1, μ = 0)

| Ví dụ | Tính | Kết quả |
| --- | --- | --- |
| `direct(A)`, Slot 1 (L 16), b = 26 | τ 16 ≤ 16; b′ = 26 − 16 | 10, khả thi |
| `charge(K)`, Slot 2 (L 12), b = 10 | b₁ = 10 − 2 = 8; Δ = min(18, 12 − 4) = 8; b₂ = 16; b′ = 16 − 2 | 14, sạc 8 phút, về lúc 16 + 4 + 8 = 28 |
| `direct(B)`, Slot 2 (L 12), b = 10 | b′ = 10 − 12 = −2 < 0 | không khả thi |
| `pre(B, K)`, Slot 3 (L 16), b = 10 | τ 16 ≤ 16; b₁ = 8; Δ = min(18, 16 − 16) = 0; b′ = 8 − 14 | −6, không khả thi: không còn phút nào để sạc |
| `post(C, K)`, Slot 1 (L 16), b = 26 | b₁ = 26 − 10 = 16; Δ = min(10, 16 − 12) = 4; b₂ = 20; b′ = 20 − 2 | 18 |
| `post(A, K)`, Slot 1 (L 16), b = 26 | τ 20 > 16 | không khả thi ngay ở bước 1 |
| `charge(L)`, Slot 2 (L 12), b = 6 | b₁ = 4; Δ = min(22, 8) = 8; b₂ = 12; b′ = 12 − 2 | 10 |

#### Ba tính chất (§8.2) và chúng dùng vào đâu

| Tính chất | Nói gì | Dùng vào đâu |
| --- | --- | --- |
| T1: đơn điệu | Pin đầu slot nhiều hơn thì pin cuối slot không ít hơn; khả thi ở b thì khả thi ở mọi mức pin ≥ b | cắt nhánh an toàn trong BATTERY_OK; lọc U3, U4 |
| T2: sạc tối đa là tốt nhất | Sạc ít hơn Δ chỉ làm b′ thấp hơn, không giúp ràng buộc nào | **không cần biến "sạc bao nhiêu phút"**: trạm đã bị giữ trọn slot (A6), không ràng buộc nào cần pin thấp |
| T3: cận trên một slot | Mọi hoạt động: F_a(b) ≤ min(B_max, b + ρ × L) | slot chưa biết trong BATTERY_OK; cận b̄_j(r) dùng cho U3, U4 |

Cận b̄_j(r) = min(B_max, b0 + ρ × T_j) là pin đầu slot j lạc quan nhất của robot r. Trước slot j đã trôi qua T_j phút; dù robot sạc suốt T_j phút đó, pin cũng không quá b0 + ρ × T_j và không quá B_max. Ví dụ Slot 2 (T_2 = 16): b̄ = min(26, 26 + 16) = 26.

### Kiến thức 3: CSP có pin, BATTERY_OK, lỗi v1, bộ vét cạn

#### Biến và miền (§8.3–§8.4)

- X_t = (robot, slot, hoạt động), hoạt động là `direct`, `pre(t, k)` hoặc `post(t, k)`.
- Y_(r, j) ∈ {không sạc, trạm k}: slot j của robot r có dành riêng để đi sạc ở trạm k không.

Lọc đơn trước khi giải:

| Lọc | Nghĩa |
| --- | --- |
| U1 | robot được làm task, sẵn sàng ở slot, slot trong cửa sổ |
| U2 | τ_a ≤ L_j |
| U3 | hoạt động của task phải khả thi ngay cả ở pin lạc quan nhất b̄_j(r) |
| U4 | Y_(r, j) chỉ chứa trạm đang bật mà `charge(k)` khả thi ở b̄_j(r) |

#### Ràng buộc (§8.5–§8.6)

| Ràng buộc | Nghĩa |
| --- | --- |
| C1 | mỗi (robot, slot) tối đa một task |
| C2 | thứ tự trước–sau giữa các task |
| C3 | Y_(r, j) là một trạm thì không task nào gán vào (r, j) |
| C4 | một trạm, một slot, tối đa một robot; kiểm giữa X–X, X–Y, Y–Y |
| C5 | chuỗi pin của mỗi robot qua cả ngày hợp lệ, kiểm bằng BATTERY_OK |

**Độ khó nằm ở C5.** Từng giá trị riêng lẻ có thể đều ổn, nhưng ghép thành chuỗi qua các slot thì thiếu pin. Không gian tìm kiếm cũng lớn hơn Base nhiều (§8.7): (|R| × |S| × (1 + 2|K|))^|T| × (1 + |K|)^(|R| × |S|), so với (|R| × |S|)^|T| của Base. Ở đây |R| là số robot, |S| số slot, |K| số trạm, |T| số task.

#### BATTERY_OK (§10): kiểm chuỗi pin trên phép gán chưa đầy đủ

Bắt đầu từ b = b0 của robot. Lần lượt từng slot j = 1, 2, 3:

1. Xác định hoạt động của robot ở slot j theo quy tắc ACTIVITY bên dưới.
2. Nếu **chưa biết**: giả định lạc quan, b = min(B_max, b + ρ × L_j) (T3).
3. Nếu **đã biết**: áp F_a. Không khả thi thì trả `False`; khả thi thì b = pin cuối slot.

Hết các slot mà không hỏng thì trả `True`. Bật refill thì đầu mỗi slot đặt lại b = B_max.

**Quy tắc ACTIVITY** ([`warehouse/scheduling_energy.py:246`](../warehouse/scheduling_energy.py#L246)), xét theo thứ tự:

1. Có task X_t đã gán vào đúng (r, j): hoạt động là hoạt động của task đó.
2. Y_(r, j) đã gán trạm k: hoạt động là `charge(k)`.
3. Y_(r, j) đã gán "không sạc" **và không còn** task chưa gán nào có thể rơi vào (r, j): `idle`.
4. Mọi trường hợp khác: **chưa biết**.

#### Lỗi v1 (§8.6): vì sao bước 3 phải có chữ "và không còn"

Bản v1 coi Y_(r, j) = "không sạc" là `idle` ngay. Sai, vì slot đó vẫn có thể nhận một task ở chế độ `pre` hoặc `post`, có sạc, làm pin cuối slot **cao hơn** đầu slot. Coi là nghỉ thì tính pin thấp hơn thật và cắt mất lời giải đúng.

Ví dụ của test hồi quy ([`tests/conftest.py:61`](../tests/conftest.py#L61), ARCHITECTURE §11): kho một hàng 9 ô, depot (0, 0), task t ở (0, 1) chỉ làm ở Slot 1, task u ở (0, 7) chỉ làm ở Slot 2, trạm k ở (0, 2). B_max = 20, b0 = 5, hai slot đều 20 phút, ρ = 1, μ = 0.

| Cách hiểu | Slot 1 | Slot 2: u `direct` tốn 14 | Kết luận |
| --- | --- | --- | --- |
| v1 (sai): Y = không sạc nên nghỉ | pin giữ 5 | 5 < 14 | cắt nhánh, mất lời giải |
| Đúng: X_t chưa gán nên chưa biết | lạc quan: min(20, 5 + 20) = 20 | 20 − 14 = 6 | còn hy vọng, đi tiếp |
| Lời giải thật: t làm ở chế độ có sạc | 5, tới trạm còn 3, sạc 16 phút lên 19, về còn 17 | 17 − 14 = 3 | khả thi |

Số trong ví dụ §8.6 của đặc tả chỉ để minh họa; số cần nhớ là số của test hồi quy ở trên.

#### Cờ refill

Refill nghĩa là đầu mỗi slot pin đầy lại, nên pin không mang từ slot này sang slot sau. C5 mất tính chuỗi, chỉ còn là điều kiện riêng từng slot (U3 với b̄ = B_max). Bài toán dễ hẳn: demo bước 5 (tắt K, bật refill) khả thi ngay mà không cần sạc.

#### Bộ duyệt vét cạn ([`tests/brute_force.py`](../tests/brute_force.py))

Bộ này viết lại công thức §8.1–§8.2 từ đầu, **không** import `battery`, `scheduling_energy` hay `planner`. Với từng robot, nó liệt kê mọi chuỗi hoạt động qua các slot (đủ 5 loại) và giữ chuỗi có pin hợp lệ. Sau đó ghép chuỗi của các robot, kiểm mỗi task được làm đúng một lần, thứ tự và trạm. Vì viết độc lập, nếu nó khớp với CSP trên 320 seed thì rất khó có chuyện cả hai cùng sai một kiểu.

#### Hạn chế của mô hình (§11)

Trạm bị giữ trọn slot; mỗi hoạt động ghé tối đa 1 trạm; robot phải về depot cuối slot; sạc tuyến tính. Các giả định này làm mô hình thiên về an toàn: có thể báo vô nghiệm cho lịch mà xếp theo từng phút vẫn chạy được. Đổi lại, mô hình gọn và kiểm chứng được.

### Đọc code theo thứ tự

| # | Chỗ | Đọc để thấy |
| --- | --- | --- |
| 1 | [`warehouse/models.py:174`](../warehouse/models.py#L174) `Activity` | một hoạt động gồm `kind`, `task`, `station`; 5 loại |
| 2 | [`warehouse/battery.py:83`](../warehouse/battery.py#L83) `activity_cost` | bảng §8.1 viết thành code. Mỗi loại tra đúng chiều chặng, không giả định đối xứng. Thiếu chặng thì trả `None`. |
| 3 | [`warehouse/battery.py:155`](../warehouse/battery.py#L155) `transition` | 4 bước F_a; mỗi nhánh không khả thi trả `feasible=False` cùng các số đã tính được |
| 4 | [`warehouse/battery.py:277`](../warehouse/battery.py#L277) `one_slot_upper_bound`, [`warehouse/battery.py:290`](../warehouse/battery.py#L290) `start_upper_bound` | T3: min(B, b + ρL); b̄_j(r) = min(B, b0 + ρT_j), hoặc B nếu bật refill |
| 5 | [`warehouse/battery.py:305`](../warehouse/battery.py#L305) `task_activities`, [`warehouse/battery.py:318`](../warehouse/battery.py#L318) `charge_activities` | hoạt động ứng viên; chỉ lấy trạm đang bật |
| 6 | [`warehouse/scheduling_energy.py:110`](../warehouse/scheduling_energy.py#L110) | dựng miền X: U1, U2, U3 trong ba vòng lặp robot × slot × hoạt động |
| 7 | [`warehouse/scheduling_energy.py:424`](../warehouse/scheduling_energy.py#L424) `build_energy_csp` | miền Y (U4); C1–C4 chỉ thêm khi có thể xung đột; mỗi robot một C5 |
| 8 | [`warehouse/scheduling_energy.py:246`](../warehouse/scheduling_energy.py#L246) | quy tắc ACTIVITY 4 bước; bước 3 sửa lỗi v1 |
| 9 | [`warehouse/scheduling_energy.py:321`](../warehouse/scheduling_energy.py#L321) `battery_ok` | BATTERY_OK §10; docstring giải thích vì sao đầy đủ |
| 10 | [`warehouse/scheduling_energy.py:371`](../warehouse/scheduling_energy.py#L371) `_make_battery_check` | bản dùng trong bộ giải, dùng chi phí tính sẵn; cờ `partial_check` |
| 11 | [`warehouse/planner.py:629`](../warehouse/planner.py#L629) `plan_energy` | khi khả thi: phát lại pin bằng `transition` để ra pin đầu/cuối, phút sạc, giờ về |
| 12 | [`warehouse/planner.py:789`](../warehouse/planner.py#L789) `mode_table`, [`warehouse/planner.py:825`](../warehouse/planner.py#L825) `activity_segments` | bảng chế độ hoạt động; đoạn đi và đoạn sạc trên Gantt |
| 13 | [`warehouse/demo.py:161`](../warehouse/demo.py#L161) `ENERGY_STEPS`, [`warehouse/demo.py:265`](../warehouse/demo.py#L265) `ENERGY_CHECKPOINTS` | 7 bước tab 2 và 5 mốc ngưỡng, mỗi bước có kết quả kỳ vọng |
| 14 | [`tests/brute_force.py:83`](../tests/brute_force.py#L83), [`tests/brute_force.py:124`](../tests/brute_force.py#L124), [`tests/brute_force.py:211`](../tests/brute_force.py#L211) | F_a viết lại, liệt kê chuỗi, vét cạn |

#### Đoạn code quan trọng nhất: phần có trạm trong `transition`

```python
b1 = b - cost.e1
if b1 < mu:
    return Transition(feasible=False, ...)
need_to_full = 0 if b1 >= B else (B - b1 + rho - 1) // rho
delta = min(need_to_full, L - cost.tau)
b2 = min(B, b1 + rho * delta)
b_end = b2 - cost.e2
```

Đọc từng dòng: tới trạm còn `b1`; thiếu pin thì dừng. `need_to_full` là số phút cần để đầy; phép chia nguyên `(B - b1 + rho - 1) // rho` chính là phép làm tròn lên ⌈(B − b₁)/ρ⌉. Số phút thật được sạc `delta` không vượt số phút dư trong slot. Sạc xong còn `b2`, về depot còn `b_end`.

#### Test nên đọc

| Test | Kiểm điều gì |
| --- | --- |
| [`tests/test_battery.py:25`](../tests/test_battery.py#L25) | sạc K ở Slot 2: 10 → 14 |
| [`tests/test_battery.py:328`](../tests/test_battery.py#L328) | cận trên T3 |
| [`tests/test_scheduling_energy.py:203`](../tests/test_scheduling_energy.py#L203) | lỗi v1 trên phép gán chưa đầy đủ |
| [`tests/test_scheduling_energy.py:276`](../tests/test_scheduling_energy.py#L276) | lỗi v1 từ đầu tới cuối |
| [`tests/test_scheduling_energy.py:354`](../tests/test_scheduling_energy.py#L354) | 7 tình huống demo |
| [`tests/test_brute_force_agreement.py:49`](../tests/test_brute_force_agreement.py#L49) | 320 seed khớp bộ vét cạn (chạy bằng `uv run pytest -m slow`) |

```bash
uv run pytest tests/test_battery.py tests/test_scheduling_energy.py tests/test_demo_energy.py -q
uv run pytest -m slow tests/test_brute_force_agreement.py
```

### Trên trang demo (tab 2): 7 bước, lập luận bằng số

#### Trên trang web (giao diện chính)

Màn hình 2 "Base + pin" có đúng 7 nút bước như tab 2 ("Bước 1: B_max = 30 …" tới "Bước 6b: b0(R2) = 22, bật thêm trạm L"). Số và lập luận dưới đây giữ nguyên. Trang web có thêm robot chạy theo phút, nên ở Bước 2 hãy bấm "▶ Chạy" hoặc kéo thanh thời gian:

| Kéo tới phút | Thấy gì |
| --- | --- |
| 18 | R1 tới trạm K, còn 8 pin |
| 22 | R1 đang sạc ở K, 12 pin, thanh pin màu cam; R2 vừa lấy C, còn 4 pin |
| 26 | R1 sạc xong, 16 pin (8 phút × ρ = 1) |
| 28 | R1 về depot, 14 pin |
| 44 | cả hai robot về depot còn 2 pin; đủ 4 dấu ✓ |

Chỗ đổi thông số: ô "Đặt B_max chung (và b₀)" + nút "Áp dụng cho mọi robot" (thử 27 và 28 cho mốc ngưỡng), khung "Thông số pin & trạm sạc" (ρ, μ, Refill, bật/tắt K, L). Bảng "Bảng chế độ hoạt động (mode_table)" và "Biểu đồ pin theo robot" nằm dưới kết quả. Màn hình 5, lọc "TV3 (17)".

Các mục dưới đây ghi theo tab 2 Streamlit (dự phòng); nội dung giữ nguyên trên trang web.

#### Lập luận nền: vì sao cần 28 pin nếu không có trạm

A có cửa sổ [1, 1]. D có cửa sổ [1, 2] nhưng đi-về 16 > Slot 2 (12). Vậy A và D đều ở Slot 1, trên hai robot khác nhau, mỗi robot tốn 16 pin. Robot nhận thêm B tốn 16 + 12 = 28; robot kia làm thêm C tốn 16 + 8 = 24. Kết luận: **không có trạm thì khả thi khi và chỉ khi B_max ≥ 28**. Mọi bước dưới đây đều xoay quanh con số này.

#### Thời gian biểu thật (pin đầu → cuối)

| Bước | Kết quả | Slot 1 | Slot 2 | Slot 3 |
| --- | --- | --- | --- | --- |
| 1: B_max 30 | Khả thi | R1 A 30→14; R2 D 30→14 | R1 B 14→2; R2 C 14→6 | nghỉ |
| 2: B_max 26 | Khả thi | R1 A 26→10; R2 D 26→10 | **R1 sạc K 8 phút 10→14**; R2 C 10→2 | **R1 B 14→2**; R2 nghỉ |
| 3: B_max 15 | Vô nghiệm, chẩn đoán bước 2, task A, D |  |  |  |
| 4: B_max 26, tắt K | Vô nghiệm, chẩn đoán bước 5, không có trạm |  |  |  |
| 5: bước 4 + refill | Khả thi | R1 A 26→10; R2 D 26→10 | R1 B 26→14; R2 C 26→18 | nghỉ |
| 6a: b0 của R2 = 22, chỉ K | Vô nghiệm, chẩn đoán bước 4: thiếu trạm |  |  |  |
| 6b: như 6a + bật L | Khả thi | R1 A 26→10; R2 D 22→6 | R1 sạc K 10→14; R2 sạc L 6→10 | R1 B 14→2; R2 C 10→2 |

#### Nói gì ở từng bước

**Bước 1 (B_max 30).** "30 ≥ 28, nên lịch Base vẫn chạy mà không cần sạc. Base là trường hợp riêng của Base + pin."

**Bước 2 (B_max 26).** Sau Slot 1, cả hai robot còn 10.

- B không vào được Slot 2: `direct` cần 12 > 10; `pre` và `post` qua K dài 16 phút > 12.
- Ở Slot 3, với 10 pin B cũng không làm được: `direct` thiếu 2; `pre(B, K)` dài đúng 16 phút nên không còn phút nào để sạc.
- Vậy robot làm B phải dành Slot 2 để chỉ đi sạc: 10, tới K còn 8, sạc 8 phút lên 16, về còn 14. Slot 3 làm B: 14 → 2.
- Robot đó phải là R1: R2 phải làm C (chỉ R2 làm được C), và R2 không còn slot trống nếu nhận cả B.

**Nói:** "Biểu đồ pin cho thấy R1 xuống 10 sau Slot 1, lên 14 nhờ sạc ở Slot 2, rồi xuống 2 sau B." Ảnh: [`docs/milestones/img/MS10-step2-map-gantt-battery.jpg`](milestones/img/MS10-step2-map-gantt-battery.jpg).

**Bước 3 (B_max 15).** A và D làm `direct` cần 16 > 15. Qua K thì chuyến dài 20 phút > 16 = Slot 1, không còn chỗ sạc. Miền A, D chỉ rỗng **sau** lọc pin U3. **Nói:** "Thời gian đủ, pin không đủ ngay cả khi sạc: chẩn đoán bước 2."

**Bước 4 (B_max 26, tắt K).** Mỗi chuyến đơn lẻ ≤ 16 ≤ 26, nên lọc U3 không loại gì. Chỉ khi ghép chuỗi mới thấy robot làm B cần 28 > 26. **Nói:** "Từng chuyến đều ổn; cái thiếu là pin mang qua các slot. Chẩn đoán bước 5, không có trạm nào bật."

**Bước 5 (tắt K, bật refill).** Pin đầy lại mỗi slot nên không còn chuỗi; khả thi ngay mà không cần sạc. **Nói:** "Độ khó thật đến từ việc pin mang qua slot."

**Bước 6a (b0 của R2 = 22, chỉ K).** Sau Slot 1, R1 còn 10, R2 còn 6.

- R1 cần sạc ở Slot 2 để làm B ở Slot 3, giống bước 2.
- R2 phải làm C (8 pin) mà chỉ có 6. Mọi cách làm C ở Slot 2 hoặc 3 đều hỏng: `pre(C, K)` ở Slot 3 chỉ còn 4 phút sạc, về còn −2; `post(C, K)` cần 10 pin mới tới được trạm.
- Vậy R2 cũng phải dành Slot 2 để sạc. Hai robot cùng cần K ở Slot 2: vi phạm C4.

**Nói:** "Bỏ ràng buộc trạm C4 thì có lịch, nên chẩn đoán là bước 4: thiếu trạm."

**Bước 6b (bật thêm L).** R1 sạc ở K, R2 sạc ở L cùng Slot 2. R2: 6, tới L còn 4, sạc 8 phút lên 12, về còn 10. Slot 3: R1 làm B 14 → 2, R2 làm C 10 → 2. Ảnh Gantt: [`docs/milestones/img/MS10-step6b-gantt.png`](milestones/img/MS10-step6b-gantt.png).

#### Các mốc ngưỡng (Exp 3+ dùng lại)

| Mốc | Kết quả | Vì sao |
| --- | --- | --- |
| Không trạm, B_max 27 | Vô nghiệm (bước 5) | 27 < 28 |
| Không trạm, B_max 28 | Khả thi | vừa đủ: R1 về 0 |
| Trạm cách depot 1 phút | Khả thi | sạc ở Slot 2: 10 → 9 → 19 → 18, làm B ở Slot 3 còn 6 |
| Trạm cách depot 2 phút (K mặc định) | Khả thi | 10 → 8 → 16 → 14, làm B còn 2 |
| Trạm cách depot 3 phút | Vô nghiệm (bước 5) | đi-về trạm 6 phút, còn 6 phút sạc: 10 → 7 → 13 → 10. Lãi ròng 0, vẫn thiếu cho B (12) |

#### Các ô khác trên tab 2

- **Thông số pin:** đổi B_max và đoán trước kết quả theo mốc 28.
- **Thời gian biểu chi tiết:** cột chế độ, trạm, phút sạc, pin đầu/cuối; đúng số ở bảng trên.
- **Bảng chế độ hoạt động:** chế độ nào vừa slot nào (bảng ở Kiến thức 1).
- **Biểu đồ Gantt (có đoạn sạc)** và **Biểu đồ pin theo robot:** đoạn sạc vẽ riêng; pin không bao giờ dưới μ.

### Thí nghiệm Exp 3+ phần A: ngưỡng pin

**File:** [`experiments/exp3p_battery.py:372`](../experiments/exp3p_battery.py#L372). Exp 3+ có 5 phần chung một CSV; TV3 trình bày phần A (ở đây) và phần C (1 trạm cho 2 robot, xem [`ON-TAP-TV3-EXP3P-EXP5P.md`](ON-TAP-TV3-EXP3P-EXP5P.md)).

**Làm gì:** đặt B_max = b0 = round(α × đi-về trung bình), cho α chạy từ 0,5 tới 4,0, bước 0,25. Kho 10×10, 4 task, 2 robot, 3 slot, 1 trạm. Chỉ giữ instance mà bản Base giải được: lấy đủ 30, bỏ 6 lượt rút ra instance Base vô nghiệm. Nhờ vậy mọi vô nghiệm đều do pin hoặc trạm.

**Đọc kết quả:**

- Mâu thuẫn kết luận giữa các phương pháp: 0.
- Vùng khó nhất (nhiều lời gọi nhất) ở α = 1,75, sát ngưỡng chuyển từ vô nghiệm sang khả thi.
- Từ α = 2,5 trở lên: 100% khả thi.
- Cả 5 mốc demo đều đúng kỳ vọng.

**Liên hệ kho demo:** đi-về trung bình (16 + 12 + 8 + 16) / 4 = 13. Ngưỡng 28 ≈ 2,15 × 13, nằm giữa vùng khó và vùng luôn khả thi.

**Nói:** "Gần ngưỡng là chỗ khó nhất: bài vừa đủ hoặc vừa thiếu pin, bộ giải phải thử nhiều mới kết luận được. Xa ngưỡng thì dễ: thừa pin là có lịch ngay, thiếu nhiều thì bị loại sớm."

### Câu hỏi có thể bị hỏi

**Vì sao không cần biến "sạc bao nhiêu phút"?**

Tính chất 2: sạc ít hơn mức tối đa chỉ làm pin cuối slot thấp hơn. Không ràng buộc nào cần pin thấp, và trạm đã bị giữ trọn slot (A6), nên sạc ít hơn không giải phóng được gì. Vậy sạc tối đa luôn tốt nhất, không cần biến quyết định.

**Vì sao B_max = 26 thì B phải dời sang Slot 3?**

Sau Slot 1 robot còn 10. B làm thẳng cần 12; ghé K thì chuyến dài 16 phút > 12 phút của Slot 2. Robot phải dùng Slot 2 để sạc (10 → 14), rồi làm B ở Slot 3 (14 → 2).

**Vì sao pin đầy lại mỗi slot thì bài toán dễ?**

Pin không mang qua slot, nên C5 không còn là chuỗi: mỗi slot xét riêng. Demo bước 5: tắt K mà bật refill thì khả thi ngay, không cần sạc.

**Vì sao b0 của R2 = 22 thì cần hai trạm?**

Sau Slot 1, R1 còn 10, R2 còn 6. Cả hai đều phải dành Slot 2 để sạc: R1 cho B, R2 cho C. Một trạm chỉ phục vụ một robot mỗi slot (C4), nên chỉ có K là không đủ. Bật L thì mỗi robot một trạm.

**B_max = 15, có trạm, sao vẫn vô nghiệm?**

A và D cần 16 pin. Ghé K thì chuyến dài 20 phút > Slot 1 (16), không còn phút nào để sạc.

**Kiểm pin ở hai điểm có đủ không?**

Đủ. Pin chỉ giảm khi đi (e ≥ 0), nên trên mỗi đoạn đi pin thấp nhất ở cuối đoạn: lúc tới trạm và lúc về depot.

**Tin bộ vét cạn thế nào?**

Nó viết lại độc lập từ đặc tả, và có test kiến trúc cấm nó import code được kiểm. Kết luận khớp 320 seed × 3 phương pháp, thêm 100 seed tắt kiểm tra dở dang và 100 seed bỏ C4. Kiến trúc sư còn so thêm 14.400 lượt với một bộ vét cạn riêng.

**Khi nào dùng sạc trước, khi nào sạc sau?**

Sạc trước (`pre`): không đủ pin để tới ô lấy hàng rồi về. Sạc sau (`post`): đủ pin đi lấy hàng rồi tới trạm, và slot còn dư phút để sạc trước khi về.

**Trạm giữ cả slot có quá thận trọng không?**

Có, và đó là hạn chế đã ghi trong §11. Mô hình có thể báo vô nghiệm cho lịch mà xếp theo từng phút vẫn chạy. Đổi lại, mô hình gọn và kiểm chứng được bằng vét cạn.

**Lỗi v1 là gì?**

Là coi "không sạc riêng" là "nghỉ" quá sớm. Slot đó vẫn có thể nhận task chế độ `pre` hoặc `post`, có sạc, làm pin cuối cao hơn. Coi là nghỉ thì cắt mất lời giải. Có test hồi quy giữ cho lỗi này không quay lại.

### Bài tự kiểm có đáp án

Tự làm ra giấy trước, rồi mới đọc đáp án.

**Bài 1.** Tính F_a của `post(C, K)` ở Slot 1 với b = 26, rồi so với `direct(C)`.

Đáp án: τ = 12 ≤ 16. b₁ = 26 − 10 = 16; Δ = min(10, 16 − 12) = 4; b₂ = 20; b′ = 20 − 2 = 18. `direct(C)` cũng ra 26 − 8 = 18. Ghé trạm tốn thêm 4 phút đi và sạc được 4 phút, nên hòa.

**Bài 2.** Tính F_a của `pre(C, K)` ở Slot 3 với b = 6 (tình huống của R2 ở bước 6a).

Đáp án: τ = 12 ≤ 16; b₁ = 4; Δ = min(22, 16 − 12) = 4; b₂ = 8; b′ = 8 − 10 = −2 < 0. Không khả thi.

**Bài 3.** Bước 2 với ρ = 2 pin/phút. R1 sạc ở Slot 2 được bao nhiêu? Lịch thế nào?

Đáp án: b₁ = 8; Δ = min(⌈18 / 2⌉ = 9, 8) = 8; b₂ = min(26, 8 + 16) = 24; b′ = 22. Lịch vẫn giống bước 2, nhưng R1 làm B ở Slot 3 còn 22 − 12 = 10.

**Bài 4.** Tắt K, đặt B_max = 28. Đoán kết quả và pin cuối của mỗi robot.

Đáp án: khả thi. Robot làm A rồi B: 28 → 12 → 0. Robot làm D rồi C: 28 → 12 → 4.

**Bài 5.** Với ví dụ lỗi v1, BATTERY_OK trả gì cho phép gán {Y(R1, 1) = không sạc, X_u = (R1, 2, `direct`)} nếu dùng quy tắc v1? Quy tắc đúng trả gì?

Đáp án: v1 coi Slot 1 là nghỉ, pin 5 < 14, trả `False` và cắt nhánh sai. Quy tắc đúng: X_t chưa gán và còn giá trị ở (R1, 1), nên Slot 1 chưa biết; pin lạc quan 20, Slot 2 còn 6, trả `True`.

**Bài 6.** Chạy test:

```bash
uv run pytest tests/test_battery.py tests/test_scheduling_energy.py tests/test_demo_energy.py -q
uv run pytest -m slow tests/test_brute_force_agreement.py
```

---

## TV4 — Tích hợp và thí nghiệm (M0 Kiểu dữ liệu, M6 Tích hợp, M7 Thí nghiệm)

TV4 giải thích dữ liệu đi vào thế nào, planner ghép các module ra sao, chẩn đoán vô nghiệm 5 bước và khung thí nghiệm. Thí nghiệm của TV4 là Exp 3+ phần B, D, E, cộng phần Results của báo cáo. TV4 cũng phải trả lời được các câu về cơ chế giao diện mà TV5 hay bị hỏi.

### Bạn phụ trách gì

| Mục | Nội dung |
| --- | --- |
| Module | M0 Kiểu dữ liệu, M6 Tích hợp và chẩn đoán, M7 Dữ liệu và thí nghiệm |
| File code | [`warehouse/models.py`](../warehouse/models.py), [`warehouse/instance_io.py`](../warehouse/instance_io.py), [`warehouse/planner.py`](../warehouse/planner.py), [`warehouse/demo.py`](../warehouse/demo.py), [`warehouse/generator.py`](../warehouse/generator.py), [`experiments/`](../experiments/), [`tests/schedule_validator.py`](../tests/schedule_validator.py) |
| Đặc tả | §9 (chẩn đoán), §13 (luồng), §14 (hợp đồng dữ liệu), §16 (thí nghiệm) |
| Trên trang demo | banner "Đang chạy"; "Chỉnh dữ liệu"; thông điệp chẩn đoán; "Chỉnh trạm và dữ liệu"; mục Thí nghiệm ở cả hai tab |
| Thí nghiệm | Exp 3+ phần B (số robot, trạm, pin), D (vị trí trạm), E (cột BFS), phần Results của báo cáo |
| Học chung với | cả nhóm, vì planner gọi module của TV1, TV2, TV3; TV5, vì giao diện gọi planner |

Khi bị hỏi, bạn phải: kể đường đi của dữ liệu từ file JSON tới màn hình; giải thích 5 bước chẩn đoán bằng ví dụ demo; giải thích vì sao chạy lại thí nghiệm ra đúng số cũ.

### Kiến thức 1: dữ liệu vào và kiểu dữ liệu

#### File JSON của một instance (§14.1)

Ví dụ rút gọn từ [`data/assignment_energy.json`](../data/assignment_energy.json) (chỉ giữ 1 robot, 1 task, 1 trạm):

```json
{
  "name": "assignment_energy",
  "grid": ["#########", "####.####", "..."],
  "terrain": {"#": "shelf", ".": "normal", "~": "slow"},
  "cost": {"normal": 1, "slow": 5},
  "depot": [3, 4],
  "slots": [16, 12, 16],
  "robots": [{"id": "R1", "available": [1, 2, 3], "B_max": 26, "b0": 26}],
  "tasks": [{"id": "A", "pickup": [7, 4], "eligible": ["R1", "R2"], "window": [1, 1], "after": []}],
  "energy": {"enabled": true, "rho": 1, "mu": 0, "refill": false,
             "stations": [{"id": "K", "cell": [1, 4], "active": true}]}
}
```

Luật kiểm tra khi đọc ([`warehouse/instance_io.py:63`](../warehouse/instance_io.py#L63)):

| Luật | Ví dụ lỗi bị bắt |
| --- | --- |
| tọa độ [hàng, cột] đếm từ 0; slot đếm từ 1 | cửa sổ có slot 0 |
| depot, ô lấy hàng, ô trạm phải là ô thường `.` | đặt ô lấy hàng lên kệ |
| giá trị mặc định: `window` = [1, m], `available` = mọi slot, `after` = rỗng |  |
| `energy` vắng hoặc `enabled: false` thì chạy bản Base |  |
| μ ≤ b0 ≤ B_max | b0 = 30 khi B_max = 26 |
| trạm không trùng depot; id không trùng nhau (C10) | hai task cùng tên A |

Lỗi trả về câu tiếng Việt; giao diện hiện lỗi và giữ instance cũ.

#### Kiểu dữ liệu chung ([`warehouse/models.py`](../warehouse/models.py))

| Kiểu | Chỗ | Chứa gì |
| --- | --- | --- |
| `Instance` | [`warehouse/models.py:59`](../warehouse/models.py#L59) | lưới, depot, slot, robot, task, cấu hình pin |
| `Leg` | [`warehouse/models.py:140`](../warehouse/models.py#L140) | một chặng: thời gian, pin, đường đi |
| `Activity` | [`warehouse/models.py:174`](../warehouse/models.py#L174) | một hoạt động pin |
| `CSP`, `SolveResult` | [`warehouse/models.py:188`](../warehouse/models.py#L188), [`warehouse/models.py:198`](../warehouse/models.py#L198) | đầu vào và đầu ra của bộ giải |
| `TimetableRow` | [`warehouse/models.py:210`](../warehouse/models.py#L210) | một dòng thời gian biểu: slot, robot, việc, chế độ, trạm, giờ đi/về, phút sạc, pin đầu/cuối |
| `Diagnosis` | [`warehouse/models.py:235`](../warehouse/models.py#L235) | chẩn đoán: mã, bước, task liên quan, thông điệp |
| `Plan` | [`warehouse/models.py:258`](../warehouse/models.py#L258) | kết quả cuối: trạng thái, thời gian biểu, lộ trình, bảng chặng, chẩn đoán, số đo |

Mọi dataclass đều "đóng băng" (frozen): không sửa được sau khi tạo. Muốn đổi thì tạo bản mới bằng `dataclasses.replace`. Nhờ vậy không hàm nào vô tình sửa dữ liệu của hàm khác.

#### Hàm sửa instance ([`warehouse/planner.py`](../warehouse/planner.py))

| Hàm | Chỗ | Dùng ở |
| --- | --- | --- |
| `with_slot_length` | [`warehouse/planner.py:310`](../warehouse/planner.py#L310) | tab 1 bước 3 (Slot 1 = 15) |
| `with_cell` | [`warehouse/planner.py:321`](../warehouse/planner.py#L321) | tab 1 bước 4b (kệ ở (6, 6)) |
| `with_robot_availability` | [`warehouse/planner.py:342`](../warehouse/planner.py#L342) | tab 1 bước 4a (R1 nghỉ Slot 2) |
| `with_task` | [`warehouse/planner.py:369`](../warehouse/planner.py#L369) | sửa một task |
| `with_battery` | [`warehouse/planner.py:873`](../warehouse/planner.py#L873) | tab 2 bước 1, 3, 6a |
| `with_station_active` | [`warehouse/planner.py:910`](../warehouse/planner.py#L910) | tab 2 bước 4, 6b |
| `with_station_cell` | [`warehouse/planner.py:928`](../warehouse/planner.py#L928) | dời trạm, mốc khoảng cách trạm |
| `with_refill` | [`warehouse/planner.py:951`](../warehouse/planner.py#L951) | tab 2 bước 5 |
| `with_charge_params` | [`warehouse/planner.py:961`](../warehouse/planner.py#L961) | đổi ρ, μ |

Mỗi hàm trả instance **mới** đã kiểm tra lại, không sửa instance cũ.

### Kiến thức 2: đường ống `plan_base` và `plan_energy`

#### `plan_base` ([`warehouse/planner.py:188`](../warehouse/planner.py#L188))

1. `build_leg_table(instance, algo)`: dựng bảng chặng (TV1).
2. `build_base_csp(instance, legs)`: dựng CSP Base (TV2).
3. `solve(csp, method, time_limit_s)`: giải (TV2).
4. Khả thi: biến phép gán thành thời gian biểu. Mỗi (robot, slot) một dòng, **kể cả dòng nghỉ** (C11). Giờ đi = T_j; giờ về = T_j + đi-về.
5. Vô nghiệm: `explain_base_infeasibility` ([`warehouse/planner.py:128`](../warehouse/planner.py#L128)) nói lý do.
6. Ghép `Plan`: trạng thái, thời gian biểu, lộ trình (đường đi lấy từ bảng chặng), số đo (lời gọi, backtrack, thời gian giải, thời gian dựng bảng chặng).

Ví dụ: kho demo ra 6 dòng. Slot 1: R1 làm A từ phút 0 tới 16, R2 làm D từ 0 tới 16. Slot 2: R1 làm B từ 16 tới 28, R2 làm C từ 16 tới 24. Slot 3: hai dòng nghỉ lúc 28.

#### `plan_energy` ([`warehouse/planner.py:629`](../warehouse/planner.py#L629))

Giống `plan_base`, khác ba chỗ:

- Chỉ nhận `ucs` hoặc `astar` để dựng bảng chặng (C12), vì lịch có pin cần chặng tối ưu.
- Dựng CSP bằng `build_energy_csp` (TV3).
- Khả thi: phát lại pin từng slot bằng `battery.transition` để ra pin đầu, pin cuối, phút sạc, giờ về. Vô nghiệm: gọi `diagnose_detail` (5 bước).

Ví dụ tab 2 bước 2, dòng R1 Slot 2: chế độ `charge`, trạm K, đi lúc 16, về lúc 28, sạc 8 phút, pin 10 → 14.

#### Base là trường hợp riêng

Pin vô hạn và không có trạm thì `plan_energy` ra đúng lịch của `plan_base`. Bộ dựng CSP có pin còn có cờ `drop_battery=True` trả thẳng về CSP Base; chẩn đoán bước 3 dùng chính CSP Base đó.

### Kiến thức 3: chẩn đoán vô nghiệm 5 bước (§9)

#### Ý tưởng: bài toán nới lỏng

Muốn biết vì sao vô nghiệm, ta bỏ bớt từng nhóm ràng buộc rồi giải lại. Bỏ nhóm nào mà bài toán thành khả thi thì nhóm đó là thủ phạm. Bài toán đã bỏ bớt ràng buộc gọi là bài toán **nới lỏng**. Chẩn đoán dừng ở bước **đầu tiên** khớp.

Hàm `diagnose_detail` ([`warehouse/planner.py:491`](../warehouse/planner.py#L491)):

| Bước | Kiểm gì | Nếu đúng thì kết luận | Mã |
| --- | --- | --- | --- |
| 1 | Có task miền rỗng sau U1–U2 (chưa xét pin)? | thiếu thời gian hoặc vi phạm ràng buộc Base của riêng task; liệt kê mọi task | `task_time_or_base` |
| 2 | Có task miền chỉ rỗng sau khi thêm U3 (pin)? | task cần nhiều pin hơn khả năng, dù có sạc | `task_battery` |
| 3 | Giải CSP Base (bỏ hết pin) vẫn vô nghiệm? | nguyên nhân thuộc Base: thời gian, thứ tự, robot | `base_infeasible` |
| 4 | Bỏ C4 (cho nhiều robot cùng trạm) thì khả thi? | thiếu trạm sạc | `station_shortage` |
| 5 | Còn lại | thiếu pin theo chuỗi slot; kèm "không có trạm nào" nếu mọi trạm tắt | `chain_battery` |

Bước nới lỏng nào hết giờ thì trả `inconclusive`: "chưa kết luận được nguyên nhân". Chẩn đoán không đoán bừa.

#### Ví dụ trên kho demo

| Tình huống | Dừng ở | Vì sao |
| --- | --- | --- |
| Tab 2 bước 3 (B_max 15) | Bước 2, task A, D | thời gian đủ (16 ≤ 16) nên qua bước 1; pin 16 > 15 nên rỗng sau U3 |
| Tab 2 bước 6a (b0 của R2 = 22) | Bước 4 | Base khả thi; cho hai robot cùng dùng K ở Slot 2 thì khả thi |
| Tab 2 bước 4 (tắt K) | Bước 5, không có trạm | qua bước 1–3; không có trạm nên bỏ qua bước 4; chuỗi cần 28 > 26 |
| Mốc trạm cách depot 3 phút | Bước 5 | có trạm nhưng bỏ C4 vẫn vô nghiệm, vì sạc lãi ròng 0 |

Chẩn đoán của tab 1 (Base) đơn giản hơn, có hai mã: `task_domain_empty` (có task miền rỗng, liệt kê từng task kèm lý do) và `pairwise_conflict` (mọi task có ứng viên nhưng C1, C2 không thỏa cùng lúc).

#### Vì sao chẩn đoán không dùng tìm đường có pin

Tìm đường có pin không giới hạn theo slot và được ghé nhiều trạm; lịch thì không. "Tới được nhờ sạc" không có nghĩa là xếp được vào lịch, nên chẩn đoán chỉ dùng bảng chặng và các CSP nới lỏng.

### Kiến thức 4: kịch bản demo, bộ sinh instance, khung thí nghiệm

#### Kịch bản demo là dữ liệu ([`warehouse/demo.py`](../warehouse/demo.py))

Mỗi bước là một `DemoStep` ([`warehouse/demo.py:25`](../warehouse/demo.py#L25)) gồm: `id`, `title`, hàm `apply` biến đổi instance, kết quả kỳ vọng (`expect_status`, `expect_code`, `expect_tasks`, `expect_no_stations`) và lời giải thích `note`. Ví dụ bước 6a: `apply` gọi `with_battery(b0=22, robot_id="R2")`, kỳ vọng `infeasible` với mã `station_shortage`.

Cùng một dữ liệu dùng cho hai việc: test kiểm kết quả thật so với kỳ vọng, và giao diện hiện banner "Đang chạy" (khớp thì xanh, lệch thì vàng). Muốn sửa kịch bản chỉ sửa một chỗ.

#### Bộ sinh instance ([`warehouse/generator.py`](../warehouse/generator.py))

- Mọi ngẫu nhiên đi qua `random.Random(seed)` riêng (R5). Không dùng `random` toàn cục, không lấy seed từ đồng hồ. Cùng seed thì cùng instance.
- `random_grid` ([`warehouse/generator.py:43`](../warehouse/generator.py#L43)): lưới ngẫu nhiên theo mật độ kệ.
- `largest_component` ([`warehouse/generator.py:78`](../warehouse/generator.py#L78)): chọn điểm trong vùng liên thông lớn nhất, để task không bị bọc kín.
- `search_case` ([`warehouse/generator.py:157`](../warehouse/generator.py#L157)), `walled_case` ([`warehouse/generator.py:172`](../warehouse/generator.py#L172)): ca tìm đường cho Exp 1, có ca cố ý bọc kín đích.
- `base_instance` ([`warehouse/generator.py:199`](../warehouse/generator.py#L199)): slot dài bằng chuyến đi-về dài nhất cộng 0 tới 4 phút, để có cả bài khả thi lẫn vô nghiệm.
- `energy_instance` ([`warehouse/generator.py:537`](../warehouse/generator.py#L537)): instance có pin cho Exp 2+, 3+, 4+.

#### Khung thí nghiệm (§16.2)

- Cột CSV chung: `exp, instance_id, seed, size, algo_or_method, status, moves, cost, expanded, calls, backtracks, time_ms`, cộng cột riêng của từng thí nghiệm.
- 30 instance mỗi điểm dữ liệu.
- Thời gian chỉ đo phần thuật toán: không tính sinh instance, dựng CSP, vẽ hình.
- Bản nhanh (`--quick`) ghi vào [`results/quick/`](../results/quick/), không đè kết quả đầy đủ.
- Exp 3+ và 4+ chỉ dùng instance mà Base giải được, để mọi vô nghiệm đều do pin hoặc trạm.
- Báo trung vị bên cạnh trung bình vì phân bố đuôi nặng.

Chạy cả 6 thí nghiệm (khoảng 7,5 phút) và sinh bảng cho báo cáo:

```bash
uv run python -m experiments.run_all --seed 0
uv run python -m experiments.make_report_tables
```

#### Bộ kiểm lịch độc lập ([`tests/schedule_validator.py:24`](../tests/schedule_validator.py#L24) `validate_plan`)

Đi lại từng ô của lộ trình và kiểm: thời gian khớp slot, pin không dưới μ ở mọi ô, sạc đúng trạm đang bật, một trạm một robot mỗi slot. Bộ này không dùng code của planner.

### Đọc code theo thứ tự

| # | Chỗ | Đọc để thấy |
| --- | --- | --- |
| 1 | [`warehouse/models.py:59`](../warehouse/models.py#L59) `Instance`, [`warehouse/models.py:210`](../warehouse/models.py#L210) `TimetableRow`, [`warehouse/models.py:235`](../warehouse/models.py#L235) `Diagnosis`, [`warehouse/models.py:245`](../warehouse/models.py#L245) `DIAGNOSIS_CODES`, [`warehouse/models.py:258`](../warehouse/models.py#L258) `Plan` | kiểu dữ liệu chung |
| 2 | [`warehouse/instance_io.py:63`](../warehouse/instance_io.py#L63) `_parse_and_validate`, [`warehouse/instance_io.py:622`](../warehouse/instance_io.py#L622) `load`, [`warehouse/instance_io.py:628`](../warehouse/instance_io.py#L628) `dumps` | luật kiểm tra; JSON chuẩn hóa, dùng làm khóa cache cho giao diện |
| 3 | [`warehouse/planner.py:47`](../warehouse/planner.py#L47) `feasible_slots`, [`warehouse/planner.py:105`](../warehouse/planner.py#L105) `round_trip_table` | bảng đi-về và slot khả thi trên tab 1 |
| 4 | [`warehouse/planner.py:188`](../warehouse/planner.py#L188) `plan_base`, [`warehouse/planner.py:128`](../warehouse/planner.py#L128) `explain_base_infeasibility` | đường ống Base và chẩn đoán Base |
| 5 | [`warehouse/planner.py:310`](../warehouse/planner.py#L310) tới dòng 369, [`warehouse/planner.py:873`](../warehouse/planner.py#L873) tới dòng 961 | các hàm `with_*` |
| 6 | [`warehouse/planner.py:491`](../warehouse/planner.py#L491) `diagnose_detail` | 5 bước chẩn đoán |
| 7 | [`warehouse/planner.py:629`](../warehouse/planner.py#L629) `plan_energy` | đường ống có pin, C12, phát lại pin |
| 8 | [`warehouse/demo.py:25`](../warehouse/demo.py#L25) `DemoStep`, [`warehouse/demo.py:63`](../warehouse/demo.py#L63) `BASE_STEPS`, [`warehouse/demo.py:161`](../warehouse/demo.py#L161) `ENERGY_STEPS` | kịch bản và kỳ vọng |
| 9 | [`warehouse/generator.py:43`](../warehouse/generator.py#L43), [`warehouse/generator.py:157`](../warehouse/generator.py#L157), [`warehouse/generator.py:199`](../warehouse/generator.py#L199), [`warehouse/generator.py:537`](../warehouse/generator.py#L537) | sinh lưới, ca tìm đường, instance Base, instance có pin |
| 10 | [`experiments/common.py`](../experiments/common.py); [`experiments/exp3p_battery.py:472`](../experiments/exp3p_battery.py#L472) (phần B), [`experiments/exp3p_battery.py:688`](../experiments/exp3p_battery.py#L688) (phần D), [`experiments/exp3p_battery.py:828`](../experiments/exp3p_battery.py#L828) (phần E) | khung thí nghiệm, Exp 3+ phần B, D, E |
| 11 | [`experiments/run_all.py`](../experiments/run_all.py), [`experiments/make_report_tables.py`](../experiments/make_report_tables.py) | chạy cả 4 thí nghiệm, sinh bảng cho báo cáo |
| 12 | [`tests/schedule_validator.py:24`](../tests/schedule_validator.py#L24) `validate_plan` | kiểm lịch độc lập |
| 13 | [`ui/state.py:112`](../ui/state.py#L112) `cached_plan_base`, [`ui/state.py:135`](../ui/state.py#L135) `cached_plan_energy` | giao diện gọi planner qua cache theo `dumps` (chỗ nối với TV5) |

#### Đoạn cần giảng được: hai bước đầu của `diagnose_detail`

```python
# Bước 1: lọc U1–U2 (chưa xét pin).
doms_no_battery = task_domains(instance, legs, battery_filter=False)
empty_step1 = tuple(task.id for task in instance.tasks if not doms_no_battery.get(task.id))
if empty_step1:
    ...  # trả Diagnosis(code="task_time_or_base", step=1, ...)

# Bước 2: lọc thêm U3 (pin tại cận trên b̄_j(r)).
doms_with_battery = task_domains(instance, legs, battery_filter=True)
```

Bước 1 và 2 dùng cùng một hàm lọc miền, chỉ khác cờ `battery_filter`. Task rỗng ở bước 2 mà không rỗng ở bước 1 thì chắc chắn rỗng **vì pin**. Bước 3 gọi `solve(build_base_csp(...))`; bước 4 gọi `solve(build_energy_csp(..., drop_station=True))`.

#### Test nên đọc

| Test | Kiểm điều gì |
| --- | --- |
| [`tests/test_planner_energy.py:374`](../tests/test_planner_energy.py#L374) | cả 5 bước chẩn đoán và trường hợp hết giờ |
| [`tests/test_planner_energy.py:45`](../tests/test_planner_energy.py#L45) | mọi bước khả thi đều qua bộ kiểm độc lập, cả 3 phương pháp |
| [`tests/test_demo_energy.py:51`](../tests/test_demo_energy.py#L51) | 7 bước tab 2 đúng kỳ vọng |
| [`tests/test_generator.py:178`](../tests/test_generator.py#L178) | 30 seed ra cả bài khả thi lẫn vô nghiệm |
| [`tests/test_experiments.py`](../tests/test_experiments.py) | 6 thí nghiệm chạy lại ra cùng số |

```bash
uv run pytest tests/test_models.py tests/test_instance_io.py tests/test_planner_base.py tests/test_planner_energy.py tests/test_generator.py tests/test_experiments.py -q
```

### Trên trang demo: bấm gì, thấy gì, nói gì

#### Trên trang web (giao diện chính)

| Cảnh | Bấm gì | Thấy gì |
| --- | --- | --- |
| Mở trang | chạy `uv run python web/build.py` rồi `uv run python -m http.server 8600 --directory web`, mở `http://localhost:8600` | chấm xanh "Pyodide 314.0.8" ở góc phải |
| Kết quả kỳ vọng | bấm một nút bước ở màn hình 1 hoặc 2 | dòng "Kỳ vọng / Thực tế ✓" (thay cho banner "Đang chạy" của Streamlit) |
| Chẩn đoán | màn hình 2, bước 3, 4, 6a | khung chẩn đoán ghi "Bước 2/5", "Bước 5/5", "Bước 4/5"; task liên quan khoanh đỏ trên bản đồ |
| Nhập sai | dùng công cụ Task đặt ô lấy hàng lên kệ | sau khoảng 200 ms hiện đúng câu lỗi của loader, ví dụ "Ô pickup của task 'A' tại (0, 0) thuộc loại 'shelf', bắt buộc phải là ô thường ('normal')"; nút "Lập lịch" bị khoá |
| Sửa dữ liệu | vẽ kệ bằng chuột, Hoàn tác / Làm lại, "Kho mới trống", "Sinh kho ngẫu nhiên", "Tải JSON", "Nạp JSON" | lịch tính lại ngay khi tick "Tự tính lại" |
| Thí nghiệm | màn hình 4 | 6 thẻ đọc từ [`results/`](../results/); trang web không chạy lại thí nghiệm, muốn chạy lại thì mở Streamlit, nút "Chạy bản nhanh" |

Đổi B_max trên trang web thì phía sau chạy: trình sửa gọi `check_instance` → gửi JSON sang Web Worker → `bridge.plan` → `plan_energy` (bảng chặng, CSP có pin, chẩn đoán nếu vô nghiệm) → `_build_events` tính vị trí và pin từng phút → JavaScript vẽ. Màn hình 5, lọc "TV4 (29)".

Các cảnh dưới đây ghi theo Streamlit (dự phòng); lời nói giữ nguyên trên trang web.

#### Cảnh 1 — Banner "Đang chạy"

**Bấm:** bất kỳ nút kịch bản nào. **Thấy:** khung "Đang chạy: Bước …", lời giải thích của bước, và dòng so kỳ vọng với kết quả thật. Khớp thì khung xanh, lệch thì vàng. Ảnh: [`docs/milestones/img/MS10-step3-banner.jpg`](milestones/img/MS10-step3-banner.jpg).

**Nói:** "Mỗi bước là dữ liệu trong [`warehouse/demo.py`](../warehouse/demo.py): một hàm biến đổi instance và kết quả kỳ vọng. Test và giao diện dùng chung dữ liệu này, nên banner xanh nghĩa là kết quả đúng như đã tính tay."

#### Cảnh 2 — Đọc thông điệp chẩn đoán

| Ở đâu | Thông điệp trên trang (rút gọn) | Giải thích |
| --- | --- | --- |
| Tab 1 bước 3 | "Task A: cần 16 phút đi-về, dài hơn mọi slot dùng được trong cửa sổ [1, 1]: Slot 1 (15 phút)." và dòng tương tự cho D, liệt kê Slot 1 (15 phút), Slot 2 (12 phút) | liệt kê **mọi** task miền rỗng, mỗi task kèm các slot đã thử |
| Tab 2 bước 3 | "Bước 2 — Task A, D cần nhiều pin hơn khả năng dù có sạc (miền chỉ rỗng sau lọc pin U3)." | qua bước 1 vì thời gian đủ |
| Tab 2 bước 4 | "Bước 5 — Thiếu pin theo chuỗi slot và không có trạm sạc nào đang hoạt động…" | từng chuyến ổn, chuỗi cần 28 > 26 |
| Tab 2 bước 6a | "Bước 4 — Thiếu trạm sạc: các robot tranh nhau cùng một trạm trong cùng slot…" | hai robot cùng cần K ở Slot 2 |

#### Cảnh 3 — Nhập sai dữ liệu

**Bấm:** "Chỉnh dữ liệu" ở tab 1, đổi loại ô của một ô lấy hàng thành kệ. **Thấy:** lỗi tiếng Việt, instance cũ giữ nguyên. Ảnh: [`docs/milestones/img/MS04-editor-error.jpg`](milestones/img/MS04-editor-error.jpg), [`docs/milestones/img/MS10-editor-error.jpg`](milestones/img/MS10-editor-error.jpg).

**Nói:** "Mọi thay đổi đi qua hàm `with_*`, rồi được kiểm lại bằng chính bộ đọc JSON. Sai thì báo lỗi và giữ dữ liệu cũ."

#### Cảnh 4 — Sửa task, dời trạm, nhập/xuất JSON

Tab 1 "Chỉnh dữ liệu": bảng sửa task, thêm task E hoặc xóa D, rồi bấm "Áp dụng thay đổi task". Tab 2 "Chỉnh trạm và dữ liệu": dời trạm sang ô khác, tải instance về dạng JSON hoặc nạp JSON vào.

#### Cảnh 5 — Mục Thí nghiệm ở hai tab

Mở "Thí nghiệm (Exp 1, Exp 2)" và "Thí nghiệm (Exp 2+, Exp 3+)". Bảng và hình đọc từ [`results/`](../results/). Nút "Chạy bản nhanh" ghi vào [`results/quick/`](../results/quick/), không đè kết quả đầy đủ.

#### Câu hay hỏi TV5 mà TV4 cũng phải trả lời: "Đổi B_max thì phía sau chạy gì?"

1. `with_battery` tạo instance mới và kiểm hợp lệ.
2. Instance mới được lưu vào `st.session_state`.
3. `cached_plan_energy(dumps(instance), …)` dùng chuỗi JSON chuẩn hóa làm khóa cache; cùng dữ liệu thì không giải lại.
4. `build_leg_table` → `build_energy_csp` → `solve` → vô nghiệm thì `diagnose_detail` → `Plan`.
5. Vẽ bản đồ, Gantt, biểu đồ pin từ `Plan`.

### Thí nghiệm Exp 3+ phần B, D, E và phần Results

Exp 3+ ([`experiments/exp3p_battery.py`](../experiments/exp3p_battery.py)) có 5 phần, chung một file CSV (cột `part`). Phần A (ngưỡng pin) và phần C (1 trạm cho 2 robot) là của TV3, xem tab TV3. TV4 trình bày phần B, D, E. Phần E chia đôi: cột BFS của TV4, cột DFS của TV5. Exp 1+ và Exp 4+ đã bỏ ngày 21/12/2026 (đặc tả Phụ lục D).

#### Phần B — cần bao nhiêu robot, trạm và pin ([`experiments/exp3p_battery.py:472`](../experiments/exp3p_battery.py#L472))

**Làm gì:** kho 6 task / 4 slot; thử 1, 2, 3 robot × 0, 1, 2 trạm. Với mỗi cấu hình, quét α từ thấp lên và ghi α nhỏ nhất giải được (`min α`). Nếu một mức α bị timeout thì `min α` chỉ là cận trên, ghi `≤`.

**Đọc:** 1 robot vô nghiệm Base 100%; 2 robot cần pin trung vị 3,25× (0 trạm) và ≤ 2,75× (2 trạm); 3 robot cần 2,25× (0 trạm). Thêm robot giảm pin cần thiết nhiều hơn thêm trạm.

**Vì sao quét từ thấp lên mà không chia đôi:** khả thi tăng đơn điệu theo B_max khi b0 = B_max, nhưng một lần timeout làm hỏng tìm nhị phân. Quét lên và gặp timeout thì đánh dấu cận trên.

#### Phần D — đặt trạm ở đâu ([`experiments/exp3p_battery.py:688`](../experiments/exp3p_battery.py#L688))

**Làm gì:** 10 kho, α = 1,5; đặt 1 trạm lần lượt ở mọi ô thường còn đi được, giải lại, rồi nhóm các ô theo độ vòng trung bình (phút phải đi thêm để ghé trạm).

**Đọc:** nhóm ô có độ vòng ≤ 4,5 phút khả thi 31,1%; nhóm xa nhất 0%. Trạm nên đặt gần đường đi của các task.

#### Phần E — thuật toán tìm chặng ảnh hưởng thế nào ([`experiments/exp3p_battery.py:828`](../experiments/exp3p_battery.py#L828))

**Làm gì:** cùng instance, dựng bảng chặng bằng từng thuật toán trong 5 thuật toán rồi giải CSP có pin.

**Đọc:** UCS = A\* trên mọi (kho, α). DFS làm chặng dài thêm trung bình 237,6 phút và kéo tỷ lệ khả thi từ 71,2% (A\*) xuống 0%. Vì e = τ, chặng dài vừa tốn thời gian vừa tốn pin.

#### Tóm tắt 4 thí nghiệm cho Results

| Thí nghiệm | Kết luận một câu |
| --- | --- |
| Exp 1 | UCS và A\* lệch 0 lần; A\* mở ít hơn UCS 3,7 lần (50×50 có ô chậm); BFS tốn thời gian gấp 1,38 lần |
| Exp 2 | 3 phương pháp mâu thuẫn 0 lần; 12 task mức `high`: trung vị lời gọi `bt` 1671,5 so với `bt_mrv_fc` 4,5 |
| Exp 2+ | mâu thuẫn 0; trung bình lời gọi `bt` 10.223,4 so với `bt_mrv_fc` 105,7 |
| Exp 3+ | A: khó nhất ở α = 1,75, sát ngưỡng; từ α = 2,5 khả thi 100%. B: 2 robot cần pin 3,25× (0 trạm), 3 robot 2,25×. C: 1 trạm cho 2 robot từ 85% (N = 2) xuống 0% (N = 6). D: trạm gần đường đi khả thi 31,1%, xa nhất 0%. E: DFS kéo khả thi từ 71,2% (A\*) xuống 0% |

Chi tiết: [`results/README.md`](../results/README.md); bảng cho báo cáo nằm trong [`docs/report/tables/`](report/tables/).

### Câu hỏi có thể bị hỏi

**Làm sao biết vô nghiệm do pin hay do thời gian?**

Dùng chẩn đoán 5 bước. Bước 1 lọc miền mà chưa xét pin: task rỗng ở đây là do thời gian hoặc ràng buộc Base. Bước 3 giải bản Base không pin: vô nghiệm thì do Base. Bước 2, 4, 5 tách ba loại lỗi pin: pin của riêng một task, thiếu trạm, thiếu pin theo chuỗi.

**Ràng buộc nào làm bài toán khó nhất? Số liệu nào chứng minh?**

Pin mang qua slot, tức C5 theo chuỗi. Demo bước 4 và 5: cùng B_max = 26, tắt K thì vô nghiệm, bật thêm refill thì khả thi ngay. Exp 3+ phần A: mọi instance đều Base giải được, vậy mà dưới ngưỡng α vẫn vô nghiệm, chỉ vì pin.

**Chạy lại thí nghiệm có ra đúng số không?**

Có. Seed được tính từ cấu hình và ghi vào cột `seed`. Không dùng `random` toàn cục. [`tests/test_experiments.py`](../tests/test_experiments.py) kiểm tính tất định. Lần chạy lại ở MS12 trùng MS11 ở mọi cột trừ cột thời gian.

**Vì sao Exp 3+ chỉ dùng instance Base giải được?**

Để mọi vô nghiệm đều do pin hoặc trạm, không lẫn lỗi thời gian.

**Kết quả thí nghiệm trên trang lấy từ đâu?**

Từ `results/*.csv` và hình PNG đã chạy sẵn. Nút "Chạy bản nhanh" ghi vào [`results/quick/`](../results/quick/).

**Vì sao planner không gọi tìm đường có pin?**

Theo §9, tìm đường có pin không giới hạn theo slot và được ghé nhiều trạm, nên trả lời câu hỏi khác. Chẩn đoán chỉ dùng bảng chặng và các CSP nới lỏng.

**Nếu bước nới lỏng bị hết giờ?**

Báo "chưa kết luận được nguyên nhân" (mã `inconclusive`), không đoán.

**Vì sao dataclass đóng băng và hàm sửa trả object mới?**

Để không hàm nào sửa nhầm dữ liệu của hàm khác. Giao diện còn dùng JSON chuẩn hóa của instance làm khóa cache: dữ liệu không đổi thì khóa không đổi, không phải giải lại.

### Bài tự kiểm có đáp án

Tự làm ra giấy trước, rồi mới đọc đáp án.

**Bài 1.** Chạy `uv run python -m experiments.exp3p_battery --quick` hai lần, rồi so hai file kết quả, bỏ cột `time_ms`. Kỳ vọng gì?

Đáp án: mọi cột khác giống hệt, vì mọi ngẫu nhiên đi qua `random.Random(seed)`.

**Bài 2.** Tab 2: tắt K, đặt B_max = 27. Chẩn đoán dừng ở bước mấy? Vì sao không dừng ở bước 4?

Đáp án: bước 5, kèm dòng "không có trạm sạc nào". Bước 4 chỉ chạy khi có ít nhất một trạm bật; không có trạm thì C4 vốn không có gì, bỏ nó cũng không đổi kết quả.

**Bài 3.** Tab 1: đặt Slot 2 = 11 phút (Slot 1, 3 giữ nguyên). Đoán kết quả.

Đáp án: vẫn khả thi. B cần 12 > 11 nên chỉ còn Slot 3; C cần 8 nên vẫn vào Slot 2. Lịch thật: Slot 2 R1 nghỉ, R2 làm C; Slot 3 R1 làm B.

**Bài 4.** Viết lại instance của test lỗi v1 ([`tests/conftest.py:61`](../tests/conftest.py#L61)) thành file JSON, nạp bằng `instance_io.load`, gọi `plan_energy`. Đoán trước thời gian biểu.

Đáp án: khả thi. Slot 1: task t ở chế độ `pre` qua trạm k, sạc 16 phút, pin 5 → 17, về lúc phút 20. Slot 2: task u `direct`, pin 17 → 3, về lúc phút 34.

**Bài 5.** Kể lại, không nhìn tài liệu, chuỗi lời gọi từ lúc bấm nút bước 6a tới lúc hiện thông điệp "Bước 4 — Thiếu trạm sạc".

Đáp án: nút gọi `apply` của `DemoStep` → `with_battery(b0=22, robot_id="R2")` → lưu instance → `cached_plan_energy(dumps(...))` → `plan_energy` → `build_leg_table` → `build_energy_csp` → `solve` trả `infeasible` → `diagnose_detail`: bước 1, 2 không có miền rỗng; bước 3 Base khả thi; bước 4 bỏ C4 thì khả thi → `station_shortage`.

**Bài 6.** Chạy test:

```bash
uv run pytest tests/test_models.py tests/test_instance_io.py tests/test_planner_base.py tests/test_planner_energy.py tests/test_generator.py tests/test_experiments.py -q
```
