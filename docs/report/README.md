# Khung báo cáo — Smart Warehouse Robot Simulator (Base + pin)

> Tài liệu này là **khung sườn báo cáo** bám sát mục 16.3 và phân công mục 19 trong
> [`docs/spec/SPEC-base-pin.md`](../spec/SPEC-base-pin.md) cùng yêu cầu đề bài tại
> [`docs/spec/ASSIGNMENT.md`](../spec/ASSIGNMENT.md). Tài liệu **không** viết sẵn văn bản phân
> tích — mỗi thành viên tự viết phần của mình dựa trên đặc tả, mã giả trong
> [`pseudocode.md`](pseudocode.md), 6 bảng số liệu tại [`tables/`](tables/) và 17 biểu đồ trong
> [`results/`](../../results/).

## Bảng phân công tổng quát (đặc tả §19 & §19.2)

| Mục báo cáo | Người phụ trách chính | Phối hợp / rà soát | Nguồn tham chiếu chính |
|---|---|---|---|
| 1. Giới thiệu (*Introduction*) | **TV3** | TV5 (ghép báo cáo) | `SPEC-base-pin.md` §1–§3; `ASSIGNMENT.md` |
| 2. Mô hình hóa bài toán (*Problem formulation*) | **TV1** (search, 1b), **TV2** (CSP Base), **TV3** (pin, CSP có pin) | TV4 (hợp đồng dữ liệu) | `SPEC-base-pin.md` §3–§8, §12.1 |
| 3. Phương pháp và thiết kế hệ thống (*Method*) | **TV1** (M1–M2), **TV2** (M3–M4), **TV3** (M5, BF), **TV4** (M0, M6), **TV5** (M8) | Cả nhóm | `SPEC-base-pin.md` §9–§10, §13–§15; `ARCHITECTURE.md`; [`pseudocode.md`](pseudocode.md) |
| 4. Thiết kế thí nghiệm (*Experiments*) | **TV4** | TV1 (Exp 1/1+), TV2 (Exp 2/2+), TV3 (Exp 3+) | `SPEC-base-pin.md` §14.4, §16.2; `ARCHITECTURE.md` §8 |
| 5. Kết quả thí nghiệm (*Results*) | **TV4** | TV1–TV3 (kiểm số liệu từng Exp) | [`tables/`](tables/); [`results/README.md`](../../results/README.md) |
| 6. Phân tích và thảo luận (*Discussion*) | **Cả nhóm (TV1–TV5)** | Cả nhóm | `SPEC-base-pin.md` §16.3, §20 |
| 7. Kết luận và hạn chế (*Conclusion and limitations*) | **TV3** | TV5 (ghép báo cáo) | `SPEC-base-pin.md` §11, §16.1, §21; [`CHECKLIST.md`](../CHECKLIST.md) |
| Ghép báo cáo, slide, video demo 2 phút | **TV5** | Cả nhóm | `SPEC-base-pin.md` §15, §16.4, §19 |

> **Cập nhật lại bảng số liệu khi cần:** chạy `uv run python -m experiments.make_report_tables`
> sau khi chạy `uv run python -m experiments.run_all`.

---

## 1. Giới thiệu (*Introduction*)

- **Phụ trách:** **TV3** (phối hợp **TV5** khi biên tập tổng thể — đặc tả §19, §19.2).
- **Nội dung cần viết:**
  - Bối cảnh vận hành kho thông minh: đội robot xuất phát từ depot, đi tới ô lấy hàng và quay về qua lưới có kệ hàng và lối đi hẹp/chậm (`ASSIGNMENT.md`; `SPEC-base-pin.md` §1).
  - Phát biểu bài toán gốc (**Base**) của môn Nhập môn Trí tuệ Nhân tạo (Chương 3): tích hợp tìm đường (state-space search) và xếp lịch CSP có chứng minh vô nghiệm và phân biệt timeout (`SPEC-base-pin.md` §1–§2).
  - Mục tiêu và phạm vi sản phẩm: 6 hạng mục Base (B1–B6) và 6 hạng mục mở rộng **Base + pin** (P1–P6); nêu rõ các nội dung ngoài phạm vi (va chạm đa robot, điều khiển robot vật lý, mô phỏng theo tick, tối ưu toàn cục lịch) (`SPEC-base-pin.md` §2).
  - Lý do chọn nâng cấp bằng **pin hữu hạn mang qua slot và trạm sạc tách khỏi depot** thay vì tránh va chạm đa robot (đề bài ghi rõ va chạm ngoài phạm vi; pin giữ nguyên kiến trúc lõi M1/M3 nhưng tạo ra bài toán khó thực chất và kiểm chứng được đầy đủ — `SPEC-base-pin.md` §1, §3).
- **Bảng / hình nên đưa vào:**
  - Hình minh họa mục tiêu sản phẩm và luồng dữ liệu hai module: [`figure-1.png`](../spec/img/figure-1.png), [`figure-3.png`](../spec/img/figure-3.png) (hoặc ảnh chụp thực tế giao diện 2 tab của ứng dụng Streamlit).
  - Bảng tóm tắt phạm vi B1–B6 và P1–P6 (chuyển thể từ `SPEC-base-pin.md` §2).

---

## 2. Mô hình hóa bài toán (*Problem formulation*)

- **Phụ trách:** **TV1** (tìm đường M1 và tìm đường có pin M2), **TV2** (CSP Base M4), **TV3** (mô hình pin, 5 loại hoạt động, hàm chuyển `F_a`, 3 tính chất và CSP có pin M5) — đặc tả §19, §19.2.
- **Nội dung cần viết:**
  - **Dữ liệu đầu vào và giả định:** bảng ký hiệu (`G`, `τ(c)`, `e(c) = τ(c)`, `d`, `K`, `S`, `R`, `T`, `ρ`, `μ`, `refill`) và 8 giả định A1–A8 (`SPEC-base-pin.md` §4–§5). Quan hệ *Base là trường hợp riêng* khi `B_max = ∞` và `K = ∅` (§3).
  - **Bài toán con 1 — Tìm đường trên lưới (TV1):** trạng thái `c`, 4 hành động đi (lên/xuống/trái/phải), chi phí đi vào `τ(c)`, kiểm tra đích, heuristic `h(c) = Manhattan(c, goal) × min τ` (chứng minh admissible & consistent), và **bảng chặng** `T(u, v), E(u, v)` cùng bất đẳng thức tam giác (`SPEC-base-pin.md` §6).
  - **Bài toán con 1b — Tìm đường có pin trên `(ô, pin)` (TV1):** câu hỏi truy vấn độc lập (vì sao không dùng trong CSP và chẩn đoán), trạng thái `(c, b)`, hành động đi và sạc 1 phút tại `K`, heuristic `h(c, b)`, 2 quy tắc cắt tỉa (energy map bằng Dijkstra ngược; cắt tỉa trội cho UCS/A* và BFS/DFS/Greedy), kích thước không gian trạng thái và 4 kết luận (`no_charge`, `with_charge`, `no_path`, `insufficient_battery`) (`SPEC-base-pin.md` §7).
  - **Bài toán con 2 — CSP Base (TV2):** biến task `t`, miền `(r, j)`, ràng buộc đơn (U1–U2) và ràng buộc đôi (C1 xung đột robot-slot, C2 thứ tự) (`ASSIGNMENT.md` Module 2; `SPEC-base-pin.md` §2, §8).
  - **Mở rộng CSP có pin (TV3):**
    - 5 loại hoạt động (`direct`, `pre`, `post`, `charge`, `idle`) cùng công thức `τ_a, E1, E2` (`SPEC-base-pin.md` §8.1).
    - Hàm chuyển pin `F_a(b)` với `Δ = min(⌈(B − b1)/ρ⌉, L_j − τ_a)` và **3 tính chất** (đơn điệu, sạc tối đa là trội, cận trên một slot `min(B, b + ρ·L_j)`) (`SPEC-base-pin.md` §8.2).
    - Biến `X_t` và biến sạc `Y_(r,j)`, miền giá trị (`SPEC-base-pin.md` §8.3).
    - Ràng buộc đơn U1–U4 với cận trên `b̄_j(r)` (§8.4), ràng buộc đôi C1–C4 (§8.5), ràng buộc chuỗi nhiều biến C5 cùng cờ `refill` và quy tắc phân loại slot Đã biết / Chưa biết tránh lỗi bản v1 (§8.6), kích thước không gian tìm kiếm (§8.7).
  - **Instance demo dùng chung:** bản đồ 8×9 (2 trạm ngõ cụt `K`, `L`) và bảng chặng chuẩn (`SPEC-base-pin.md` §12.1).
- **Bảng / hình nên đưa vào:**
  - Hình minh họa BFS vs A* trên địa hình có trọng số: [`figure-2.png`](../spec/img/figure-2.png).
  - Bảng ký hiệu đầu vào (§4), bảng 5 loại hoạt động (§8.1), bảng ràng buộc U1–U4 & C1–C5 (§8.4–§8.6), sơ đồ bản đồ demo và bảng chặng (§12.1).

---

## 3. Phương pháp và thiết kế hệ thống (*Method*)

- **Phụ trách:** **TV1** (M1, M2), **TV2** (M3, M4), **TV3** (M5, bộ duyệt vét cạn), **TV4** (M0, M6 chẩn đoán 5 bước), **TV5** (M8 giao diện 2 tab) — đặc tả §19, §19.2.
- **Nội dung cần viết:**
  - **Kiến trúc tổng thể 3 lớp, 8 module + M0:** luồng dữ liệu `data → M1 (LegTable) → M4/M5 (CSP) → M3 (solve) → M6 (Plan/Diagnosis) → M8 (Streamlit)` và nhánh độc lập `M2` cho truy vấn tìm đường có pin + lớp energy map; nguyên tắc tách tầng (lõi `warehouse/` chỉ dùng thư viện chuẩn Python; M6 không gọi M2) (`SPEC-base-pin.md` §9, §13, Phụ lục B; `ARCHITECTURE.md` §1).
  - **Thuật toán tìm đường M1 (TV1):** BFS, DFS, UCS, Greedy Best-First, A*; quy ước late goal test, thứ tự kề lên/xuống/trái/phải và phá hòa FIFO (`SPEC-base-pin.md` §6, §14.4; `ARCHITECTURE.md` §5.3, C9).
  - **Bộ giải CSP M3 (TV2):** Backtracking, Backtracking + MRV (đếm giá trị hợp lệ theo phép gán hiện tại — C8; phá hòa bậc + thứ tự khai báo), Backtracking + MRV + Forward Checking hỗ trợ `global_checks` copy-on-write, xử lý `timeout` và quy ước đếm `calls`/`backtracks` (`SPEC-base-pin.md` §8.6, §14.4; `ARCHITECTURE.md` §5.4, C7–C8).
  - **Tìm đường trên `(ô, pin)` M2 (TV1):** Dijkstra ngược tạo energy map, hàm sinh trạng thái, cắt tỉa energy map và hai dạng cắt tỉa trội (`SPEC-base-pin.md` §7, §10; `ARCHITECTURE.md` §5.9, §5.11).
  - **Ràng buộc chuỗi `BATTERY_OK` / `ACTIVITY` M5 và kiểm chứng độc lập (TV3):** lập luận bảo toàn tính đầy đủ khi kiểm tra dở dang; đối chiếu với bộ duyệt vét cạn độc lập (`tests/brute_force.py`, 320 instance nhỏ đủ 5 loại hoạt động) và bộ kiểm tra từng ô độc lập (`tests/schedule_validator.py`) (`SPEC-base-pin.md` §8.6, §10; `ARCHITECTURE.md` §7).
  - **Chẩn đoán vô nghiệm 5 bước M6 (TV4):** thứ tự 5 bước nới lỏng dừng sớm (`task_time_or_base`, `task_battery`, `base_infeasible`, `station_shortage`, `chain_battery` + `no_stations`, và `inconclusive` khi timeout); giải thích vì sao không dùng M2 (`SPEC-base-pin.md` §9; `ARCHITECTURE.md` §5.6).
  - **Giao diện 2 tab M8 (TV5):** thiết kế sidebar dùng chung, Tab 1 Base (kịch bản 4 bước, chỉnh sửa trực tiếp, JSON I/O), Tab 2 Base + pin (kịch bản 6 bước / 7 tình huống, lớp energy map, Gantt có đoạn sạc, biểu đồ pin, ô truy vấn M2, mục thí nghiệm) (`SPEC-base-pin.md` §15; `ARCHITECTURE.md` §9).
- **Bảng / hình nên đưa vào:**
  - Toàn bộ mã giả chuẩn khớp mã nguồn: [`pseudocode.md`](pseudocode.md) (5 thuật toán search, BT/MRV/FC, tìm đường `(ô, pin)`, `BATTERY_OK`/`ACTIVITY`, chẩn đoán 5 bước).
  - Sơ đồ kiến trúc module (`ARCHITECTURE.md` §1) và bảng hợp đồng kiểu dữ liệu (`SPEC-base-pin.md` §14.2).
  - Bảng 7 tình huống kịch bản demo (`SPEC-base-pin.md` §12.2).

---

## 4. Thiết kế thí nghiệm (*Experiments*)

- **Phụ trách:** **TV4** (chính), phối hợp **TV1** (Exp 1, Exp 1+), **TV2** (Exp 2, Exp 2+), **TV3** (Exp 3+) — đặc tả §19, §19.2.
- **Nội dung cần viết:**
  - Mục tiêu và bố trí chi tiết 6 thí nghiệm: **Exp 1**, **Exp 2**, **Exp 1+**, **Exp 2+**, **Exp 3+**, **Exp 4+** (tham số kích thước, mật độ, số task/robot/slot/trạm, mức pin `level` / `α`, 4 biến thể ablation) (`SPEC-base-pin.md` §16.2; `ARCHITECTURE.md` §8).
  - Bộ sinh instance tất định theo seed (`warehouse/generator.py`): cách đặt điểm trên thành phần liên thông lớn nhất, hiệu chuẩn độ dài slot `max_rt + randint(0, 4)` để tránh rỗng miền tầm thường ở Exp 2, công thức `B_max` và bộ lọc chỉ giữ instance Base-feasible ở Exp 3+ & Exp 4+ (`ARCHITECTURE.md` §5.8, §8).
  - Số mẫu (mặc định 30 seed mỗi điểm dữ liệu), giới hạn thời gian CSP (10 s), quy ước đo `expanded`, `calls`, `backtracks`, `time_ms` bằng `time.perf_counter()` loại trừ khâu dựng CSP/đọc file/vẽ hình (`SPEC-base-pin.md` §14.4).
  - Môi trường chạy (Python 3.12, `uv`) và lệnh tái lập chính xác (`uv run python -m experiments.run_all --seed 0`).
- **Bảng / hình nên đưa vào:**
  - Bảng tổng hợp thiết kế 6 thí nghiệm (`SPEC-base-pin.md` §16.2).
  - Tham chiếu tổng quan cấu hình và thời gian chạy tại [`results/README.md`](../../results/README.md).

---

## 5. Kết quả thí nghiệm (*Results*)

- **Phụ trách:** **TV4** (tổng hợp và kiểm nhất quán số liệu), **TV1–TV3** rà soát các thí nghiệm phụ trách — đặc tả §19, §19.2.
- **Nội dung cần viết (trình bày khách quan các xu hướng đo được từ bảng và biểu đồ; để phần giải thích sâu sang Mục 6):**
  - **5.1 Exp 1 (Search Base):** so sánh 5 thuật toán trên lưới 10×10, 20×20, 50×50 (chi phí đều vs không đều), tỷ số chi phí so với UCS, số node mở rộng, thời gian, kiểm tra UCS = A* (`0` sai lệch) và tỷ lệ phát hiện ca không tới được (`100%`).
  - **5.2 Exp 2 (CSP Base):** so sánh `bt`, `bt_mrv`, `bt_mrv_fc` theo họ `tasks` và `robots` ở hai mức `low`/`high` (tỷ lệ khả thi, số lời gọi trung vị/trung bình/cực đại, backtrack, thời gian, `0` mâu thuẫn kết luận).
  - **5.3 Exp 1+ (Tìm đường `(ô, pin)`):** độ phình không gian trạng thái `state_ratio` so với M1, mức giảm node và thời gian khi bật `energy_map`, `dominance` và `both`, phân bố 4 kết luận theo mức pin `{0.5, 0.75, 1.0, 1.5} × E*` và số trạm `1/2/4`, kiểm tra UCS = A* (`0` sai lệch).
  - **5.4 Exp 2+ (CSP Base + pin):** so sánh 3 phương pháp trên 4 họ (`tasks`, `robots`, `slots`, `stations`), số timeout ở `n_tasks = 8`, và phân bố chẩn đoán vô nghiệm 5 bước.
  - **5.5 Exp 3+ (Ngưỡng dung lượng pin `B_max`):** đường cong `% khả thi` và chi phí giải theo `α ∈ [0.5, 4.0]`, vị trí vùng khó nhất quanh ngưỡng, cùng bảng kiểm chứng các mốc demo (`27` vs `28` không trạm; `x1, x2` vs `x3`).
  - **5.6 Exp 4+ (Bật/tắt ràng buộc — ablation):** so sánh `default` với `refill=on`, `c4_station=off`, `modes=charge_only`, `partial_check=off` trên cả 3 phương pháp (Δ% khả thi, backtrack, tỷ số thời gian).
- **Bảng và biểu đồ cần đưa vào:**
  - **Exp 1:**
    - Bảng: [`tables/exp1_search.md`](tables/exp1_search.md)
    - Hình: [`exp1_search_expanded.png`](../../results/exp1_search_expanded.png), [`exp1_search_cost_ratio.png`](../../results/exp1_search_cost_ratio.png), [`exp1_search_time.png`](../../results/exp1_search_time.png)
  - **Exp 2:**
    - Bảng: [`tables/exp2_csp.md`](tables/exp2_csp.md)
    - Hình: [`exp2_csp_calls.png`](../../results/exp2_csp_calls.png), [`exp2_csp_time.png`](../../results/exp2_csp_time.png), [`exp2_csp_status.png`](../../results/exp2_csp_status.png)
  - **Exp 1+:**
    - Bảng: [`tables/exp1p_energy_search.md`](tables/exp1p_energy_search.md)
    - Hình: [`exp1p_energy_search_expanded.png`](../../results/exp1p_energy_search_expanded.png), [`exp1p_energy_search_state_ratio.png`](../../results/exp1p_energy_search_state_ratio.png), [`exp1p_energy_search_outcomes.png`](../../results/exp1p_energy_search_outcomes.png)
  - **Exp 2+:**
    - Bảng: [`tables/exp2p_energy_csp.md`](tables/exp2p_energy_csp.md)
    - Hình: [`exp2p_energy_csp_calls.png`](../../results/exp2p_energy_csp_calls.png), [`exp2p_energy_csp_time.png`](../../results/exp2p_energy_csp_time.png), [`exp2p_energy_csp_status.png`](../../results/exp2p_energy_csp_status.png), [`exp2p_energy_csp_diagnosis.png`](../../results/exp2p_energy_csp_diagnosis.png)
  - **Exp 3+:**
    - Bảng: [`tables/exp3p_threshold.md`](tables/exp3p_threshold.md)
    - Hình: [`exp3p_threshold_feasible.png`](../../results/exp3p_threshold_feasible.png), [`exp3p_threshold_calls.png`](../../results/exp3p_threshold_calls.png)
  - **Exp 4+:**
    - Bảng: [`tables/exp4p_ablation.md`](tables/exp4p_ablation.md)
    - Hình: [`exp4p_ablation_solved.png`](../../results/exp4p_ablation_solved.png), [`exp4p_ablation_cost.png`](../../results/exp4p_ablation_cost.png)

---

## 6. Phân tích và thảo luận (*Discussion*)

- **Phụ trách:** **Cả nhóm (TV1–TV5)** cùng viết (đặc tả §19.1, §19.2).
- **Nội dung cần viết (5 câu hỏi phân tích cốt lõi theo đặc tả §16.3; không viết sẵn văn mẫu ở khung này):**
  - **Khi nào heuristic không giúp (hoặc chậm hơn về thời gian thực):** phân tích đánh đổi giữa số node/lời gọi và chi phí tính heuristic ở từng nút — đối chiếu `bt_mrv` vs `bt` trên instance nhỏ trong Exp 2 & Exp 2+, chi phí tính trước 2 lần Dijkstra ngược của `energy_map` trên lưới 10×10/20×20 trong Exp 1+, và chất lượng đường của Greedy trên địa hình có ô chậm trong Exp 1 (`ASSIGNMENT.md` §Exp 2; `SPEC-base-pin.md` §16.3, §20).
  - **Vì sao pin mang qua slot làm bài toán khó:** phân tích sự suy yếu của lọc miền đơn U3 khi phải liên kết qua nhiều slot bằng ràng buộc toàn cục C5 (`SPEC-base-pin.md` §8.7), so sánh trực tiếp `default` vs `refill=on` trong Exp 4+ và tình huống demo Bước 4 vs Bước 5 (§12.2).
  - **Vùng khó quanh ngưỡng `B_max` (hiện tượng chuyển pha *easy–hard–easy*):** lý giải vì sao ở `α` rất thấp bài toán bị loại nhanh bởi U3 (`calls = 0`), ở `α` cao dễ tìm nghiệm ngay không cần sạc, còn ở vùng chuyển pha (`α ≈ 1.75–2.0`) cây tìm kiếm phải quay lui nhiều nhất để chứng minh vô nghiệm hoặc ghép lịch sạc; đối chiếu ngưỡng `27/28` và khoảng cách trạm `x1/x2/x3` trong Exp 3+ (`SPEC-base-pin.md` §12.2, §16.3).
  - **Cái giá của không gian trạng thái `(ô, pin)` và hiệu quả cắt tỉa:** phân tích độ phình theo `|ô| × (B_max − μ + 1)` (`SPEC-base-pin.md` §7), so sánh tác dụng bổ trợ giữa `energy_map` và `dominance` khi tăng kích thước lưới từ 10×10 lên 50×50 trong Exp 1+, cùng lưu ý về tính không đơn điệu cục bộ của DFS khi cắt tỉa trội.
  - **Vì sao kiểm tra dở dang phải dùng cận trên đúng:** phân tích lỗi bản v1 khi coi sớm `Y_(r,j) = none` là `idle` dẫn tới cắt mất nghiệm có `pre`/`post` (`SPEC-base-pin.md` §8.6, Phụ lục A), vai trò của Tính chất 1 & 3 trong chứng minh tính đầy đủ (§8.2), và cái giá khi tắt kiểm tra dở dang (`partial_check=off` trong Exp 4+).
- **Bảng / hình tham chiếu chéo:** dùng trực tiếp các bảng tại [`tables/`](tables/) và các biểu đồ ở Mục 5.

---

## 7. Kết luận và hạn chế (*Conclusion and limitations*)

- **Phụ trách:** **TV3** (phối hợp **TV5** khi ghép báo cáo — đặc tả §19, §19.2).
- **Nội dung cần viết:**
  - **Kết luận:** tóm tắt hệ thống hoàn chỉnh đã xây dựng cho Base và Base + pin (đối chiếu tiêu chí chức năng §16.1 và kiểm chứng độc lập §21).
  - **Hạn chế của mô hình (đặc tả §11):**
    1. Trạm sạc bị giữ trọn cả slot (giả định thận trọng A6 — có thể báo vô nghiệm khi lịch theo từng phút vẫn khả thi).
    2. Mỗi hoạt động trong một slot chỉ ghé tối đa một trạm (A4), khác với truy vấn độc lập M2.
    3. Robot phải quay về depot vào cuối mỗi slot (A3, giữ tương thích với Base).
    4. Sạc tuyến tính, đứng chờ không tiêu hao pin, và đồng nhất `e(c) = τ(c)` (A2, A5).
    5. Không xét va chạm đa robot, thời gian lấy/dỡ hàng bằng 0 và thời gian di chuyển tất định (A1, A8).
  - **Hướng phát triển:** lập lịch theo mốc thời gian liên tục/từng phút cho trạm sạc, tối ưu hàm mục tiêu (tổng thời gian / tổng năng lượng / cân bằng tải), tích hợp tránh va chạm đa robot (MAPF), lập lịch đơn hàng trực tuyến (online), và bổ sung thuật toán lọc cung MAC/AC-3 (đã thiết kế sẵn ở `SPEC-base-pin.md` §8.6, MS13).
- **Bảng / hình nên đưa vào:**
  - Tóm tắt mức độ hoàn thành các tiêu chí kiểm chứng từ [`docs/CHECKLIST.md`](../CHECKLIST.md).

---

## Ghi chú hoàn thiện hồ sơ nộp bài (TV5 — đặc tả §16.4)

- [ ] Tập hợp đầy đủ văn bản 7 mục từ TV1–TV5, chuẩn hóa ký hiệu và đánh số hình/bảng thống nhất.
- [ ] Gắn đầy đủ mã giả từ [`pseudocode.md`](pseudocode.md), bảng từ [`tables/`](tables/) và hình từ [`results/`](../../results/).
- [ ] Kiểm tra lại demo trực tiếp trên trang web `web/` (màn hình 1: 4 bước; màn hình 2: 6 bước; màn hình 3: phát lại BFS cạnh A*), mở sẵn Streamlit ở tab khác để dự phòng, và quay video demo 2 phút.
- [ ] Trước buổi bảo vệ: `uv run python web/build.py`, chuẩn bị Pyodide offline (`docs/milestones/MS15-web-interactive-demo.md` mục 10), mở thử và thấy "bản offline" ở góc phải.
- [ ] Chạy thử `docker compose build && docker compose up -d` và kiểm tra `/_stcore/health` trên máy có cài Docker.
- [ ] Mỗi thành viên ôn luyện và trình bày thử 10 phút cho module phụ trách (đặc tả §20).
