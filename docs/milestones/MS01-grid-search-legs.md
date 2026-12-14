# MS01 — Lưới, 5 thuật toán tìm đường, bảng chặng: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV1 học sâu phần này; cả nhóm đọc để hiểu luồng.
> Commit: tag `ms01` · Prompt: [`MS01-grid-search-legs.md`](../antigravity/prompts/MS01-grid-search-legs.md) ·
> Hand-off: [`MS01-handoff.md`](MS01-handoff.md)

## 1. Tóm tắt

- `warehouse/grid.py`: lớp `Grid` mô tả bản đồ kho, gồm loại ô, thời gian τ để đi vào một ô, năng lượng
  e, các ô kề theo thứ tự cố định lên, xuống, trái, phải, và `min_tau` cho heuristic.
- `warehouse/search.py`: 5 thuật toán BFS, DFS, UCS, Greedy Best-First, A* tự cài bằng thư viện chuẩn.
  Cả 5 dùng chung một quy ước đếm `expanded` và kiểm tra đích; hàm `search` chọn thuật toán theo tên.
- `build_leg_table`: bảng chặng, tức thời gian, năng lượng và đường đi giữa mọi cặp điểm có thứ tự
  (depot, ô lấy hàng, trạm sạc). Mọi bộ xếp lịch về sau chỉ đọc thời lượng từ bảng này (luật R2).
- 65 test mới, tổng cộng 115 test. Kiến trúc sư còn so độc lập 3.990 kết quả với một bản cài đặt tham
  chiếu: không lệch kết quả nào.

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 13 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 115 passed (khoảng 0,3 giây) |
| Lệnh acceptance (mục 10), depot → A trên bản đồ demo | `bfs True 4 12 11`, `dfs True 4 12 7`, `ucs True 8 8 21`, `greedy True 4 12 5`, `astar True 8 8 14` |

Cột trong lệnh acceptance: thuật toán, tìm thấy, số bước, thời gian (phút), số trạng thái mở rộng.

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đề bài / đặc tả §, checklist §21) | Hiện thực ở đâu (file:hàm) | Bằng chứng (test) |
|---|---|---|
| Đề Module 1: tự cài BFS, DFS, UCS, Greedy Best-First, A* | `search.bfs`, `dfs`, `ucs`, `greedy`, `astar` | cả `tests/test_search.py`; `test_architecture.py` chặn thư viện có sẵn |
| Đề: tự suy ra trạng thái, hành động, ô kế tiếp, kiểm tra đích, chi phí từ lưới; không hard-code đồ thị (§6) | `Grid.neighbors`, `Grid.tau`, các thuật toán | `test_demo_with_shelf_at_6_6_changes_only_task_a` (sửa bản đồ thì chặng đổi theo) |
| Đề: heuristic Manhattan × chi phí nhỏ nhất mỗi bước | `search.heuristic`, `Grid.min_tau` | `test_heuristic_and_path_cost_helpers` |
| Đề: xử lý start = goal, đích không tới được, địa hình có trọng số | các thuật toán | `test_start_equals_goal_expands_once`, `test_unreachable_goal_walled_in`, `test_weighted_terrain_bfs_vs_ucs_astar` |
| Đề: UCS và A* cho cùng chi phí tối ưu | `ucs`, `astar` | `test_ucs_and_astar_same_cost_on_random_maps` (60 bản đồ) |
| Đề, Figure 2: BFS 4 bước/12 phút, A* 8 bước/8 phút | dữ liệu `figure2_instance.json` + thuật toán | `test_figure2_map_depot_to_task_a` |
| Checklist §21: demo cho round trip 16/12/8/16, BFS 4 bước/12 phút và A* 8 bước/8 phút tới A | `build_leg_table`, `search` | `test_demo_map_depot_to_task_a`, `test_round_trips_across_reference_instances` |
| §12.1: bảng chặng depot, K, L | `build_leg_table` | `test_energy_demo_leg_table_matches_architecture_reference` |
| §14.3: `search(grid, start, goal, algo)`, `build_leg_table(instance, algo="astar")` | `search.search`, `search.build_leg_table` | các test trên |
| §14.4: quy ước đếm `expanded`, đo `time_ms` | 5 thuật toán | `test_corridor_expands_all_four_cells` (expanded = 4) |
| C6: không tìm thấy thì `path=()`, `moves`/`cost` là `None`; chặng không tới được là `Leg(None, None, ())` | `_not_found_result`, `build_leg_table` | `test_impassable_or_out_of_bounds_endpoints_expand_zero`, `test_walled_in_pickup_yields_unreachable_leg` |
| C9: kiểm tra đích khi lấy ra khỏi frontier; thứ tự ô kề lên, xuống, trái, phải; start = goal cho expanded = 1 | 5 thuật toán, `NEIGHBOR_ORDER` | `test_neighbors_exact_order_on_open_3x3`, `test_start_equals_goal_expands_once` |

## 3. Cây thư mục thay đổi

```text
+ warehouse/grid.py                 lớp Grid
+ warehouse/search.py               5 thuật toán, search, leg_points, build_leg_table
~ tests/conftest.py                 thêm fixture demo_grid
+ tests/test_grid.py                10 test
+ tests/test_search.py              46 test
+ tests/test_leg_table.py           9 test
+ docs/milestones/MS01-handoff.md   ghi chú bàn giao của Antigravity
```

## 4. Giải thích từng file

### 4.1 `warehouse/grid.py`

- **Vai trò:** biến các hàng ký tự của bản đồ thành một đối tượng biết ô nào đi được, đi vào mất bao
  lâu và tốn bao nhiêu pin. `search.py` dùng nó ngay; energy map (MS06) và tìm đường có pin (MS07) sẽ
  dùng lại. File chỉ import thư viện chuẩn và `warehouse.models`.

**API public:**

| Thành viên | Làm gì | Trên bản đồ demo |
|---|---|---|
| `NEIGHBOR_ORDER` (dòng 11) | `((-1, 0), (1, 0), (0, -1), (0, 1))`: lên, xuống, trái, phải | — |
| `Grid(rows, terrain, cost)` (dòng 22) | dựng lưới, kiểm tra dữ liệu, ném `ValueError` tiếng Việt nếu sai | — |
| `Grid.from_instance(inst)` (dòng 84) | dựng lưới từ `Instance` | — |
| `rows`, `height`, `width`, `terrain`, `cost` | dữ liệu của lưới; `terrain`, `cost` là bản chép chỉ đọc | 8 hàng, 9 cột |
| `in_bounds(c)` (dòng 88) | ô có nằm trong lưới không | — |
| `kind(c)` (dòng 93) | `"shelf"`, `"normal"` hoặc `"slow"`; ô ngoài lưới thì `ValueError` | `kind((5, 4))` là `"slow"` |
| `passable(c)` (dòng 100) | trong lưới và không phải kệ | `passable((0, 0))` là False |
| `tau(c)` (dòng 107) | số phút để **đi vào** ô c; kệ hoặc ngoài lưới thì `ValueError` | 1 với ô thường, 5 với ô chậm |
| `energy(c)` (dòng 114) | năng lượng để đi vào ô c; hiện bằng `tau(c)` | như trên |
| `neighbors(c)` (dòng 119) | các ô kề đi được, đúng thứ tự `NEIGHBOR_ORDER` | `neighbors((3, 4))` là (2, 4), (4, 4), (3, 3) |
| `min_tau` (dòng 130) | chi phí nhỏ nhất trong các loại ô đi được của bảng `cost` | 1 |

**Chi tiết dễ bị hỏi:**

- Hàm dựng tự kiểm tra dữ liệu dù loader đã kiểm: lưới rỗng, hàng dài ngắn khác nhau, ký tự không có
  trong `terrain`, loại ô đi được thiếu chi phí hoặc chi phí không phải số nguyên dương. Lý do: `Grid`
  còn được dựng trực tiếp (trong test, ở bộ sinh bản đồ MS05) mà không qua loader.
- `terrain` và `cost` được chép ra rồi bọc bằng `MappingProxyType` (chỉ đọc), nên sửa dict gốc sau khi
  dựng không làm đổi lưới. Có test kiểm điều này.
- `energy` tách khỏi `tau` dù hiện hai hàm cho cùng giá trị (đặc tả §4: e = τ). Mọi chỗ tính pin gọi
  `energy()`, nên nếu sau này đổi mô hình năng lượng thì chỉ cần sửa một chỗ.
- `min_tau` tính một lần khi dựng lưới, lấy trên mọi loại ô đi được có trong bảng `cost`.

### 4.2 `warehouse/search.py`

**Phát biểu bài toán** (đặc tả §6, đề Module 1):

| Thành phần | Trong code |
|---|---|
| Trạng thái | một ô `(hàng, cột)` |
| Trạng thái đầu | ô xuất phát |
| Hành động, ô kế tiếp | đi sang một ô kề 4 hướng đi được: `grid.neighbors(c)` |
| Chi phí một bước | τ của ô **đi vào**: `grid.tau(n)`; ô xuất phát tốn 0 |
| Kiểm tra đích | ô hiện tại bằng ô đích |
| Heuristic | h(c) = Manhattan(c, đích) × `min_tau` |

h chấp nhận được (admissible) và nhất quán (consistent): mỗi bước đi làm khoảng cách Manhattan giảm
nhiều nhất 1 và tốn ít nhất `min_tau`, nên h(c) ≤ τ(n) + h(n) với mọi bước c → n. Từ đó h không bao
giờ vượt chi phí thật còn lại.

**Năm thuật toán:**

| Thuật toán | Dòng | Frontier | Xử lý trùng lặp | Tối ưu? |
|---|---|---|---|---|
| BFS | 78 | hàng đợi FIFO (`deque`) | đánh dấu đã gặp ngay khi đẩy vào | tối ưu số bước, **không** tối ưu thời gian |
| DFS | 102 | ngăn xếp các cặp (ô, cha) | đánh dấu đã thăm khi lấy ra; đẩy ô kề theo thứ tự ngược | không |
| UCS | 131 | heap `(g, bộ đếm, ô)` | bảng g tốt nhất; tập đóng; bỏ qua ô đã đóng khi lấy ra | tối ưu thời gian |
| Greedy | 165 | heap `(h, bộ đếm, ô)` | tập đóng; cha cố định từ lần gặp đầu tiên | không |
| A* | 195 | heap `(g + h, bộ đếm, ô)` | bảng g tốt nhất; tập đóng; bỏ qua ô đã đóng khi lấy ra | tối ưu thời gian |

Quy tắc chung cho cả 5 (C6, C9, §14.4):

- **Kiểm tra đích khi lấy trạng thái ra khỏi frontier**, không phải khi sinh ra nó. Không có nhánh riêng
  cho start = goal: lần lấy ra đầu tiên chính là đích, nên `path = (start,)`, `moves = 0`, `cost = 0`,
  `expanded = 1`.
- `expanded` cộng 1 cho mỗi trạng thái lấy ra mà không bị bỏ qua, tính cả đích. Các bản ghi cũ trong
  heap (ô đã đóng) bị bỏ qua và không được đếm.
- Ô xuất phát hoặc ô đích là kệ hay nằm ngoài lưới: không tìm thấy, `expanded = 0`.
- Duyệt hết frontier mà không gặp đích: `found = False`, `path = ()`, `moves` và `cost` là `None`,
  `expanded` là số trạng thái thật sự đã mở rộng.
- Hoà điểm trong heap được phá bằng bộ đếm `itertools.count()`: hai mục cùng ưu tiên thì mục đẩy vào
  trước được lấy ra trước (FIFO). Heap không bao giờ phải so sánh hai ô với nhau, nên kết quả hoàn toàn
  tất định.
- `time_ms` đo bằng `time.perf_counter()` từ đầu hàm thuật toán tới lúc đóng gói kết quả, gồm cả việc
  dựng lại đường đi; không gồm việc dựng `Grid`.

**Hàm phụ và hàm điều phối:**

| Hàm | Dòng | Làm gì |
|---|---|---|
| `manhattan(a, b)` | 15 | \|r1 − r2\| + \|c1 − c2\| |
| `heuristic(grid, c, goal)` | 20 | `manhattan(c, goal) * grid.min_tau` |
| `path_cost(grid, path)` | 25 | Σ τ trên `path[1:]`; `cost` của mọi kết quả bằng đúng giá trị này |
| `_reconstruct`, `_found_result`, `_not_found_result` | 30, 41, 64 | lần ngược bảng cha để dựng đường; đóng gói `SearchResult` |
| `ALGORITHMS` | 231 | dict tên → hàm, theo thứ tự bfs, dfs, ucs, greedy, astar |
| `search(grid, start, goal, algo)` | 240 | gọi thuật toán theo tên; tên lạ thì `ValueError` liệt kê các tên hợp lệ |
| `leg_points(instance)` | 249 | dict có thứ tự: `"depot"`, các task (ô lấy hàng), mọi trạm (kể cả trạm tắt) khi `energy` khác `None` |
| `build_leg_table(instance, algo="astar")` | 260 | bảng chặng (xem dưới) |

**`build_leg_table`:**

1. Kiểm tra tên thuật toán trước khi làm gì khác.
2. Dựng `Grid` từ instance và lấy `leg_points`.
3. Với mỗi cặp điểm có thứ tự (u, v), kể cả u = v:
   - cùng một ô thì `Leg(0, 0, (ô,))`;
   - khác ô thì chạy `search` một lần cho cặp ô có hướng (ô_u, ô_v), nhớ kết quả để cặp điểm khác trùng
     ô dùng lại. Tìm thấy thì `Leg(time = cost, energy = Σ grid.energy trên path[1:], path)`; không
     thì `Leg(None, None, ())`.
4. Hai chiều (u, v) và (v, u) được tìm riêng, không giả định đối xứng, vì τ là chi phí đi **vào** ô:
   trên lưới `.~.`, đi từ (0, 0) vào ô chậm (0, 1) mất 5 phút, chiều ngược lại chỉ mất 1 phút.

Với n điểm nằm ở n ô khác nhau, hàm chạy n(n − 1) lần tìm đường và trả n² khoá. Demo có pin: 7 điểm,
42 lần tìm, 49 khoá. Demo Base: 5 điểm, 25 khoá.

**Độ phức tạp** (V = số ô, mỗi ô có tối đa 4 cạnh): BFS và DFS O(V); UCS, Greedy, A* O(V log V) vì
dùng heap. Bộ nhớ O(V) cho bảng cha, tập đóng và frontier.

**Chi tiết dễ bị hỏi:**

- BFS cũng kiểm tra đích khi lấy ra (sách thường kiểm khi sinh). Lý do: cả 5 thuật toán đếm `expanded`
  theo một quy ước nên so sánh được với nhau trong Exp 1. Với UCS và A*, kiểm khi lấy ra còn là điều
  kiện để tối ưu.
- BFS tới A tốn 12 phút dù chỉ 4 bước, vì nó tối ưu số bước chứ không tối ưu thời gian: đường thẳng đi
  qua hai ô chậm, 1 + 5 + 5 + 1 = 12. UCS và A* vòng 8 bước qua ô thường, mỗi bước 1 phút.
- A* mở rộng ít hơn UCS (14 so với 21 trên demo). Với h nhất quán, A* chỉ mở rộng các ô có
  g + h ≤ C* (C* là chi phí tối ưu), còn UCS mở rộng mọi ô có g < C*. Vì h ≥ 0, tập của A* nằm trong
  tập của UCS. Test kiểm `astar.expanded <= ucs.expanded` trên 60 bản đồ ngẫu nhiên.
- DFS đẩy ô kề theo thứ tự ngược để ô "lên" nằm trên đỉnh ngăn xếp và được thăm trước, cùng thứ tự ưu
  tiên với các thuật toán khác.
- Greedy không theo dõi g nên không đổi cha khi gặp lại một ô; cha cố định từ lần gặp đầu tiên.
- UCS và A* không có thao tác "giảm khoá" trong heap: khi tìm được g tốt hơn, chúng đẩy thêm một bản ghi
  mới, và bản ghi cũ bị bỏ qua khi lấy ra vì ô đã đóng.

## 5. Luồng dữ liệu và một lần chạy tay

Luồng: `Instance` → `Grid.from_instance` → `search(grid, start, goal, algo)` → `SearchResult`;
`build_leg_table(instance)` → `LegTable` → bộ xếp lịch (MS03).

Bản đồ demo, phần quanh depot (0) và A, với đường đi của BFS (b) và của UCS/A* (a):

```text
        cột 0 1 2 3 4 5 6 7 8
hàng 3      # # L . 0 # # # #
hàng 4      # # # # b a a C .      (4, 4) thuộc cả hai đường
hàng 5      . . . # b # a . B      (5, 4) là ô chậm ~
hàng 6      . . . # b # a . .      (6, 4) là ô chậm ~
hàng 7      . . . . A a a . D
```

- BFS: (3, 4) → (4, 4) → (5, 4) → (6, 4) → (7, 4). 4 bước, 1 + 5 + 5 + 1 = 12 phút.
- UCS và A*: (3, 4) → (4, 4) → (4, 5) → (4, 6) → (5, 6) → (6, 6) → (7, 6) → (7, 5) → (7, 4). 8 bước, 8 phút.

**Chạy tay A* từ depot (3, 4) tới A (7, 4).** h = khoảng cách Manhattan tới (7, 4) (`min_tau` = 1).
Mỗi dòng là một lần lấy ra khỏi heap; f = g + h; hoà f thì mục đẩy vào trước ra trước:

| # | Ô lấy ra | g | h | f | Đẩy thêm vào heap (f) |
|---|---|---|---|---|---|
| 1 | (3, 4) | 0 | 4 | 4 | (2, 4) f 6, (4, 4) f 4, (3, 3) f 6 |
| 2 | (4, 4) | 1 | 3 | 4 | (5, 4) chậm, g 6, f 8; (4, 5) f 6 |
| 3 | (2, 4) | 1 | 5 | 6 | (1, 4) f 8 |
| 4 | (3, 3) | 1 | 5 | 6 | (3, 2) f 8 |
| 5 | (4, 5) | 2 | 4 | 6 | (4, 6) f 8 |
| 6 | (5, 4) | 6 | 2 | 8 | (6, 4) chậm, g 11, f 12 |
| 7 | (1, 4) | 2 | 6 | 8 | — (ngõ cụt) |
| 8 | (3, 2) | 2 | 6 | 8 | — (ngõ cụt) |
| 9 | (4, 6) | 3 | 5 | 8 | (5, 6) f 8, (4, 7) f 10 |
| 10 | (5, 6) | 4 | 4 | 8 | (6, 6) f 8, (5, 7) f 10 |
| 11 | (6, 6) | 5 | 3 | 8 | (7, 6) f 8, (6, 7) f 10 |
| 12 | (7, 6) | 6 | 2 | 8 | (7, 5) f 8, (7, 7) f 10 |
| 13 | (7, 5) | 7 | 1 | 8 | (7, 4) f 8 |
| 14 | (7, 4) | 8 | 0 | 8 | là đích: dừng, `expanded` = 14 |

Thứ tự mở rộng của BFS (11 lần, theo từng lớp khoảng cách): (3, 4); (2, 4), (4, 4), (3, 3); (1, 4),
(5, 4), (4, 5), (3, 2); (6, 4), (4, 6); rồi tới đích (7, 4).

**Bảng chặng đầy đủ của demo có pin** (phút, cũng là năng lượng). Hàng depot, K, L khớp ARCHITECTURE
§11; bảng đối xứng vì mọi điểm đều nằm trên ô thường:

| từ \ tới | depot | A | B | C | D | K | L |
|---|---|---|---|---|---|---|---|
| depot | 0 | 8 | 6 | 4 | 8 | 2 | 2 |
| A | 8 | 0 | 6 | 6 | 4 | 10 | 10 |
| B | 6 | 6 | 0 | 2 | 2 | 8 | 8 |
| C | 4 | 6 | 2 | 0 | 4 | 6 | 6 |
| D | 8 | 4 | 2 | 4 | 0 | 10 | 10 |
| K | 2 | 10 | 8 | 6 | 10 | 0 | 4 |
| L | 2 | 10 | 8 | 6 | 10 | 4 | 0 |

Round trip T(depot, t) + T(t, depot): A 16, B 12, C 8, D 16.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_grid.py` (10 test) | loại ô, τ, e trên demo; ô ngoài lưới (5 ca); thứ tự ô kề trên lưới 3×3; bỏ qua kệ; `min_tau` với bảng chi phí riêng; sửa dict gốc không đổi lưới; dữ liệu lưới sai ném `ValueError` | qua |
| `test_start_equals_goal_expands_once` (×5 thuật toán) | path (s,), 0 bước, 0 phút, expanded 1 | qua |
| `test_unreachable_goal_walled_in` (×5) | đích bị kệ vây kín: không tìm thấy, `moves`, `cost` là `None` | qua |
| `test_impassable_or_out_of_bounds_endpoints_expand_zero` (×20) | điểm đầu hoặc đích là kệ hay ngoài lưới: expanded 0 | qua |
| `test_corridor_expands_all_four_cells` (×5) | hành lang 1×4: expanded 4 với cả 5 thuật toán | qua |
| `test_weighted_terrain_bfs_vs_ucs_astar` | lưới `.~~~.`: BFS 4 bước/16 phút; UCS, A* 6 bước/6 phút | qua |
| `test_ucs_and_astar_same_cost_on_random_maps` | 60 bản đồ ngẫu nhiên 8/12/20 ô: cả 5 đồng ý `found`; UCS = A* về chi phí; A* mở rộng ≤ UCS; BFS ít bước nhất; đường đi hợp lệ | qua |
| `test_demo_map_depot_to_task_a`, `test_figure2_map_depot_to_task_a` | BFS 4/12, UCS và A* 8/8 trên cả hai bản đồ | qua |
| `test_determinism_repeated_runs` (×5) | chạy hai lần cho cùng `path`, `expanded` | qua |
| `test_unknown_algorithm_raises_value_error`, `test_heuristic_and_path_cost_helpers` | tên thuật toán lạ; hàm phụ | qua |
| `test_energy_demo_leg_table_matches_architecture_reference` | 49 khoá; hàng depot/K/L như §11; đối xứng; energy = time; hai đầu đường đi đúng điểm; đường chéo `Leg(0, 0, (ô,))` | qua |
| `test_base_demo_leg_table_has_25_keys`, `test_round_trips_across_reference_instances` | 25 khoá; round trip 16/12/8/16 (demo, Figure 2), 16/12/18/14 (legacy) | qua |
| `test_build_leg_table_honours_algorithm_choice` | bảng chặng dựng bằng BFS: depot → A = 12 | qua |
| `test_demo_with_shelf_at_6_6_changes_only_task_a`, `test_legacy_with_shelf_at_9_3_increases_task_c_round_trip` | thêm kệ: depot → A = 10 (B, C, D giữ nguyên); round trip C của legacy = 22 | qua |
| `test_walled_in_pickup_yields_unreachable_leg` | ô lấy hàng bị vây: `Leg(None, None, ())` | qua |
| `test_build_leg_table_computes_both_directions_without_assuming_symmetry` | lưới `.~.`: 5 phút một chiều, 1 phút chiều ngược | qua |
| `test_build_leg_table_unknown_algo_raises` | tên thuật toán lạ | qua |

Kiểm chứng độc lập của kiến trúc sư: một bản cài đặt lại cả 5 thuật toán theo đúng quy ước ARCHITECTURE
§5.3, viết riêng, được so từng trường (`found`, `path`, `moves`, `cost`, `expanded`) với code của dự án
trên 3.990 truy vấn, không lệch truy vấn nào. Các truy vấn gồm:

- mọi cặp điểm trên 3 bản đồ chuẩn;
- bảng chặng dựng bằng cả 5 thuật toán;
- 600 bản đồ ngẫu nhiên kích thước 1–18, với 4 bảng chi phí khác nhau, kể cả trường hợp ô chậm rẻ hơn
  ô thường và trường hợp `min_tau` = 2.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| Kiểm tra đích khi lấy ra, cho cả BFS và DFS (C9) | cả 5 thuật toán đếm `expanded` cùng một cách | `expanded` của BFS lớn hơn cách làm trong sách một chút |
| Không có nhánh riêng cho start = goal (C9) | nhất quán với quy tắc trên | `expanded` = 1; code cũ cho 0 |
| DFS dùng tập đã thăm (tìm kiếm trên đồ thị, không phải trên cây) | tránh lặp vô hạn trên lưới có chu trình | DFS luôn dừng và đầy đủ trên lưới hữu hạn |
| Phá hoà bằng bộ đếm FIFO | kết quả tất định, không phụ thuộc cách so sánh tuple ô | cùng đầu vào luôn cho cùng `path`, `expanded` |
| `Grid` tự kiểm tra dữ liệu của mình | có thể dựng `Grid` mà không qua loader | dữ liệu sai bị báo sớm |
| `Grid.terrain`, `Grid.cost` là thuộc tính chỉ đọc (ARCHITECTURE không liệt kê) | tiện cho code dùng lại bảng chi phí | chỉ thêm, không đổi hợp đồng |
| Bảng chặng nhớ kết quả theo cặp ô có hướng, không theo cặp id | hai id chung một ô dùng lại kết quả; hai chiều luôn tìm riêng | không giả định đối xứng (§6) |
| `leg_points` gồm cả trạm đang tắt | bảng chặng không đổi số khoá khi bật/tắt trạm trên UI | bộ xếp lịch có pin (MS08) chỉ dùng các trạm đang bật |

## 8. Hạn chế và việc để lại cho sau

- `search` chỉ nhận toạ độ dạng tuple, đúng hợp đồng `Cell`. Nếu đích là list (ví dụ `[7, 4]`), không ô
  nào bằng nó nên thuật toán duyệt hết 33 ô đi tới được rồi báo không tìm thấy mà không báo lỗi; nếu
  điểm đầu là list thì ném `TypeError`. Mọi chỗ gọi hiện nay đều truyền tuple. Code UI về sau cần nhớ đổi
  toạ độ sang tuple trước khi gọi.
- Test bản đồ ngẫu nhiên kiểm UCS = A* và UCS rẻ nhất trong 5 thuật toán, nhưng không so với một bộ tính
  đường ngắn nhất độc lập. Kiến trúc sư đã so độc lập (mục 6); nếu muốn đưa vào bộ test thì thêm ở
  `tests/` sau.
- `time_ms` là thời gian thực nên đổi giữa các lần chạy và các máy; các phép kiểm tất định bỏ qua cột này.
- `Grid.rows`, `height`, `width` là thuộc tính thường (gán lại được); chỉ `terrain`, `cost` được khoá
  chỉ đọc. Quy ước: không sửa `Grid` sau khi dựng.
- `neighbors(c)` chỉ kiểm c nằm trong lưới, không kiểm c đi được. Các thuật toán không bao giờ gọi nó
  trên ô kệ.

## 9. Dành cho người phụ trách (TV1)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Đoán kết quả trước khi chạy, rồi so với bảng đáp án ở cuối mục.

1. Bản đồ Figure 2, depot → A, cả 5 thuật toán: số bước, số phút, `expanded` là bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.grid import Grid; from warehouse.search import search
   i = load('data/figure2_instance.json'); g = Grid.from_instance(i)
   for a in ('bfs', 'dfs', 'ucs', 'greedy', 'astar'):
       r = search(g, i.depot, i.task('A').pickup, a); print(a, r.moves, r.cost, r.expanded)"
   ```

2. Giảm chi phí ô chậm xuống 2 phút trên bản đồ demo. UCS và A* còn đi vòng 8 bước không?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.grid import Grid; from warehouse.search import search
   i = load('data/assignment_energy.json'); g = Grid(i.grid, i.terrain, {'normal': 1, 'slow': 2})
   for a in ('bfs', 'ucs', 'astar'):
       r = search(g, i.depot, i.task('A').pickup, a); print(a, r.moves, r.cost)"
   ```

3. Đặt kệ ở (4, 4), ngay dưới depot. Có tới được A không, và mỗi thuật toán mở rộng bao nhiêu ô?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.grid import Grid; from warehouse.search import search
   i = load('data/assignment_energy.json'); rows = list(i.grid); rows[4] = '#####....'; g = Grid(rows, i.terrain, i.cost)
   for a in ('bfs', 'dfs', 'ucs', 'greedy', 'astar'):
       r = search(g, i.depot, i.task('A').pickup, a); print(a, r.found, r.expanded)"
   ```

4. Tìm đường từ depot tới chính depot với cả 5 thuật toán: `expanded` bằng bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.grid import Grid; from warehouse.search import search
   i = load('data/assignment_energy.json'); g = Grid.from_instance(i)
   print([search(g, i.depot, i.depot, a).expanded for a in ('bfs', 'dfs', 'ucs', 'greedy', 'astar')])"
   ```

5. Dựng bảng chặng bằng BFS cho demo Base. Round trip của A là bao nhiêu, có vừa Slot 1 (16 phút) không?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.search import build_leg_table
   i = load('data/assignment_instance.json'); L = build_leg_table(i, 'bfs')
   print(L['depot', 'A'].time + L['A', 'depot'].time)"
   ```

6. Trên lưới `.~.`, chi phí đi (0, 0) → (0, 1) và chiều ngược lại là bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.grid import Grid; from warehouse.instance_io import DEFAULT_TERRAIN, DEFAULT_COST; from warehouse.search import search
   g = Grid(['.~.'], DEFAULT_TERRAIN, DEFAULT_COST)
   print(search(g, (0, 0), (0, 1), 'ucs').cost, search(g, (0, 1), (0, 0), 'ucs').cost)"
   ```

7. Đổi chi phí ô thường thành 2: `min_tau` và h từ depot tới A bằng bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.grid import Grid; from warehouse.search import heuristic
   i = load('data/assignment_energy.json'); g = Grid(i.grid, i.terrain, {'normal': 2, 'slow': 5})
   print(g.min_tau, heuristic(g, (3, 4), (7, 4)))"
   ```

8. DFS trên lưới trống 3×3 từ tâm (1, 1) tới góc (2, 2): đường đi là gì?

   ```bash
   uv run python -c "
   from warehouse.grid import Grid; from warehouse.instance_io import DEFAULT_TERRAIN, DEFAULT_COST; from warehouse.search import search
   g = Grid(['...', '...', '...'], DEFAULT_TERRAIN, DEFAULT_COST)
   r = search(g, (1, 1), (2, 2), 'dfs'); print(r.moves, r.path)"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | bfs 4 12 11; dfs 12 12 13; ucs 8 8 18; greedy 4 12 5; astar 8 8 11 | ở (0, 0) không lên được nên DFS đi xuống rồi cứ thế đi sâu, vòng quanh cả bản đồ (12 bước, toàn ô thường); A* mở rộng ít hơn UCS |
| 2 | bfs 4 6; ucs 4 6; astar 4 6 | đường thẳng giờ tốn 1 + 2 + 2 + 1 = 6 < 8, nên đường tối ưu trùng đường của BFS |
| 3 | cả 5: `False 5` | depot chỉ còn nối với 4 ô trong hai ngõ cụt K và L; không tới được thì thuật toán nào cũng duyệt hết 5 ô |
| 4 | `[1, 1, 1, 1, 1]` | kiểm tra đích khi lấy ra, không có nhánh riêng cho start = goal |
| 5 | `24` | BFS đi thẳng qua 2 ô chậm cả hai chiều: 12 + 12 > 16, nên với bảng chặng BFS, A không vừa Slot 1 |
| 6 | `5 1` | τ là chi phí đi **vào** ô; vì vậy bảng chặng tìm riêng hai chiều |
| 7 | `2 8` | `min_tau` = min(2, 5) = 2; h = 4 × 2 |
| 8 | 6 bước: (1, 1), (0, 1), (0, 0), (1, 0), (2, 0), (2, 1), (2, 2) | DFS ưu tiên "lên" rồi đi sâu; đường ngắn nhất chỉ có 2 bước |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Phát biểu bài toán tìm đường thành bài toán tìm kiếm?
  **Gợi ý:** Trạng thái là một ô; trạng thái đầu là ô xuất phát; hành động là đi sang ô kề 4 hướng không
  phải kệ; chi phí một bước là τ của ô đi vào; kiểm tra đích là ô hiện tại bằng ô đích. Bảng ở mục 4.2.
- **Hỏi:** BFS có tối ưu không?
  **Gợi ý:** Tối ưu số bước, không tối ưu thời gian khi có ô chậm. Ví dụ depot → A: BFS 4 bước nhưng 12
  phút; A* 8 bước, 8 phút.
- **Hỏi:** Vì sao A* tối ưu, và vì sao h của nhóm hợp lệ?
  **Gợi ý:** h = Manhattan × `min_tau` không bao giờ vượt chi phí thật vì mỗi bước giảm Manhattan nhiều
  nhất 1 và tốn ít nhất `min_tau`. Nó còn nhất quán (h(c) ≤ τ(n) + h(n)), đây là điều kiện để A* dùng
  tập đóng mà vẫn tối ưu.
- **Hỏi:** Vì sao A* mở rộng ít ô hơn UCS?
  **Gợi ý:** h hướng tìm kiếm về phía đích. A* chỉ mở rộng ô có g + h ≤ C*, và mọi ô như vậy UCS cũng mở
  rộng. Demo: 14 so với 21.
- **Hỏi:** Greedy và DFS có tối ưu, có đầy đủ không?
  **Gợi ý:** Không tối ưu (ví dụ DFS ở bài 8 đi 6 bước thay vì 2). Cả hai đầy đủ trên lưới hữu hạn vì có
  tập đã thăm hoặc tập đóng, không lặp lại ô.
- **Hỏi:** `expanded` được đếm thế nào? Vì sao BFS cũng kiểm tra đích khi lấy ra?
  **Gợi ý:** Mỗi lần lấy một trạng thái ra khỏi frontier mà không bỏ qua thì cộng 1, tính cả đích (§14.4).
  Cả 5 dùng cùng quy ước nên con số so sánh được trong Exp 1.
- **Hỏi:** Hai ô cùng độ ưu tiên thì ô nào ra trước? Vì sao phải quy định?
  **Gợi ý:** Ô đẩy vào trước ra trước, nhờ bộ đếm trong khoá heap. Quy định này giúp kết quả tất định:
  chạy lại luôn ra cùng đường đi và cùng `expanded`, nên thí nghiệm tái lập được.
- **Hỏi:** Bảng chặng là gì, vì sao không giả định đối xứng?
  **Gợi ý:** Thời gian, năng lượng và đường đi giữa mọi cặp điểm có thứ tự (depot, ô lấy hàng, trạm); bộ
  xếp lịch chỉ đọc thời lượng từ đây. τ là chi phí đi vào ô nên hai chiều có thể khác nhau, ví dụ lưới
  `.~.` cho 5 phút và 1 phút.
- **Hỏi:** Độ phức tạp?
  **Gợi ý:** BFS, DFS O(V); UCS, Greedy, A* O(V log V) do heap; bộ nhớ O(V). Bảng chặng chạy n(n − 1) lần
  tìm đường với n điểm.
- **Hỏi:** `time_ms` đo cái gì?
  **Gợi ý:** Thời gian chạy thuật toán, đo bằng `time.perf_counter()` từ đầu hàm tới lúc có kết quả;
  không gồm việc đọc file hay dựng lưới.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_grid.py tests/test_search.py tests/test_leg_table.py
```

Lệnh acceptance: depot → A trên bản đồ demo với cả 5 thuật toán. BFS phải in `4 12`; UCS và A* phải in
`8 8`.

```bash
uv run python -c "
from warehouse.instance_io import load
from warehouse.grid import Grid
from warehouse.search import search
i = load('data/assignment_energy.json'); g = Grid.from_instance(i)
for a in ('bfs','dfs','ucs','greedy','astar'):
    r = search(g, i.depot, i.task('A').pickup, a); print(a, r.found, r.moves, r.cost, r.expanded)"
```

In bảng chặng 7 × 7 của demo có pin:

```bash
uv run python -c "
from warehouse.instance_io import load; from warehouse.search import build_leg_table, leg_points
i = load('data/assignment_energy.json'); L = build_leg_table(i); p = list(leg_points(i))
print('      ' + ' '.join(f'{v:>5}' for v in p))
for u in p: print(f'{u:>5} ' + ' '.join(f'{L[u, v].time:>5}' for v in p))"
```
