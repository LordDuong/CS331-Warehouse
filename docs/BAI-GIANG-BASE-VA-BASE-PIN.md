# Bài giảng: Base và Base + pin hoạt động như thế nào

> Bài giảng cho cả nhóm, viết bằng lời thường. Nguồn: đề của giảng viên [`spec/ASSIGNMENT.md`](spec/ASSIGNMENT.md) và đặc tả nhóm [`spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md) (số § là số mục của đặc tả). Cuối bài (Phần 10) có bộ câu hỏi chuyên sâu để chủ trì hỏi cả nhóm.
>
> Các con số trong bài đều là số của kho demo. Những số tôi tự suy ra (ngưỡng khi đổi μ, ngưỡng vị trí trạm...) đã được chạy lại trên code và khớp. Cách đọc: đọc tuần tự Phần 1 → 9, mỗi phần có "Tự kiểm" ngắn ở cuối; Phần 10 dùng để hỏi nhau.

## Mục lục

1. [Bức tranh lớn](#phần-1-bức-tranh-lớn)
2. [Kho demo](#phần-2-kho-demo)
3. [Base, bài toán 1: tìm đường](#phần-3-base-bài-toán-1-tìm-đường)
4. [Base, bài toán 2: xếp lịch bằng CSP](#phần-4-base-bài-toán-2-xếp-lịch-bằng-csp)
5. [Ghép hai bài toán: cách Base chạy từ đầu đến cuối](#phần-5-ghép-hai-bài-toán-cách-base-chạy-từ-đầu-đến-cuối)
6. [Base + pin: thêm gì, vì sao khó hơn](#phần-6-base--pin-thêm-gì-vì-sao-khó-hơn)
7. [Base + pin: CSP có pin](#phần-7-base--pin-csp-có-pin)
8. [Base + pin: tìm đường có pin và chẩn đoán vô nghiệm](#phần-8-base--pin-tìm-đường-có-pin-và-chẩn-đoán-vô-nghiệm)
9. [Bảy tình huống demo, lập luận bằng số](#phần-9-bảy-tình-huống-demo-lập-luận-bằng-số)
10. [Câu hỏi chuyên sâu cho cả nhóm](#phần-10-câu-hỏi-chuyên-sâu-cho-cả-nhóm)

---

## Phần 1. Bức tranh lớn

### 1.1 Bài toán bằng lời thường

Một công ty có kho hàng. Thay vì cử người đi lấy hàng, họ dùng **robot**. Mỗi lần lấy hàng, robot:

1. xuất phát từ **depot** (cổng kho),
2. đi tới **ô lấy hàng** (pickup),
3. lấy hàng (mất 0 phút, đề cho vậy),
4. đi về depot.

Mỗi lần như vậy gọi là một **task**, và là một chuyến **đi-về**. Quản lý có một danh sách task, vài robot, và một ngày làm việc chia thành các **slot** (khung giờ) liên tiếp. Quản lý hỏi: *"Xếp được hết các task không? Task nào giao robot nào, làm ở slot nào?"*

Nhóm phải viết chương trình trả lời. Muốn trả lời, chương trình phải giải **hai bài toán nối tiếp nhau**:

| Bài toán | Câu hỏi | Công cụ | Tương ứng trong code |
|---|---|---|---|
| 1. Tìm đường | Từ depot tới ô lấy hàng đi đường nào nhanh nhất? Mất bao nhiêu phút? | BFS, DFS, UCS, Greedy, A\* | M1 `search.py` |
| 2. Xếp lịch | Biết mỗi task tốn bao nhiêu phút, giao task nào cho (robot, slot) nào để mọi điều kiện đều thỏa? | CSP: Backtracking, MRV, Forward Checking | M3 `csp.py`, M4 `scheduling.py` |

Mối liên hệ giữa hai bài toán là điểm mấu chốt của đề: **bài toán 2 không được tự bịa thời gian đi-về, nó phải dùng đúng con số bài toán 1 tính ra** (đề, mục Integration). Vì vậy nhóm không viết cứng đường đi hay thời gian nào. Đổi bản đồ thì con số đổi theo, lịch đổi theo.

### 1.2 Base và Base + pin

- **Base** là phần đề bắt buộc: tìm đường + xếp lịch, như trên.
- **Base + pin** (nhóm tự chọn thêm, thay cho "va chạm giữa robot") là **cùng bài toán đó nhưng robot có bình pin hữu hạn**. Pin hao khi đi, và muốn nạp lại phải đi tới **trạm sạc**, mà đi và sạc đều tốn thời gian trong slot.

Hai quy tắc thiết kế xuyên suốt:

1. **Base + pin gọi lại Base, không viết lại.** Tìm đường và bộ giải CSP dùng chung; Base + pin chỉ mở rộng trạng thái, biến và ràng buộc.
2. **Base là trường hợp riêng của Base + pin.** Cho pin vô hạn và không có trạm sạc thì Base + pin phải ra đúng kết quả Base (§3). Đây là một test bắt buộc.

### 1.3 Bản đồ tổng thể của hệ thống

```text
Bản đồ + task + robot + slot (file JSON)
        │
        ▼
   [M0] đọc & kiểm tra dữ liệu ─────────────┐
        │                                    │
        ▼                                    │
   [M1] tìm đường  ──►  BẢNG CHẶNG           │  (M2: nhánh riêng,
        │            (thời gian, pin, đường) │   tìm đường có pin,
        ▼                                    │   không nằm trên luồng này)
   [M4/M5] dựng CSP (chỉ đọc bảng chặng)     │
        │                                    │
        ▼                                    │
   [M3] bộ giải CSP                          │
        │                                    │
        ▼                                    │
   [M6] planner: ghép thời gian biểu,  ◄─────┘
        hoặc chẩn đoán vì sao vô nghiệm
        │
        ▼
   [M8] giao diện (web / Streamlit)
```

Câu nên thuộc lòng: *bộ tìm đường tính thời gian và pin của mọi chặng; CSP chỉ đọc bảng chặng đó để gán task vào (robot, slot); planner ghép lại thành thời gian biểu, hoặc chứng minh vô nghiệm và nói vì sao.*

**Tự kiểm 1.** Vì sao bộ xếp lịch không được tự gán "task A mất 16 phút"? Nếu gán sẵn thì mất gì?
*Đáp án:* Nếu gán sẵn thì đổi bản đồ (đặt thêm kệ) lịch vẫn như cũ dù thực tế đường đi đã đổi, tức là chương trình sai và vi phạm đề (cấm hard-code).

---

## Phần 2. Kho demo

Cả bài giảng chạy trên một kho (§12.1). Hãy vẽ lại ra giấy.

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

- `#` kệ hàng, không đi qua được. `.` ô thường, đi vào mất **1 phút**. `~` ô chậm, đi vào mất **5 phút**.
- `0` là depot ở (3,4). A (7,4), B (5,8), C (4,7), D (7,8) là các ô lấy hàng. Tọa độ là (hàng, cột), đếm từ 0, hàng 0 ở trên.
- K (1,4) và L (3,2) là trạm sạc, chỉ dùng ở Base + pin. Chúng nằm trong **ngõ cụt** cạnh depot, mỗi trạm cách depot 2 phút. Mọi đường từ trạm đi đâu cũng phải qua depot.
- Giá trị phải nhớ: ô vào mất τ phút, ô xuất phát mất 0. Đi vào ô nào thì tốn đúng τ của ô đó (không tính ô đang đứng).

**Dữ liệu còn lại:**

| Thứ | Giá trị |
|---|---|
| Robot | R1, R2, cả hai sẵn sàng cả 3 slot |
| Slot | 3 slot dài 16, 12, 16 phút, bắt đầu ở phút 0, 16, 28 |
| Task A | lấy ở (7,4), R1 hoặc R2, **chỉ Slot 1** |
| Task B | lấy ở (5,8), R1 hoặc R2, **sau A** (slot của B > slot của A) |
| Task C | lấy ở (4,7), **chỉ R2**, slot nào cũng được |
| Task D | lấy ở (7,8), R1 hoặc R2, **hạn chót hết Slot 2** (cửa sổ [1,2]) |

Hai chỗ dễ nhầm:

- "Complete in Slot 1" nghĩa là cửa sổ [1,1]. "Complete by the end of Slot 2" nghĩa là cửa sổ [1,2]. Còn "later slot than A" **không phải cửa sổ** mà là quan hệ thứ tự giữa hai task.
- Không phải mọi slot đều đủ dài cho mọi task, nên thời gian đi-về phải so với độ dài slot.

**Tự kiểm 2.** Vẽ lại kho và chỉ ra: ô nào là ngõ cụt, vì sao đường thẳng từ depot xuống A "trông ngắn" nhưng không nhanh?
*Đáp án:* K và L là ngõ cụt. Đường thẳng xuống A là 4 bước nhưng đi qua (5,4) và (6,4), hai ô chậm: 1+5+5+1 = 12 phút.

---

## Phần 3. Base, bài toán 1: tìm đường

### 3.1 Biến "đi đường nào" thành bài toán có hình thức

Một bài toán tìm kiếm chỉ cần 4 thứ. Với kho của nhóm:

| Thành phần | Nghĩa | Trong kho |
|---|---|---|
| Trạng thái | robot đang ở đâu | một ô (hàng, cột) |
| Hành động | robot làm được gì | đi sang 1 trong 4 ô kề (lên, xuống, trái, phải) mà không phải kệ |
| Chi phí một bước | mỗi hành động tốn gì | τ của ô **đi vào** (1 hoặc 5 phút) |
| Kiểm tra đích | khi nào dừng | ô hiện tại là ô cần tới |

Không có đồ thị nào được viết sẵn. Chương trình nhìn bản đồ rồi tự "sinh" ô kề theo luật trên. Đây là điều đề yêu cầu: *"Do not hard-code a graph or specific routes"*.

Quy ước cố định để kết quả giống nhau mỗi lần chạy: thứ tự ô kề là **lên, xuống, trái, phải**; khi hai ô cùng ưu tiên thì ô **vào hàng trước ra trước** (FIFO).

### 3.2 Vòng lặp chung của cả 5 thuật toán

Cả 5 thuật toán chạy cùng một khung. Hình dung robot có một "danh sách việc cần xét" gọi là **frontier** (những ô đã thấy nhưng chưa xét kỹ):

1. Bỏ ô xuất phát vào frontier.
2. **Lấy một ô ra** khỏi frontier (pop). Mỗi lần pop không bị bỏ qua thì đếm `expanded` thêm 1.
3. Nếu ô đó là đích: dừng, lần ngược "cha" của từng ô để dựng đường đi.
4. Nếu không: đưa các ô kề (chưa xét) vào frontier, ghi ô vừa lấy làm "cha" của chúng. Quay lại bước 2.

Năm thuật toán **chỉ khác nhau ở bước 2: lấy ô nào ra trước**.

| Thuật toán | Frontier hoạt động như | Hình dung | Đường tìm được |
|---|---|---|---|
| **BFS** | hàng đợi (vào trước ra trước) | loang như vệt dầu, ít bước nhất trước | ít **bước** nhất (chưa chắc ít phút nhất) |
| **DFS** | ngăn xếp (vào sau ra trước) | cứ đâm sâu theo một hướng, hết đường thì quay lại | đường nào gặp trước, thường dài |
| **UCS** | hàng đợi ưu tiên theo g (thời gian đã đi) | luôn mở ô "rẻ nhất tính từ xuất phát" | ít **phút** nhất (tối ưu) |
| **Greedy** | hàng đợi ưu tiên theo h (ước lượng còn lại) | luôn lao về phía đích, bỏ qua giá đã trả | tìm nhanh, chưa chắc tối ưu |
| **A\*** | hàng đợi ưu tiên theo f = g + h | cân cả "đã đi" lẫn "còn phải đi" | ít phút nhất (tối ưu), mở ít ô hơn UCS |

### 3.3 Heuristic: "ước lượng còn bao xa"

Greedy và A\* cần hàm **h(c)** ước lượng thời gian còn lại từ ô c tới đích. Nhóm dùng:

> **h(c) = Manhattan(c, đích) × (chi phí nhỏ nhất của một bước)**

Manhattan là |chênh hàng| + |chênh cột|, tức số bước ít nhất nếu không có kệ. Ở kho demo chi phí nhỏ nhất của một bước là 1 phút. Ví dụ: depot (3,4) tới A (7,4): Manhattan = 4, h = 4.

Vì sao chọn công thức này, và vì sao phải là "chi phí nhỏ nhất", không phải 5?

- **Admissible (không ước lượng lố):** muốn tới đích thì ít nhất phải đi "Manhattan" bước, mỗi bước tốn ít nhất 1 phút. Vậy thời gian thật luôn ≥ h. Đó là điều kiện để A\* chắc chắn tìm ra đường rẻ nhất. Nếu nhân với 5 thì h(depot→A) = 20 mà thời gian thật chỉ 8: ước lượng lố, A\* có thể bỏ lỡ đường tốt.
- **Consistent (nhất quán):** đi một bước thì h giảm tối đa 1 phút (bằng chi phí nhỏ nhất), trong khi bước đó tốn ≥ 1 phút. Nhờ vậy khi A\* lấy một ô ra lần đầu thì g của ô đó đã tốt nhất, không phải mở lại.

### 3.4 Chạy thử: depot → A

Kết quả thật (theo tài liệu ôn tập, chương trình trả về đúng như vậy):

| Thuật toán | Số bước | Phút | Ô mở rộng | Đường đi |
|---|---|---|---|---|
| BFS | 4 | 12 | 11 | thẳng xuống, qua 2 ô chậm |
| DFS | 4 | 12 | 7 | thẳng xuống (sau khi lỡ vào ngõ cụt K) |
| UCS | 8 | 8 | 21 | vòng bên phải |
| Greedy | 4 | 12 | 5 | thẳng xuống |
| A\* | 8 | 8 | 14 | vòng bên phải |

Giải thích từng dòng bằng lời:

- **BFS:** mở theo "lớp" số bước. A cách depot 4 bước theo đường thẳng nên BFS gặp A ở lớp thứ 4, trước khi kịp thấy đường vòng 8 bước. BFS không biết ô nào chậm.
- **DFS:** ưu tiên hướng "lên" nên đâm vào ngõ cụt K trước, quay ra, rồi đi thẳng xuống. Ít ô mở rộng nhưng chỉ nhờ may.
- **UCS:** ô chậm (5,4) có g = 1 + 5 = 6, bị để sau; ô (6,4) có g = 11 nên chưa bao giờ được mở. Khi lấy A ra với g = 8, mọi ô có g < 8 đều đã xét, nên chắc chắn không còn đường nào rẻ hơn 8.
- **Greedy:** đi thẳng xuống thì h giảm đều 4, 3, 2, 1, 0 nên lao thẳng, mở có 5 ô nhưng trả 12 phút. Nó không biết ô chậm đắt vì bỏ qua g.
- **A\*:** ô chậm (5,4) có f = 6 + 2 = 8 nên vẫn được xét, nhưng đi tiếp xuống (6,4) thì f = 11 + 1 = 12 > 8, nên A\* quay sang đường vòng toàn f = 8. A\* mở 14 ô, ít hơn UCS (21) vì h kéo nó về phía đích, không mở các ô lệch hướng.

**Câu chốt:** BFS tối thiểu số bước · UCS tối thiểu thời gian · A\* tối thiểu thời gian mà mở ít ô hơn · Greedy mở ít ô nhất nhưng không tối ưu · DFS chỉ bảo đảm tìm thấy nếu có đường.

Hệ quả cho đề: UCS và A\* phải ra **cùng chi phí** (không nhất thiết cùng đường). Đây là một acceptance test của đề.

### 3.5 Quy ước đếm (để so sánh công bằng)

- **Kiểm tra đích khi pop, không phải khi đẩy vào frontier**, cho cả 5 thuật toán. Lý do: với UCS và A\*, lúc mới thấy đích thì chưa chắc đường tới đó rẻ nhất; chỉ khi lấy đích ra khỏi hàng đợi ưu tiên mới chắc. Áp dụng chung cho cả 5 để số `expanded` so sánh được.
- `expanded` = số lần pop không bị bỏ qua, **tính cả ô đích**. Xuất phát trùng đích: `expanded = 1`.
- Không có đường: `found = False`, đường rỗng, số bước và chi phí là `None`.
- Thời gian chạy đo bằng `time.perf_counter()`, chỉ bao quanh thuật toán (không tính vẽ hình, đọc file).

### 3.6 Bảng chặng: món quà tìm đường gửi cho bài toán xếp lịch

Bài toán xếp lịch không cần biết robot đi qua ô nào, nó chỉ cần biết "đi từ u tới v mất bao lâu, tốn bao nhiêu pin". Vì vậy ta tính trước một **bảng chặng** (`LegTable`): với mọi cặp điểm quan trọng (depot, các ô lấy hàng, các trạm sạc), chạy tìm đường rẻ nhất và lưu **thời gian, pin, đường đi**.

- Phải tính bằng UCS hoặc A\*, vì cần đường **rẻ nhất**. Nếu chọn BFS, đường tới A thành 12 phút một chiều, đi-về A = 24 > 16 nên lịch hỏng. (Ở Base + pin, nếu thanh trên đang chọn BFS/DFS/Greedy thì chương trình tự dùng A\* để dựng bảng chặng.)
- Không giả định hai chiều bằng nhau; code tính riêng chiều đi và chiều về.
- Thời gian T(u,v) và pin E(u,v) lưu thành hai trường riêng, dù ở đề này E = T (quy ước e(c) = τ(c): đi 1 phút tốn 1 đơn vị pin). Lưu riêng để sau này đổi mô hình pin chỉ sửa một chỗ.
- Bảng chặng của kho demo:

| | depot | A | B | C | D | K | L |
|---|---|---|---|---|---|---|---|
| depot | 0 | 8 | 6 | 4 | 8 | 2 | 2 |
| K | 2 | 10 | 8 | 6 | 10 | 0 | 4 |
| L | 2 | 10 | 8 | 6 | 10 | 4 | 0 |

- Đi-về mỗi task = T(depot, p) + T(p, depot): **A 16, B 12, C 8, D 16**.
- Vì K, L ở ngõ cụt cách depot 2 phút: T(K, p) = T(depot, p) + 2. Ghé trạm trong một chuyến luôn tốn thêm đúng 4 phút (2 vào, 2 ra).
- **Bất đẳng thức tam giác:** T(u,k) + T(k,v) ≥ T(u,v). Đi vòng qua trạm không bao giờ nhanh hơn đi thẳng. Ví dụ depot → K → A = 2 + 10 = 12 ≥ 8.

**Tự kiểm 3.** (a) Vì sao Greedy mở ít ô nhất mà vẫn không tối ưu? (b) Nếu đặt thêm một kệ ở (6,6), đi-về A bằng bao nhiêu?
*Đáp án:* (a) Nó chỉ nhìn h, bỏ qua g, nên lao qua ô chậm. (b) Đường vòng ở cột 6 bị chặn nhưng còn đường vòng dài hơn: (4,4) sang phải tới (4,7), xuống (5,7), (6,7), (7,7), rồi sang trái (7,6), (7,5), (7,4). Đó là 10 ô, tức 10 phút một chiều, nên đi-về A = **20** phút > 16 và lịch vô nghiệm (đã chạy lại trên code: đi-về D vẫn 16, A thành 20).

---

## Phần 4. Base, bài toán 2: xếp lịch bằng CSP

### 4.1 CSP là gì?

CSP (Constraint Satisfaction Problem) gồm ba phần:

- **Biến:** những thứ cần quyết định.
- **Miền:** các giá trị mỗi biến có thể nhận.
- **Ràng buộc:** điều kiện các giá trị phải thỏa cùng nhau.

*Giải CSP* là gán cho mỗi biến một giá trị sao cho mọi ràng buộc đúng. Ví dụ quen thuộc: xếp chỗ ngồi sao cho người ghét nhau không ngồi cạnh.

### 4.2 Mô hình hóa lịch kho thành CSP (Base)

- **Biến:** mỗi task là một biến. Kho demo có 4 biến: A, B, C, D.
- **Miền:** mỗi biến nhận giá trị là một cặp **(robot, slot)**. Ví dụ A = (R1, Slot 1).
- **Ràng buộc đơn (chỉ nhìn một biến, dùng để *lọc miền* trước khi giải):**
  - robot phải đủ điều kiện làm task và đang sẵn sàng ở slot đó;
  - slot nằm trong cửa sổ [e_t, l_t] của task;
  - **đi-về của task phải ≤ độ dài slot** (chuyến đi về nằm gọn trong slot).
- **Ràng buộc đôi (nhìn hai biến):**
  - **C1:** hai task không được cùng (robot, slot): mỗi robot chỉ làm tối đa 1 task trong 1 slot;
  - **C2:** thứ tự: nếu u phải làm sau t thì slot của u > slot của t (ví dụ B sau A).

Con số đi-về trong ràng buộc "đi-về ≤ slot" được đọc từ bảng chặng. Đây chính là chỗ hai bài toán gặp nhau.

### 4.3 Lọc miền trên kho demo

Trước khi giải, xóa sạch giá trị sai bằng ràng buộc đơn:

| Task | Đi-về | Slot đủ dài (16, 12, 16) | Cửa sổ | Robot | Miền còn lại |
|---|---|---|---|---|---|
| A | 16 | 1, 3 | [1,1] | R1, R2 | (R1,1), (R2,1) |
| B | 12 | 1, 2, 3 | [1,3] | R1, R2 | 6 giá trị: 2 robot × 3 slot |
| C | 8 | 1, 2, 3 | [1,3] | chỉ R2 | (R2,1), (R2,2), (R2,3) |
| D | 16 | 1, 3 | [1,2] | R1, R2 | (R1,1), (R2,1) |

Tổng 13 giá trị còn lại (khớp số `n_values = 13` của code). "B sau A" là ràng buộc đôi nên chưa lọc được ở bước này. Chỉ nhìn bảng, ta đã đoán được: **A và D đều chỉ có Slot 1**, nên chúng phải do hai robot khác nhau làm (không thì vi phạm C1).

### 4.4 Ba cách giải: từ ngây thơ đến thông minh

Cả ba đều là **tìm kiếm quay lui** (đệ quy): gán từng biến, sai thì quay lại thử giá trị khác. Chúng chỉ khác nhau ở hai chỗ: chọn biến nào trước, và xử lý giá trị hỏng sớm hay muộn.

**Backtracking thuần (`bt`):** lấy biến theo thứ tự cố định, thử từng giá trị theo thứ tự, gán xong kiểm tra ràng buộc với các biến đã gán; mâu thuẫn thì thử giá trị khác, hết giá trị thì quay lại biến trước. Đơn giản nhưng có thể đâm vào nhánh hỏng rất lâu mới phát hiện.

**+ MRV (Minimum Remaining Values):** chọn **biến còn ít giá trị nhất** làm tiếp. Giống việc xếp chỗ cho người kén chọn nhất trước: nếu họ không xếp được thì biết ngay để quay lui sớm, đỡ phí công xếp người dễ tính.

**+ Forward Checking (FC):** ngay sau mỗi phép gán, **gạch khỏi miền của các biến chưa gán** những giá trị vừa trở nên sai. Miền của biến nào về rỗng thì quay lui ngay, không cần thử tiếp.

**Chạy tay `bt_mrv_fc` trên kho demo** (minh họa; thứ tự hòa của code có thể khác chút, ý chính không đổi):

1. MRV: A và D đều có 2 giá trị, chọn A. Thử **A = (R1, 1)**.
   FC: D mất (R1,1) (cùng robot cùng slot, vi phạm C1) → D còn {(R2,1)}. B mất mọi giá trị ở Slot 1 (phải sau A) → B còn 4 giá trị (Slot 2, 3). C không bị ảnh hưởng.
2. MRV: D chỉ còn 1 giá trị. **D = (R2, 1)**.
   FC: C mất (R2,1) → C còn {(R2,2), (R2,3)}.
3. MRV: C (2 giá trị) ít hơn B (4). **C = (R2, 2)**.
   FC: B mất (R2,2) → B còn {(R1,2), (R1,3), (R2,3)}.
4. **B = (R1, 2)** (hoặc giá trị khác còn lại). Mọi biến đã gán, mọi ràng buộc đúng.

Kết quả: R1 làm A (Slot 1) rồi B (Slot 2); R2 làm D (Slot 1) rồi C (Slot 2); Slot 3 hai robot nghỉ. Chương trình thật báo **5 lời gọi, 0 quay lui** (4 lần gán + 1 lần kiểm tra "đã gán hết"), và đây cũng đúng là bảng lịch của đề.

### 4.5 Ba kết luận có thể có

| Kết luận | Nghĩa | Khi nào |
|---|---|---|
| `solved` | tìm được lịch | như trên |
| `infeasible` | **đã xét hết** mọi khả năng, chứng minh không có lịch | ví dụ Slot 1 = 15 phút |
| `timeout` | hết giờ trước khi xét xong, **chưa kết luận gì** | giới hạn thời gian mặc định 10 giây |

Đề nhấn mạnh phải **phân biệt** `infeasible` với `timeout`. Chương trình không bao giờ gộp: `infeasible` là một chứng minh, `timeout` thì không chứng minh được gì (có thể còn lịch mà chưa tìm ra).

**Ví dụ vô nghiệm của đề: đổi Slot 1 từ 16 xuống 15 phút.** A chỉ được ở Slot 1 và cần 16 phút > 15. Miền của A rỗng ngay sau bước lọc, bộ giải kết luận vô nghiệm mà không cần thử gì (0 lời gọi). Giải thích bằng lời: *"Task A cần 16 phút và chỉ được làm ở Slot 1, nhưng Slot 1 chỉ có 15."*

### 4.6 Cách đếm của bộ giải (quy ước chung cho thí nghiệm)

- **`calls` (lời gọi):** mỗi lần vào hàm đệ quy.
- **`backtracks` (quay lui):** mỗi lần một lời gọi **không phải gốc** trả về thất bại cho lời gọi cha. Thất bại ở gốc không tính vì không có lời gọi cha để quay về.
- Thời gian: `perf_counter()` chỉ bao quanh bộ giải, không tính dựng CSP hay vẽ hình.

Đề dặn: *"do not assume that a heuristic always improves runtime."* Quả thật MRV có lúc chậm hơn backtracking thuần: mỗi nút MRV phải đếm giá trị của mọi biến chưa gán nên đắt hơn, còn ở bài dễ `bt` gặp lời giải ngay. Vì vậy thí nghiệm Exp 2 mới có ý nghĩa.

**Tự kiểm 4.** (a) Trong kho demo, vì sao A và D phải do hai robot khác nhau làm? (b) FC khác MRV ở điểm nào?
*Đáp án:* (a) Cả hai chỉ có Slot 1 (miền chỉ gồm (R1,1), (R2,1)); cùng robot thì vi phạm C1. (b) MRV quyết định *chọn biến nào làm tiếp*; FC quyết định *làm gì ngay sau khi gán*, tức là xóa giá trị hỏng khỏi miền biến chưa gán.

---

## Phần 5. Ghép hai bài toán: cách Base chạy từ đầu đến cuối

Với kho demo, từng bước:

1. **Đọc dữ liệu.** `instance_io.py` đọc file JSON (bản đồ, depot, slot, robot, task), kiểm tra lỗi, tạo đối tượng `Instance`. Ô depot, ô lấy hàng, ô trạm trong `grid` phải là `.` và được khai báo bằng tọa độ riêng.
2. **Dựng bảng chặng.** M1 chạy tìm đường (mặc định A\*) cho mọi cặp điểm. Kết quả: đi-về A 16, B 12, C 8, D 16.
3. **Dựng CSP.** M4 tạo 4 biến, lọc miền (đi-về ≤ slot, cửa sổ, robot), liệt kê ràng buộc C1, C2.
4. **Giải.** M3 chạy bt / bt_mrv / bt_mrv_fc.
5. **Ghép.** Planner (M6) biến phép gán thành thời gian biểu: robot, slot, thời gian bắt đầu và kết thúc, và lộ trình từng chuyến.
6. **Hiển thị.** Giao diện vẽ bản đồ với đường đi, Gantt, kiểm tra lịch.

**Kịch bản demo 4 bước của đề** và vì sao ra kết quả đó:

| Bước | Thao tác | Kết quả | Lý do |
|---|---|---|---|
| 1 | Nạp kho, tính đường cho mọi task | đi-về 16/12/8/16 | bảng chặng |
| 2 | Xếp lịch | khả thi (lịch ở 4.4) | CSP giải được |
| 3 | Slot 1: 16 → 15 phút | vô nghiệm | A cần 16 > 15 và chỉ được ở Slot 1 |
| 4 | Khôi phục Slot 1, rồi đổi kệ hoặc cho R1 nghỉ Slot 2 | tính lại theo dữ liệu mới | không có con số nào viết cứng |

Nếu R1 nghỉ ở Slot 2 thì lịch vẫn khả thi nhưng phải đổi: R1 làm A ở Slot 1 và B ở Slot 3, R2 làm D ở Slot 1 và C ở Slot 2. Nếu đặt kệ ở (6,6) thì đi-về A thành 20, A không vừa Slot 1 (16) và lịch vô nghiệm. Hai kịch bản này cho thấy hệ thống thật sự **tính lại** từ dữ liệu.

---

## Phần 6. Base + pin: thêm gì, vì sao khó hơn

### 6.1 Ba điều làm bài toán khó hơn (§3)

1. **Pin mang qua slot.** Pin đầu slot sau = pin cuối slot trước. Không có chuyện "sang slot mới là đầy pin".
2. **Trạm sạc nằm ngoài depot.** Muốn sạc phải đi tới trạm, vừa tốn thời gian vừa tốn pin.
3. **Sạc ăn thời gian trong slot.** Thời gian sạc tranh chỗ với chính chuyến làm task.

Hậu quả quan trọng: một lựa chọn *nhìn riêng thì ổn* (robot đủ pin cho Slot 2) nhưng *ghép lại thành chuỗi nhiều slot thì thiếu pin*. Chính chỗ này làm CSP khó hơn và là nguồn gốc các thí nghiệm Exp 2+, 3+, 4+.

### 6.2 Dữ liệu thêm vào

| Ký hiệu | Nghĩa | Kho demo |
|---|---|---|
| B_max | dung lượng pin tối đa của robot | 26 (tab 2 mặc định) |
| b0 | pin lúc đầu ngày (≤ B_max) | = B_max trừ khi ghi khác |
| ρ | tốc độ sạc, pin/phút | 1 |
| μ | pin dự trữ tối thiểu, pin **không bao giờ** xuống dưới mức này | 0 |
| K | tập trạm sạc (không chứa depot, có thể rỗng) | K bật, L tắt |
| e(c) | pin tốn khi đi vào ô c; chốt e(c) = τ(c) | 1 phút = 1 pin |
| refill | công tắc giả định "đầu mỗi slot pin tự đầy lại" | tắt |

### 6.3 Tám giả định của mô hình (§5)

Thuộc nằm lòng vì nhiều câu hỏi chặt chẽ bắt nguồn từ đây:

| | Giả định | Ý nghĩa thực tế |
|---|---|---|
| A1 | Thời gian di chuyển xác định; lấy/dỡ hàng mất 0 | như đề |
| A2 | Pin chỉ tốn khi **di chuyển** | đứng yên, chờ, sạc không tốn pin |
| A3 | Mỗi slot robot xuất phát và về lại depot trước khi hết slot | như Base: mỗi task là một chuyến đi-về |
| A4 | Mỗi slot mỗi robot làm **đúng một hoạt động**, ghé tối đa **một** trạm | nghỉ / làm một task / chỉ đi sạc |
| A5 | Sạc tuyến tính: ở trạm Δ phút thì pin tăng ρΔ, không vượt B_max | |
| A6 | Mỗi trạm phục vụ tối đa 1 robot **trong một slot** | thận trọng: tính theo slot chứ không theo phút |
| A7 | Pin không bao giờ xuống dưới μ, ở bất kỳ thời điểm nào | |
| A8 | Không xét va chạm giữa robot | đề cho phép |

### 6.4 Năm hoạt động của một robot trong một slot (§8.1)

Với task t có ô lấy hàng p, và trạm k:

| Hoạt động | Lộ trình | Nói bằng lời |
|---|---|---|
| `direct(t)` | depot → p → depot | đi lấy hàng như Base, không sạc |
| `pre(t,k)` | depot → k → **sạc** → p → depot | **sạc trước** rồi mới đi lấy hàng; dùng khi pin không đủ để đi lấy hàng |
| `post(t,k)` | depot → p → k → **sạc** → depot | lấy hàng rồi ghé trạm sạc trên đường về; dùng khi đủ pin đi lấy hàng và slot còn dư thời gian |
| `charge(k)` | depot → k → **sạc** → depot | cả slot chỉ để đi sạc, không làm task nào |
| `idle` | ở depot | nghỉ |

Điều kiện thời gian của mọi hoạt động: **tổng thời gian đi τ_a ≤ độ dài slot L_j**. Thời gian dư L_j − τ_a được dùng để sạc (với hoạt động có ghé trạm).

Ví dụ trên kho demo với trạm K: `direct(A)` mất 16 phút (không sạc); `charge(K)` mất 2 + 2 = 4 phút di chuyển, phần còn lại của slot dùng sạc; `post(C,K)` mất T(d,C) + T(C,K) + T(K,d) = 4 + 6 + 2 = 12 phút di chuyển.

### 6.5 Hàm chuyển pin F_a: đi hết một slot thì pin còn bao nhiêu (§8.2)

Gọi b là pin đầu slot, B = B_max của robot. Với hoạt động có ghé trạm, tính **tuần tự từng bước**:

1. **b₁ = b − E₁**: pin lúc tới trạm. Phải ≥ μ. (E₁ là pin tốn trên đoạn đi tới trạm.)
2. **Δ = min( ⌈(B − b₁)/ρ⌉ , L_j − τ_a )**: số phút sạc. Hai cận: "sạc đầy" và "hết thời gian dư". Lấy cái nào tới trước.
3. **b₂ = min(B, b₁ + ρ·Δ)**: pin sau khi sạc, không vượt B_max.
4. **b′ = b₂ − E₂**: pin lúc về depot, cuối slot. Phải ≥ μ. (E₂ là pin tốn trên đoạn từ trạm về depot, hoặc từ trạm đi lấy hàng rồi về.)

Robot **luôn sạc hết thời gian dư** (hoặc tới khi đầy). Với `direct`: b′ = b − (pin của cả chuyến), cần ≥ μ. Với `idle`: b′ = b.

**Vì sao chỉ cần kiểm pin ≥ μ ở hai điểm** (tới trạm, về depot)? Vì pin chỉ giảm khi đi (e ≥ 0), nên trên mỗi đoạn đi, pin thấp nhất luôn nằm ở **cuối đoạn**.

**Ví dụ chạy tay: slot 2, robot R1 `charge(K)`, pin đầu b = 10, B = 26, ρ = 1, L = 12.**

1. τ_a = T(d,K) + T(K,d) = 2 + 2 = 4 ≤ 12 ✓.
2. b₁ = 10 − 2 = 8 ≥ 0 ✓.
3. Δ = min(⌈(26 − 8)/1⌉ = 18, 12 − 4 = 8) = **8** phút.
4. b₂ = min(26, 8 + 8) = 16.
5. b′ = 16 − 2 = **14**. Robot về depot lúc 16 + 4 + 8 = 28, đúng hết Slot 2.

Như vậy sau Slot 2, R1 có 14 pin, đủ để làm B (12 pin) ở Slot 3 và còn 2. Đây chính là lịch của tab 2 bước 2 (xem Phần 9).

**Ví dụ thứ hai, kiểm tra hiểu: `post(C, K)` ở Slot 1, b = 26.** Chuyến dài T(d,C) + T(C,K) + T(K,d) = 4 + 6 + 2 = 12 ≤ 16. E₁ = E(d,C) + E(C,K) = 4 + 6 = 10, nên b₁ = 16. Δ = min(⌈10/1⌉ = 10, 16 − 12 = 4) = 4; b₂ = 20; E₂ = E(K,d) = 2; b′ = 18. Làm `direct(C)` cũng cho 26 − 8 = 18. Ghé trạm tốn thêm 4 phút đi và sạc lại được đúng 4 phút nên hòa.

### 6.6 Ba tính chất của F_a (cái "bảo hiểm" cho bộ giải)

Nói bằng lời thường:

- **Tính chất 1 (đơn điệu):** pin đầu slot càng cao thì pin cuối slot càng cao, và hoạt động khả thi ở mức pin thấp thì khả thi ở mọi mức cao hơn. Lý do: mỗi bước chỉ là "trừ một hằng số" hoặc "lấy min với một hằng số".
- **Tính chất 2 (sạc tối đa là tốt nhất):** sạc ít hơn mức tối đa chỉ làm pin cuối slot thấp hơn mà không nới ràng buộc nào, vì trạm đã bị giữ cả slot (A6) và không ràng buộc nào cần pin *thấp*. **Hệ quả:** không cần thêm biến "sạc bao nhiêu phút"; miền biến vẫn nhỏ.
- **Tính chất 3 (cận trên một slot):** dù làm gì (khả thi), pin cuối slot ≤ min(B, b + ρ·L_j). Lý do: pin chỉ tăng khi sạc, sạc tối đa L_j phút, và không vượt B. Đây là con số "lạc quan nhất có thể" cho một slot chưa biết.

Ba tính chất này là cơ sở chứng minh bộ giải có pin **không bỏ sót lời giải** (Phần 7.5).

**Tự kiểm 5.** Với ρ = 2, tính lại ví dụ `charge(K)` ở Slot 2 (b = 10, B = 26).
*Đáp án:* b₁ = 8; Δ = min(⌈18/2⌉ = 9, 8) = 8; b₂ = min(26, 8 + 16) = 24; b′ = 22. R1 làm B ở Slot 3 còn 22 − 12 = 10.

---

## Phần 7. Base + pin: CSP có pin

### 7.1 Biến và miền mới (§8.3)

- **Biến task X_t** (mỗi task một biến). Miền: các bộ **(robot, slot, hoạt động)** với hoạt động ∈ {`direct`} ∪ {`pre(t,k)`, `post(t,k)` : k ∈ K}. Tức là ngoài "giao cho ai, slot nào", còn chọn *có sạc không, sạc trước hay sau, ở trạm nào*.
- **Biến sạc Y_(r,j)** (mỗi cặp robot-slot một biến). Miền: {`none`} ∪ {`charge(k)` : k ∈ K}. Đây là cách mô hình "đi sạc cả slot" như một "task đặc biệt chiếm slot".
- Robot r **nghỉ** ở slot j khi không task nào gán vào (r, j) *và* Y_(r,j) = `none`.

Kích thước trên kho demo (tab 2: 4 task, 2 robot, 3 slot, 1 trạm bật):

| | Cách tính | Giá trị |
|---|---|---|
| Số biến | \|T\| + \|R\|·\|S\| = 4 + 2·3 | **10** (4 biến X + 6 biến Y) |
| Miền tối đa của X | \|R\|·\|S\|·(1 + 2\|K\|) = 2·3·3 | 18 giá trị |
| Miền của Y | 1 + \|K\| | 2 giá trị (`none`, `charge(K)`) |
| Số phép gán đầy đủ tối đa | 18⁴ · 2⁶ | khoảng 6,7 triệu |
| So với Base | (\|R\|·\|S\|)^\|T\| = 6⁴ | 1 296 |

(Con số 6,7 triệu là cận trên thô; lọc miền và quay lui cắt phần lớn xuống rất nhỏ.)

### 7.2 Ràng buộc lọc miền trước khi giải (đơn, §8.4)

Gọi **b̄_j(r) = min(B_max, b0 + ρ·T_j)** là cận trên của pin đầu slot j (từ Tính chất 3). Khi bật refill thì b̄_j = B_max.

| | Ràng buộc |
|---|---|
| U1 (Base) | robot đủ điều kiện và sẵn sàng; slot nằm trong cửa sổ |
| U2 (thời gian) | τ_a ≤ L_j |
| U3 (pin, cận trên) | hoạt động khả thi *ngay cả khi* robot có pin lạc quan nhất b̄_j. Nếu cả mức lạc quan nhất cũng không đủ thì xóa giá trị |
| U4 (biến sạc) | `charge(k)` chỉ khi robot sẵn sàng ở slot đó và khả thi ở b̄_j |

### 7.3 Ràng buộc giữa các biến (§8.5)

| | Ràng buộc |
|---|---|
| C1 (Base) | mỗi robot tối đa 1 task mỗi slot |
| C2 (Base) | thứ tự giữa các task (B sau A) |
| C3 | nếu Y_(r,j) ≠ `none` (robot dùng slot đó để sạc) thì không task nào được gán vào (r, j) |
| C4 | **mỗi trạm tối đa 1 robot mỗi slot**: hai hoạt động của hai robot khác nhau trong cùng slot không được dùng chung trạm. Áp dụng cho cả cặp X–X, X–Y, Y–Y |

C1–C4 đều là ràng buộc **hai biến**, bộ giải Base xử lý được. Ràng buộc còn lại thì không:

### 7.4 C5: ràng buộc pin theo chuỗi (§8.6), trung tâm của Base + pin

Với mỗi robot r, một phép gán đầy đủ cho biết robot làm gì ở từng slot. Đặt pin đầu b_(r,1) = b0(r), rồi pin slot sau = F_a(pin slot trước):

> **C5:** với mọi slot j, hoạt động a_(r,j) phải **khả thi** tại pin b_(r,j).

C5 dính tới **mọi biến** X, Y có thể rơi vào robot r, nên đây là ràng buộc **nhiều biến**. Bộ giải phải được mở rộng: thêm loại ràng buộc "global check" (scope + hàm kiểm), được gọi sau mỗi phép gán chạm vào scope, và kiểm tra được trên **phép gán dở dang**.

Vấn đề: khi mới gán một phần, nhiều slot của robot r **chưa biết** robot làm gì. Làm sao kiểm tra mà không sai? Hàm `BATTERY_OK(r, phép gán, miền)` đi từ slot 1 tới m:

```text
b ← b0(r)
với mỗi slot j:
    (nếu refill: b ← B_max)
    a ← ACTIVITY(r, j)          # một hoạt động xác định, hoặc UNKNOWN
    nếu a = UNKNOWN: b ← min(B_max, b + ρ·L_j)   # cận trên lạc quan
    ngược lại: nếu a không khả thi tại b → trả về SAI;  b ← F_a(b)
trả về ĐÚNG
```

Slot được coi là **đã biết** khi: (1) có task t với X_t = (r, j, a): hoạt động là a; hoặc (2) Y_(r,j) = `charge(k)`; hoặc (3) Y_(r,j) = `none` **và không còn task chưa gán nào có giá trị (r, j, ·) trong miền hiện tại**: lúc đó là `idle`. Còn lại là **chưa biết**, và dùng cận lạc quan.

### 7.5 Lỗi bản v1 và vì sao bản đúng không làm mất lời giải

**Lỗi bản v1:** coi Y_(r,j) = `none` là "robot nghỉ" ngay. Sai, vì slot đó vẫn có thể nhận một task ở chế độ `pre`/`post` (có sạc), làm pin cuối slot **cao hơn** pin đầu slot. "Nghỉ" không phải cận trên, nên cắt nhánh sẽ **làm mất lời giải đúng**.

Ví dụ của đặc tả: B_max = 20, b0 = 5, hai slot 20 phút, task t có ô lấy hàng sát trạm, task u tốn 15 pin. Giả sử bộ giải gán trước Y_(r,1) = `none` và X_u = (r, 2, `direct`). Cách v1 coi Slot 1 là nghỉ, pin còn 5 < 15 nên cắt nhánh. Nhưng lời giải thật tồn tại: X_t = (r, 1, `post`) sạc 17 phút, về depot còn 19 pin, rồi u làm được. Bản đúng thấy Slot 1 "chưa biết" vì X_t còn giá trị (r,1,·), dùng cận lạc quan nên không cắt oan.

**Vì sao bộ giải vẫn đầy đủ (không bỏ sót):** theo Tính chất 1 và 3, nếu C5 sai *ngay cả khi mọi slot chưa biết được tính theo mức pin tốt nhất có thể*, thì mọi cách gán tiếp theo đều sai. Nên chỉ cắt những nhánh chắc chắn hỏng. Khi đã gán hết thì mọi slot đều "đã biết" và kiểm tra là chính xác.

**Cách chứng minh thực tế:** so với bộ vét cạn trên 400 instance ngẫu nhiên nhỏ: cách đúng khớp 400/400, cách v1 sai 1. Trong repo: `tests/brute_force.py` khớp 320 seed × 3 phương pháp.

### 7.6 Forward checking và MAC với pin

- **FC với C5:** sau mỗi phép gán, với mỗi giá trị còn lại của mỗi biến chưa gán *cùng robot*, **thử gán tạm** rồi gọi `BATTERY_OK`; sai thì xóa giá trị đó. Miền rỗng thì quay lui.
- **MAC/AC-3 (tùy chọn):** chỉ chạy trên ràng buộc hai biến C1–C4. C5 không đưa vào hàng đợi cung vì nó nhiều biến; nó vẫn được kiểm bằng `BATTERY_OK` ở mỗi nút.

### 7.7 Vì sao C5 làm bài toán khó

Lọc miền ban đầu (U3) chỉ nhìn **từng giá trị riêng lẻ**. Nhưng chuỗi "A rồi B" có thể thiếu pin dù A và B riêng lẻ đều ổn. Ví dụ ở kho demo, không trạm, B_max = 26: A hay D tốn 16, B tốn 12, mỗi chuyến đều ≤ 26 nên U3 không xóa được gì; nhưng robot làm B cũng phải làm A hoặc D ở Slot 1, tổng 28 > 26. Chỉ C5 mới bắt được lỗi này.

### 7.8 Cờ refill: công cụ để hiểu độ khó

Bật refill = giả định robot được đầy pin đầu mỗi slot. Khi đó C5 mất tính chuỗi, chỉ còn là ràng buộc đơn (U3 với b̄ = B_max). Mục đích duy nhất: **so sánh** để thấy "độ khó đến từ việc pin mang qua slot". Dùng ở demo bước 5 và Exp 4+.

**Tự kiểm 6.** Không trạm, B_max = 26 vô nghiệm. Bật refill thì khả thi. Vì sao hai kết quả này cùng đúng?
*Đáp án:* Không refill, robot làm B phải gánh 16 + 12 = 28 pin liên tiếp > 26. Có refill, mỗi slot xét riêng, chuyến nặng nhất chỉ 16 ≤ 26.

---

## Phần 8. Base + pin: tìm đường có pin và chẩn đoán vô nghiệm

### 8.1 Bài toán tìm đường có pin (bài toán con 1b, M2)

Câu hỏi: *robot ở ô s với pin b_s có tới được ô g với pin ≥ μ không, được phép ghé trạm sạc dọc đường (không giới hạn số trạm, không giới hạn slot), và nếu được thì mất ít phút nhất là bao nhiêu?*

Đây là **truy vấn độc lập** (Exp 1+ và ô "Tìm đường có pin" ở tab 2). Nó **không** dùng trong CSP và **không** là bước của chẩn đoán.

Mô hình tìm kiếm:

- **Trạng thái: (ô c, pin b)** với b ∈ {μ, ..., B_max}. Mỗi ô giờ có nhiều "phiên bản" theo mức pin.
- **Hành động đi:** sang ô kề n không phải kệ, nếu b − e(n) ≥ μ. Trạng thái mới (n, b − e(n)), chi phí τ(n).
- **Hành động sạc:** chỉ khi c là trạm và b < B_max. Trạng thái mới (c, min(B_max, b + ρ)), tốn 1 phút.
- **Heuristic:** vẫn là Manhattan × chi phí nhỏ nhất. Vẫn admissible (bỏ qua pin và sạc chỉ làm ước lượng *thấp hơn* thật) và consistent (sạc tốn 1 phút, h không đổi).
- Cả 5 thuật toán chạy trên không gian này.

**Kích thước:** tối đa số ô × (B_max − μ + 1) trạng thái, lớn hơn bài toán gốc gần B_max lần. Hai cách cắt tỉa giữ cho nó nhỏ:

1. **Cắt tỉa bằng energy map.** Tính *một lần* e_g(c) (pin ít nhất từ c tới đích) và e_K(c) (pin ít nhất từ c tới trạm gần nhất) bằng **Dijkstra trên đồ thị ngược**. Bỏ trạng thái (c, b) nếu b − μ < min(e_g(c), e_K(c)): từ đó robot chắc chắn không tới được đích, cũng không tới được trạm nào để sạc thêm. Bỏ những trạng thái này không mất lời giải vì chúng *chắc chắn* vô vọng.
2. **Cắt tỉa trội.** Với UCS và A\*: bỏ (c, b) nếu đã mở (c, b′) với b′ ≥ b và chi phí không lớn hơn: trạng thái cũ vừa nhiều pin hơn vừa không chậm hơn nên tốt hơn mọi cách. Với BFS, DFS, Greedy: bỏ (c, b) nếu đã thăm (c, b′) với b′ ≥ b. Giữ được tính "tìm thấy đường", không bàn tới tối ưu.

**Bốn kết luận có thể có (EnergySearchResult.outcome):**

| Kết luận | Nghĩa |
|---|---|
| `no_charge` | tới được mà không cần sạc |
| `with_charge` | tới được nhờ sạc dọc đường |
| `no_path` | không có đường trên lưới (kệ chặn kín) |
| `insufficient_battery` | có đường trên lưới nhưng không đủ pin |

Ví dụ của đặc tả: từ depot với 5 pin tới A, khi **tắt cả hai trạm**: có đường (8 phút) nhưng 5 < 8 pin và không có chỗ sạc → `insufficient_battery`. Bật trạm K thì robot ghé K sạc rồi đi tiếp → `with_charge` (đã chạy A\*: tổng 19 phút, trong đó sạc 7 phút).

**Vì sao ở đây sạc "vừa đủ" còn trong lịch thì sạc tối đa?** Trong tìm đường, mỗi phút sạc cộng vào tổng thời gian cần tối thiểu, nên sạc vừa đủ là tốt nhất. Trong lịch, trạm đã bị giữ trọn slot và robot dù sao cũng chiếm hết slot, nên sạc thêm không làm muộn gì và sạc tối đa luôn tốt nhất.

### 8.2 Chẩn đoán vô nghiệm 5 bước (§9, M6)

Khi lịch vô nghiệm, hệ thống không chỉ nói "không có". Nó giải các **bài toán nới lỏng** theo thứ tự và **dừng ở bước đầu tiên khớp**:

| Bước | Kiểm tra | Nếu khớp, kết luận |
|---|---|---|
| 1 | Miền của một task rỗng sau U1–U2 (chưa xét pin) | **thiếu thời gian** (hoặc vi phạm ràng buộc Base của riêng task đó). Liệt kê mọi task như vậy |
| 2 | Miền của một task chỉ rỗng sau U3 | **task đó cần nhiều pin hơn khả năng** dù có sạc. Liệt kê mọi task như vậy |
| 3 | Bỏ mọi ràng buộc pin (giải Base) mà vẫn vô nghiệm | **nguyên nhân thuộc Base** (thời gian, thứ tự, robot) |
| 4 | Base khả thi, và **bỏ C4** thì khả thi | **thiếu trạm sạc**: các robot tranh nhau trạm trong cùng slot |
| 5 | Còn lại | **thiếu pin theo chuỗi slot**. Nếu K = ∅ thì ghi thêm "không có trạm sạc nào" |

Nếu một bài toán nới lỏng bị timeout thì báo **"chưa kết luận được nguyên nhân"**, không đoán.

**Vì sao chẩn đoán không gọi bài toán 1b?** Bài 1b trả lời một câu hỏi khác: đi từ ô này tới ô kia, không giới hạn slot, được ghé nhiều trạm. CSP thì giới hạn mỗi hoạt động trong **một slot**, ghé tối đa **một** trạm (A3, A4). Vì vậy 1b báo "tới được nhờ sạc" chưa có nghĩa task xếp được vào lịch, và ngược lại. Câu hỏi "task t có bao giờ đủ pin trong lịch không" đã được bước 2 trả lời chính xác. Hai kết quả không mâu thuẫn, chúng trả lời hai câu hỏi khác nhau.

**Tự kiểm 7.** Một instance vừa thiếu thời gian (đi-về A > Slot 1) vừa thiếu pin chuỗi. Chẩn đoán báo gì?
*Đáp án:* Bước 1 (thiếu thời gian), vì kiểm theo thứ tự và dừng ở bước đầu khớp.

---

## Phần 9. Bảy tình huống demo, lập luận bằng số

Tham số chung: 2 robot sẵn sàng cả 3 slot; slot 16/12/16; μ = 0, ρ = 1; b0 = B_max trừ khi ghi khác; chỉ trạm K bật trừ khi ghi khác.

**Vài sự thật suy ra trước khi đi vào từng bước:**

- Ràng buộc Base buộc **Slot 1 chứa A và D trên hai robot khác nhau**; B ở Slot 2 hoặc 3; C thuộc R2 ở Slot 2 hoặc 3.
- Không sạc: robot nhận B tốn 16 + 12 = **28** pin, robot kia 16 + 8 = **24**. Nên **không có trạm thì khả thi khi và chỉ khi B_max ≥ 28** (27 vô nghiệm, 28 khả thi).

| Bước | Tình huống | Kết quả | Lập luận |
|---|---|---|---|
| **1** | B_max = 30 | Khả thi, lịch của đề | 30 ≥ 28 nên không cần sạc: R1 làm A rồi B (28 pin), R2 làm D rồi C (24 pin). Đây chính là Base: Base là trường hợp riêng |
| **2** | B_max = 26 | Khả thi nhưng **đổi lịch** | Sau Slot 1 cả hai robot còn 10. B cần 12 > 10; ghé K thì chuyến dài 16 phút > 12 (Slot 2) nên cũng không được. Lời giải: R1 làm A ở Slot 1 (còn 10), **chỉ sạc ở K trong Slot 2** (tới trạm còn 8, sạc 8 phút lên 16, về depot còn 14), làm B ở Slot 3 (còn 2). R2 làm D ở Slot 1 (còn 10) và C ở Slot 2 (còn 2) |
| **3** | B_max = 15 | Vô nghiệm, bước 2: "A và D cần nhiều pin hơn khả năng" | A và D đều tốn 16 > 15 và chỉ vào được Slot 1. Ghé trạm cũng vô ích: chuyến qua K dài 20 phút > 16, không còn phút nào để sạc. Song song với ca "Slot 1 = 15 phút" của đề |
| **4** | B_max = 26, bỏ trạm | Vô nghiệm, bước 5: "thiếu pin theo chuỗi, không có trạm sạc" | Cần ≥ 28. Mỗi chuyến riêng ≤ 26 nên U3 không loại được gì; chỉ C5 phát hiện |
| **5** | Như bước 4, bật refill | Khả thi, không cần sạc | Mỗi chuyến ≤ 16 ≤ 26. Chuỗi biến mất: độ khó đến từ việc pin mang qua slot |
| **6a** | B_max = 26, b0(R2) = 22, chỉ trạm K | Vô nghiệm, bước 4: **thiếu trạm sạc** | Sau Slot 1, R1 còn 10, R2 còn 6. R1 phải sạc ở Slot 2 để làm B ở Slot 3. R2 cần 8 cho C mà chỉ có 6, nên cũng phải sạc ở Slot 2 để làm C ở Slot 3. Cả hai cần K trong cùng Slot 2: vi phạm C4. Bỏ C4 thì khả thi |
| **6b** | Như 6a, thêm trạm L | Khả thi | Slot 2: R1 sạc ở K, R2 sạc ở L (về depot còn 10). Slot 3: R1 làm B (còn 2), R2 làm C (còn 2) |

**Chuỗi suy luận mẫu cho bước 2** (nên tập nói thành lời): *"Sau Slot 1 robot còn 10 pin. B cần 12 pin nên không làm thẳng được ở Slot 2. Ghé trạm thì chuyến dài 16 phút, lớn hơn Slot 2 chỉ có 12 phút. Vậy B phải dời sang Slot 3. Để Slot 3 có đủ 12 pin, robot dùng cả Slot 2 để đi sạc ở K: mất 4 phút đi lại, 8 phút còn lại sạc, pin lên 14. Slot 3 làm B còn 2."*

**Những mốc phụ dùng trong Exp 3+:**
- Không trạm: B_max = 27 vô nghiệm, 28 khả thi.
- Một trạm ở ngõ cụt cách depot x phút: bước 2 khả thi khi x ≤ 2, vô nghiệm khi x = 3. (Lý do ở câu 5.4, Phần 10.)

---

## Phần 10. Câu hỏi chuyên sâu cho cả nhóm

Mức: ★ nắm vững khái niệm, ★★ phải suy luận, ★★★ phản biện/"nếu đổi thì sao". Phần → là ý khóa. Gợi ý dùng: chủ trì đọc câu, cho 30 giây suy nghĩ, một người trả lời, người khác bổ sung hoặc phản biện; câu ★★★ cho cả nhóm thảo luận 1–2 phút.

### Nhóm 1. Mô hình hóa và kiến trúc

**1.1 ★ Vì sao nhóm chia thành hai bài toán (tìm đường, xếp lịch) thay vì một bài toán lớn? Chỗ nối giữa chúng là gì?**
→ Hai bài toán có bản chất khác nhau: tìm đường là tìm kiếm trên đồ thị, xếp lịch là CSP. Chỗ nối là bảng chặng: CSP chỉ đọc con số thời gian (và pin) từ bảng, không tự bịa.

**1.2 ★★ Vì sao Base + pin "gọi lại Base" thay vì viết solver mới? Nếu phải viết mới thì mất gì?**
→ Giữ được tính đúng đã kiểm của Base, và có thể chứng minh Base là trường hợp riêng (pin vô hạn, không trạm → ra đúng Base). Viết mới thì mất khả năng đối chiếu và nhân đôi rủi ro lỗi.

**1.3 ★★ Chứng minh (bằng lời) khi B_max = ∞ và K = ∅ thì Base + pin cho kết quả Base.**
→ Mọi ràng buộc pin luôn đúng; không có trạm nên mọi biến Y chỉ còn `none` và mọi biến X chỉ còn `direct` (pre/post cần trạm). Hệ thu về đúng CSP Base.

**1.4 ★ Planner có gọi M2 (tìm đường có pin) không? Vì sao?**
→ Không. M2 không giới hạn theo slot và được ghé nhiều trạm; CSP giới hạn mỗi hoạt động trong một slot, tối đa một trạm. Hai câu hỏi khác nhau, nên chẩn đoán chỉ dùng bảng chặng và các CSP nới lỏng.

**1.5 ★★ Vì sao nhóm chốt e(c) = τ(c)? Nếu e ≠ τ thì bảng chặng gặp vấn đề gì?**
→ Nếu khác nhau, đường nhanh nhất chưa chắc là đường tốn pin ít nhất, bài toán thành hai tiêu chí (cần tập Pareto). Chốt e = τ để T(u,v) = E(u,v). Code vẫn lưu hai trường riêng để sau này tách được.

### Nhóm 2. Tìm đường

**2.1 ★ A\* và UCS cùng chi phí nhưng có cùng đường không? Test kiểm tra điều gì?**
→ Không nhất thiết cùng đường (có thể nhiều đường cùng giá rẻ nhất). Test kiểm **chi phí bằng nhau** trên mọi bản đồ.

**2.2 ★★ Heuristic Manhattan × 5 thay vì × min τ sai ở đâu? Cho ví dụ số.**
→ Không admissible: h(depot → A) = 20 mà thời gian thật là 8. A\* có thể bỏ lỡ đường tối ưu.

**2.3 ★★ Vì sao kiểm tra đích khi pop? Nếu kiểm khi push thì UCS/A\* có thể sai thế nào?**
→ Lúc mới thấy đích thì đường tới đó chưa chắc rẻ nhất (có thể còn đường rẻ hơn chưa xét). Kiểm khi push có thể trả về đường chưa tối ưu.

**2.4 ★★ DFS có đầy đủ không? Có tối ưu không? Trên lưới hữu hạn thì thế nào?**
→ Với tập đã thăm trên lưới hữu hạn thì đầy đủ (có đường thì tìm thấy). Không tối ưu: trả về đường gặp trước.

**2.5 ★★ Nếu chọn BFS làm thuật toán dựng bảng chặng thì lịch demo ra sao? Vì sao hệ thống ép dùng A\* ở tab 2?**
→ Đường tới A và D thành 12 phút một chiều, đi-về 24 > 16, A và D không vào được Slot 1 → vô nghiệm. Lịch pin cần chặng **rẻ nhất** nên tab 2 tự dùng A\*.

**2.6 ★★★ Trong tìm đường có pin, vì sao h "bỏ qua pin" vẫn admissible? Hành động sạc làm h có consistent không?**
→ Bỏ pin làm ước lượng thấp hơn hoặc bằng chi phí thật nên không lố. Sạc tốn 1 phút, không đổi vị trí nên h không đổi, và h(c) ≤ 1 + h(c): consistent.

**2.7 ★★★ Hai cách cắt tỉa của tìm đường có pin có thể làm mất lời giải không? Giải thích từng cách.**
→ Energy map chỉ bỏ trạng thái chắc chắn không tới được đích cũng không tới được trạm nào. Cắt tỉa trội chỉ bỏ trạng thái bị trạng thái đã có (cùng ô, pin ≥, chi phí ≤) lấn át về mọi mặt.

### Nhóm 3. CSP

**3.1 ★ Kể biến, miền, ràng buộc của CSP Base trên kho demo. Miền A là gì?**
→ Biến = task; miền = (robot, slot); ràng buộc U (robot, cửa sổ, đi-về ≤ slot), C1, C2. Miền A = {(R1,1), (R2,1)}.

**3.2 ★★ Chạy tay MRV + FC ở bước đầu: sau khi gán A = (R1,1), miền của D và B thay đổi thế nào?**
→ D mất (R1,1) nên còn {(R2,1)}; B mất mọi giá trị ở Slot 1 (phải sau A) nên còn 4 giá trị.

**3.3 ★★ Vì sao MRV có lúc làm số lời gọi tăng, như `bt` 14 lời gọi và `bt_mrv` 20 ở tab 2 bước 2?**
→ MRV chỉ là heuristic thứ tự: tiêu chí "ít giá trị nhất" có thể dẫn vào nhánh tệ; mỗi nút lại đắt hơn vì phải tính miền mọi biến chưa gán. Lý do đề dặn "đừng giả định heuristic luôn tốt hơn".

**3.4 ★★ `infeasible` và `timeout` khác nhau thế nào? Chẩn đoán gặp timeout ở một bước nới lỏng thì báo gì?**
→ `infeasible` là chứng minh (đã duyệt hết), `timeout` là chưa kết luận. Báo "chưa kết luận được nguyên nhân", không đoán.

**3.5 ★★★ Vì sao 3 phương pháp luôn cho cùng kết luận khả thi/vô nghiệm dù số lời gọi khác nhau? Nếu một phương pháp cho kết luận khác thì suy ra điều gì?**
→ Cả ba đầy đủ: chỉ cắt nhánh chắc chắn sai nên không bỏ sót. Kết luận khác nhau (khi không timeout) nghĩa là có lỗi trong code của phương pháp đó.

**3.6 ★★ `calls`, `backtracks` đếm thế nào? Vì sao thất bại ở gốc không tính backtrack?**
→ `calls` mỗi lần vào đệ quy; `backtracks` lời gọi không phải gốc trả về thất bại. Gốc không có lời gọi cha để quay về. Ví dụ Base demo: 5 calls, 0 backtrack.

### Nhóm 4. Mô hình pin

**4.1 ★ Kể 5 hoạt động và nói khi nào dùng `pre`, khi nào `post`.**
→ `direct`, `pre`, `post`, `charge`, `idle`. `pre` khi pin không đủ đi lấy hàng; `post` khi đủ pin đi lấy hàng và slot dư phút để sạc trước khi về.

**4.2 ★★ Tính F_a của `charge(K)` ở Slot 2 khi b = 10, B_max = 26, ρ = 1.**
→ b₁ = 8, Δ = min(18, 8) = 8, b₂ = 16, b′ = 14, robot về lúc phút 28.

**4.3 ★★ Vì sao không cần biến "sạc bao nhiêu phút"?**
→ Tính chất 2: sạc ít hơn tối đa chỉ làm pin cuối slot thấp hơn mà không nới ràng buộc nào, vì trạm bị giữ trọn slot (A6). Sạc tối đa luôn tốt nhất.

**4.4 ★★ Vì sao chỉ cần kiểm pin ≥ μ tại hai điểm (tới trạm, về depot)?**
→ Pin chỉ giảm khi đi (e ≥ 0), nên trên mỗi đoạn đi, điểm thấp nhất là cuối đoạn.

**4.5 ★★★ Vì sao bước 2 (B_max = 26) bắt buộc B dời sang Slot 3? Có cách nào làm B ở Slot 2 không? Thử cả `direct`, `pre`, `post`.**
→ Sau Slot 1 còn 10 pin. `direct(B)` cần 12 > 10. `pre`/`post` qua K đều dài 16 phút > 12 (Slot 2). Nên B không vào được Slot 2. Slot 3 cần ≥ 12 pin đầu slot, mà chỉ có 10, nên phải sạc ở Slot 2 (`charge(K)` lên 14).

**4.6 ★★★ Bật refill có cứu được B_max = 15 không? Vì sao?**
→ Không (đã chạy: vẫn vô nghiệm, chẩn đoán bước 2). A và D cần 16 pin trong **một** chuyến và ghé trạm thì dài 20 > 16. Refill chỉ xóa tính chuỗi, không xóa giới hạn của từng chuyến.

**4.7 ★★★ Hai robot khác dung lượng thì bộ lọc U3 dùng b̄_j(r) có khác nhau giữa robot không? Vì sao dùng b̄_j thay vì B_max?**
→ Có: b̄_j(r) = min(B_max(r), b0(r) + ρ·T_j) phụ thuộc robot. Dùng b̄_j lọc chặt hơn B_max khi b0 < B_max mà vẫn không mất lời giải (là cận trên thật của pin đầu slot j).

### Nhóm 5. Ràng buộc chuỗi C5 và tính đầy đủ

**5.1 ★★ Vì sao C5 không đưa vào AC-3 được?**
→ AC-3 xử lý ràng buộc **hai biến** (cung). C5 dính nhiều biến (mọi X, Y của một robot), nên nó được kiểm bằng `BATTERY_OK` ở mỗi nút chứ không vào hàng đợi cung.

**5.2 ★★★ Khi chưa gán hết, dựa vào đâu để cắt nhánh mà không bỏ sót lời giải? Dùng Tính chất 1 và 3 để lập luận.**
→ Slot chưa biết được tính theo cận lạc quan min(B, b + ρ·L_j) (Tính chất 3: pin cuối không thể cao hơn). F_a đơn điệu (Tính chất 1), nên nếu cả mức lạc quan nhất cũng hỏng chuỗi thì mọi cách gán tiếp đều hỏng.

**5.3 ★★★ Kể lỗi bản v1 và cho ví dụ số.**
→ Coi Y = `none` là nghỉ khi vẫn còn task chưa gán có giá trị ở (r, j). Ví dụ: B_max = 20, b0 = 5, hai slot 20 phút; gán Y(r,1) = `none` và X_u = (r,2,`direct`, tốn 15): v1 tính pin 5 < 15 và cắt, nhưng X_t = (r,1,`post`) sạc 17 phút lên 19 pin nên lời giải tồn tại.

**5.4 ★★★ Trạm ở ngõ cụt cách depot x phút. Vì sao bước 2 khả thi khi x ≤ 2 nhưng vô nghiệm khi x = 3?** *(đã kiểm với số liệu đặc tả)*
→ Sạc cả Slot 2 (12 phút): đi lại tốn 2x phút, sạc được 12 − 2x phút, nhưng chuyến cũng tiêu 2x pin. Pin ròng thu được = 12 − 4x. Robot cần thêm ít nhất 2 pin (10 → ≥ 12 để làm B). x = 2: +4 ✓; x = 3: +0 ✗.

**5.5 ★★★ Vì sao `ACTIVITY` chỉ trả về `idle` khi "không task chưa gán nào còn giá trị (r, j, ·) trong *miền hiện tại*"? Điều này có phụ thuộc thứ tự gán không?**
→ Vì slot chỉ chắc chắn nghỉ khi không thể có task nào rơi vào nó. Dùng miền hiện tại (đã bị FC thu hẹp) nên FC càng làm miền nhỏ thì càng nhiều slot "đã biết", kiểm chặt hơn. Kết luận cuối không phụ thuộc thứ tự (chỉ độ chặt của cắt nhánh).

### Nhóm 6. Chẩn đoán, kiểm chứng và "nếu đổi thì sao"

**6.1 ★★ Kể 5 bước chẩn đoán theo đúng thứ tự. Vì sao thứ tự đó, và vì sao dừng ở bước đầu khớp?**
→ Từ nguyên nhân đơn giản/rẻ đến phức tạp: thời gian → pin của riêng một task → thuộc Base → thiếu trạm → thiếu pin chuỗi. Dừng ở bước đầu khớp để báo nguyên nhân gốc, không báo lẫn.

**6.2 ★★ Bước 4 "bỏ C4 thì khả thi" chứng minh gì? Nếu bỏ C4 mà vẫn vô nghiệm thì rơi vào đâu?**
→ Chứng minh vấn đề chỉ là tranh trạm. Nếu vẫn vô nghiệm (và Base khả thi) thì rơi xuống bước 5: thiếu pin theo chuỗi.

**6.3 ★★ Tìm đường có pin báo "tới được nhờ sạc" mà lịch vẫn vô nghiệm. Có mâu thuẫn không?**
→ Không. Tìm đường không giới hạn slot, được ghé nhiều trạm. Lịch bắt mỗi hoạt động nằm trong một slot và ghé tối đa một trạm.

**6.4 ★★★ Nếu đặt μ = 3, không trạm, ngưỡng B_max tối thiểu để khả thi là bao nhiêu? Vì sao?** *(đã chạy lại: 28 vô nghiệm, 31 khả thi)*
→ 31. Robot làm B tốn 28 pin trong chuỗi và pin cuối phải ≥ μ = 3, nên cần 28 + 3 = 31.

**6.5 ★★★ Nếu ρ = 2, lịch bước 2 có đổi không? R1 còn bao nhiêu pin sau khi sạc?**
→ Lịch vẫn giống (R1 sạc ở Slot 2, B ở Slot 3). b′ = 22 sau sạc, làm B còn 10.

**6.6 ★★ Vì sao trạm bị giữ cả slot là giả định "thận trọng"? Nó có thể gây báo vô nghiệm sai không?**
→ Thực tế hai robot có thể dùng cùng trạm ở hai khoảng thời gian khác nhau trong slot. Mô hình cấm điều đó nên có thể báo vô nghiệm cho một lịch mà xếp theo phút vẫn chạy. Là hạn chế đã ghi (§11); đổi lại mô hình gọn và kiểm chứng được bằng vét cạn.

**6.7 ★★ Chúng ta tin kết quả đúng nhờ những bộ kiểm nào? Vì sao bộ vét cạn phải "độc lập"?**
→ `tests/brute_force.py` (vét cạn), `tests/schedule_validator.py`, `ui/validation.py`. Vét cạn viết lại từ đặc tả, có test cấm import code được kiểm; nếu dùng chung code thì lỗi sẽ lặp lại ở cả hai phía và không bị bắt.

**6.8 ★★★ Không gian tìm kiếm Base so với Base + pin trên kho demo là bao nhiêu? Con số lớn như vậy mà chương trình vẫn chạy nhanh nhờ đâu?**
→ Base: 6⁴ = 1 296. Pin: 18⁴·2⁶ ≈ 6,7 triệu. Nhờ lọc miền (U1–U4), forward checking và cắt nhánh bằng `BATTERY_OK`; phần lớn không gian bị loại trước khi duyệt.

**6.9 ★★★ Phản biện: nếu hôm bảo vệ giảng viên hỏi "AI viết code thì các em có chứng minh được hiểu không?", mỗi người nên làm gì ngay hôm nay?**
→ Đây là điểm còn mở §22 (quy định của môn về code do AI viết). Cách trả lời an toàn: mỗi người giảng được từng dòng code module của mình, tự đổi tham số rồi đoán trước kết quả, và nhóm hỏi giảng viên trong tuần 1 xem điều này có được tính là "tự cài" không, có cần ghi chú trong báo cáo không.

---

### Gợi ý chấm và điều hành nhanh

| Mức | Cách dùng |
|---|---|
| ★ | Hỏi người ít nói nhất trước; trả lời đúng ý khóa là đạt |
| ★★ | Yêu cầu nói thành lời có số liệu (không chỉ "vì tối ưu") |
| ★★★ | Cho cả nhóm thảo luận; chủ trì chốt đáp án; ai tìm ra lỗi/giả định ngầm của mô hình thì ghi nhận |

**Dấu hiệu chưa nắm:** nhầm số kho demo (16/12/8/16; BFS 12 phút vs A\* 8 phút); không phân biệt được `infeasible` và `timeout`; nói "tính lại" mà không chỉ ra con số nào đổi; nhầm "chẩn đoán gọi M2".
