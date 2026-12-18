> **Nguồn:** `Smart-Warehouse-BasePin-hop-nhat.docx` (bản hợp nhất 14/12/2026), chuyển sang Markdown ngày 14/12/2026 để agent đọc được.
> Nội dung giữ nguyên, kể cả số mục. Đây là **nguồn sự thật** của dự án; mục 14 là hợp đồng giao tiếp. Các điểm kiến trúc sư làm rõ/bổ sung nằm ở [`../ARCHITECTURE.md`](../ARCHITECTURE.md) (mục "Contract clarifications"). Đề gốc: [`ASSIGNMENT.md`](ASSIGNMENT.md).

# Smart Warehouse Robot Simulator — Base + pin

Bài toán, thiết kế hệ thống và kế hoạch thực hiện

Bản hợp nhất · 14/12/2026 · @Phuong · gộp từ *Base + pin — Problem formulation (v2)* và *Smart Warehouse Robot Simulator — Tóm tắt project (v2)*, cả hai ngày 13/12/2026.

**Về bản hợp nhất.** Tài liệu này thay cho hai bản v2 ở trên; hai bản gốc được giữ nguyên để đối chiếu. Phần trùng lặp (bản đồ demo, các tình huống demo, tóm tắt formulation) chỉ còn một chỗ, mọi tham chiếu chéo đã đổi sang số mục của tài liệu này. Nội dung không đổi so với hai bản v2, trừ một chỗ sửa cho nhất quán: M6 dựng bảng chặng bằng M1, **không** gọi M2 (xem Phụ lục B).

**Cấu trúc.** Phần I nêu tổng quan và phạm vi. Phần II là problem formulation đầy đủ, đi từ Base sang các mở rộng về pin. Phần III là instance demo dùng chung cho cả hai tab. Phần IV là thiết kế hệ thống: module, hợp đồng giao tiếp, giao diện. Phần V là delivery, lịch, phân vai, tiêu chí hoàn thành và các điểm còn mở.

## Phần I. Tổng quan và phạm vi

### 1. Tổng quan

Nhóm xây một simulator Python lập kế hoạch cho đội robot lấy hàng trong kho. **Base** (Chapter 3 – Project 1, môn Intro to AI) là phần bắt buộc. **Base + pin** là phần nâng cao: cùng bài toán, thêm ràng buộc pin để bài toán khó hơn mà vẫn giải được đầy đủ.

**Bối cảnh.** Mỗi robot xuất phát từ depot, đi tới ô lấy hàng rồi quay về. Kệ hàng chặn đường. Ô thường tốn 1 phút, ô chậm tốn 5 phút. Trong Base + pin, robot có pin hữu hạn, pin không đầy lại giữa các slot, và muốn sạc phải đi tới trạm sạc nằm ngoài depot, mất thêm thời gian.

**Sản phẩm cuối.**

- **Base:** chương trình nhận bản đồ, task, robot, slot, rồi trả về đường đi và thời gian biểu, hoặc báo vô nghiệm hay timeout; kèm Exp 1 và Exp 2.
- **Base + pin:** cùng đầu vào, thêm pin và trạm sạc. Trả về thời gian biểu có các lần sạc và đường pin của từng robot, hoặc báo vô nghiệm kèm nguyên nhân (thời gian, thiếu pin cho một task, thiếu trạm, thiếu pin theo chuỗi slot); kèm Exp 1+ đến Exp 4+.
- **Giao diện:** hai giao diện dùng chung một code Python (cập nhật 16/12/2026, sau MS15):
  - **Trang web tương tác** (`web/`, HTML/JS chạy code Python bằng Pyodide) là **giao diện demo chính khi bảo vệ**: vẽ kho bằng chuột, animation robot, phát lại thuật toán từng bước, giải thích thuật ngữ và hỏi đáp bảo vệ.
  - **Trang Streamlit** (`app.py`), tab 1 giải đề của thầy, tab 2 giải bài toán có pin, là **giao diện dự phòng**, và là nơi chạy lại thí nghiệm bản nhanh ngay tại chỗ.
  - Cả hai đều có kịch bản demo và phần kết quả thí nghiệm. Đề của thầy không bắt dùng thư viện giao diện nào ("Libraries are permitted for visualization"; Figure 1 "not a required interface layout").

**Nguyên tắc.** Hai module của Base (tìm đường, CSP) là lõi. Base + pin gọi lại chúng, chỉ mở rộng trạng thái, biến và ràng buộc. Thuật toán tự cài, không dùng thư viện search hay CSP. Base + pin với pin vô hạn và không có trạm phải cho đúng kết quả của Base (mục 3).

**Cách làm.** Toàn bộ hệ thống được viết với sự hỗ trợ của AI. Sau đó 5 thành viên chia nhau phụ trách từng nhóm module: học kỹ code, tự giải thích, sửa lỗi và trả lời câu hỏi về phần mình khi demo. (Xem điểm còn mở số 1 ở mục 22 về quy định của môn.)

### 2. Phạm vi

Phạm vi gồm 6 hạng mục Base (bắt buộc theo đề, quyết định điểm môn học) và 6 hạng mục Base + pin. Base phải hoàn chỉnh và đóng băng (chỉ sửa lỗi) ở cuối tuần 1 rồi mới làm Base + pin.

| **Hạng mục** | **Cụ thể làm gì** |
|---|---|
| B1 – Tìm đường | Bản đồ lưới 2D, đi 4 hướng; ô thường 1 phút, ô chậm 5 phút, kệ không đi được. Tự cài BFS, DFS, UCS, Greedy Best-First, A*. Trả về đường đi hoặc "no path", số bước, tổng thời gian, số node mở rộng, runtime. Qua các ca test: start = goal, đích không tới được, địa hình có trọng số, UCS và A* cùng chi phí. |
| B2 – Xếp lịch CSP | Mỗi task là một biến, giá trị là cặp (robot, slot). Ràng buộc: chuyến đi về nằm gọn trong slot, cửa sổ slot [e_t, l_t], robot đủ điều kiện và sẵn sàng, mỗi robot 1 task/slot, thứ tự giữa các task. Tự cài Backtracking, + MRV, + MRV + Forward Checking. Trả về thời gian biểu hoặc báo vô nghiệm, phân biệt với timeout. |
| B3 – Tích hợp | Thời gian đi về của mỗi task do B1 tính, B2 chỉ dùng con số đó. Đổi bản đồ, task hoặc robot rồi tính lại được. |
| B4 – Demo Base (tab 1) | Dùng instance demo ở mục 12. Kịch bản 4 bước của đề (mục 15). |
| B5 – Thí nghiệm | Exp 1 và Exp 2 (mục 16.2). Seed cố định, chạy lại ra đúng số. |
| B6 – Nộp bài | Mã nguồn Python, dữ liệu test tái lập được, báo cáo (formulation, pseudocode, kết quả, phân tích), demo. |
| P1 – Mô hình pin và dữ liệu | Thêm vào instance: trạm sạc (tách khỏi depot), B_max và pin đầu b0 của từng robot, tốc độ sạc ρ, pin dự trữ μ, cờ refill (mục 4, 5). |
| P2 – Tìm đường có pin | Bảng chặng giữa depot, ô lấy hàng và trạm (mục 6). Tìm đường trên trạng thái (ô, pin) có hành động sạc, cho cả 5 thuật toán, có cắt tỉa (mục 7). |
| P3 – CSP có pin | Biến task có thêm chế độ, biến sạc cho từng (robot, slot), ràng buộc trạm và pin mang qua slot, kiểm tra trên phép gán dở dang (mục 8). Dùng chung 3 phương pháp của B2. |
| P4 – Tích hợp và chẩn đoán | Thời gian biểu có các lần sạc, pin đầu và cuối mỗi slot; chẩn đoán vô nghiệm 5 bước (mục 9); cờ refill để so với bản dễ. |
| P5 – Demo Base + pin (tab 2) | Kịch bản 6 bước trên instance demo (mục 12, 15). Mọi số đã kiểm bằng duyệt vét cạn. |
| P6 – Thí nghiệm Base + pin | Exp 1+ đến Exp 4+ (mục 16.2). Seed cố định. |

**Ngoài phạm vi:** va chạm giữa nhiều robot (đề ghi rõ nằm ngoài phạm vi), điều khiển robot vật lý, tối ưu toàn cục lịch, mô phỏng theo tick, đơn online, đấu giá, API và dashboard real-time. Các phần này được nhắc trong báo cáo ở mục hạn chế và hướng phát triển.

**Ràng buộc kỹ thuật:** tự cài thuật toán, không hard-code đồ thị hay lịch; thư viện chỉ dùng cho hiển thị và xử lý dữ liệu (pandas, matplotlib, Streamlit).

## Phần II. Problem formulation

### 3. Mục tiêu và quan hệ với Base

Base của đề gồm hai bài toán: tìm đường trên lưới có trọng số, và xếp lịch CSP gán mỗi task vào một cặp (robot, slot). **Base + pin** giữ nguyên hai bài toán đó và thêm một tài nguyên thứ ba là pin của robot. Ba điều làm bài toán khó hơn:

- **Pin mang qua slot:** pin đầu slot sau bằng pin cuối slot trước, không đầy lại.
- **Trạm sạc tách khỏi depot:** muốn sạc phải đi tới trạm, tốn cả thời gian lẫn pin.
- **Sạc tốn thời gian trong slot:** thời gian sạc tranh chỗ với chính chuyến làm task.

Hai tính chất của Base được giữ nguyên:

- Thời gian và năng lượng của mọi chặng do bộ tìm đường tính; scheduler không gán sẵn con số nào.
- Lời giải đầy đủ: hệ thống chứng minh được vô nghiệm và phân biệt với timeout.

**Base là trường hợp riêng.** Khi B_max(r) = ∞ với mọi robot và K = ∅, mọi ràng buộc pin luôn đúng, mọi biến sạc chỉ còn giá trị "none", mọi biến task chỉ còn chế độ direct, nên Base + pin cho đúng kết quả của Base.

### 4. Dữ liệu đầu vào

| **Ký hiệu** | **Ý nghĩa** |
|---|---|
| G | Lưới 2D, đi 4 hướng. Mỗi ô thuộc một loại: thường, chậm, kệ (không đi được), depot, ô lấy hàng, trạm sạc. |
| τ(c) | Thời gian đi vào ô c: 5 phút với ô chậm, 1 phút với mọi ô đi được khác (kể cả depot, ô lấy hàng, trạm sạc). Ô xuất phát tốn 0. |
| e(c) | Năng lượng tiêu tốn khi đi vào ô c. **Chốt e(c) = τ(c)** (1 phút đi = 1 đơn vị pin). |
| d | Depot. |
| K | Tập trạm sạc, không chứa depot. Có thể rỗng. |
| S = (1, …, m) | Các slot liên tiếp. Slot j dài L_j phút, bắt đầu lúc T_j = L_1 + … + L_(j−1). |
| R | Tập robot. Mỗi robot r có dung lượng B_max(r), pin đầu b0(r) ≤ B_max(r), và (như Base) tập slot mà r sẵn sàng. |
| T | Tập task. Mỗi task t có ô lấy hàng p_t, tập robot đủ điều kiện, cửa sổ slot [e_t, l_t] (mặc định [1, m]), và tập task phải làm trước nó. |
| ρ | Tốc độ sạc, đơn vị pin mỗi phút, số nguyên dương. |
| μ | Mức pin dự trữ tối thiểu, số nguyên ≥ 0. |
| refill | Cờ "pin đầy lại mỗi slot", mặc định tắt. Định nghĩa ở mục 8.6. |

Ràng buộc thời gian của đề ánh xạ vào cửa sổ như sau: "Complete in Slot 1" là [1, 1]; "Complete by the end of Slot 2" là [1, 2]; task không có hạn là [1, m]. "Execute in a later slot than A" là quan hệ thứ tự, không phải cửa sổ.

### 5. Giả định

|   | **Giả định** |
|---|---|
| A1 | Thời gian di chuyển xác định. Thời gian lấy và dỡ hàng bằng 0 (như đề). |
| A2 | Pin chỉ tốn khi di chuyển: đi vào ô c tốn e(c) = τ(c). Đứng yên, chờ hoặc sạc không tốn pin. |
| A3 | Mỗi slot, robot xuất phát ở depot và phải về depot trước khi slot kết thúc (như Base: mỗi task là một chuyến đi về). |
| A4 | Trong một slot, mỗi robot làm đúng một hoạt động: nghỉ, làm một task, hoặc chỉ đi sạc. Mỗi hoạt động ghé tối đa một trạm. |
| A5 | Sạc tuyến tính: ở trạm Δ phút (Δ nguyên) thì pin tăng ρΔ, không vượt B_max(r). |
| A6 | Mỗi trạm phục vụ tối đa 1 robot trong một slot. Đây là giả định thận trọng: xét theo slot chứ không theo từng phút. |
| A7 | Pin không bao giờ được xuống dưới μ, ở bất kỳ thời điểm nào. |
| A8 | Không xét va chạm giữa các robot (theo đề). |

### 6. Bài toán con 1: tìm đường (giữ nguyên Base)

- **Trạng thái:** ô hiện tại c.
- **Hành động:** đi sang một trong 4 ô kề không phải kệ.
- **Chi phí bước:** τ(ô đi vào).
- **Kiểm tra đích:** c = ô đích.
- **Heuristic cho A* và Greedy:** h(c) = Manhattan(c, đích) × min τ. Admissible và consistent vì mỗi bước tốn ít nhất min τ.
- **Thuật toán:** BFS, DFS, UCS, Greedy Best-First, A*, như đề.

Base + pin dùng bài toán này để tính **bảng chặng**: thời gian T(u, v) của đường mà thuật toán đã chọn tìm được giữa mọi cặp điểm cần dùng (với UCS hoặc A* là đường nhanh nhất; người dùng được chọn cả 5 thuật toán, xem đoạn cuối mục này), gồm depot, các ô lấy hàng và các trạm sạc. Vì e = τ nên năng lượng E(u, v) = T(u, v); hai đại lượng vẫn được ghi riêng trong code để sau này có thể tách. Bảng chặng là đầu vào duy nhất về đường đi của CSP (mục 8) và của chẩn đoán (mục 9).

Với UCS hoặc A*, bảng chặng thỏa bất đẳng thức tam giác: T(u, k) + T(k, v) ≥ T(u, v), vì nối hai đường u → k và k → v cho ra một đường từ u tới v. Hệ quả: ghé trạm không bao giờ làm chuyến ngắn hơn đi thẳng.

**Bảng chặng từ BFS, DFS, Greedy (chốt 19/12/2026).** Cả Base và Base + pin đều chạy được với 5 thuật toán. BFS, DFS, Greedy không bảo đảm đường nhanh nhất, nên chuyến đi-về có thể dài hơn; vì e = τ, chuyến dài hơn cũng tốn pin hơn. Bất đẳng thức tam giác có thể không còn đúng: chuyến ghé trạm có thể nhanh hơn chặng "đi thẳng" mà thuật toán tìm được. Kết quả lập lịch khi đó đúng **với bảng chặng của thuật toán đó**, không phải với kho: "vô nghiệm" với BFS không chứng minh kho vô nghiệm. Giao diện hiển thị thuật toán đã chọn (không tự đổi sang A*) và ghi rõ chặng nào dài hơn đường nhanh nhất. Ví dụ trên instance demo: BFS và Greedy cho A, D đi-về 24 phút, DFS cho B 36 phút, nên mọi bước demo pin đều vô nghiệm ngay ở bước 1 của chẩn đoán (thiếu thời gian) trước khi pin kịp có vai trò.

Vì depot và ô lấy hàng cùng tốn 1 phút, T(d, p) = T(p, d) với mọi ô lấy hàng p. Code vẫn tính cả hai chiều, không giả định đối xứng.

### 7. Bài toán con 1b: tìm đường có pin

**Câu hỏi:** robot ở ô s với pin b_s có tới được ô g với pin còn ít nhất μ không, được phép ghé trạm sạc dọc đường (**không giới hạn số trạm, không giới hạn thời gian slot**), và nếu được thì mất ít phút nhất là bao nhiêu?

**Vị trí của bài toán 1b.** Đây là một **truy vấn độc lập**, dùng cho Exp 1+ và cho ô "Tìm đường có pin" ở tab 2. Nó tự phân loại kết quả của chính truy vấn, trong đó có loại "có đường trên lưới nhưng không đủ pin". Nó **không** dùng trong CSP và **không** là một bước của chẩn đoán vô nghiệm (mục 9); CSP và chẩn đoán chỉ dùng bảng chặng của mục 6.

- **Trạng thái:** (c, b), với c là ô và b ∈ {μ, …, B_max} là pin. Pin là số nguyên vì τ, e và ρ đều nguyên.
- **Hành động đi:** sang ô kề n không phải kệ, nếu b − e(n) ≥ μ. Trạng thái mới (n, b − e(n)), chi phí τ(n).
- **Hành động sạc:** chỉ khi c ∈ K và b < B_max. Trạng thái mới (c, min(B_max, b + ρ)), chi phí 1 phút.
- **Trạng thái đầu:** (s, b_s). **Kiểm tra đích:** c = g. Điều kiện pin ≥ μ đã được bảo đảm bởi điều kiện của hành động.
- **Chi phí đường:** tổng số phút đi và sạc.
- **Heuristic:** h(c, b) = Manhattan(c, g) × min τ. Vẫn admissible và consistent, vì bỏ qua pin và thời gian sạc chỉ làm ước lượng thấp hơn chi phí thật, và hành động sạc tốn 1 phút mà không đổi h.

**Cả 5 thuật toán** chạy trên cùng không gian trạng thái này, cùng hàm sinh trạng thái kế tiếp. Như Base: UCS và A* trả về chi phí tối ưu và phải bằng nhau; BFS tối thiểu số hành động (đi + sạc), DFS và Greedy chỉ bảo đảm tìm thấy đường nếu có.

Hai cách cắt tỉa, đều không làm mất khả năng tìm thấy đường:

- **Cắt tỉa theo energy map:** gọi e_g(c) và e_K(c) là năng lượng ít nhất từ c tới g và từ c tới trạm gần nhất, tính một lần bằng Dijkstra trên đồ thị ngược. Bỏ trạng thái (c, b) nếu b − μ < min(e_g(c), e_K(c)): từ đó robot không tới được đích, cũng không tới được trạm nào. Áp dụng cho cả 5 thuật toán.
- **Cắt tỉa trội:**
  - Với UCS và A*: bỏ (c, b) nếu đã mở (c, b′) với b′ ≥ b và chi phí không lớn hơn. Giữ được tính tối ưu.
  - Với BFS, DFS, Greedy: bỏ (c, b) nếu đã thăm (c, b′) với b′ ≥ b. Giữ được tính tìm thấy, không bàn tới tối ưu.

**Kích thước:** tối đa |ô| × (B_max − μ + 1) trạng thái, tức lớn hơn bài toán gốc khoảng B_max lần. Exp 1+ đo cái giá này và hiệu quả của hai cách cắt tỉa.

**Kết luận có thể có:** tới được mà không cần sạc; tới được nhờ sạc; không tới được. Trường hợp cuối tách làm hai: không có đường trên lưới (như Base, kiểm bằng bài toán con 1), hoặc có đường nhưng không đủ pin.

### 8. Bài toán con 2: CSP có pin

#### 8.1 Hoạt động và chế độ

Mỗi robot trong mỗi slot có đúng một hoạt động (A4). Với task t (ô lấy hàng p) và trạm k ∈ K:

| **Hoạt động** | **Lộ trình** | **Thời gian di chuyển τ_a** | **Năng lượng trước trạm E₁** | **Năng lượng sau trạm E₂** |
|---|---|---|---|---|
| direct(t): đi thẳng | d → p → d | T(d,p) + T(p,d) | — | — |
| pre(t, k): sạc trước | d → k → [sạc] → p → d | T(d,k) + T(k,p) + T(p,d) | E(d,k) | E(k,p) + E(p,d) |
| post(t, k): sạc sau | d → p → k → [sạc] → d | T(d,p) + T(p,k) + T(k,d) | E(d,p) + E(p,k) | E(k,d) |
| charge(k): chỉ sạc | d → k → [sạc] → d | T(d,k) + T(k,d) | E(d,k) | E(k,d) |
| idle: nghỉ | ở depot | 0 | — | — |

Pre dùng khi pin không đủ để đi lấy hàng; post dùng khi slot còn dư thời gian; charge là "task sạc" chiếm cả slot. **Điều kiện thời gian:** τ_a ≤ L_j. Thời gian dư L_j − τ_a được dùng để sạc.

#### 8.2 Hàm chuyển pin

Gọi b là pin đầu slot j của robot r, viết gọn B = B_max(r). Với hoạt động có ghé trạm:

b₁ = b − E₁ — pin khi tới trạm, cần b₁ ≥ μ

Δ = min( ⌈(B − b₁) / ρ⌉ , L_j − τ_a ) — số phút sạc, nguyên

b₂ = min(B, b₁ + ρ·Δ) = min(B, b₁ + ρ·(L_j − τ_a)) — pin sau khi sạc

b′ = b₂ − E₂ — pin cuối slot, cần b′ ≥ μ

t_về = T_j + τ_a + Δ ≤ T_j + L_j — thời điểm robot về depot

Robot dùng toàn bộ thời gian dư để sạc và chỉ dừng sớm khi pin đầy. Vì Δ không bao giờ vượt L_j − τ_a, điều kiện "cả chuyến đi lẫn thời gian sạc nằm gọn trong slot" luôn đúng khi τ_a ≤ L_j; ràng buộc U2 chỉ cần kiểm tra τ_a. Với post(t, k), hàng tới depot lúc t_về.

Với direct(t): b′ = b − E(d,p) − E(p,d), cần b′ ≥ μ. Với idle: b′ = b.

Vì E ≥ 0 và pin chỉ giảm khi đi, kiểm tra pin ≥ μ ở hai điểm (tới trạm, về depot) là đủ để pin ≥ μ ở mọi ô trên đường (A7).

Ký hiệu chung: b′ = F_a(b). Hoạt động a **khả thi tại b** nếu τ_a ≤ L_j và mọi điều kiện ≥ μ ở trên đều đúng.

**Tính chất 1 (đơn điệu).** F_a không giảm theo b, và nếu a khả thi tại b thì a khả thi tại mọi b̃ ≥ b. Lý do: mỗi bước chỉ là trừ một hằng số hoặc lấy min với một hằng số.

**Tính chất 2 (sạc tối đa là trội).** Sạc ít hơn mức ở công thức trên chỉ làm b′ nhỏ hơn mà không nới ràng buộc nào: không có ràng buộc nào cần pin thấp, và theo A6 trạm đã bị giữ cả slot. Vì vậy không cần biến "sạc bao nhiêu"; miền vẫn hữu hạn và nhỏ.

**Tính chất 3 (cận trên một slot).** Với mọi hoạt động a khả thi tại b: F_a(b) ≤ min(B, b + ρ·L_j). Lý do: pin chỉ tăng khi sạc, sạc tối đa L_j phút, và b₂ ≤ B.

#### 8.3 Biến và miền

- **Biến task X_t**, mỗi task một biến. Miền: các bộ (r, j, a) với a ∈ {direct(t)} ∪ {pre(t,k), post(t,k) : k ∈ K}.
- **Biến sạc Y_(r,j)**, mỗi cặp robot và slot một biến. Miền: {none} ∪ {charge(k) : k ∈ K}. Đây là "lần sạc là task đặc biệt chiếm slot".
- Số biến: |T| + |R|·|S|. Miền của X tối đa |R|·|S|·(1 + 2|K|) giá trị; miền của Y có 1 + |K| giá trị.
- Robot r **nghỉ** ở slot j khi không task nào gán vào (r, j) và Y_(r,j) = none.

#### 8.4 Ràng buộc đơn (lọc miền trước khi giải)

Gọi b̄_j(r) = min(B_max(r), b0(r) + ρ·T_j) là cận trên của pin đầu slot j (theo Tính chất 3; b̄_1(r) = b0(r)). Khi bật refill, b̄_j(r) = B_max(r).

|   | **Ràng buộc** |
|---|---|
| U1 (Base) | r đủ điều kiện làm t; r sẵn sàng ở slot j; e_t ≤ j ≤ l_t. |
| U2 (thời gian) | τ_a ≤ L_j. |
| U3 (pin, cận trên) | a khả thi tại b = b̄_j(r). Nếu cả cận trên cũng không đủ thì bỏ giá trị. |
| U4 (biến sạc) | Y_(r,j) = charge(k) chỉ khi r sẵn sàng ở slot j và charge(k) khả thi tại b̄_j(r). |

#### 8.5 Ràng buộc đôi

|   | **Ràng buộc** |
|---|---|
| C1 (Base) | Mỗi robot tối đa 1 task mỗi slot: hai biến X_t, X_u phải có (r, j) khác nhau. |
| C2 (Base) | Thứ tự: nếu u phải làm sau t thì j_u > j_t. |
| C3 (slot dùng để sạc) | Nếu Y_(r,j) ≠ none thì không task nào được gán vào (r, j). |
| C4 (trạm 1 robot/slot) | Hai hoạt động của hai robot khác nhau trong cùng slot không dùng chung một trạm. Áp dụng cho cặp X–X, X–Y và Y–Y. |

#### 8.6 Ràng buộc pin theo chuỗi (nhiều biến)

Với mỗi robot r, một phép gán đầy đủ xác định hoạt động a_(r,j) của r trong từng slot. Đặt b_(r,1) = b0(r) và b_(r,j+1) = F_(a_(r,j))(b_(r,j)).

**C5 (pin):** với mọi slot j, hoạt động a_(r,j) khả thi tại b_(r,j).

**Cờ refill.** Khi bật, b_(r,j) = B_max(r) với mọi j ≥ 1. C5 khi đó chỉ còn là ràng buộc đơn (U3 với b̄ = B_max) và mất tính chuỗi. Cờ này chỉ dùng để so sánh trong demo bước 5 và Exp 4+.

C5 dính tới mọi biến X_t và Y_(r,j) có thể rơi vào robot r. Bộ giải Base chỉ có ràng buộc hai biến, nên cần thêm loại ràng buộc nhiều biến, kiểm tra được trên phép gán dở dang. Mỗi slot (r, j) được xếp vào một trong hai loại:

- **Đã biết** khi một trong ba điều sau đúng: (1) có task t với X_t = (r, j, a): hoạt động là a; (2) Y_(r,j) = charge(k): hoạt động là charge(k); (3) Y_(r,j) = none **và** không task chưa gán nào còn giá trị (r, j, ·) trong miền hiện tại: hoạt động là idle.
- **Chưa biết** trong mọi trường hợp khác. Dùng cận trên lạc quan U_j(b) = min(B_max(r), b + ρ·L_j) theo Tính chất 3.

**Chú ý (lỗi của bản v1).** Không được coi Y_(r,j) = none là "nghỉ" khi còn task chưa gán có thể rơi vào (r, j). Task đó có thể được gán sau với chế độ pre hoặc post và làm pin cuối slot **cao hơn** pin đầu slot, nên "nghỉ" không phải cận trên và việc cắt nhánh sẽ làm mất lời giải. Ví dụ: B_max = 20, b0 = 5, hai slot 20 phút, task t có ô lấy hàng sát trạm, task u tốn 15 pin. Gán Y_(r,1) = none và X_u = (r, 2, direct) trước thì cách cũ tính pin còn 5 < 15 và cắt nhánh, trong khi X_t = (r, 1, post) sạc 17 phút và về depot còn 19 pin.

- Theo Tính chất 1 và 3, nếu C5 sai ngay cả khi dùng cận trên cho slot chưa biết thì mọi cách gán tiếp đều sai. Vì vậy cắt nhánh không làm mất lời giải và bộ giải vẫn đầy đủ. Khi đã gán hết, mọi slot đều đã biết và kiểm tra là chính xác.
- **Forward checking:** sau mỗi phép gán, với mỗi giá trị còn lại của mỗi biến chưa gán có cùng robot, thử gán tạm và gọi lại BATTERY_OK (mục 10); bỏ giá trị nếu sai.
- **MAC/AC-3 (tùy chọn):** chỉ chạy trên các ràng buộc hai biến C1–C4. C5 không đưa vào hàng đợi cung; nó vẫn được kiểm tra bằng BATTERY_OK ở mỗi nút.

**Kiểm chứng:** so với duyệt vét cạn trên 400 instance ngẫu nhiên nhỏ (2 robot, 2–3 slot, 2–3 task, 1–2 trạm, đủ cả 5 loại hoạt động), cách phân loại trên cho đúng kết luận 400/400; cách cũ sai 1 instance. Script: `kiem-chung/battery_ok_vs_brute_force.py`.

#### 8.7 Không gian tìm kiếm

Số phép gán đầy đủ tối đa: (|R|·|S|·(1 + 2|K|))^|T| · (1 + |K|)^(|R|·|S|). So với Base, chỉ có (|R|·|S|)^|T|, pin thêm cả số chế độ lẫn số biến. Quan trọng hơn, C5 làm việc lọc miền trước khi giải yếu đi: từng giá trị riêng lẻ đều ổn, nhưng ghép thành chuỗi slot thì có thể thiếu pin. Đây là nguồn gốc độ khó mà Exp 2+, 3+ và 4+ đo.

### 9. Đầu ra và chẩn đoán vô nghiệm

**Khi khả thi:** bảng thời gian biểu. Mỗi dòng gồm slot, robot, hoạt động (task, chỉ sạc, nghỉ), chế độ, trạm, giờ bắt đầu và kết thúc, số phút sạc, pin đầu và cuối slot (kiểu TimetableRow, mục 14.2).

**Trạng thái:** như Base, gồm solved, infeasible (đã chứng minh) và timeout (chưa kết luận).

**Khi vô nghiệm**, chỉ ra nguyên nhân bằng các bài toán nới lỏng, kiểm tra theo thứ tự và dừng ở bước đầu tiên khớp:

- Miền của task t rỗng sau U1–U2: **thiếu thời gian** hoặc vi phạm ràng buộc Base của riêng task t. Liệt kê mọi task như vậy.
- Miền của task t chỉ rỗng sau U3: **task t cần nhiều pin hơn khả năng** dù có sạc. Liệt kê mọi task như vậy.
- Bỏ mọi ràng buộc pin (giải Base) mà vẫn vô nghiệm: **nguyên nhân thuộc Base** (thời gian, thứ tự, robot).
- Base khả thi, và bỏ C4 thì khả thi: **thiếu trạm sạc** (các robot tranh nhau trạm trong cùng slot).
- Còn lại: **thiếu pin theo chuỗi slot**. Nếu K = ∅, báo kèm "không có trạm sạc nào".

Nếu một bài toán nới lỏng bị timeout thì báo "chưa kết luận được nguyên nhân".

**Vì sao chẩn đoán không gọi bài toán con 1b.** Bài toán 1b trả lời một câu hỏi khác: đi từ một ô tới một ô, không có giới hạn thời gian slot, được ghé nhiều trạm. CSP thì giới hạn mỗi hoạt động trong một slot và ghé tối đa một trạm (A3, A4). Vì vậy 1b báo "tới được nhờ sạc" chưa có nghĩa là task đó xếp được vào lịch, và ngược lại. Câu hỏi "task t có bao giờ đủ pin không" trong ngữ cảnh lịch đã được trả lời chính xác bởi bước 2 (U3 trên các chế độ direct, pre, post với cận pin b̄_j(r)). Kết luận "có đường nhưng không đủ pin" của 1b chỉ xuất hiện ở truy vấn tìm đường, không xuất hiện trong chẩn đoán lịch.

### 10. Pseudocode

**Kiểm tra pin theo chuỗi trên phép gán dở dang**

```text
function BATTERY_OK(r, assignment, domains):
    b ← b0(r)
    for j ← 1 to m:
        if refill: b ← B_max(r)
        a ← ACTIVITY(r, j, assignment, domains)   // một hoạt động, hoặc UNKNOWN
        if a = UNKNOWN:
            b ← min(B_max(r), b + ρ·L_j)          // cận trên lạc quan (Tính chất 3)
        else:
            if not FEASIBLE(a, b, L_j): return false
            b ← F_a(b)
    return true
```

```text
function ACTIVITY(r, j, assignment, domains):
    if có task t với assignment[X_t] = (r, j, a): return a
    if Y_(r,j) đã gán và assignment[Y_(r,j)] = charge(k): return charge(k)
    if Y_(r,j) đã gán và assignment[Y_(r,j)] = none:
        if không task chưa gán nào có giá trị (r, j, ·) trong domains: return idle
    return UNKNOWN
```

**Tìm đường trên trạng thái (ô, pin)** — viết cho A*; UCS bỏ h, BFS dùng hàng đợi FIFO, DFS dùng ngăn xếp, Greedy xếp theo h; BFS, DFS, Greedy dùng dạng trội không xét chi phí (mục 7).

```text
function ENERGY_SEARCH(G, s, b_s, g, B, μ, ρ, K):
    frontier ← hàng đợi ưu tiên theo f = cost + h; push (s, b_s) với cost 0
    best[c] ← danh sách (b, cost) đã mở tại ô c        // cắt tỉa trội
    while frontier không rỗng:
        (c, b, cost) ← pop
        if c = g: return đường, cost
        if tồn tại (b′, cost′) ∈ best[c] với b′ ≥ b và cost′ ≤ cost: continue
        thêm (b, cost) vào best[c]
        for n ∈ ô kề đi được của c:
            b2 ← b − e(n)
            if b2 − μ ≥ min(e_g(n), e_K(n)):             // energy map; bao hàm b2 ≥ μ
                push (n, b2, cost + τ(n))
        if c ∈ K and b < B:
            push (c, min(B, b + ρ), cost + 1)
    if không có đường trên lưới (bài toán con 1): return "không có đường"
    return "có đường nhưng không đủ pin"
```

### 11. Hạn chế của mô hình

- Trạm bị giữ cả slot (A6). Cách này thận trọng: có thể báo vô nghiệm cho một lịch mà xếp theo từng phút thì vẫn chạy được.
- Mỗi hoạt động ghé tối đa một trạm (A4). Bài toán con 1b không có giới hạn này và dùng để đo mức ảnh hưởng.
- Robot về depot cuối mỗi slot (A3), giống Base.
- Sạc tuyến tính, đứng chờ không tốn pin, e = τ.
- Không xét va chạm, theo đề.

## Phần III. Instance demo

### 12. Instance demo và kết quả (chốt)

#### 12.1 Bản đồ

Bản đồ dưới đây khớp đúng instance của đề: round trip A = 16, B = 12, C = 8, D = 16; BFS tới A 4 bước tốn 12 phút, A* tới A 8 bước tốn 8 phút (như Figure 2 của đề). Hai trạm K và L nằm ở **ngõ cụt sau depot**, mỗi trạm cách depot 2 phút. Vì mọi đường từ trạm đều phải qua depot, T(k, p) = T(d, p) + 2 với mọi ô lấy hàng p, tức chế độ pre và post luôn đi vòng thêm đúng 4 phút qua depot. Vị trí này làm bảng chặng đơn giản và cố định, nên kết quả demo không đổi khi các phần khác của bản đồ thay đổi (miễn round trip giữ nguyên 16/12/8/16).

```text
#########
####K####
####.####
##L.0####
####...C.
...#~#..B
...#~#...
....A...D
```

Ký hiệu: `#` kệ, `.` ô thường, `~` ô chậm (5 phút), `0` depot, `A B C D` ô lấy hàng, `K L` trạm sạc. Ở tab 1 (Base), ô trạm chỉ là ô thường nằm trong ngõ cụt, không ảnh hưởng tới đường đi của task nào. Khoảng cách đã kiểm bằng Dijkstra (`kiem-chung/demo_map_distances.py`).

Bảng chặng (phút, cũng là pin):

|   | **depot** | **A** | **B** | **C** | **D** | **K** | **L** |
|---|---|---|---|---|---|---|---|
| depot | 0 | 8 | 6 | 4 | 8 | 2 | 2 |
| K | 2 | 10 | 8 | 6 | 10 | 0 | 4 |
| L | 2 | 10 | 8 | 6 | 10 | 4 | 0 |

#### 12.2 Tham số và 7 tình huống

Tham số chung: 2 robot sẵn sàng cả 3 slot; 3 slot dài 16, 12, 16 phút; A cửa sổ [1, 1], D cửa sổ [1, 2], B sau A, C chỉ R2 làm; μ = 0, ρ = 1 pin/phút; b0 = B_max trừ khi ghi khác; chỉ trạm K trừ khi ghi khác.

Ràng buộc Base đã buộc Slot 1 chứa A và D trên hai robot khác nhau; C thuộc R2 ở Slot 2 hoặc 3; B ở Slot 2 hoặc 3. Khi không sạc, robot nhận B tiêu tốn 16 + 12 = 28 pin, robot kia 16 + 8 = 24. Nên **không có trạm thì khả thi khi và chỉ khi B_max ≥ 28**.

| **Bước** | **Tình huống** | **Kết quả** | **Giải thích** |
|---|---|---|---|
| 1 | B_max = 30 | Khả thi, lịch của đề vẫn đúng | R1: A rồi B (28 pin). R2: D rồi C (24 pin). Base là trường hợp riêng. |
| 2 | B_max = 26 | Khả thi nhưng phải đổi lịch | Sau Slot 1 cả hai robot còn 10 pin, B tốn 12 nên không thể ở Slot 2 (B tốn đúng 12 phút = L_2, không còn thời gian ghé trạm). Lời giải: R1 làm A ở Slot 1 (còn 10); chỉ sạc ở K trong Slot 2 (tới trạm còn 8, sạc 8 phút lên 16, về depot còn 14); làm B ở Slot 3 (còn 2). R2 làm D ở Slot 1 (còn 10) và C ở Slot 2 hoặc 3 (còn 2). |
| 3 | B_max = 15 | Vô nghiệm, chẩn đoán bước 2: task A và task D cần nhiều pin hơn khả năng | A và D đều tốn 16 pin và chỉ vào được Slot 1. Ghé trạm cũng vô ích: chuyến qua trạm dài ít nhất 16 phút = L_1 nên không còn phút nào để sạc. Song song với bước "Slot 1 = 15 phút" của đề. |
| 4 | B_max = 26, bỏ trạm (K = ∅) | Vô nghiệm, chẩn đoán bước 5: thiếu pin theo chuỗi, không có trạm sạc | Cần ít nhất 28. Mỗi chuyến riêng lẻ đều ≤ 26 nên U3 không loại được gì; chỉ C5 mới phát hiện được. |
| 5 | Như bước 4, bật refill | Khả thi, không cần sạc | Mỗi chuyến ≤ 16 ≤ 26. Ràng buộc chuỗi biến mất: độ khó đến từ việc pin mang qua slot. |
| 6a | B_max = 26, b0(R2) = 22, chỉ trạm K | Vô nghiệm, chẩn đoán bước 4: thiếu trạm sạc | Sau Slot 1, R1 còn 10, R2 còn 6. R1 phải sạc ở Slot 2 để làm B ở Slot 3. R2 cần 8 cho C mà chỉ có 6, nên cũng phải sạc ở Slot 2 rồi làm C ở Slot 3. Hai robot cần K trong cùng Slot 2; bỏ C4 thì khả thi. |
| 6b | Như 6a, thêm trạm L | Khả thi | Slot 2: R1 sạc ở K, R2 sạc ở L (về depot còn 10). Slot 3: R1 làm B (còn 2), R2 làm C (còn 2). |

**Kiểm chứng:** mọi kết quả trên đã được kiểm bằng duyệt vét cạn trên đủ 5 loại hoạt động (direct, pre, post, charge, idle), script `kiem-chung/demo_brute_force.py`. Thêm hai mốc dùng cho Exp 3+: không trạm thì B_max = 27 vô nghiệm, 28 khả thi; với một trạm ở ngõ cụt cách depot x phút, bước 2 khả thi khi x ≤ 2 và vô nghiệm khi x = 3.

## Phần IV. Thiết kế hệ thống

### 13. Kiến trúc và các module

Hệ thống có 8 module chia làm 3 lớp: lõi thuật toán (M1–M3), mô hình bài toán (M4–M6), dữ liệu, thí nghiệm và giao diện (M7, M8). Thêm M0 dùng chung chứa các kiểu dữ liệu ở mục 14. Không còn lớp mô phỏng.

| **Lớp** | **Module** | **File** | **Trạng thái trong repo** |
|---|---|---|---|
| Chung | M0 – Kiểu dữ liệu | models.py, instance_io.py | Mới; đọc/ghi JSON theo mục 14 |
| Lõi | M1 – Tìm đường | search.py, grid.py | Đã có; thêm ô trạm sạc, bảng chặng |
| Lõi | M2 – Tìm đường có pin, energy map | search_energy.py, energy.py | Mới; energy map lấy lại thuật toán từ sim/energy.py |
| Lõi | M3 – Bộ giải CSP | csp.py | Đã có; thêm ràng buộc nhiều biến |
| Mô hình | M4 – Lịch Base | scheduling.py | Đã có |
| Mô hình | M5 – Lịch có pin | scheduling_energy.py | Mới |
| Mô hình | M6 – Tích hợp và chẩn đoán | planner.py | Đã có cho Base; thêm bản có pin và chẩn đoán |
| Dữ liệu, giao diện | M7 – Dữ liệu, sinh instance, thí nghiệm | data/, generator.py, experiments/, tests/brute_force.py | Có Exp 1, 2; thêm instance demo, Exp 1+ đến 4+, bộ duyệt vét cạn |
| Dữ liệu, giao diện | M8 – Giao diện 2 tab | app.py (Streamlit) | Gộp từ base_app.py |

Luồng tổng thể: **bản đồ → bảng chặng (M1) → CSP có pin (M5) → bộ giải (M3) → thời gian biểu hoặc nguyên nhân vô nghiệm (M6) → giao diện (M8)**. M2 là nhánh riêng cho truy vấn "tìm đường có pin" và lớp energy map, không nằm trên luồng xếp lịch.

#### 13.1 Lớp lõi

**M1 – Tìm đường (search.py)**

- Bài toán con 1 (mục 6): lưới 4 hướng; ô thường 1, chậm 5, kệ không đi được; depot, ô lấy hàng và trạm sạc 1; ô xuất phát 0.
- BFS, DFS, UCS, Greedy Best-First, A* (heuristic = Manhattan × chi phí nhỏ nhất mỗi bước).
- Output: đường đi hoặc "no path", số bước, tổng thời gian, node mở rộng, runtime.
- Bảng chặng: thời gian và pin của đường mà thuật toán đã chọn tìm được giữa depot, các ô lấy hàng và các trạm (UCS/A*: đường nhanh nhất; BFS/DFS/Greedy: xem cuối mục 6). Vì e = τ, pin = thời gian; vẫn lưu hai trường riêng.

**M2 – Tìm đường có pin (search_energy.py, energy.py)**

- Bài toán con 1b (mục 7): trạng thái (ô, pin); hành động đi (trừ pin) và sạc 1 phút tại trạm (cộng ρ, tối đa B_max). Cả 5 thuật toán; UCS và A* phải cùng chi phí.
- Energy map: năng lượng ít nhất từ mỗi ô tới trạm gần nhất và tới đích, tính bằng Dijkstra trên đồ thị ngược; dùng để cắt tỉa và để vẽ lớp energy map ở tab 2.
- Cắt tỉa trội: UCS/A* bỏ trạng thái cùng ô có pin không hơn và chi phí không thấp hơn; BFS/DFS/Greedy bỏ trạng thái cùng ô có pin không hơn trạng thái đã thăm.
- Là truy vấn độc lập (Exp 1+ và ô "Tìm đường có pin" ở tab 2). Kết luận "có đường nhưng không đủ pin" thuộc truy vấn này; M6 **không** gọi M2 (lý do ở mục 9).

**M3 – Bộ giải CSP (csp.py)**

- Backtracking; + MRV; + MRV + Forward Checking; có giới hạn thời gian, phân biệt timeout với vô nghiệm. MAC/AC-3 là tùy chọn và chỉ chạy trên ràng buộc hai biến.
- Thêm loại ràng buộc nhiều biến (global check), kiểm tra trên phép gán dở dang; forward checking áp dụng được cho nó.
- Đếm số lời gọi đệ quy, số backtrack, thời gian chạy theo quy ước ở mục 14.4.

#### 13.2 Lớp mô hình

**M4 – Lịch Base (scheduling.py)**

- Biến là task, miền là cặp (robot, slot); ràng buộc slot, cửa sổ, robot đủ điều kiện và sẵn sàng, 1 task/robot/slot, thứ tự.
- Round trip mỗi task lấy từ bảng chặng của M1, không gán sẵn.

**M5 – Lịch có pin (scheduling_energy.py)**

- Năm loại hoạt động và hàm chuyển pin (mục 8.1, 8.2), sạc tối đa (phút nguyên) trong thời gian dư.
- Biến task (robot, slot, chế độ) và biến sạc cho từng (robot, slot) (mục 8.3).
- Ràng buộc U1–U4, C1–C5 (mục 8.4–8.6); C5 bằng hàm BATTERY_OK (mục 10).
- Cờ refill để so sánh với bản dễ.

**M6 – Tích hợp và chẩn đoán (planner.py)**

- plan_base() như hiện tại; plan_energy() gọi M1 để lấy bảng chặng, dựng CSP của M5, giải bằng M3.
- Thời gian biểu có các lần sạc, giờ bắt đầu và kết thúc, pin đầu và cuối mỗi slot.
- Chẩn đoán vô nghiệm 5 bước (mục 9); không gọi M2.
- Hàm sửa instance để demo: đổi slot, đổi ô, đổi B_max hoặc b0, thêm hoặc bỏ trạm, bật/tắt refill.

#### 13.3 Lớp dữ liệu và giao diện

**M7 – Dữ liệu, sinh instance, thí nghiệm**

- data/assignment_instance.json: instance demo ở mục 12, energy tắt. Bản đồ cũ trong repo giữ lại làm instance phụ.
- data/assignment_energy.json: cùng bản đồ, energy bật, trạm K (trạm L có sẵn trong file nhưng tắt).
- generator.py: sinh bản đồ và instance ngẫu nhiên theo seed (kích thước, mật độ vật cản, số task, robot, slot, trạm, B_max).
- tests/brute_force.py: duyệt vét cạn trên đủ 5 loại hoạt động, dùng để kiểm M5 trên instance nhỏ.
- Script Exp 1, 2, 1+, 2+, 3+, 4+; ghi CSV và PNG vào results/.

**M8 – Giao diện 2 tab (app.py, Streamlit):** một trang, sidebar chung và hai tab. Chi tiết ở mục 15.

#### 13.4 Phần code cũ không còn dùng

Các thư mục warehouse/sim/, api/, dashboard/, service dashboard trong docker-compose, Exp 3–5 cũ và test của simulator, API được chuyển sang một nhánh lưu trữ, không nộp. Riêng thuật toán energy map trong sim/energy.py được chuyển sang energy.py để M2 dùng lại.

### 14. Hợp đồng giao tiếp giữa module

Phần này chốt định dạng instance và giao diện ràng buộc nhiều biến. Ai đổi một mục ở đây phải báo cả nhóm và sửa tài liệu này trước khi sửa code.

#### 14.1 Định dạng instance (JSON)

Tọa độ là [hàng, cột], đếm từ 0, hàng 0 ở trên. Slot đánh số từ 1. Lưới chỉ chứa địa hình; depot, ô lấy hàng và trạm khai báo bằng tọa độ để không trùng ký tự.

```json
{
  "name": "assignment_energy",
  "grid": ["#########", "####.####", "####.####", "##...####",
           "####.....", "...#~#...", "...#~#...", "........."],
  "terrain": {"#": "shelf", ".": "normal", "~": "slow"},
  "cost": {"normal": 1, "slow": 5},
  "depot": [3, 4],
  "slots": [16, 12, 16],
  "robots": [
    {"id": "R1", "available": [1, 2, 3], "B_max": 26, "b0": 26},
    {"id": "R2", "available": [1, 2, 3], "B_max": 26, "b0": 26}
  ],
  "tasks": [
    {"id": "A", "pickup": [7, 4], "eligible": ["R1", "R2"], "window": [1, 1], "after": []},
    {"id": "B", "pickup": [5, 8], "eligible": ["R1", "R2"], "window": [1, 3], "after": ["A"]},
    {"id": "C", "pickup": [4, 7], "eligible": ["R2"],       "window": [1, 3], "after": []},
    {"id": "D", "pickup": [7, 8], "eligible": ["R1", "R2"], "window": [1, 2], "after": []}
  ],
  "energy": {
    "enabled": true, "rho": 1, "mu": 0, "refill": false,
    "stations": [
      {"id": "K", "cell": [1, 4], "active": true},
      {"id": "L", "cell": [3, 2], "active": false}
    ]
  }
}
```

- Ô depot, ô lấy hàng, ô trạm trong `grid` phải là `.`; loader báo lỗi nếu không. Grid trong ví dụ chính là bản đồ ở mục 12.1 sau khi thay K, L, 0, A–D bằng `.`.
- `energy` vắng mặt hoặc `enabled: false` thì chạy Base; `B_max`, `b0` bị bỏ qua.
- `window` mặc định [1, số slot]; `available` mặc định mọi slot; `after` mặc định rỗng.

#### 14.2 Kiểu dữ liệu chung (models.py)

| **Kiểu** | **Trường chính** | **Do ai tạo** | **Ai dùng** |
|---|---|---|---|
| Instance | grid, depot, slots, robots, tasks, energy | M0 (instance_io.load) | Tất cả |
| SearchResult | found, path, moves, cost, expanded, time_ms | M1 | M6, M7, M8 |
| Leg | time, energy, path | M1 | M4, M5, M6, M8 |
| LegTable | dict[(id_u, id_v)] → Leg; id là "depot", id task, id trạm | M1 (build_leg_table) | M4, M5, M6 |
| EnergySearchResult | các trường của SearchResult + outcome ∈ {no_charge, with_charge, no_path, insufficient_battery}, charge_minutes, states_generated | M2 | M7, M8 |
| CSP | variables, domains, binary_constraints, global_checks | M4, M5 | M3 |
| SolveResult | status ∈ {solved, infeasible, timeout}, assignment, calls, backtracks, time_ms | M3 | M6, M7 |
| Plan | status, timetable (list TimetableRow), routes, legs, diagnosis, stats | M6 | M7, M8 |
| TimetableRow | slot, robot, activity ∈ {task, charge, idle}, task_id, mode ∈ {direct, pre, post, none}, station, start, end, charge_minutes, battery_start, battery_end | M6 | M8 |

#### 14.3 Chữ ký hàm

```python
# M1 search.py
search(grid, start, goal, algo) -> SearchResult           # algo: bfs|dfs|ucs|greedy|astar
build_leg_table(instance, algo="astar") -> LegTable
```

```python
# M2 search_energy.py
energy_search(instance, start, b_start, goal, algo,
              prune_energy_map=True, prune_dominance=True) -> EnergySearchResult
```

```python
# M3 csp.py
solve(csp, method, time_limit_s=10) -> SolveResult        # method: bt|bt_mrv|bt_mrv_fc|mac
#   binary_constraints: list[(var_x, var_y, fn(val_x, val_y) -> bool)]
#   global_checks:      list[(scope: set[var], fn(assignment, domains) -> bool)]
#   global_checks được gọi sau mỗi phép gán chạm scope; FC gọi thử từng giá trị còn lại.
```

```python
# M4, M5
build_base_csp(instance, legs) -> CSP
build_energy_csp(instance, legs, drop_battery=False, drop_station=False) -> CSP
```

```python
# M6 planner.py  (chỉ dùng M1, M3, M4, M5; không gọi M2)
plan_base(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10) -> Plan
plan_energy(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10) -> Plan
diagnose(instance, legs, method, time_limit_s) -> str     # một trong 5 nguyên nhân hoặc "chưa kết luận"
```

#### 14.4 Quy ước đo

- **Node mở rộng (search):** đếm mỗi lần lấy một trạng thái ra khỏi frontier mà không bị bỏ vì đã thăm hoặc bị trội, kể cả trạng thái đích.
- **Lời gọi (CSP):** mỗi lần vào hàm đệ quy. **Backtrack:** mỗi lần một lời gọi đệ quy trả về thất bại cho lời gọi cha.
- **Thời gian:** `time.perf_counter()`, chỉ bao quanh lời gọi thuật toán; không tính dựng CSP, đọc file, vẽ hình.
- **CSV kết quả:** mỗi dòng một lần chạy, cột `exp, instance_id, seed, size, algo_or_method, status, moves, cost, expanded, calls, backtracks, time_ms` cùng các cột riêng của từng Exp (ví dụ `B_max, stations, outcome, diagnosis`). Cột không áp dụng để trống.

### 15. Giao diện: một trang, hai tab

> **Cập nhật 16/12/2026 (sau MS15):** khi bảo vệ, nhóm demo bằng trang web `web/` (5 màn hình: Kho & lịch Base, Base + pin, Tìm đường từng bước, Thí nghiệm, Hỏi đáp bảo vệ). Trang web làm đủ mọi mục của tab 1 và tab 2 dưới đây; riêng việc chạy lại thí nghiệm chỉ có ở Streamlit. Trang Streamlit mô tả ở mục này được giữ làm dự phòng. Cách chạy và kịch bản demo: `docs/milestones/MS15-web-interactive-demo.md` mục 10.

Streamlit, mở bằng `streamlit run app.py`. Sidebar chung: thuật toán tìm đường, phương pháp CSP, giới hạn thời gian CSP.

**Tab 1 – Base: giải đề của thầy**

- Instance demo (mục 12), tự load khi mở tab.
- Bản đồ có đường đi của từng task; bảng round trip (đi, về, tổng, slot khả thi); thời gian biểu dạng Gantt; trạng thái solved, infeasible hoặc timeout.
- Kịch bản 4 bước của đề: (1) load kho mẫu, tính đường cho mọi task; (2) hiện lịch khả thi, vẽ từng chuyến đi về trong slot của nó; (3) đổi Slot 1 từ 16 xuống 15 phút → báo vô nghiệm (task A cần 16 phút, bắt buộc ở Slot 1); (4) khôi phục Slot 1, sửa vật cản hoặc tính khả dụng của robot → tính lại.
- Mục Thí nghiệm: bảng và biểu đồ Exp 1, Exp 2 đọc từ results/, có nút chạy bản nhanh.

**Tab 2 – Base + pin**

- Instance demo có trạm. Chỉnh được B_max, pin đầu của từng robot, tốc độ sạc, μ, bật/tắt từng trạm, bật/tắt refill.
- Bản đồ có trạm sạc và lớp energy map (pin cần để tới trạm gần nhất ở mỗi ô).
- Bảng chặng: thời gian, pin, các chế độ khả thi của từng task.
- Ô "Tìm đường có pin" (bài toán 1b, M2): chọn điểm đầu, pin đầu, đích và thuật toán → đường đi (có đoạn sạc), số phút, số phút sạc, kết luận (không cần sạc, nhờ sạc, không có đường, có đường nhưng không đủ pin). Ví dụ: từ depot với 5 pin tới A → có đường nhưng không đủ pin khi tắt cả hai trạm.
- Thời gian biểu Gantt có đoạn sạc; biểu đồ pin của từng robot qua các slot; trạng thái và nguyên nhân khi vô nghiệm.
- Kịch bản 6 bước, số liệu và giải thích ở bảng mục 12.2: (1) B_max = 30 → lịch giống tab 1; (2) B_max = 26 → R1 chỉ sạc ở Slot 2, B dời sang Slot 3, biểu đồ pin cho thấy lý do; (3) B_max = 15 → vô nghiệm, task A và D cần nhiều pin hơn khả năng; (4) khôi phục 26, tắt trạm K → thiếu pin theo chuỗi, không có trạm sạc; (5) bật refill → khả thi ngay; (6) tắt refill, bật lại K, đặt b0(R2) = 22 → thiếu trạm; bật trạm L → khả thi.
- Mục Thí nghiệm: bảng và biểu đồ Exp 1+ đến Exp 4+, có nút chạy bản nhanh.

## Phần V. Delivery và kế hoạch

### 16. Delivery

Nhóm nộp 5 thứ: robot làm đúng các tính năng ở mục 16.1, giao diện 2 tab (mục 15), kết quả thí nghiệm, báo cáo, và code kèm tài liệu chạy.

#### 16.1 Robot cần làm được gì

**Base:**

- Tìm đường đúng và rẻ nhất: né kệ, đi 4 hướng, chịu đi vòng tránh ô chậm nếu tổng thời gian thấp hơn.
- Báo "no path" khi kệ bị chặn kín.
- Nhận đúng việc, đúng giờ: 1 task mỗi slot, chuyến đi về gọn trong slot, đúng robot, đúng thứ tự và cửa sổ slot.
- Báo vô nghiệm rõ ràng, phân biệt với timeout.

**Base + pin:**

- Không để pin xuống dưới mức dự trữ ở bất kỳ chặng nào trong lịch.
- Tự chèn lần sạc khi cần: chọn sạc trước, sạc sau task, hay dùng cả slot để sạc; chọn trạm.
- Đổi phân công khi pin không đủ, ví dụ dời task B sang Slot 3 để Slot 2 dùng sạc.
- Không để 2 robot dùng chung 1 trạm trong cùng slot.
- Báo vô nghiệm kèm nguyên nhân: thiếu thời gian, thiếu pin cho một task, thiếu trạm, hoặc thiếu pin theo chuỗi slot; phân biệt với timeout.
- Tìm đường nhanh nhất có ghé trạm; báo "có đường nhưng không đủ pin" khi đúng như vậy.

#### 16.2 Thí nghiệm

| **Thí nghiệm** | **So sánh** | **Đo** |
|---|---|---|
| Exp 1 – Search (Base) | 5 thuật toán trên lưới 10×10, 20×20, 50×50; chi phí đều và không đều; nhiều mật độ vật cản; có ca không tới được | Tìm được không, số bước, chi phí, node mở rộng, ms |
| Exp 2 – CSP (Base) | 3 phương pháp; ca khả thi và vô nghiệm; tăng dần số task, robot, ràng buộc | Trạng thái, số lời gọi đệ quy, số backtrack, ms |
| Exp 1+ – Tìm đường có pin | 5 thuật toán trên trạng thái (ô, pin); nhiều mức B_max; 1, 2, 4 trạm; có và không có cắt tỉa | Như Exp 1, thêm số trạng thái so với Exp 1, số phút sạc, loại kết luận |
| Exp 2+ – CSP có pin | 3 phương pháp (+ MAC/AC-3 nếu làm) trên cùng instance có pin; tăng dần task, robot, slot, trạm | Như Exp 2, thêm nguyên nhân vô nghiệm |
| Exp 3+ – Ngưỡng pin | Quét B_max từ thấp lên cao, tính theo bội số round trip trung bình. Mốc kiểm tra trên instance demo: không trạm thì 27 vô nghiệm, 28 khả thi | % instance khả thi; lời gọi và thời gian trung vị của từng phương pháp; vị trí vùng khó nhất quanh ngưỡng |
| Exp 4+ – Bật/tắt ràng buộc | Refill so với pin mang qua slot; có và không có ràng buộc trạm; chỉ "chỉ sạc" so với đủ chế độ; có và không có kiểm tra trên phép gán dở dang | Số backtrack, thời gian, % khả thi; ràng buộc nào làm bài toán khó nhất |
| Exp 5+ – Quy mô đội robot (thêm 19/12/2026) | A: số robot × số trạm × B_max nhỏ nhất để hoàn thành cùng một khối lượng việc; B: 1 trạm có đủ cho 2 robot khi số task tăng; C: đặt 1 trạm ở từng ô; D: bảng chặng từ 5 thuật toán tìm đường | A: hệ số B_max nhỏ nhất theo (robot, trạm); B: % khả thi và nguyên nhân theo khối lượng; C: bản đồ nhiệt vị trí trạm; D: % khả thi, phút di chuyển (= pin) so với A* |

Mọi thí nghiệm dùng seed cố định, mỗi điểm dữ liệu chạy trên nhiều instance (mặc định 30), không tính thời gian vẽ hình.

#### 16.3 Báo cáo

- **Introduction:** bối cảnh kho, bài toán, mục tiêu, phạm vi; vì sao chọn nâng cấp bằng pin thay vì va chạm.
- **Problem formulation:** lấy từ Phần II của tài liệu này: tìm đường; CSP Base; mô hình pin, các loại hoạt động, hàm chuyển pin, ba tính chất; tìm đường trên (ô, pin); CSP có pin với ràng buộc theo chuỗi.
- **Method:** pseudocode 5 thuật toán search, 3 phương pháp CSP, tìm đường trên (ô, pin), BATTERY_OK, chẩn đoán vô nghiệm; kiến trúc hệ thống.
- **Experiments:** cách bố trí 7 thí nghiệm (gồm Exp 5+), seed, bộ sinh instance, quy ước đo.
- **Results:** bảng và biểu đồ.
- **Discussion:** khi nào heuristic không giúp; vì sao pin mang qua slot làm bài toán khó; vùng khó quanh ngưỡng B_max; cái giá của trạng thái (ô, pin); vì sao kiểm tra dở dang phải dùng cận trên đúng.
- **Conclusion và hạn chế:** theo mục 11; hướng phát triển.

#### 16.4 Nộp kèm

- Code Python theo 8 module và models.py, dữ liệu test (gồm instance demo) và script sinh instance với seed cố định.
- README: cách cài, chạy giao diện (trang web và Streamlit), chạy thí nghiệm, chạy test.
- Trang web `web/` (build bằng `uv run python web/build.py`; nên kèm bản Pyodide offline để demo không cần mạng).
- Docker / docker-compose với một service Streamlit (dự phòng).
- Video demo 2 phút.

### 17. Lịch 3 tuần và thứ tự cắt bớt

Đề cho 3 tuần. Ngày cụ thể điền khi biết hạn nộp (điểm còn mở số 2, mục 22).

| **Tuần** | **Mục tiêu** | **Mốc kết thúc tuần** |
|---|---|---|
| 1 | models.py, instance_io, M1, M3, M4, M6 bản Base, tab 1, instance demo; đối chiếu code cũ với hợp đồng giao tiếp | **Đóng băng Base:** checklist Base đạt trừ Exp 1, 2 đầy đủ; từ đây Base chỉ sửa lỗi |
| 2 | Exp 1, 2 đầy đủ; M2, M5, BATTERY_OK, tests/brute_force.py, plan_energy, chẩn đoán | Tab 2 chạy đủ 6 bước; M5 khớp duyệt vét cạn |
| 3 | Exp 1+ đến 4+, báo cáo, slide, Docker, video | Nộp bài |

**Nếu trễ, cắt theo thứ tự này** (cắt cái trên trước): MAC/AC-3; Exp 1+ chỉ còn UCS và A*; Exp 4+ chỉ còn hai cặp bật/tắt (refill, kiểm tra dở dang); lớp energy map trên bản đồ của tab 2. Không cắt: toàn bộ Base, M5, demo 6 bước, Exp 2+, Exp 3+.

### 18. Quy tắc làm việc chung

- Mỗi file có đúng một người phụ trách (theo mục 19). Người khác muốn sửa thì mở PR và người phụ trách duyệt.
- models.py và instance_io.py do TV4 phụ trách; đổi trường nào phải sửa mục 14 trong tài liệu này trước.
- Mỗi người làm trên nhánh riêng, merge vào nhánh chính qua PR; nhánh chính luôn chạy được `pytest` và `streamlit run app.py`.
- Test bắt buộc trước khi merge: acceptance test của đề (M1), UCS = A* về chi phí, Base + pin với pin vô hạn và không trạm cho đúng kết quả Base, M5 khớp duyệt vét cạn trên instance nhỏ, 7 tình huống của instance demo (mục 12.2).

### 19. Phân vai

Code được viết với sự hỗ trợ của AI. Mỗi người nhận 1 module nặng và 1 module nhẹ hoặc vừa, kèm thí nghiệm và phần báo cáo tương ứng, chịu trách nhiệm hiểu, kiểm tra, sửa và trình bày phần đó.

| **Thành viên** | **Vai** | **Module** | **Thí nghiệm** | **Phần báo cáo** |
|---|---|---|---|---|
| TV1 | Đường đi | M1 Tìm đường (vừa), M2 Tìm đường có pin (nặng) | Exp 1, Exp 1+ | Formulation và Method phần tìm đường, tìm đường có pin |
| TV2 | Bộ giải CSP | M3 Bộ giải CSP, thêm ràng buộc nhiều biến (nặng), M4 Lịch Base (nhẹ) | Exp 2, Exp 2+ | Formulation và Method phần CSP |
| TV3 | Mô hình pin | M5 Lịch có pin (nặng), tests/brute_force.py | Exp 3+ | Mô hình pin, hàm chuyển pin, ba tính chất; Introduction, Conclusion |
| TV4 | Tích hợp và thí nghiệm | M0 Kiểu dữ liệu (nhẹ), M6 Tích hợp và chẩn đoán (vừa), M7 Dữ liệu, sinh instance, khung thí nghiệm (vừa); **thuật toán BFS** ở cả Base và Base + pin (từ 19/12/2026, xem 19.3) | Exp 4+, Exp 5+; cột BFS của Exp 1, Exp 1+, Exp 5+ phần D; chạy lại toàn bộ để lấy số | Experiments, Results; pseudocode và phân tích BFS |
| TV5 | Giao diện và đóng gói | M8 Giao diện 2 tab và trang web (nặng); Docker, README, video; **thuật toán DFS** ở cả Base và Base + pin (từ 19/12/2026, xem 19.3) | Cột DFS của Exp 1, Exp 1+, Exp 5+ phần D | Ghép báo cáo, slide, dẫn demo; pseudocode và phân tích DFS |

**Vì sao cân bằng:** TV1 và TV2 giữ phần lõi được chấm điểm nhiều nhất (thuật toán đúng 30%) và mỗi người hai thí nghiệm. TV3 chỉ có một module nhưng đó là phần mới và khó nhất về mặt mô hình, kèm bộ duyệt vét cạn để kiểm chính module đó. TV4 không có module nặng nhưng gánh hợp đồng dữ liệu, chẩn đoán và chạy toàn bộ thí nghiệm để viết Results. TV5 làm giao diện nên chỉ ghép báo cáo.

#### 19.1 Ai phối hợp với ai

| **Cặp** | **Mức** | **Phối hợp về việc gì** |
|---|---|---|
| TV2 – TV3 | Rất chặt | global_checks trong bộ giải; BATTERY_OK và quy tắc slot đã biết/chưa biết; forward checking cho ràng buộc pin |
| TV1 – TV3 | Chặt | Bảng chặng thời gian và pin; energy map; trạm sạc trên bản đồ |
| TV3 – TV4 | Chặt | Trường energy trong JSON; chẩn đoán vô nghiệm 5 bước; tham số sinh instance cho Exp 3+ |
| TV2 – TV4 | Chặt | Exp 2 và Exp 2+; quy ước đếm lời gọi, backtrack, timeout |
| TV4 – TV5 | Chặt | Plan và TimetableRow cho hai tab; CSV kết quả cho mục thí nghiệm |
| TV1 – TV4 | Vừa | Bản đồ ngẫu nhiên cho Exp 1 và Exp 1+ |
| TV3 – TV5 | Vừa | Biểu đồ pin, đoạn sạc trên Gantt, lớp energy map |
| TV1 – TV5 | Nhẹ | Vẽ đường đi trên bản đồ; ô "Tìm đường có pin" |
| TV2 – TV5 | Nhẹ | Hiển thị thời gian biểu và trạng thái |

Phần Discussion cả nhóm cùng viết.

#### 19.3 Thay đổi phân công (19/12/2026): BFS cho TV4, DFS cho TV5

File `search.py` và `search_energy.py` vẫn do TV1 phụ trách (duyệt PR), nhưng trách nhiệm hiểu, kiểm tra, sửa và trình bày từng thuật toán chia như sau:

| **Phần** | **TV4 – BFS** | **TV5 – DFS** |
|---|---|---|
| Base (M1) | `search.bfs`: hàng đợi FIFO, tập đã thăm, kiểm tra đích khi lấy ra, vì sao ít bước nhất nhưng không ít phút nhất | `search.dfs`: ngăn xếp LIFO, tập đã thăm, thứ tự đẩy láng giềng, vì sao đường có thể rất dài |
| Bảng chặng và lịch (M5, M6) | Bảng chặng BFS trong `plan_base` và `plan_energy`; vì sao demo báo thiếu thời gian cho A, D | Bảng chặng DFS; vì sao demo báo thiếu thời gian cho cả 4 task |
| Tìm đường có pin (M2) | `_run_bfs` trên (ô, pin): BFS tối thiểu số hành động (đi + sạc); quy tắc trội cho BFS | `_run_dfs` trên (ô, pin); quy tắc trội cho DFS |
| Test | `tests/test_bfs.py` (gom mọi test BFS của Base và Base + pin) | `tests/test_dfs.py` |
| Thí nghiệm | Cột BFS của Exp 1, Exp 1+, Exp 5+ phần D | Cột DFS của Exp 1, Exp 1+, Exp 5+ phần D |
| Trang web | Dòng BFS trong bảng "Thuật toán nào dùng được với pin" và bảng so sánh 5 thuật toán | Dòng DFS tương ứng |
| Báo cáo | Pseudocode BFS, phân tích BFS trong Results/Discussion | Pseudocode DFS, phân tích DFS |

TV1 giữ UCS, Greedy, A*, heuristic, khung trạng thái (ô, pin), energy map và hai dạng cắt tỉa; TV1 trả lời các câu so sánh chéo (UCS = A*, vì sao A* mở ít node hơn).

#### 19.2 Toàn cảnh: delivery, module và người phụ trách

| **Delivery** | **Module** | **Phụ trách** | **Liên quan** |
|---|---|---|---|
| Kiểu dữ liệu, đọc instance | M0 | TV4 | Cả nhóm |
| Tìm đường đúng, rẻ nhất, báo no path | M1 | TV1 (UCS, Greedy, A*, heuristic); TV4 (BFS); TV5 (DFS) | TV2, TV3 |
| Tìm đường có pin, báo "có đường nhưng thiếu pin" | M2 | TV1 (khung (ô, pin), cắt tỉa, UCS, Greedy, A*); TV4 (BFS); TV5 (DFS) | TV3 |
| Nhận đúng việc, đúng giờ, báo vô nghiệm | M3, M4 | TV2 | TV1 |
| Lịch có pin, tự chèn lần sạc, trạm 1 robot/slot | M5 | TV3 | TV2, TV1 |
| Báo nguyên nhân vô nghiệm | M6 | TV4 | TV3, TV2 |
| Instance demo, bộ sinh instance, duyệt vét cạn | M7 | TV4 (duyệt vét cạn: TV3) | TV1, TV3 |
| Tab 1 Base: 4 bước của đề | M8 | TV5 | TV1, TV2 |
| Tab 2 Base + pin: 6 bước | M8 | TV5 | TV3, TV4 |
| Exp 1, Exp 1+ | M1, M2, M7 | TV1 | TV4 |
| Exp 2, Exp 2+ | M3, M4, M5, M7 | TV2 | TV4 |
| Exp 3+ | M5, M7 | TV3 | TV4 |
| Exp 4+ | M5, M6, M7 | TV4 | TV2, TV3 |
| Exp 5+ | M5, M6, M7 | TV4 (phần D: TV4 cột BFS, TV5 cột DFS) | TV3, TV5 |
| Introduction, Conclusion | — | TV3 | TV5 |
| Formulation và Method | — | TV1 (search), TV2 (CSP), TV3 (pin) | TV4 |
| Experiments, Results | — | TV4 | TV1, TV2, TV3 |
| Discussion | — | Cả nhóm | Cả nhóm |
| Ghép báo cáo, slide, README, Docker, video | — | TV5 | Cả nhóm |

### 20. Mỗi người học phần gì

Mỗi người nắm sâu module của mình và hiểu đủ module láng giềng để trả lời câu hỏi chéo. Ai cũng phải nói được luồng tổng thể ở mục 13.

**TV1 – Đường đi**

- **Học sâu:** BFS, DFS, UCS, Greedy, A*; heuristic admissible và vì sao UCS = A* về chi phí; trạng thái (ô, pin) và hành động sạc; vì sao heuristic vẫn admissible; cắt tỉa bằng energy map (Dijkstra ngược) và hai dạng cắt tỉa trội, vì sao không mất lời giải.
- **Hiểu thêm:** Bảng chặng được M5 dùng thế nào; bất đẳng thức tam giác và vì sao ghé trạm không làm chuyến ngắn hơn; vì sao chẩn đoán lịch không dùng bài toán 1b.
- **Câu có thể bị hỏi:** "Vì sao BFS ít bước hơn mà tốn thời gian hơn UCS?", "Thêm pin vào trạng thái thì không gian tăng bao nhiêu, cắt tỉa có làm mất lời giải không?"

**TV2 – Bộ giải CSP**

- **Học sâu:** Biến, miền, ràng buộc; backtracking, MRV, forward checking; timeout và vô nghiệm; ràng buộc nhiều biến; kiểm tra trên phép gán dở dang bằng cận trên lạc quan và vì sao bộ giải vẫn đầy đủ.
- **Hiểu thêm:** Hàm chuyển pin, Tính chất 1 (đơn điệu) và Tính chất 3 (cận trên một slot) ở mục 8.2.
- **Câu có thể bị hỏi:** "Vì sao Slot 1 = 15 phút thì vô nghiệm?", "Khi chưa gán hết, dựa vào đâu để cắt nhánh mà không bỏ sót lời giải?", "Vì sao biến sạc = không sạc chưa chắc là robot nghỉ?", "Vì sao MRV có lúc chậm hơn backtracking thuần?"

**TV3 – Mô hình pin**

- **Học sâu:** Các loại hoạt động, hàm chuyển pin, ba tính chất; biến sạc; ràng buộc trạm; 7 tình huống của instance demo; bộ duyệt vét cạn.
- **Hiểu thêm:** Bảng chặng của M1; global_checks của M3; chẩn đoán vô nghiệm của M6.
- **Câu có thể bị hỏi:** "Vì sao không cần biến 'sạc bao nhiêu'?", "Vì sao B_max = 26 thì B phải dời sang Slot 3?", "Vì sao pin đầy lại mỗi slot thì bài toán dễ?", "Vì sao b0(R2) = 22 thì cần hai trạm?"

**TV4 – Tích hợp và thí nghiệm**

- **Học sâu:** models.py và định dạng JSON; plan_base, plan_energy; chẩn đoán vô nghiệm 5 bước; bộ sinh instance theo seed; thiết kế 7 thí nghiệm, quy ước đo và cách bật/tắt ràng buộc; **BFS** ở Base (hàng đợi FIFO, ít bước nhất) và Base + pin (bảng chặng BFS, BFS trên (ô, pin)); Exp 5+.
- **Hiểu thêm:** Kết quả của cả 7 thí nghiệm để viết Results.
- **Câu có thể bị hỏi:** "Làm sao biết vô nghiệm do pin hay do thời gian?", "Ràng buộc nào làm bài toán khó nhất, số liệu nào chứng minh?", "Vì sao BFS ít bước hơn mà lịch Base + pin lại vô nghiệm?", "Doanh nghiệp cần bao nhiêu robot, trạm, pin để làm hết việc?"

**TV5 – Giao diện và đóng gói**

- **Học sâu:** Streamlit (tab, session state, sidebar); vẽ bản đồ, Gantt, biểu đồ pin; Docker Compose.
- **Hiểu thêm:** Nội dung các phần báo cáo để ghép và làm slide; mỗi nút trên giao diện gọi hàm nào.
- **Học thêm (từ 19/12/2026):** **DFS** ở Base (ngăn xếp LIFO, thứ tự láng giềng) và Base + pin (bảng chặng DFS, DFS trên (ô, pin)).
- **Câu có thể bị hỏi:** "Đổi B_max trên giao diện thì phía sau chạy những gì?", "Kết quả thí nghiệm trên tab lấy từ đâu?", "Vì sao DFS đi đường dài và tốn pin hơn?", "Chọn DFS ở tab Base + pin thì lịch thay đổi thế nào?"

**Cách học**

- Nhờ AI giải thích code module của mình từng đoạn.
- Tự sửa một tham số (heuristic, B_max, μ, số trạm, vị trí trạm), đoán trước kết quả rồi chạy kiểm tra.
- Viết sẵn câu trả lời cho các câu có thể bị hỏi.
- Mỗi người giảng lại module của mình cho cả nhóm trong 10 phút, người khác hỏi vặn.

### 21. Tiêu chí chấm điểm và hoàn thành

Điểm môn học chấm theo đề. Base phải đạt đủ trước; Base + pin dùng để làm sâu thêm phần Formulation, thí nghiệm và Discussion.

| **Tiêu chí (theo đề)** | **Trọng số** | **Người chính** | **Base + pin đóng góp gì** |
|---|---|---|---|
| Cài đặt thuật toán và tính đúng | 30% | TV1, TV2 | Tìm đường trên (ô, pin); ràng buộc nhiều biến có kiểm tra dở dang |
| Thí nghiệm so sánh | 25% | TV1, TV2, TV3, TV4 | Exp 1+ đến Exp 4+ |
| Problem formulation | 20% | TV1, TV2, TV3 | Mô hình pin, hàm chuyển, CSP có pin |
| Phân tích và thảo luận | 15% | Cả nhóm | Nguồn gốc độ khó, vùng ngưỡng, cái giá của trạng thái có pin |
| Demo và thuyết trình | 10% | TV5 dẫn, cả nhóm trả lời | Tab 2, 6 bước |

**Checklist Base**

- 5 thuật toán search qua hết acceptance test; UCS và A* cùng chi phí trên mọi bản đồ test
- 3 phương pháp CSP ra cùng kết luận khả thi/vô nghiệm; phân biệt được timeout
- Instance demo cho đúng round trip 16/12/8/16, BFS 4 bước/12 phút và A* 8 bước/8 phút tới A, và một lịch khả thi
- Tab 1 chạy đủ 4 bước, kể cả ca Slot 1 = 15 phút báo vô nghiệm
- Exp 1 và Exp 2 đầy đủ, chạy lại bằng seed ra đúng số
- Báo cáo có formulation, pseudocode, kết quả và phân tích

**Checklist Base + pin**

- Pin vô hạn và không có trạm thì cho đúng kết quả của Base trên mọi instance test
- Mọi lịch trả về: pin không xuống dưới μ ở bất kỳ chặng nào (có test kiểm tra độc lập)
- Không có 2 robot dùng chung 1 trạm trong cùng slot
- 3 phương pháp CSP ra cùng kết luận trên instance có pin; kiểm tra dở dang không cắt mất lời giải (so với duyệt vét cạn **đủ 5 loại hoạt động, gồm sạc trước và sạc sau**, trên ít nhất 300 instance nhỏ)
- Có test riêng cho trường hợp biến sạc = không sạc nhưng task gán sau ở chế độ sạc sau (ví dụ ở mục 8.6)
- Tìm đường có pin: 5 thuật toán qua test; A* và UCS cùng chi phí; phân biệt "không có đường" với "thiếu pin"
- Chẩn đoán vô nghiệm đúng nguyên nhân trên 7 tình huống của instance demo (mục 12.2)
- Tab 2 chạy đủ 6 bước
- Exp 1+ đến Exp 4+ đầy đủ, chạy lại bằng seed ra đúng số
- README, Docker, video demo 2 phút
- Mỗi thành viên giảng lại được module của mình

### 22. Điểm còn cần cân nhắc

Mọi điểm khác đã được chốt trong tài liệu này. Chỉ còn ba điểm cần người ngoài nhóm hoặc thông tin nhóm chưa có:

- **Quy định của môn về dùng AI viết code.** Đề yêu cầu thuật toán search và CSP phải tự cài. Cần hỏi giảng viên trong tuần 1 xem code do AI viết rồi nhóm hiểu và sửa có được tính là "tự cài" không, và có cần ghi chú trong báo cáo không. Nếu không được, M1–M5 phải viết lại bằng tay và nên cắt Base + pin theo thứ tự ở mục 17.
- **Ngày bắt đầu và hạn nộp thật.** Lịch ở mục 17 tính theo tuần; điền ngày cụ thể khi biết.
- **Code Base đang có trong repo.** Tài liệu này chưa đối chiếu với code thật. Tuần 1, TV4 kiểm xem search.py, csp.py, scheduling.py, planner.py hiện có khớp hợp đồng giao tiếp (mục 14) tới đâu và ghi lại phần phải sửa.

## Phụ lục A. Thay đổi từ v1 sang v2

Gộp từ phụ lục của hai bản v2. Số mục ở cột đầu là số mục của tài liệu này.

| **Mục** | **Thay đổi** | **Lý do** |
|---|---|---|
| 8.6, 10 | Sửa cách xác định slot "đã biết" trong ACTIVITY | Bản v1 coi Y = none là nghỉ quá sớm, có thể cắt mất lời giải |
| 2, 4, 8.4 | "Slot hạn chót" thành cửa sổ [e_t, l_t] | Đề yêu cầu "time windows"; giữ Base là trường hợp riêng |
| 4, 8.6 | Định nghĩa cờ refill | Demo bước 5 và Exp 4+ dùng nhưng bản v1 chưa định nghĩa |
| 4 | Chốt e = τ | Tránh bài toán hai tiêu chí khi tính bảng chặng |
| 7, 10 | Cả 5 thuật toán chạy trên (ô, pin); quy tắc trội cho từng loại | Khớp với Exp 1+ |
| 8.2 | Δ làm tròn lên, ghi B_max(r), thêm Tính chất 3 | Thời gian nguyên, robot có thể khác dung lượng, làm cơ sở cho cận trên |
| 8.4 | U3, U4 dùng cận b̄_j(r) | Lọc chặt hơn khi b0 < B_max, vẫn không mất lời giải |
| 8.6 | MAC chỉ chạy trên C1–C4 | C5 là ràng buộc nhiều biến |
| 9 | Bước 2 liệt kê mọi task; bước 5 báo khi K = ∅ | Khớp output thật (B_max = 15 báo cả A và D) |
| 7, 9, 13 | Bài toán 1b là truy vấn độc lập, không thuộc chẩn đoán vô nghiệm, và lý do | Bản v1 viết 1b "dùng để chẩn đoán" nhưng 5 bước chẩn đoán không gọi 1b |
| 12 | Bản đồ cụ thể, trạm ở ngõ cụt, thêm bước 6a/6b | Kết quả demo không còn phụ thuộc vị trí trạm; có số cho bước xung đột trạm |
| 13 | Thêm M0 (models.py, instance_io.py), tests/brute_force.py | Có chỗ cho hợp đồng dữ liệu và bộ kiểm chứng |
| 14 (mới) | JSON instance, kiểu dữ liệu, chữ ký hàm, quy ước đo, cột CSV | Chốt hai thứ trước đây ghi là "phải chốt đầu tiên" |
| 17, 18 (mới) | Mốc đóng băng Base, thứ tự cắt bớt, chủ sở hữu file, test trước khi merge | Cả nhóm không phải chốt lại |
| 19 | TV3 thêm bộ duyệt vét cạn, TV4 thêm M0 | Cân bằng theo module mới |
| 21 | Duyệt vét cạn phải gồm sạc trước/sau; test riêng cho lỗi ACTIVITY | Bắt đúng lỗi của v1 |
| 22 (mới) | 3 điểm còn mở |  |

## Phụ lục B. Ghi chú hợp nhất (14/12/2026)

- Hai bản v2 gộp thành một; hai file gốc giữ nguyên trong thư mục v2/.
- Bỏ trùng: phần "Problem formulation tóm tắt" của bản tóm tắt project (đã có đầy đủ ở Phần II); hai bảng demo gộp thành bảng ở mục 12.2; bản đồ demo chỉ còn ở mục 12.1; kịch bản tab 2 ở mục 15 trỏ về bảng 12.2 thay vì chép lại; giả định chung và hạn chế trỏ về mục 5 và mục 11.
- Tham chiếu "formulation v2 mục 6.6 / mục 7 / mục 9" đổi thành mục 8.6 / mục 9 / mục 10 của tài liệu này.
- **Sửa cho nhất quán:** bản tóm tắt v2 ghi plan_energy() "gọi M1, M2 để lấy bảng chặng", trái với quy tắc M6 không gọi M2. Bản này ghi plan_energy() chỉ gọi M1; bảng kiểu dữ liệu bỏ M6 khỏi bên dùng EnergySearchResult và thêm M6 vào bên dùng LegTable.
- Thuật ngữ thống nhất: "Base + pin" cho phần nâng cao; tên hoạt động direct/pre/post/charge/idle kèm tên tiếng Việt (đi thẳng, sạc trước, sạc sau, chỉ sạc, nghỉ) định nghĩa một lần ở mục 8.1; "bài toán con 1b" và "tìm đường có pin" chỉ cùng một thứ (M2).
- Thêm đường dẫn tới các script kiểm chứng trong v2/kiem-chung/.

## Phụ lục C. Thay đổi ngày 19/12/2026

| **Mục** | **Thay đổi** | **Lý do** |
|---|---|---|
| 6, 13 | Bảng chặng của Base + pin được tính bằng cả 5 thuật toán; BFS, DFS, Greedy được ghi rõ là không tối ưu và có thể phá bất đẳng thức tam giác | Trước đây tab Base + pin cho chọn BFS/DFS/Greedy nhưng lặng lẽ chạy A*; nay chạy đúng thuật toán đã chọn và giải thích ảnh hưởng tới thời gian và pin |
| 16.2 | Thêm Exp 5+ (quy mô đội robot, trạm sạc, B_max; vị trí trạm; ảnh hưởng của thuật toán tìm đường) | Cho kết quả pin ý nghĩa thực tế: doanh nghiệp cần bao nhiêu robot, trạm, dung lượng pin |
| 19, 19.2, 19.3, 20 | TV4 phụ trách BFS, TV5 phụ trách DFS ở cả Base và Base + pin | Phân công lại theo nhóm |
