# Ôn tập bảo vệ — TV1 đến TV4

> Soạn ngày 16/12/2026 từ [`spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md) (§19–§20 phân vai) và code
> thật trong repo. Mọi con số "trên màn hình" dưới đây đã được chạy lại bằng `plan_base`,
> `plan_energy`, `search` và `energy_search` trên instance demo, phương pháp `bt_mrv_fc`, bảng chặng A*.
> Đường dẫn dạng `file.py:dòng` mở thẳng tới hàm cần đọc. TV5 (giao diện, đóng gói) không nằm trong
> tài liệu này.
>
> **Lưu ý MS14:** panel "Tìm đường — so sánh 5 thuật toán", "Kiểm tra lịch", bảng sửa task, dời trạm và
> nhập/xuất JSON đang nằm trong thư mục làm việc, **chưa duyệt**. Các mục đó có thể đổi chút trước buổi
> bảo vệ.

Mỗi phần có 6 mục: **A** kiến thức phải học · **B** code phải đọc (theo thứ tự) · **C** chỗ cần chỉ trên
trang demo · **D** thí nghiệm và số liệu · **E** câu hỏi có thể bị hỏi, kèm ý trả lời · **F** bài tự kiểm.

---

## 0. Phần chung — cả 4 người đều phải nói được

### 0.1 Luồng tổng thể (§13)

```text
JSON → instance_io → Instance → grid/search → LegTable (bảng chặng)
     → scheduling (Base) | scheduling_energy + battery (có pin) → CSP
     → csp.solve → SolveResult → planner (Plan, TimetableRow, Diagnosis) → ui / experiments
Nhánh riêng: energy + search_energy (tìm đường có pin, lớp energy map, Exp 1+) — planner KHÔNG gọi.
```

Câu một dòng: *bộ tìm đường tính thời gian và pin của mọi chặng; CSP chỉ đọc bảng chặng đó để gán
task vào (robot, slot); planner ghép lại thành thời gian biểu, hoặc chứng minh vô nghiệm và nói vì sao.*

### 0.2 Năm điều ai cũng phải trả lời được

| Điều | Nói gì | Bằng chứng trong repo |
|---|---|---|
| Không hard-code | Scheduler chỉ đọc `LegTable`; đổi bản đồ là thời gian đi-về đổi theo | [`test_planner_base.py:129`](../tests/test_planner_base.py#L129) `test_durations_come_from_legs_not_hardcoded` |
| Tự cài thuật toán | `warehouse/` chỉ import thư viện chuẩn; cấm networkx, python-constraint, ortools… | [`test_architecture.py`](../tests/test_architecture.py) kiểm bằng AST |
| 3 trạng thái | `solved`, `infeasible` (đã duyệt hết cây ⇒ chứng minh), `timeout` (hết giờ ⇒ chưa kết luận) | [`csp.py:229`](../warehouse/csp.py#L229) |
| Base là trường hợp riêng | Pin vô hạn và không trạm ⇒ mọi ràng buộc pin luôn đúng, Y chỉ còn "không sạc", X chỉ còn `direct` ⇒ ra đúng kết quả Base (§3) | [`test_scheduling_energy.py:307`](../tests/test_scheduling_energy.py#L307) |
| Kiểm chứng độc lập | 3 bộ kiểm không dùng code được kiểm: `tests/brute_force.py` (vét cạn), `tests/schedule_validator.py` (đi lại từng ô), `ui/validation.py` (6 điều kiện của đề) | [`test_brute_force_agreement.py:49`](../tests/test_brute_force_agreement.py#L49) |

**Điểm còn mở §22:** code được viết với AI hỗ trợ. Hội đồng có thể hỏi "em tự cài à?". Câu trả lời an
toàn nhất là giảng được từng dòng của module mình, nên phần B dưới đây là bắt buộc.

### 0.3 Bản đồ demo và bảng chặng (§12.1) — thuộc lòng

```text
#########     depot 0 = (3,4)   A = (7,4)   B = (5,8)   C = (4,7)   D = (7,8)
####K####     K = (1,4)  L = (3,2): hai trạm ở ngõ cụt, cách depot 2 phút
####.####     ~ = ô chậm 5 phút; mọi ô đi được khác 1 phút; ô xuất phát 0
##L.0####
####...C.     Đi-về: A 16 · B 12 · C 8 · D 16 (phút = pin, vì e = τ)
...#~#..B     Slot: 16 · 12 · 16 phút (bắt đầu lúc 0, 16, 28)
...#~#...     A cửa sổ [1,1] · D [1,2] · B sau A · C chỉ R2 làm
....A...D
```

| từ \ tới | depot | A | B | C | D | K | L |
|---|---|---|---|---|---|---|---|
| depot | 0 | 8 | 6 | 4 | 8 | 2 | 2 |
| K, L | 2 | 10 | 8 | 6 | 10 | — | 4 |

Vì trạm nằm sau depot, mọi đường từ trạm phải qua depot: T(k, p) = T(d, p) + 2. Chế độ sạc trước/sau
luôn tốn thêm đúng 4 phút.

### 0.4 Bản đồ trang demo — khu vực nào, ai giải thích

Chạy: `uv run streamlit run app.py`. Ảnh chụp tham khảo trong [`milestones/img/`](milestones/img/).

| Khu vực trên trang | Phía sau gọi gì | Người trả lời chính |
|---|---|---|
| Thanh bên: thuật toán tìm đường | `build_leg_table(instance, algo)` | **TV1** |
| Thanh bên: phương pháp CSP, giới hạn thời gian | `csp.solve(csp, method, time_limit_s)` | **TV2** |
| **Tab 1** — 5 nút kịch bản + banner "Đang chạy" (kỳ vọng vs thực tế) | `demo.BASE_STEPS`, `planner.with_*` | TV2 (vì sao), **TV4** (cơ chế) |
| Tab 1 — "Chỉnh dữ liệu" (độ dài slot, robot sẵn sàng, đổi ô, bảng task) | `with_slot_length`, `with_robot_availability`, `with_cell`, `ui/task_editor.py` | **TV4** |
| Tab 1 — "Kết quả": nhãn trạng thái, chẩn đoán, 4 số đo | `plan_base` → `stats`, `explain_base_infeasibility` | **TV2** (calls, backtrack), TV4 (chẩn đoán) |
| Tab 1 — "Bản đồ kho và lộ trình" | `Plan.routes` từ đường trong bảng chặng | **TV1** |
| Tab 1 — "Bảng chặng đi-về" (đi, về, tổng, slot khả thi) | `round_trip_table`, `feasible_slots` | **TV1**, TV2 |
| Tab 1 — "Thời gian biểu", "Kiểm tra lịch", Gantt | `Plan.timetable`, `ui/validation.base_checks` | **TV2** |
| Tab 1 — "Tìm đường — so sánh 5 thuật toán" (MS14) | `ui/route_panel.run_all_algorithms` → `search` ×5 | **TV1** |
| Tab 1 — "Thí nghiệm (Exp 1, Exp 2)" | đọc `results/*.csv`, nút chạy nhanh | **TV1** (Exp 1), **TV2** (Exp 2), TV4 (khung) |
| **Tab 2** — 7 nút kịch bản + banner | `demo.ENERGY_STEPS` | **TV3** (vì sao), TV4 (chẩn đoán) |
| Tab 2 — "Thông số pin" (B_max, b0, ρ, μ, bật/tắt trạm, refill) | `with_battery`, `with_charge_params`, `with_station_active`, `with_refill` | **TV3** (ý nghĩa), TV4 (cơ chế) |
| Tab 2 — "Chỉnh trạm và dữ liệu" (dời trạm, JSON, MS14) | `with_station_cell`, `instance_io` | **TV4** |
| Tab 2 — "Kết quả lịch" + nguyên nhân vô nghiệm | `plan_energy` → `diagnose_detail` (5 bước) | **TV4**, TV3 |
| Tab 2 — "Thời gian biểu chi tiết" (chế độ, trạm, phút sạc, pin đầu/cuối) | `plan_energy` phát lại pin bằng `battery.transition` | **TV3** |
| Tab 2 — Bản đồ + ô "lớp energy map" | `energy.energy_map_matrix` | **TV1** |
| Tab 2 — Gantt có đoạn sạc, biểu đồ pin | `planner.activity_segments`, `ui/draw.draw_battery` | **TV3** |
| Tab 2 — "Ma trận chặng" | `Plan.legs` | **TV1** |
| Tab 2 — "Bảng chế độ hoạt động" | `planner.mode_table` | **TV3** |
| Tab 2 — "Tìm đường có pin (truy vấn độc lập M2)" | `search_energy.energy_search` | **TV1** |
| Tab 2 — "Thí nghiệm (Exp 1+ … 4+)" | `results/exp*p_*.csv` | TV1 (1+), TV2 (2+), TV3 (3+), **TV4** (4+) |

---

## 1. TV1 — Đường đi (M1 Tìm đường, M2 Tìm đường có pin · Exp 1, Exp 1+)

### A. Kiến thức phải học

1. **Bài toán tìm kiếm (§6):** trạng thái = ô; hành động = đi sang 4 ô kề không phải kệ; chi phí bước =
   τ(ô **đi vào**) (ô xuất phát tốn 0); kiểm tra đích c = goal.
2. **Năm thuật toán** — nắm frontier và tính chất:

   | Thuật toán | Frontier | Đầy đủ | Tối ưu theo thời gian |
   |---|---|---|---|
   | BFS | hàng đợi FIFO | có | không (chỉ tối thiểu **số bước**) |
   | DFS | ngăn xếp LIFO | có (lưới hữu hạn, có tập đã thăm) | không |
   | UCS | hàng đợi ưu tiên theo g | có | **có** |
   | Greedy | hàng đợi ưu tiên theo h | có | không |
   | A* | hàng đợi ưu tiên theo f = g + h | có | **có**, vì h admissible và consistent |

3. **Heuristic** h(c) = Manhattan(c, goal) × min τ. Admissible vì mỗi bước tốn ít nhất min τ và cần ít nhất
   Manhattan bước. Consistent vì đi một bước h giảm tối đa min τ ≤ τ(ô đi vào). Nếu nhân với 5 (τ ô
   chậm) thì h ước lượng lố ⇒ A* mất tối ưu.
4. **Quy ước của nhóm:** kiểm tra đích khi **pop** cho cả 5 thuật toán (C9); thứ tự ô kề lên, xuống,
   trái, phải; hòa ưu tiên phá bằng bộ đếm chèn (FIFO); `expanded` đếm mỗi lần pop không bị bỏ, kể cả
   đích; start = goal ⇒ `expanded = 1`.
5. **Bảng chặng:** thời gian (và pin) của đường nhanh nhất giữa mọi cặp điểm {depot, ô lấy hàng, trạm}.
   Tính bằng UCS/A* vì cần đường rẻ nhất. Không giả định đối xứng (tính cả hai chiều). e = τ nhưng vẫn lưu
   hai trường riêng. **Bất đẳng thức tam giác** T(u,k) + T(k,v) ≥ T(u,v) ⇒ ghé trạm không bao giờ làm
   chuyến ngắn hơn.
6. **Bài toán 1b — tìm đường có pin (§7):** trạng thái (ô, pin). Hành động đi: b − e(n) ≥ μ. Hành động sạc:
   chỉ ở trạm và b < B, pin thành min(B, b + ρ), tốn 1 phút. Cả 5 thuật toán chạy trên cùng không gian.
   Heuristic giữ nguyên và vẫn admissible/consistent (bỏ qua pin và sạc chỉ làm ước lượng thấp hơn; sạc
   tốn 1 phút mà không đổi h). Kích thước tối đa |ô| × (B − μ + 1).
7. **Energy map:** e_g(c), e_K(c) = năng lượng ít nhất từ c tới đích / tới trạm gần nhất. Tính **một lần**
   bằng Dijkstra nhiều nguồn trên **đồ thị ngược** (chi phí tính theo ô đi vào nên cạnh ngược v→u nặng
   e(v)).
8. **Hai cách cắt tỉa và vì sao không mất lời giải:**
   - Energy map: bỏ (c, b) nếu b − μ < min(e_g(c), e_K(c)) — từ đó không tới được đích, cũng không tới
     được trạm nào để sạc, nên không có đường nào đi tiếp.
   - Trội: UCS/A* bỏ (c, b, g) nếu đã có (c, b′, g′) với b′ ≥ b và g′ ≤ g (biên Pareto) — trạng thái kia
     làm được mọi việc trạng thái này làm, với chi phí không cao hơn, nên vẫn tối ưu. BFS/DFS/Greedy bỏ
     nếu đã thăm (c, b′) với b′ ≥ b — chỉ giữ tính tìm thấy.
9. **Bốn kết luận:** `no_charge`, `with_charge`, `no_path` (lưới không nối), `insufficient_battery` (lưới
   nối nhưng thiếu pin). Phân biệt hai loại cuối bằng một lần BFS Base.
10. **Vì sao chẩn đoán lịch không dùng 1b (§9):** 1b không giới hạn thời gian slot và được ghé nhiều trạm;
    CSP giới hạn mỗi hoạt động trong 1 slot, tối đa 1 trạm. "Tới được nhờ sạc" ở 1b không có nghĩa là xếp
    được vào lịch.
11. **C12:** `plan_energy` chỉ nhận `ucs`/`astar`; tab 1 cho chọn cả 5 nhưng cảnh báo khi chọn thuật toán
    không tối ưu.

### B. Code phải đọc (theo thứ tự)

| # | Chỗ | Đọc để hiểu |
|---|---|---|
| 1 | [`grid.py:11`](../warehouse/grid.py#L11), [`tau:107`](../warehouse/grid.py#L107), [`energy:114`](../warehouse/grid.py#L114), [`neighbors:119`](../warehouse/grid.py#L119), [`min_tau:130`](../warehouse/grid.py#L130) | thứ tự ô kề, chi phí ô, min τ cho heuristic |
| 2 | [`search.py:20`](../warehouse/search.py#L20) `heuristic` | Manhattan × min τ |
| 3 | [`search.py:78`](../warehouse/search.py#L78) `bfs` | đánh dấu khi **đẩy** vào hàng đợi, kiểm tra đích khi pop |
| 4 | [`search.py:102`](../warehouse/search.py#L102) `dfs` | đẩy ngược thứ tự ô kề để "lên" được pop trước |
| 5 | [`search.py:131`](../warehouse/search.py#L131) `ucs` | `best_g`, tập `closed`, bộ đếm `tie` |
| 6 | [`search.py:165`](../warehouse/search.py#L165) `greedy` | cha cố định ở lần phát hiện đầu |
| 7 | [`search.py:195`](../warehouse/search.py#L195) `astar` | giống UCS, ưu tiên theo g + h |
| 8 | [`search.py:260`](../warehouse/search.py#L260) `build_leg_table` | cache theo cặp ô có hướng; chặng không tới được là `Leg(None, None, ())` |
| 9 | [`energy.py:17`](../warehouse/energy.py#L17) `reverse_dijkstra` | Dijkstra nhiều nguồn trên đồ thị ngược |
| 10 | [`search_energy.py:87`](../warehouse/search_energy.py#L87) `_build_min_energy_map` | min(e_g, e_K) |
| 11 | [`search_energy.py:107`](../warehouse/search_energy.py#L107) `_successors` | hành động đi (có cắt tỉa energy map) rồi hành động sạc |
| 12 | [`search_energy.py:140`](../warehouse/search_energy.py#L140), [`:145`](../warehouse/search_energy.py#L145) | kiểm tra trội và biên Pareto |
| 13 | [`search_energy.py:155`](../warehouse/search_energy.py#L155) `_run_bfs`, [`:337`](../warehouse/search_energy.py#L337) `_run_weighted` (UCS/A*) | hai dạng trội |
| 14 | [`search_energy.py:413`](../warehouse/search_energy.py#L413), [`:475`](../warehouse/search_energy.py#L475) | dựng lại đường, đếm phút sạc; phân loại `no_path` / `insufficient_battery` |
| 15 | [`search_energy.py:491`](../warehouse/search_energy.py#L491) `energy_search` | hàm công khai, cờ `prune_energy_map`, `prune_dominance` |
| 16 | [`ui/route_panel.py:135`](../ui/route_panel.py#L135) (MS14) | panel so sánh 5 thuật toán gọi `search` thế nào |

Test nên đọc: [`test_search.py:150`](../tests/test_search.py#L150) (địa hình có trọng số: BFS vs UCS/A*),
[`:173`](../tests/test_search.py#L173) (UCS = A* trên bản đồ ngẫu nhiên),
[`:216`](../tests/test_search.py#L216) (số demo), [`test_energy_map.py:24`](../tests/test_energy_map.py#L24)
(energy map khớp UCS), [`test_search_energy.py:202–289`](../tests/test_search_energy.py#L202) (số demo, 4 tổ
hợp cắt tỉa).

### C. Trên trang demo

- **Panel "So sánh 5 thuật toán" (tab 1), depot → A** (số đã chạy):

  | Thuật toán | Số bước | Phút | Node mở rộng |
  |---|---|---|---|
  | BFS | 4 | 12 | 11 |
  | DFS | 4 | 12 | 7 |
  | UCS | 8 | 8 | 21 |
  | Greedy | 4 | 12 | 5 |
  | A* | 8 | 8 | 14 |

  Chỉ vào bản đồ: BFS/DFS/Greedy đi thẳng xuống qua 2 ô `~` (2 × 5 + 2 = 12 phút); UCS/A* đi vòng 8 ô thường
  = 8 phút. A* mở 14 node so với UCS 21: heuristic dẫn hướng. Khớp Figure 2 của đề.
- **Thanh bên → chọn BFS ở tab 1:** lịch thành **vô nghiệm**, vì bảng chặng BFS cho A và D đi-về 24 phút >
  16. Ý cần nói: bảng chặng phải tối ưu; vì vậy tab 2 tự chuyển về A* (`ui/state.resolve_energy_algo`, C12).
  Ảnh: [`MS04-bfs-warning.jpg`](milestones/img/MS04-bfs-warning.jpg).
- **"Bảng chặng đi-về" (tab 1):** đi 8 + về 8 = 16 cho A; cột "slot khả thi" A [1], B [2, 3], C [1, 2, 3], D [1].
- **"Ma trận chặng" (tab 2):** hàng K = hàng depot + 2.
- **Ô "lớp energy map" (tab 2):** mỗi ô ghi pin ít nhất để tới trạm gần nhất; tắt hết trạm thì mọi ô ∞.
  Ảnh: [`MS10-step6a-energy-layer.jpg`](milestones/img/MS10-step6a-energy-layer.jpg).
- **Form "Tìm đường có pin" (tab 2)**, B_max 26, ρ 1, μ 0:

  | Đầu vào | Kết luận | Phút | Phút sạc | Giải thích |
  |---|---|---|---|---|
  | depot, pin 5 → A, trạm K bật | `with_charge` | 19 | 7 | depot→K 2 (còn 3), sạc 7 lên 10, K→A 10 (còn 0) |
  | như trên, tắt K | `insufficient_battery` | — | — | lưới nối nhưng 5 < 8 |
  | depot, pin 26 → A | `no_charge` | 8 | 0 | đi thẳng |
  | depot, pin 7 → A, K bật | `with_charge` | 17 | 5 | 2 + 5 + 10 |

  Pin 5, A*, bật cả hai cắt tỉa: 58 node mở rộng, 70 trạng thái sinh ra (UCS 98/117, BFS 102/119). Ảnh:
  [`MS10-path-query.jpg`](milestones/img/MS10-path-query.jpg).

### D. Thí nghiệm

- **Exp 1** ([`exp1_search.py:82`](../experiments/exp1_search.py#L82)): 5 thuật toán, lưới 10/20/50, mật
  độ kệ 0,1/0,2/0,3, chi phí đều và không đều, 30 seed, cộng ca bị bọc kín. Kết quả
  ([`results/README.md`](../results/README.md)): UCS = A* lệch **0** lần; nhận ra 100% ca không tới được.
  Lưới 50×50 có ô chậm: A* mở trung bình 333,6 node so với UCS 1234,7 (ít hơn 3,7 lần); BFS 45,4 bước/72,1
  phút so với UCS 48,4 bước/53,2 phút (đắt hơn 1,38 lần); Greedy mở 68,9 node nhưng đắt hơn 1,52 lần; DFS
  đắt hơn 17,3 lần.
- **Exp 1+** ([`exp1p_energy_search.py:119`](../experiments/exp1p_energy_search.py#L119)): 5 thuật toán ×
  4 kiểu cắt tỉa × lưới 10/20/50 × 1/2/4 trạm × 4 mức pin (0,5; 0,75; 1; 1,5 × E*), 21.600 lượt. UCS = A*
  lệch 0. A* mở trung bình 1870,9 node khi không cắt tỉa, còn 407,8 khi bật cả hai (giảm 4,59 lần). Với cả
  hai cắt tỉa, số trạng thái chỉ gấp 1,78 lần bài Base, xa dưới mức B_max lần theo lý thuyết. Mức 0,75 × E*:
  38,9% phải sạc, 61,1% thiếu pin.

### E. Câu hỏi có thể bị hỏi

- **"Vì sao BFS ít bước hơn mà tốn thời gian hơn UCS?"** BFS tối thiểu số cạnh, coi mọi bước như nhau;
  ô chậm tốn 5 phút. Demo: BFS 4 bước/12 phút, UCS 8 bước/8 phút. Exp 1 50×50: 45,4 bước/72,1 phút so với
  48,4/53,2.
- **"Thêm pin vào trạng thái thì không gian tăng bao nhiêu? Cắt tỉa có làm mất lời giải không?"** Tối đa
  |ô| × (B − μ + 1); đo được chỉ 1,78 lần nhờ cắt tỉa. Không mất: energy map chỉ bỏ trạng thái chắc chắn
  không tới được đích hay trạm; trội chỉ bỏ trạng thái kém hơn một trạng thái đã có cả về pin lẫn chi phí.
- **"Heuristic còn admissible khi có pin và sạc không?"** Có: h bỏ qua pin và thời gian sạc nên chỉ thấp
  hơn chi phí thật; hành động sạc tốn 1 phút, không đổi h, nên vẫn consistent.
- **"Vì sao kiểm tra đích khi pop chứ không khi đẩy?"** Với UCS/A*, lúc đẩy đích chưa chắc là đường rẻ
  nhất; chỉ khi pop mới chắc. Nhóm áp dụng cho cả 5 để đếm `expanded` thống nhất.
- **"Vì sao energy map dùng Dijkstra ngược?"** Cần khoảng cách từ **mọi** ô tới một đích: chạy một lần từ
  đích trên đồ thị ngược thay vì chạy từ từng ô. Chi phí là ô đi vào nên cạnh ngược mang e của ô đầu.
- **"Ghé trạm có làm chuyến ngắn hơn không?"** Không, bất đẳng thức tam giác.
- **"1b báo tới được nhờ sạc mà lịch vẫn vô nghiệm, có mâu thuẫn không?"** Không: hai câu hỏi khác nhau
  (xem A.10).
- **"Vì sao Greedy mở ít node mà không tối ưu?"** Chỉ nhìn h, bỏ qua g đã đi, nên lao qua ô chậm.

### F. Tự kiểm

- `uv run pytest tests/test_grid.py tests/test_search.py tests/test_leg_table.py tests/test_energy_map.py tests/test_search_energy.py -q`
- Trên tab 1, sửa ô (6, 6) thành kệ: đoán trước A đi-về thành 20 phút và lịch vô nghiệm (bước 4b).
- Trong form tab 2, tắt từng cắt tỉa và so số node mở rộng; giải thích vì sao kết luận không đổi.

---

## 2. TV2 — Bộ giải CSP (M3 Bộ giải, M4 Lịch Base · Exp 2, Exp 2+)

### A. Kiến thức phải học

1. **CSP:** biến, miền, ràng buộc đơn / đôi / nhiều biến. **CSP Base:** biến = task; giá trị = (robot,
   slot). U1 (robot đủ điều kiện, sẵn sàng, slot trong cửa sổ [e_t, l_t]) và U2 (đi-về ≤ L_j) lọc miền
   trước khi giải. Ràng buộc đôi C1 (mỗi robot tối đa 1 task mỗi slot) và C2 (u trước t ⇒ slot_u < slot_t).
2. **Backtracking:** chọn biến, thử từng giá trị nhất quán, đệ quy, gỡ khi thất bại. Đầy đủ: duyệt hết cây
   mà không có lời giải ⇒ **chứng minh** vô nghiệm.
3. **MRV:** chọn biến còn ít giá trị hợp lệ nhất ("fail first"). Bản `bt_mrv` **đếm giá trị hợp lệ theo
   phép gán hiện tại** (C8); hòa thì chọn biến có bậc lớn hơn (nhiều ràng buộc tới biến chưa gán), rồi theo
   thứ tự khai báo.
4. **Forward checking:** sau mỗi phép gán, lọc miền các biến chưa gán nối với biến vừa gán; miền nào rỗng ⇒
   quay lui ngay, **không tạo lời gọi con**. `bt_mrv_fc` dùng luôn kích thước miền đã lọc cho MRV.
5. **Quy ước đếm (§14.4, C7):** `calls` = mỗi lần vào hàm đệ quy; `backtracks` = lời gọi **khác gốc** trả
   thất bại; miền rỗng ngay từ đầu ⇒ `infeasible`, `calls = 0`. Thời gian đo bằng `perf_counter` chỉ quanh
   lời giải, không tính dựng CSP.
6. **Timeout vs vô nghiệm:** hết giờ khi chưa duyệt hết ⇒ `timeout` ("chưa kết luận"), không bao giờ gộp
   vào `infeasible`.
7. **Ràng buộc nhiều biến (global check):** `(scope, fn(assignment, domains))`, gọi sau mỗi phép gán chạm
   scope; FC gọi thử từng giá trị còn lại của biến chưa gán trong scope.
8. **CSP có pin (phối hợp rất chặt với TV3):** biến X_t = (r, j, chế độ), Y_(r,j) ∈ {không sạc, trạm};
   C3 (slot sạc không nhận task), C4 (một trạm một robot mỗi slot); C5 = BATTERY_OK trên phép gán dở dang.
9. **Vì sao kiểm tra dở dang vẫn đầy đủ:** slot chưa biết dùng cận trên lạc quan min(B, b + ρL)
   (Tính chất 3); F_a đơn điệu (Tính chất 1). Nếu ngay cả với cận trên mà chuỗi pin vẫn sai, thì mọi cách gán
   tiếp đều sai ⇒ cắt nhánh an toàn.
10. **Lỗi v1:** không được coi Y_(r,j) = "không sạc" là "nghỉ" khi còn task chưa gán có thể rơi vào (r, j):
    task đó có thể được gán sau ở chế độ sạc sau, làm pin cuối slot **cao hơn**.
11. **MAC/AC-3** (MS13) **chưa làm**, là phần tùy chọn bị cắt đầu tiên (§17). Nếu bị hỏi: AC-3 chỉ chạy trên
    C1–C4; C5 không vào hàng đợi cung.

### B. Code phải đọc (theo thứ tự)

| # | Chỗ | Đọc để hiểu |
|---|---|---|
| 1 | [`models.py:188`](../warehouse/models.py#L188) `CSP`, [`:198`](../warehouse/models.py#L198) `SolveResult` | hợp đồng giữa M4/M5 và M3 |
| 2 | [`csp.py:83`](../warehouse/csp.py#L83) `solve` | miền rỗng ⇒ `calls=0`; ràng buộc đôi đăng ký cả hai chiều (`_flip`); lập chỉ mục global check theo biến |
| 3 | [`csp.py:159`](../warehouse/csp.py#L159) `_is_consistent` | kiểm ràng buộc đôi với biến đã gán, rồi global check trên phép gán thử |
| 4 | [`csp.py:182`](../warehouse/csp.py#L182) `_select_variable` | `bt` lấy biến đầu; `bt_mrv` đếm giá trị hợp lệ; `bt_mrv_fc` dùng cỡ miền |
| 5 | [`csp.py:203`](../warehouse/csp.py#L203) `_forward_check` | sao chép khi ghi; lọc cả theo global check |
| 6 | [`csp.py:229`](../warehouse/csp.py#L229) `_recurse` | đếm `calls`, kiểm hết giờ, đếm `backtracks` khi `depth > 0` |
| 7 | [`scheduling.py:20`](../warehouse/scheduling.py#L20) `round_trip`, [`:32`](../warehouse/scheduling.py#L32) `build_base_csp` | U1/U2 lọc miền; C1 chỉ thêm khi hai miền giao nhau; C2 |
| 8 | [`planner.py:188`](../warehouse/planner.py#L188) `plan_base`, [`:128`](../warehouse/planner.py#L128) `explain_base_infeasibility` | từ phép gán ra thời gian biểu; chẩn đoán Base |
| 9 | [`scheduling_energy.py:424`](../warehouse/scheduling_energy.py#L424) `build_energy_csp` | biến X/Y, C1–C4 và mỗi robot một global check |
| 10 | [`scheduling_energy.py:246`](../warehouse/scheduling_energy.py#L246), [`:371`](../warehouse/scheduling_energy.py#L371) | quy tắc ACTIVITY (đã biết / chưa biết) và hàm C5 cắm vào bộ giải |
| 11 | [`ui/validation.py:19`](../ui/validation.py#L19) `base_checks` (MS14) | 6 điều kiện của đề, kiểm độc lập, không dùng CSP |

Test nên đọc: [`test_csp.py:127`](../tests/test_csp.py#L127) (tô màu tam giác, đếm tay),
[`:185`](../tests/test_csp.py#L185) (n-queens 1–8, 3 phương pháp cùng kết luận),
[`:224`](../tests/test_csp.py#L224) (miền rỗng ⇒ 0 lời gọi), [`:246`](../tests/test_csp.py#L246)
(chuồng bồ câu: vô nghiệm vs hết giờ), [`:484`](../tests/test_csp.py#L484) (MRV đếm giá trị hợp lệ),
[`:528`](../tests/test_csp.py#L528) (global check trong FC),
[`test_scheduling_energy.py:203`](../tests/test_scheduling_energy.py#L203) (lỗi v1).

### C. Trên trang demo

- **Tab 1, các bước kịch bản** (số đã chạy, `bt_mrv_fc`):

  | Bước | Kết quả | Lời gọi / backtrack | Ý cần nói |
  |---|---|---|---|
  | 1–2 mặc định | khả thi | 5 / 0 | 4 biến ⇒ gốc + 4 tầng. Lịch: Slot 1 R1-A, R2-D; Slot 2 R1-B, R2-C; Slot 3 nghỉ |
  | 3 Slot 1 = 15 | vô nghiệm, task A **và** D | 0 / 0 | miền A, D rỗng sau U2 ⇒ chứng minh trước khi tìm kiếm |
  | 4a R1 nghỉ Slot 2 | khả thi | 5 / 0 | B dời sang Slot 3 hoặc giao R2 |
  | 4b kệ tại (6, 6) | vô nghiệm, chỉ task A | 0 / 0 | A đi-về 20 > 16; D vẫn 16 |

  Ảnh: [`MS04-step3-result.jpg`](milestones/img/MS04-step3-result.jpg),
  [`MS04-step4a-timetable.jpg`](milestones/img/MS04-step4a-timetable.jpg).
- **Ô "Kiểm tra lịch" (tab 1, MS14):** 6 dòng ✅: mỗi task đúng một lần; robot không làm 2 task một slot;
  đúng cửa sổ và robot đủ điều kiện; robot chỉ làm slot sẵn sàng; thứ tự trước–sau; đi-về vừa slot.
- **Đổi phương pháp ở thanh bên rồi nhìn 4 số đo.** Tab 2 cho thấy khác biệt rõ hơn:

  | Bước tab 2 | `bt` | `bt_mrv` | `bt_mrv_fc` |
  |---|---|---|---|
  | 2 (B_max 26) | 14 / 3 | **20 / 9** | 15 / 4 |
  | 4 (tắt K) | 28 / 27 | 13 / 12 | 11 / 10 |
  | 6a (b0 R2 = 22) | 106 / 105 | 45 / 44 | 19 / 18 |
  | 6b (thêm L) | 21 / 10 | 32 / 21 | 13 / 2 |

  (lời gọi / backtrack). Bước 2 và 6b là ví dụ sống cho câu "MRV có lúc tệ hơn backtracking thuần".
- **Giới hạn thời gian** ở thanh bên (1–60 giây): giải thích nhãn vàng "Hết thời gian — chưa kết luận".

### D. Thí nghiệm

- **Exp 2** ([`exp2_csp.py:127`](../experiments/exp2_csp.py#L127)): 3 phương pháp, 4–12 task, 2–4 robot,
  mức ràng buộc `low`/`high`, 30 instance mỗi điểm, 480 instance. Mâu thuẫn kết luận **0**; 2 lượt timeout;
  điểm dữ liệu khả thi ít nhất 23,3%. 12 task mức `high`: trung vị lời gọi `bt` 1671,5 so với `bt_mrv_fc`
  4,5. Lời gọi lớn nhất: `bt` 1.719.325, `bt_mrv_fc` 991.564. Báo cả trung vị, trung bình và max vì phân
  bố đuôi nặng. Ở bài dễ, thời gian trung vị của `bt_mrv` cao hơn `bt` ở 10/16 điểm.
- **Exp 2+** ([`exp2p_energy_csp.py:162`](../experiments/exp2p_energy_csp.py#L162)): 3 phương pháp trên
  CSP có pin, tăng dần task/robot/slot/trạm, 1080 dòng. Mâu thuẫn 0; 6 timeout. Trung vị lời gọi `bt` 27 so
  với `bt_mrv_fc` 14; trung bình 10.223,4 so với 105,7. Chẩn đoán vô nghiệm (`bt_mrv_fc`): bước 1: 1,
  bước 2: 4, bước 3 (do Base): 45, bước 5 (thiếu pin theo chuỗi): 28.

### E. Câu hỏi có thể bị hỏi

- **"Vì sao Slot 1 = 15 phút thì vô nghiệm?"** A cửa sổ [1, 1] cần 16 > 15. D cửa sổ [1, 2] cần 16, nhưng
  Slot 1 = 15 và Slot 2 = 12. Miền A và D rỗng sau lọc U2 ⇒ vô nghiệm được chứng minh với 0 lời gọi.
- **"Khi chưa gán hết, dựa vào đâu để cắt nhánh mà không bỏ sót?"** Xem A.9.
- **"Vì sao biến sạc = không sạc chưa chắc là robot nghỉ?"** Xem A.10. Ví dụ của test hồi quy
  (ARCHITECTURE §11; số trong §8.6 chỉ minh họa): B_max 20, b0 5, hai slot 20 phút, task u tốn 14. Nếu coi
  slot 1 là nghỉ thì còn 5 < 14 và cắt nhánh, trong khi `post(t, k)` ở slot 1 sạc 16 phút, về còn 17, làm u
  xong còn 3. Test hồi quy này bắt buộc giữ.
- **"Vì sao MRV có lúc chậm hơn backtracking thuần?"** Mỗi nút MRV phải đếm giá trị hợp lệ cho **mọi** biến
  chưa gán (gọi cả global check), nên một nút đắt hơn. Với bài dễ, `bt` gặp lời giải ngay. Tiêu chí MRV/bậc
  cũng có thể chọn biến dẫn vào nhánh tệ: bước 2 tab 2, `bt` 14 lời gọi, `bt_mrv` 20.
- **"FC làm gì với ràng buộc pin nhiều biến?"** Thử gán tạm từng giá trị còn lại của biến chưa gán cùng
  robot và gọi BATTERY_OK; bỏ giá trị sai.
- **"Vì sao 3 phương pháp luôn ra cùng kết luận?"** Cả ba đều đầy đủ, chỉ khác thứ tự duyệt và cắt tỉa.
  Exp 2/2+ mâu thuẫn 0; khớp vét cạn 320 seed.
- **"Vì sao thất bại ở gốc không tính là backtrack?"** Không có lời gọi cha để quay về (quy ước C7).

### F. Tự kiểm

- `uv run pytest tests/test_csp.py tests/test_scheduling_base.py tests/test_planner_base.py tests/test_scheduling_energy.py -q`
- Dò tay `test_hand_traced_triangle_2_coloring`: đếm `calls`, `backtracks` trên giấy cho cả 3 phương pháp,
  rồi so với test.
- Tab 1: cho R1 chỉ sẵn sàng Slot 1 (bỏ Slot 2, 3). Đoán: B và C đều phải do R2 làm ở Slot 2/3 ⇒ vẫn khả thi.

---

## 3. TV3 — Mô hình pin (M5 Lịch có pin, bộ duyệt vét cạn · Exp 3+)

### A. Kiến thức phải học

1. **Giả định (§5):** A2 pin chỉ tốn khi đi (e = τ); A3 mỗi slot xuất phát và về depot; A4 mỗi slot một hoạt
   động, ghé tối đa 1 trạm; A5 sạc tuyến tính ρ/phút, không vượt B_max; A6 mỗi trạm 1 robot mỗi slot (theo
   slot, không theo phút — thận trọng); A7 pin không bao giờ < μ.
2. **Năm hoạt động (§8.1)** và số của demo (task A, trạm K):

   | Hoạt động | Lộ trình | τ_a | E₁ (tới trạm) | E₂ (sau trạm) | A với K |
   |---|---|---|---|---|---|
   | direct(t) | d → p → d | T(d,p) + T(p,d) | — | E(d,p) + E(p,d) | τ 16, E₂ 16 |
   | pre(t, k) | d → k → sạc → p → d | T(d,k) + T(k,p) + T(p,d) | E(d,k) | E(k,p) + E(p,d) | τ 20, 2, 18 |
   | post(t, k) | d → p → k → sạc → d | T(d,p) + T(p,k) + T(k,d) | E(d,p) + E(p,k) | E(k,d) | τ 20, 18, 2 |
   | charge(k) | d → k → sạc → d | T(d,k) + T(k,d) | E(d,k) | E(k,d) | τ 4, 2, 2 |
   | idle | ở depot | 0 | — | — | |

3. **Hàm chuyển pin F_a (§8.2):** b₁ = b − E₁ (cần ≥ μ); Δ = min(⌈(B − b₁)/ρ⌉, L_j − τ_a); b₂ = min(B, b₁ + ρΔ);
   b′ = b₂ − E₂ (cần ≥ μ); về depot lúc T_j + τ_a + Δ. Ví dụ bước 2: charge(K) ở Slot 2 (L = 12), b = 10 ⇒
   b₁ = 8, Δ = min(18, 8) = 8, b₂ = 16, b′ = 14. Kiểm pin ở 2 điểm (tới trạm, về depot) là đủ vì pin chỉ giảm
   khi đi.
4. **Ba tính chất và hệ quả:**
   - T1 đơn điệu: F_a không giảm theo b; khả thi tại b ⇒ khả thi tại mọi b̃ ≥ b.
   - T2 sạc tối đa là trội ⇒ **không cần biến "sạc bao nhiêu"**: sạc ít hơn chỉ làm b′ thấp hơn, không nới
     ràng buộc nào, và trạm đã bị giữ cả slot.
   - T3 cận trên một slot: F_a(b) ≤ min(B, b + ρL_j) ⇒ cơ sở cho cận lạc quan trong BATTERY_OK và cho
     b̄_j(r) = min(B, b0 + ρT_j) dùng ở U3, U4.
5. **Biến, miền, ràng buộc (§8.3–8.6):** X_t ∈ {(r, j, a)}, Y_(r,j) ∈ {không sạc} ∪ {charge(k)}. U1–U4 lọc
   miền; C1–C4 là ràng buộc đôi; C5 = chuỗi pin của từng robot, kiểm bằng BATTERY_OK. Slot **đã biết** /
   **chưa biết**, lỗi v1.
6. **Cờ refill:** pin đầy lại mỗi slot ⇒ C5 mất tính chuỗi, chỉ còn U3 với b̄ = B_max.
7. **Không gian tìm kiếm (§8.7):** (|R||S|(1 + 2|K|))^|T| · (1 + |K|)^(|R||S|) so với (|R||S|)^|T| của Base;
   độ khó thật đến từ C5: từng giá trị đều ổn nhưng ghép chuỗi thì thiếu pin.
8. **7 tình huống demo** — phải tự tính lại được bằng tay (mục C).
9. **Bộ duyệt vét cạn:** cài lại công thức §8.1–8.2 từ đầu, không import `battery`, `scheduling_energy`,
   `planner`; thử mọi chuỗi hoạt động (đủ 5 loại) của từng robot qua các slot, rồi ghép và kiểm thứ tự, trạm.
10. **Hạn chế (§11):** trạm giữ cả slot; 1 trạm mỗi hoạt động; về depot cuối slot; sạc tuyến tính.

### B. Code phải đọc (theo thứ tự)

| # | Chỗ | Đọc để hiểu |
|---|---|---|
| 1 | [`models.py:174`](../warehouse/models.py#L174) `Activity` | biểu diễn 5 loại hoạt động |
| 2 | [`battery.py:83`](../warehouse/battery.py#L83) `activity_cost` | bảng §8.1 thành code, tra đúng chiều chặng |
| 3 | [`battery.py:155`](../warehouse/battery.py#L155) `transition` | công thức §8.2, ⌈·⌉ bằng chia nguyên, các nhánh không khả thi |
| 4 | [`battery.py:277`](../warehouse/battery.py#L277), [`:290`](../warehouse/battery.py#L290) | cận trên một slot (T3) và b̄_j(r) |
| 5 | [`battery.py:305`](../warehouse/battery.py#L305), [`:318`](../warehouse/battery.py#L318) | hoạt động ứng viên, chỉ trạm đang bật |
| 6 | [`scheduling_energy.py:110`](../warehouse/scheduling_energy.py#L110) | lọc U1, U2, U3 cho miền X |
| 7 | [`scheduling_energy.py:424`](../warehouse/scheduling_energy.py#L424) `build_energy_csp` | miền Y (U4), C3, C4 (X–X, X–Y, Y–Y), C5 mỗi robot một global check |
| 8 | [`scheduling_energy.py:246`](../warehouse/scheduling_energy.py#L246) | quy tắc ACTIVITY 4 bước — chỗ sửa lỗi v1 ở bước 3 |
| 9 | [`scheduling_energy.py:321`](../warehouse/scheduling_energy.py#L321) `battery_ok` | BATTERY_OK §10, docstring giải thích tính đầy đủ |
| 10 | [`planner.py:629`](../warehouse/planner.py#L629) `plan_energy` (phần `solved`) | phát lại pin từng slot để ra cột pin đầu/cuối |
| 11 | [`planner.py:789`](../warehouse/planner.py#L789) `mode_table`, [`:825`](../warehouse/planner.py#L825) `activity_segments` | bảng chế độ, đoạn sạc trên Gantt |
| 12 | [`demo.py:161`](../warehouse/demo.py#L161) `ENERGY_STEPS`, [`:265`](../warehouse/demo.py#L265) `ENERGY_CHECKPOINTS` | 7 bước và 5 mốc ngưỡng |
| 13 | [`tests/brute_force.py:83`](../tests/brute_force.py#L83), [`:124`](../tests/brute_force.py#L124), [`:211`](../tests/brute_force.py#L211) | cài lại F_a, liệt kê chuỗi, vét cạn |

Test nên đọc: [`test_battery.py:25`](../tests/test_battery.py#L25) (sạc K Slot 2),
[`:328`](../tests/test_battery.py#L328) (cận trên), [`test_scheduling_energy.py:276`](../tests/test_scheduling_energy.py#L276)
(lỗi v1 từ đầu tới cuối), [`:354`](../tests/test_scheduling_energy.py#L354) (7 tình huống),
[`test_brute_force_agreement.py:49`](../tests/test_brute_force_agreement.py#L49) (320 seed, chạy bằng
`uv run pytest -m slow`).

### C. Trên trang demo (tab 2) — phần chính của buổi demo

Thời gian biểu thực tế (pin đầu → cuối):

| Bước | Kết quả | Slot 1 | Slot 2 | Slot 3 |
|---|---|---|---|---|
| 1 B_max 30 | khả thi | R1 A 30→14 · R2 D 30→14 | R1 B 14→2 · R2 C 14→6 | nghỉ |
| 2 B_max 26 | khả thi | R1 A 26→10 · R2 D 26→10 | **R1 sạc K 8 phút 10→14** · R2 C 10→2 | **R1 B 14→2** · R2 nghỉ |
| 3 B_max 15 | vô nghiệm, bước 2: task A, D | | | |
| 4 26, tắt K | vô nghiệm, bước 5, không có trạm | | | |
| 5 bước 4 + refill | khả thi | R1 A 26→10 · R2 D 26→10 | R1 B 26→14 · R2 C 26→18 | nghỉ |
| 6a b0(R2) 22, chỉ K | vô nghiệm, bước 4: thiếu trạm | | | |
| 6b 6a + trạm L | khả thi | R1 A 26→10 · R2 D 22→6 | R1 sạc K 10→14 · R2 sạc L 6→10 | R1 B 14→2 · R2 C 10→2 |

Lập luận cho từng bước (phải nói được không cần nhìn):

- **Chung:** A cửa sổ [1,1], D đi-về 16 > Slot 2 (12) ⇒ cả A và D ở Slot 1, trên hai robot khác nhau, mỗi
  robot mất 16. Robot nhận B tốn 16 + 12 = 28; robot kia 16 + 8 = 24 ⇒ **không trạm thì khả thi ⇔ B_max ≥ 28**.
- **Bước 2:** sau Slot 1 cả hai còn 10; B direct cần 12 > 10; pre/post B qua K dài 16 > 12 ⇒ B không vào
  được Slot 2. Robot làm B phải sạc ở Slot 2 (10 → 14) rồi làm B ở Slot 3 (14 → 2). Biểu đồ pin cho thấy lý
  do. Ảnh: [`MS10-step2-map-gantt-battery.jpg`](milestones/img/MS10-step2-map-gantt-battery.jpg).
- **Bước 3:** A, D direct cần 16 > 15; pre/post qua K dài 20 > 16 = Slot 1 ⇒ miền A, D chỉ rỗng **sau** lọc
  pin U3.
- **Bước 4:** mỗi chuyến ≤ 16 ≤ 26 nên U3 không loại gì; chỉ C5 (chuỗi) phát hiện 28 > 26.
- **Bước 5:** refill xóa tính chuỗi ⇒ khả thi ngay: độ khó đến từ việc pin mang qua slot.
- **Bước 6a:** R1 còn 10 cần sạc trước B; R2 còn 6 < 8 cần sạc trước C; sạc trước/sau C ở Slot 2 hay 3 đều
  không đủ pin hoặc không còn phút sạc ⇒ cả hai cần K ở Slot 2 ⇒ vi phạm C4. Bỏ C4 thì khả thi.
- **Bước 6b:** R2 sạc ở L: 6 → 4 → 12 → 10, rồi C ở Slot 3 còn 2.
- **Mốc ngưỡng (Exp 3+):** không trạm, 27 vô nghiệm / 28 khả thi. Trạm cách depot x phút: x = 1 khả thi
  (9 → 19 → 18); x = 2 khả thi; **x = 3 vô nghiệm**: đi-về trạm 6 phút, còn 6 phút sạc, 10 → 7 → 13 → 10,
  lãi ròng 0, không đủ 12 cho B.

Chỉ thêm trên trang: **"Bảng chế độ hoạt động"** (chế độ nào khả thi cho mỗi task), **Gantt có đoạn sạc**
([`MS10-step6b-gantt.png`](milestones/img/MS10-step6b-gantt.png)), **"Thông số pin"** để đổi B_max và đoán
trước kết quả.

### D. Thí nghiệm

- **Exp 3+** ([`exp3p_threshold.py:136`](../experiments/exp3p_threshold.py#L136)): B_max = b0 = round(α ×
  đi-về trung bình), α từ 0,5 tới 4,0 bước 0,25, lưới 10×10, 4 task, 2 robot, 3 slot, 1 trạm. Chỉ giữ instance
  mà Base giải được (lấy đủ 30, bỏ 6 lượt rút Base-vô-nghiệm) để mọi vô nghiệm là do pin/trạm. Kết quả: mâu
  thuẫn 0; vùng khó nhất (nhiều lời gọi nhất) ở **α = 1,75**, sát ngưỡng chuyển khả thi/vô nghiệm; từ α = 2,5
  khả thi 100%. Cả 5 mốc demo đúng kỳ vọng. Trên instance demo, đi-về trung bình 13 nên ngưỡng 28 ≈ 2,15 lần.

### E. Câu hỏi có thể bị hỏi

- **"Vì sao không cần biến 'sạc bao nhiêu'?"** T2 (A.4).
- **"Vì sao B_max = 26 thì B phải dời sang Slot 3?"** Mục C, bước 2.
- **"Vì sao pin đầy lại mỗi slot thì bài toán dễ?"** C5 mất chuỗi, thành ràng buộc đơn; Exp 4+: khả thi
  33,3% → 100%.
- **"Vì sao b0(R2) = 22 thì cần hai trạm?"** Mục C, bước 6a.
- **"B_max = 15 có trạm sao vẫn vô nghiệm?"** Chuyến qua trạm 20 phút > Slot 1, không còn phút sạc.
- **"Kiểm pin ở hai điểm có đủ không?"** Đủ: E ≥ 0, pin chỉ giảm khi đi, nên thấp nhất ở lúc tới trạm hoặc
  về depot.
- **"Tin bộ vét cạn thế nào?"** Viết lại độc lập từ đặc tả, test kiến trúc cấm import code được kiểm; khớp
  320 seed × 3 phương pháp, thêm 100 seed tắt kiểm tra dở dang và 100 seed bỏ C4; kiến trúc sư so thêm
  14.400 lượt với bộ vét cạn riêng.
- **"Khi nào dùng sạc trước, khi nào sạc sau?"** Trước: không đủ pin để tới ô lấy hàng. Sau: đủ pin đi lấy
  hàng và slot còn dư phút để sạc trước khi về.
- **"Trạm giữ cả slot có quá thận trọng không?"** Có, đó là hạn chế đã ghi (§11): có thể báo vô nghiệm cho lịch
  mà xếp theo phút vẫn chạy được; đổi lại mô hình gọn, kiểm chứng được.

### F. Tự kiểm

- `uv run pytest tests/test_battery.py tests/test_scheduling_energy.py tests/test_demo_energy.py -q`, rồi
  `uv run pytest -m slow tests/test_brute_force_agreement.py`.
- Tự tính F_a của post(A, K) ở Slot 1 với b = 26, rồi đặt b = 20 và đoán kết quả trước khi mở test.
- Trên trang: đặt ρ = 2 ở bước 4 rồi bật lại K. Đoán robot cần sạc bao nhiêu phút trước khi xem lịch.

---

## 4. TV4 — Tích hợp và thí nghiệm (M0 Kiểu dữ liệu, M6 Tích hợp/chẩn đoán, M7 Dữ liệu/thí nghiệm · Exp 4+, Results)

### A. Kiến thức phải học

1. **Hợp đồng dữ liệu (§14.1–14.2):** JSON tọa độ [hàng, cột] từ 0, slot từ 1; ô depot, ô lấy hàng, ô trạm
   trong lưới phải là `.`; mặc định `window` [1, m], `available` mọi slot, `after` rỗng; `energy` vắng hoặc
   `enabled: false` ⇒ chạy Base. Loader còn kiểm μ ≤ b0 ≤ B_max, trạm không trùng depot, id không trùng (C10).
   Dataclass đóng băng; hàm sửa trả object mới, không sửa đầu vào.
2. **Đường ống `plan_base` / `plan_energy`:** bảng chặng (M1) → dựng CSP (M4/M5) → `solve` (M3) → thời gian
   biểu một dòng cho mỗi (robot, slot), kể cả nghỉ (C11) → lộ trình. `plan_energy` phát lại pin bằng
   `battery.transition` để ra pin đầu/cuối, phút sạc, giờ về.
3. **Chẩn đoán vô nghiệm 5 bước (§9)** — bài toán nới lỏng, dừng ở bước đầu khớp:
   1. miền rỗng sau U1–U2 ⇒ thiếu thời gian / ràng buộc Base của riêng task (liệt kê mọi task);
   2. miền chỉ rỗng sau U3 ⇒ task cần nhiều pin hơn khả năng dù có sạc;
   3. giải CSP Base vẫn vô nghiệm ⇒ nguyên nhân thuộc Base;
   4. bỏ C4 thì khả thi ⇒ thiếu trạm sạc;
   5. còn lại ⇒ thiếu pin theo chuỗi slot (kèm "không có trạm nào" nếu K = ∅).

   Bước nới lỏng bị timeout ⇒ "chưa kết luận". **Không gọi M2** (lý do §9). Base có chẩn đoán riêng:
   `task_domain_empty` hoặc `pairwise_conflict`.
4. **Kịch bản demo là dữ liệu:** `DemoStep(apply, expect_status, expect_code, expect_tasks, …)` dùng chung
   cho test và cho banner "kỳ vọng vs thực tế" trên giao diện.
5. **Bộ sinh instance theo seed:** mọi ngẫu nhiên đi qua `random.Random(seed)` (R5); slot dài bằng chuyến
   đi-về dài nhất + 0..4 phút (để có cả instance khả thi); `largest_component` bảo đảm điểm nằm trong vùng
   liên thông; `walled_case` tạo ca không tới được.
6. **Thiết kế 6 thí nghiệm (§16.2):** cột CSV chung `exp, instance_id, seed, size, algo_or_method, status,
   moves, cost, expanded, calls, backtracks, time_ms` + cột riêng; 30 instance mỗi điểm; bản nhanh ghi vào
   `results/quick/`; thời gian không tính sinh instance, dựng CSP, vẽ hình. Exp 3+/4+ chỉ dùng instance mà
   Base giải được. Báo trung vị vì phân bố đuôi nặng.
7. **Cách bật/tắt ràng buộc (Exp 4+):** refill (`with_refill`), C4 (`drop_station=True`), chỉ sạc riêng
   (`modes=("direct",)`), kiểm tra dở dang (`partial_check=False`).
8. **Kết quả cả 6 thí nghiệm** để viết Results (bảng trong [`report/tables/`](report/tables/)).
9. **Bộ kiểm lịch độc lập** `tests/schedule_validator.py`: đi lại từng ô, kiểm thời gian, pin ≥ μ, sạc đúng trạm,
   độc quyền trạm.

### B. Code phải đọc (theo thứ tự)

| # | Chỗ | Đọc để hiểu |
|---|---|---|
| 1 | [`models.py:59`](../warehouse/models.py#L59) `Instance`, [`:210`](../warehouse/models.py#L210) `TimetableRow`, [`:235`](../warehouse/models.py#L235) `Diagnosis`, [`:245`](../warehouse/models.py#L245) `DIAGNOSIS_CODES`, [`:258`](../warehouse/models.py#L258) `Plan` | kiểu dữ liệu chung |
| 2 | [`instance_io.py:63`](../warehouse/instance_io.py#L63) `_parse_and_validate`, [`:622`](../warehouse/instance_io.py#L622) `load`, [`:628`](../warehouse/instance_io.py#L628) `dumps` | luật kiểm tra, JSON chuẩn hóa (dùng làm khóa cache cho UI) |
| 3 | [`planner.py:47`](../warehouse/planner.py#L47) `feasible_slots`, [`:105`](../warehouse/planner.py#L105) `round_trip_table` | bảng đi-về trên tab 1 |
| 4 | [`planner.py:188`](../warehouse/planner.py#L188) `plan_base`, [`:128`](../warehouse/planner.py#L128) `explain_base_infeasibility` | đường ống Base, chẩn đoán Base |
| 5 | [`planner.py:310–369`](../warehouse/planner.py#L310) `with_*`, [`:873–961`](../warehouse/planner.py#L873) | hàm sửa instance cho demo và UI |
| 6 | [`planner.py:491`](../warehouse/planner.py#L491) `diagnose_detail` | 5 bước chẩn đoán |
| 7 | [`planner.py:629`](../warehouse/planner.py#L629) `plan_energy` | đường ống có pin, C12, phát lại pin |
| 8 | [`demo.py:25`](../warehouse/demo.py#L25) `DemoStep`, [`:63`](../warehouse/demo.py#L63) `BASE_STEPS`, [`:161`](../warehouse/demo.py#L161) `ENERGY_STEPS` | kịch bản và kỳ vọng |
| 9 | [`generator.py:43`](../warehouse/generator.py#L43), [`:157`](../warehouse/generator.py#L157), [`:199`](../warehouse/generator.py#L199), [`:537`](../warehouse/generator.py#L537) | sinh lưới, ca tìm đường, instance Base, instance có pin |
| 10 | [`experiments/common.py`](../experiments/common.py), [`exp4p_ablation.py:68`](../experiments/exp4p_ablation.py#L68) và [`:131–139`](../experiments/exp4p_ablation.py#L131) | khung thí nghiệm, 5 biến thể Exp 4+ |
| 11 | [`experiments/run_all.py`](../experiments/run_all.py), [`make_report_tables.py`](../experiments/make_report_tables.py) | chạy cả 6, sinh bảng cho báo cáo |
| 12 | [`tests/schedule_validator.py:24`](../tests/schedule_validator.py#L24) `validate_plan` | kiểm lịch độc lập |
| 13 | [`ui/state.py:108–161`](../ui/state.py#L108) | UI gọi planner qua cache theo `dumps` (giao diện với TV5) |

Test nên đọc: [`test_planner_energy.py:374`](../tests/test_planner_energy.py#L374) (cả 5 bước chẩn đoán và
timeout), [`:45`](../tests/test_planner_energy.py#L45) (mọi bước khả thi qua validator × 3 phương pháp),
[`test_demo_energy.py:51`](../tests/test_demo_energy.py#L51), [`test_generator.py:178`](../tests/test_generator.py#L178)
(30 seed ra cả khả thi lẫn vô nghiệm), [`test_experiments.py`](../tests/test_experiments.py) (tất định của 6
thí nghiệm).

### C. Trên trang demo

- **Banner "Đang chạy"** ở mỗi bước: so kỳ vọng trong `DemoStep` với kết quả thật; khớp thì xanh, lệch thì
  vàng. Ảnh: [`MS10-step3-banner.jpg`](milestones/img/MS10-step3-banner.jpg).
- **Thông điệp chẩn đoán** (giải thích từng chữ):
  - Tab 1 bước 3: "Không thể xếp lịch… Task A … Task D: cần 16 phút đi-về, dài hơn mọi slot dùng được…".
  - Tab 2 bước 3: "Bước 2 — Task A, D cần nhiều pin hơn khả năng dù có sạc (miền chỉ rỗng sau lọc pin U3)".
  - Tab 2 bước 4: "Bước 5 — Thiếu pin theo chuỗi slot và không có trạm sạc nào đang hoạt động…".
  - Tab 2 bước 6a: "Bước 4 — Thiếu trạm sạc: … bỏ ràng buộc trạm C4 thì tìm được lịch khả thi".
- **Nhập sai dữ liệu** (vd. ô lấy hàng lên kệ, b0 > B_max): loader báo lỗi tiếng Việt, giữ instance cũ.
  Ảnh: [`MS04-editor-error.jpg`](milestones/img/MS04-editor-error.jpg), [`MS10-editor-error.jpg`](milestones/img/MS10-editor-error.jpg).
- **Bảng sửa task (tab 1) và dời trạm / JSON (tab 2), MS14:** thêm task E, xóa D, tải instance JSON về.
- **Mục Thí nghiệm hai tab:** đọc CSV/PNG trong `results/`; nút "Chạy bản nhanh" ghi vào `results/quick/`,
  không đè kết quả đầy đủ.
- **Câu TV5 hay bị hỏi mà TV4 cũng phải biết — "Đổi B_max thì phía sau chạy gì?"** `with_battery` → kiểm
  hợp lệ → lưu vào `st.session_state` → `cached_plan_energy(dumps(instance), …)` → `build_leg_table` →
  `build_energy_csp` → `solve` → (vô nghiệm thì `diagnose_detail`) → `Plan` → vẽ bản đồ, Gantt, biểu đồ pin.

### D. Thí nghiệm — Exp 4+ và bức tranh Results

- **Exp 4+** ([`exp4p_ablation.py:143`](../experiments/exp4p_ablation.py#L143)): 30 instance Base-khả thi
  (bỏ 10 lượt rút Base-vô-nghiệm), hệ số pin 0,7, `bt_mrv_fc`:

  | Biến thể | % khả thi | Ghi chú |
  |---|---|---|
  | mặc định | 33,3% | |
  | refill bật | **100%** (+66,7 điểm) | ràng buộc làm khó nhất là pin mang qua slot |
  | tắt C4 | 40,0% (+6,7) | tranh trạm có ảnh hưởng nhưng nhỏ |
  | chỉ sạc riêng (bỏ sạc trước/sau) | 3,3% (−30,0) | chế độ sạc trước/sau quan trọng |
  | tắt kiểm tra dở dang | 33,3% (không đổi) | backtrack trung bình +639,1, thời gian ×1,65 |

  Câu kết: **refill** là thay đổi lớn nhất về khả thi; **kiểm tra dở dang** không đổi kết luận (đúng như lý
  thuyết: nó chỉ cắt nhánh sớm) nhưng tiết kiệm rất nhiều backtrack.
- **Tóm tắt 6 thí nghiệm cho Results:** xem [`results/README.md`](../results/README.md). Bản đầy đủ chạy
  khoảng 7,5 phút: `uv run python -m experiments.run_all --seed 0`; bảng báo cáo:
  `uv run python -m experiments.make_report_tables`.

### E. Câu hỏi có thể bị hỏi

- **"Làm sao biết vô nghiệm do pin hay do thời gian?"** Chẩn đoán 5 bước: bước 1 (không xét pin) bắt lỗi
  thời gian của từng task; bước 3 giải Base không pin — vô nghiệm thì do Base; các bước 2, 4, 5 tách pin của
  một task, thiếu trạm, thiếu pin theo chuỗi.
- **"Ràng buộc nào làm bài toán khó nhất, số liệu nào chứng minh?"** Exp 4+: refill +66,7 điểm %; tắt C4
  chỉ +6,7.
- **"Chạy lại có ra đúng số không?"** Có: seed là công thức của cấu hình và được ghi vào cột `seed`; không
  dùng `random` toàn cục; test tất định trong `test_experiments.py`; chạy lại MS12 trùng MS11 trừ cột thời
  gian.
- **"Vì sao Exp 3+/4+ chỉ dùng instance Base-khả thi?"** Để mọi vô nghiệm đều do pin hoặc trạm; trước khi
  sửa, Exp 4+ với hệ số 1,0 không bao giờ thiếu pin nên refill và C4 không đổi được gì.
- **"Kết quả thí nghiệm trên tab lấy từ đâu?"** `results/*.csv` và PNG; nút chạy nhanh ghi `results/quick/`.
- **"Vì sao planner không gọi tìm đường có pin?"** §9: câu hỏi khác; chẩn đoán chỉ dùng bảng chặng.
- **"Nếu bước nới lỏng bị timeout?"** Báo "chưa kết luận được nguyên nhân", không đoán.

### F. Tự kiểm

- `uv run pytest tests/test_models.py tests/test_instance_io.py tests/test_planner_base.py tests/test_planner_energy.py tests/test_generator.py tests/test_experiments.py -q`
- `uv run python -m experiments.exp4p_ablation --quick` chạy hai lần; so các cột trừ `time_ms`.
- Tự viết một instance JSON nhỏ (1 robot, 2 task, 1 trạm), nạp bằng `instance_io.load`, gọi `plan_energy`
  và đoán trước chẩn đoán.

---

## 5. Câu hỏi chéo theo cặp (§19.1)

| Cặp | Người kia có thể hỏi | Ý trả lời |
|---|---|---|
| TV2 – TV3 | BATTERY_OK cắm vào bộ giải thế nào? FC xử lý C5 ra sao? | global check `(scope, fn)` mỗi robot; gọi sau mỗi phép gán chạm scope; FC thử từng giá trị còn lại |
| TV1 – TV3 | Bảng chặng có pin không? Trạm có trong bảng chặng không? | có trường `energy` riêng; điểm gồm depot, task, **mọi** trạm (cả trạm tắt) |
| TV3 – TV4 | Trường `energy` trong JSON? Tham số Exp 3+? | ρ, μ, refill, danh sách trạm có `active`; B_max = round(α × đi-về TB) |
| TV2 – TV4 | Đếm lời gọi, backtrack, timeout trong CSV? | §14.4, C7; `status` = trạng thái giải |
| TV1 – TV4 | Bản đồ ngẫu nhiên cho Exp 1 và panel MS14 có cùng không? | cùng `generator.search_case`/`walled_case`, cùng seed ⇒ cùng ca |

## 6. Danh sách tự kiểm trước buổi bảo vệ

- [ ] Vẽ lại được luồng tổng thể §13 trên giấy (cả 4 người).
- [ ] Nói được bảng chặng demo và đi-về 16/12/8/16 không cần nhìn.
- [ ] Mỗi người giảng module mình 10 phút cho cả nhóm, người khác hỏi vặn bằng mục E (§20 "Cách học").
- [ ] Mỗi người tự làm mục F và đoán đúng kết quả trước khi chạy.
- [ ] Chạy thử app, bấm đủ 5 bước tab 1 và 7 bước tab 2, mỗi người đứng đúng khu vực của mình ở bảng 0.4.
- [ ] `uv run pytest` xanh trên máy dùng để demo.
