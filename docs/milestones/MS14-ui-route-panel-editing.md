# MS14 — So sánh 5 thuật toán, kho ngẫu nhiên, sửa task, kiểm tra lịch: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV1 học phần "Tìm đường — so sánh 5 thuật toán"; TV5 học phần giao diện; cả nhóm đọc
> mục 10 để demo.
> Commit: tag `ms14` · Prompt: [`MS14-ui-route-panel-editing.md`](../antigravity/prompts/MS14-ui-route-panel-editing.md) ·
> Hand-off: [`MS14-handoff.md`](MS14-handoff.md) · Vòng sửa: [`MS14-fix-1.md`](../antigravity/fixes/MS14-fix-1.md)

## 1. Tóm tắt

MS14 lấp các chỗ trống giữa tab 1 và đề bài, và làm buổi demo sinh động hơn. Không dòng nào trong
`warehouse/` bị sửa (Base đã đóng băng).

- **So sánh 5 thuật toán (Module 1).** Mục mới ở tab 1 chạy cả BFS, DFS, UCS, Greedy, A* trên cùng một
  cặp điểm và in đúng các đầu ra đề yêu cầu cho Module 1: đường đi, số bước, chi phí, số node mở rộng,
  thời gian.
  - Bản đồ có hai nguồn: kho đang sửa ở tab 1, hoặc **kho ngẫu nhiên** sinh bằng chính bộ sinh của Exp 1
    (kích thước 10/20/50, mật độ 0,1/0,2/0,3, chi phí đều hoặc không đều, seed, tuỳ chọn đích bị vây kín).
  - Cùng seed thì ra đúng ca trong `results/exp1_search_raw.csv`.
- **Sửa danh sách task**: thêm, sửa, xoá task trong một bảng rồi tính lại. Đề yêu cầu người quản lý "đổi
  được bản đồ, task hoặc lịch rảnh của robot rồi tính lại"; trước MS14 chỉ chưa sửa được task.
- **Kiểm tra lịch**: 6 dòng ✅/❌ giống khung "Validation" trong Figure 1 của đề, tính độc lập với CSP.
- **Sửa thêm**: nút đổi ô thường ↔ ô chậm ở tab 1; ở tab 2 dời được trạm sạc và nhập/xuất JSON.
- **Thanh trượt thời gian** (phần tuỳ chọn, đã làm): kéo tới phút *t* để thấy từng robot đang đứng ở ô nào.
- Một vòng sửa: bảng 5 thuật toán bị cắt mất 2 cột ở màn hình 1440 px, và test dời trạm kiểm quá lỏng.

Trạng thái Definition of Done (sau vòng sửa):

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 64 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 445 passed, 3 deselected (khoảng 30 giây; trước MS14 là 414 test, 55,6 giây) |
| `uv run streamlit run app.py` | kiến trúc sư bấm thử ở cửa sổ 1440 × 900 (mục 6.2) |

Bộ test nhanh hơn dù có thêm 31 test, vì các hình vẽ giờ được cache dưới dạng ảnh PNG (mục 7).

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu | Hiện thực ở đâu | Bằng chứng |
|---|---|---|
| Đề, Module 1: in đường đi, số bước, chi phí, node mở rộng, thời gian | [`run_all_algorithms`](../../ui/route_panel.py#L134), [`results_table`](../../ui/route_panel.py#L146) | `test_demo_depot_to_a_numbers_and_results_table`, `test_demo_depot_to_d_numbers` |
| Đặc tả §12.1: BFS 4 bước/12 phút, A* 8 bước/8 phút tới A | như trên, kho hiện tại | `test_route_panel_current_and_random_cases` (AppTest) |
| Đề, Experiment 1: nhiều kích thước, mật độ, chi phí đều/không đều, ca không tới được | [`random_route_case`](../../ui/route_panel.py#L92) gọi `generator.search_case` / `walled_case` | `test_random_route_case_matches_exp1_rows` (3 ca), `test_random_walled_case_unreachable_and_table` |
| Đề: "change the map, tasks or robot availability and recalculate" | [`instance_with_task_rows`](../../ui/task_editor.py#L98), [`_on_toggle_slow`](../../ui/tab_base.py#L176) | 13 test sửa task trong `tests/test_ui_helpers.py`; `test_validation_slow_toggle_and_tab2_station_move` |
| Đề, Figure 1: khung Validation | [`base_checks`](../../ui/validation.py#L19) | `test_base_checks_tampered_inputs_fail_exact_single_check`, `test_validation_module_is_independent_of_csp_and_planner` |
| Đặc tả §15: tab 2 chỉnh trạm và dữ liệu | [`_render_station_and_data_editor`](../../ui/tab_energy.py#L584), [`_on_move_station`](../../ui/tab_energy.py#L237) | `test_validation_slow_toggle_and_tab2_station_move` |
| R5: tất định | `random_route_case` chỉ dùng seed | `test_random_route_case_is_deterministic` |
| ARCHITECTURE §9: `ui/draw.py` không import streamlit | `draw_search_case` chỉ import `RouteCase` khi kiểm kiểu | `test_ui_draw_does_not_import_streamlit` |

## 3. Cây thư mục thay đổi

```text
+ ui/route_panel.py          mục "Tìm đường — so sánh 5 thuật toán"
+ ui/task_editor.py          đọc/ghi bảng task (hàm thuần)
+ ui/validation.py           6 kiểm tra lịch (hàm thuần, không gọi CSP)
+ ui/timeline.py             vị trí robot ở phút t (hàm thuần)
~ ui/draw.py                 + draw_search_case; draw_map có thêm robot_positions=
~ ui/state.py                + ALGO_ORDER, figure_to_png_uri
~ ui/tab_base.py             bảng sửa task, nút ô chậm, Kiểm tra lịch, thanh trượt, gắn mục tìm đường, cache ảnh
~ ui/tab_energy.py           expander "Chỉnh trạm và dữ liệu", cache ảnh
+ tests/test_route_panel.py  8 test
+ tests/test_ui_helpers.py   19 test
~ tests/test_draw.py         +2 test (9 → 11)
~ tests/test_ui_smoke.py     +2 test AppTest (7 → 9); 1 test cũ tìm bảng theo cột thay vì theo vị trí
~ README.md                  mục giao diện
+ docs/milestones/MS14-handoff.md
```

Kiến trúc sư thêm file này, 3 ảnh `docs/milestones/img/MS14-*.png` và cập nhật `docs/CODEBASE.md`,
`docs/ARCHITECTURE.md` §9, `docs/CHECKLIST.md`.

## 4. Giải thích từng file

### 4.1 `ui/route_panel.py` — so sánh 5 thuật toán

**Vai trò.** Phần trên của file là hàm thuần (test được không cần Streamlit), phần dưới là
`render_route_panel`, được [`tab_base.render`](../../ui/tab_base.py#L662) gọi ngay trước mục thí nghiệm.

**`RouteCase`** gói đủ dữ liệu của một ca tìm đường độc lập: `grid`, `terrain`, `cost`, `start`, `goal`,
`label` (tiêu đề hình) và `point_labels` (nhãn ô, ví dụ `{depot: "0", ô A: "A"}` hoặc `{S, G}`). Ca tìm
đường không cần robot, slot hay task, nên không dùng `Instance`.

**Hai cách tạo ca:**
- `instance_route_case(instance, start, goal)` lấy lưới, địa hình, chi phí của kho tab 1. Ca được dựng
  lại ở mỗi lần Streamlit chạy lại, nên vừa sửa kho là bảng đổi theo ngay.
- `random_route_case(size, density, weighted, seed, *, walled=False)` **không tự sinh lưới**. Nó gọi đúng
  `generator.search_case(seed, size, density, weighted)`, hoặc `generator.walled_case(seed, size)` khi
  chọn đích bị vây kín, với `DEFAULT_TERRAIN` / `DEFAULT_COST`, giống hệt `experiments/exp1_search.py`.
  Nhờ vậy ca trên trang **chính là** ca trong thí nghiệm. `walled_case` tự cố định mật độ 0,2 và chi phí
  không đều, nên khi bật "vây kín" hai ô mật độ và chi phí bị khoá lại.

**`run_all_algorithms(case)`** dựng `Grid` một lần rồi gọi `search.search` cho 5 thuật toán theo thứ tự
`ALGO_ORDER`. Không cache: trên lưới 50 × 50, sinh kho mất khoảng 1,5 ms và cả 5 thuật toán khoảng 2 ms.
Cột thời gian vì vậy luôn là số đo của lần chạy này.

**`results_table(results)`** ra đúng 7 cột:

| Cột | Ý nghĩa |
|---|---|
| Thuật toán | BFS, DFS, UCS, Greedy, A* |
| Tìm thấy | Có / Không |
| Số bước | `moves`, hoặc "—" khi không tìm thấy |
| Chi phí (phút) | `cost` = tổng τ các ô đi vào, hoặc "—" |
| Tối ưu | ✓ nếu bằng chi phí của UCS; ✗ (+k phút) nếu đắt hơn; "—" nếu không tìm thấy |
| Node mở rộng | số lần lấy ra khỏi frontier, tính cả đích (§14.4) |
| Thời gian (ms) | chỉ đo quanh thuật toán |

Cột chữ và cột số không trộn lẫn (cùng quy ước "—" với bảng chế độ ở tab 2). Lấy UCS làm mốc "tối ưu" vì
UCS luôn tìm được đường rẻ nhất (§6).

**Giao diện** (tên khoá widget dùng trong test):
- `route_source`: chọn "Kho hiện tại (tab 1)" hay "Kho ngẫu nhiên (bộ sinh Exp 1)".
- Kho hiện tại: `route_start`, `route_goal` chọn Depot, một task, hoặc "Ô tuỳ chọn" (thêm 4 ô nhập
  hàng/cột). Nếu điểm đầu hoặc đích là kệ, trang cảnh báo; cả 5 thuật toán trả "không tìm thấy" với 0 node
  (ARCHITECTURE §5.3).
- Kho ngẫu nhiên: `route_rand_size`, `route_rand_density`, `route_rand_weighted`, `route_rand_walled`,
  `route_rand_seed`; nút `route_rand_generate` ("Sinh kho ngẫu nhiên") và `route_rand_next` ("Seed kế
  tiếp", tăng seed rồi sinh luôn).
  - Kho chỉ được sinh khi bấm nút, rồi lưu trong `st.session_state["route_random_case"]`, để bản đồ đứng
    yên trong lúc người xem chọn đường cần vẽ.
  - Đổi thông số mà chưa bấm thì trang nhắc "Thông số đã đổi — bấm Sinh kho ngẫu nhiên để áp dụng".
- Bảng 5 thuật toán chiếm cả bề ngang (sau vòng sửa). Bên dưới là `route_show_algos` (mặc định BFS và
  A*) và bản đồ.

**Chi tiết dễ bị hỏi:** mục này **luôn chạy cả 5 thuật toán**, không theo lựa chọn ở thanh bên. Thanh bên
chỉ quyết định thuật toán dùng để dựng bảng chặng cho lập lịch.

### 4.2 `ui/draw.py` — `draw_search_case` và vị trí robot

- [`draw_search_case(case, paths, *, title=None)`](../../ui/draw.py#L1111):
  - Vẽ địa hình bằng **một lệnh `imshow`** trên mảng màu, thay vì 2.500 hình chữ nhật cho lưới 50 × 50.
  - Ô đầu viền xanh dương, ô đích viền xanh lá; đường đi theo thứ tự màu `ROUTE_COLORS`, có chú thích
    dưới trục.
  - **Lưới lớn** (cạnh > 20): không ghi số "5" lên ô chậm, vạch chia mỗi 5 ô, đường lưới 0,25 pt, đường đi
    không có chấm, hình rộng tối đa 8,4 inch.
  - File vẫn không import Streamlit: `RouteCase` chỉ được import dưới `TYPE_CHECKING`.
- `draw_map(..., robot_positions=None)`: tham số mới, không bắt buộc. Mỗi robot là một nhãn màu theo
  `_ROBOT_STYLES`; nhiều robot cùng ô thì xếp lệch ngang, ô có nhãn sẵn (depot, task) thì nhãn robot dời
  lên trên. Mọi lời gọi cũ không đổi.

![Kho demo, depot → A](img/MS14-route-demo.png)

BFS (xanh) đi thẳng qua 2 ô chậm: 4 bước, 12 phút. A* (cam) đi vòng: 8 bước, 8 phút. Đây đúng là ví dụ
§12.1 của đặc tả.

![Kho ngẫu nhiên 50 × 50, seed 501300](img/MS14-route-50x50.png)

Kho 50 × 50, mật độ 0,3, chi phí không đều, seed 501300. BFS đi 35 bước tốn 63 phút. A* đi 39 bước, dài
hơn 4 bước, nhưng chỉ tốn 51 phút vì tránh được ô chậm.

### 4.3 `ui/task_editor.py` — sửa danh sách task

- `TASK_COLUMNS`: Mã task, Hàng, Cột, Robot được phép, Slot sớm nhất, Slot muộn nhất, Làm sau.
- [`tasks_to_rows(instance)`](../../ui/task_editor.py#L78): mỗi task một dòng; robot và "làm sau" viết
  thành chuỗi cách nhau bằng dấu phẩy (`"R1, R2"`, `"A"`).
- [`instance_with_task_rows(instance, rows)`](../../ui/task_editor.py#L98):
  - chuyển instance sang dict bằng `instance_io.to_dict`, thay `tasks`, rồi đọc lại bằng
    `instance_io.from_dict`;
  - vì vậy **loader kiểm mọi thứ**: ô lấy hàng phải là ô thường, mã task không trùng, robot có thật,
    cửa sổ hợp lệ, task trong "làm sau" có thật.
- **Quy tắc đọc một dòng:**
  - bỏ qua dòng có mã task trống;
  - để trống cột robot thì mọi robot đều được làm (mặc định của loader);
  - để trống cả hai cột slot thì cửa sổ là cả ca; chỉ điền một cột là lỗi;
  - để trống "Làm sau" thì không có ràng buộc thứ tự;
  - số không nguyên ở hàng, cột hoặc slot là lỗi, kèm số dòng.
- **Vì sao không dùng `planner.with_task`:** hàm đó chỉ sửa được task có sẵn, không thêm hay xoá được, mà
  phần Base của planner đã đóng băng.
- **Trên tab 1:** bảng `st.data_editor` cho thêm/xoá dòng và nút "Áp dụng thay đổi task". Khoá của bảng
  kèm số phiên bản (`base_task_editor_<n>`). Số này tăng mỗi khi instance bị thay từ chỗ khác (bước demo,
  khôi phục, tải JSON, đổi ô, sửa slot); nếu không, bảng vẫn giữ các sửa đổi cũ của instance trước. Khi
  có lỗi, trang báo lỗi và giữ instance cũ.

### 4.4 `ui/validation.py` — kiểm tra lịch

[`base_checks(instance, plan)`](../../ui/validation.py#L19) trả `[]` nếu lịch chưa khả thi. Nếu khả thi, nó
trả 6 `Check(label, ok, detail)`, chỉ đọc các dòng `activity == "task"` của thời gian biểu, instance và
`plan.legs`:

| # | Dòng hiện trên trang | Điều kiện |
|---|---|---|
| 1 | Mọi task được giao đúng một lần | mỗi task xuất hiện đúng 1 lần |
| 2 | Không robot nào làm hai task trong một slot | mỗi cặp (robot, slot) có tối đa 1 task |
| 3 | Đúng cửa sổ slot và robot đủ điều kiện | `e_t ≤ j ≤ l_t` và robot ∈ `eligible` |
| 4 | Robot chỉ làm việc trong slot sẵn sàng | j ∈ `available` của robot |
| 5 | Thứ tự trước–sau được tôn trọng | `slot(u) < slot(t)` với mọi u trong `t.after` |
| 6 | Đi-về vừa độ dài slot | `legs[(depot, t)] + legs[(t, depot)] ≤ L_j` |

**Chi tiết dễ bị hỏi:** module không import `scheduling`, `csp` hay `planner` (có test kiểm bằng AST). Nó
là một bộ kiểm thứ hai, viết lại các ràng buộc từ đầu. Nếu CSP sai, ví dụ quên một ràng buộc, khung này sẽ
hiện ❌. Trên trang, lịch luôn do CSP tạo nên luôn ✅; các ca ❌ được tạo trong test bằng cách cố ý làm sai
lịch (mục 6).

### 4.5 `ui/timeline.py` — vị trí robot theo phút

[`robot_positions(instance, plan, minute)`](../../ui/timeline.py#L19):
- Tìm slot j chứa phút đó (`T_j ≤ minute < T_j + L_j`, với `T_j` là tổng độ dài các slot trước) và số phút
  đã trôi `e = minute − T_j`.
- Robot có task ở slot j đi theo `plan.routes[(robot, j)].cells` (đường đi-về). Nó đứng ở ô cuối cùng mà
  tổng τ các ô đã bước vào ≤ e. Bước vào ô chậm mất 5 phút, nên robot đứng yên ở ô trước đó 4 phút rồi
  mới "nhảy" sang.
- Robot rảnh, robot đã về, lịch chưa khả thi, hay phút ≥ tổng độ dài ca: đứng ở depot.
- Trên tab 1: expander "Vị trí robot theo thời gian" có thanh trượt `base_time_slider` (0 … 44 trên kho
  demo), chỉ hiện khi lịch khả thi.

![Phút 22 trên kho demo](img/MS14-timeline-t22.png)

Phút 22 (slot 2 bắt đầu ở phút 16, đã trôi 6 phút): R1 vừa tới B (5,8); R2 đã lấy C ở phút 20 và đang về,
đứng ở (4,5).

### 4.6 Các phần sửa trong `ui/tab_base.py`, `ui/tab_energy.py`, `ui/state.py`

- **Tab 1, nút `base_toggle_slow`** ("Đổi ô thường ↔ ô chậm"): dùng chung hai ô hàng/cột với nút đổi kệ.
  Ô đang là kệ thì báo "Ô đang là kệ; đổi sang ô thường trước." Ô depot hay ô lấy hàng thì loader báo
  lỗi, vì các ô này phải là ô thường.
- **Tab 1, mục "Kiểm tra lịch"**: nằm dưới bảng thời gian biểu, trước Gantt.
- **Tab 2, expander "Chỉnh trạm và dữ liệu":**
  - Mỗi trạm có hai ô hàng/cột và nút "Dời trạm" (`energy_move_<id>`), gọi `planner.with_station_cell`.
    Trạm trùng depot hoặc trên kệ thì báo lỗi và giữ nguyên.
  - Tải xuống / tải lên JSON giống tab 1. Tệp không có khối `energy` đang bật bị từ chối.
  - Sau khi tải lên, các khoá cũ của form "Tìm đường có pin" được chỉnh lại cho khớp instance mới.
- **`ui/state.py`**: `ALGO_ORDER` (thứ tự 5 thuật toán) và `figure_to_png_uri(fig)` (lưu hình thành chuỗi
  PNG để `st.image` hiển thị).
- **Cache ảnh:** bản đồ, Gantt, biểu đồ pin và hình "Tìm đường có pin" ở cả hai tab giờ được vẽ một lần cho
  mỗi bộ đầu vào (`instance_json`, thuật toán, phương pháp, giới hạn giờ, …). Lần sau Streamlit chỉ lấy
  ảnh từ cache (`@st.cache_data(max_entries=64)`). Xem mục 7 vì sao.

## 5. Luồng dữ liệu và một lần chạy tay

**Ca 1 — kho hiện tại, depot (3,4) → A (7,4):**
1. `instance_route_case` lấy lưới 8 × 9 của kho demo; nhãn ô: `0` ở depot, `A`–`D` ở ô lấy hàng.
2. `run_all_algorithms` gọi 5 lần `search`, ra (số bước, chi phí, node mở rộng):

   | BFS | DFS | UCS | Greedy | A* |
   |---|---|---|---|---|
   | 4, 12, 11 | 4, 12, 7 | 8, 8, 21 | 4, 12, 5 | 8, 8, 14 |

3. `results_table`: UCS và A* được ✓; BFS, DFS, Greedy được "✗ (+4 phút)". A* mở 14 node so với 21 của
   UCS, vì heuristic Manhattan × τ_min hướng nó về phía A.
4. Bản đồ vẽ BFS và A* (mặc định), như hình ở mục 4.2.

**Ca 2 — kho ngẫu nhiên, nhập 10 × 10, mật độ 0,1, chi phí đều, seed 100100:**
1. `random_route_case(10, 0.1, False, 100100)` gọi `search_case`, ra start (3,2), goal (3,7).
2. Cả 5 thuật toán tìm thấy. BFS 5/5/44; DFS 55/55/65; UCS 5/5/44; Greedy 5/5/6; A* 5/5/6.
3. Mở `results/exp1_search_raw.csv`, tìm `instance_id = exp1-rand-n10-w0-d1-s100100`: 5 dòng mang đúng các
   số trên. Kiến trúc sư đã lặp lại phép so này cho **cả 630 ca × 5 thuật toán = 3.150 dòng**: không lệch
   dòng nào.

**Ca 3 — thêm task E ở (4,8) bằng bảng sửa task:**
1. Bảng ra 5 dòng; `instance_with_task_rows` đọc lại qua loader. E có cửa sổ cả ca và mọi robot.
2. Bảng chặng: depot ↔ E = 5 + 5 = 10 phút, vừa mọi slot.
3. `plan_base` vẫn khả thi: R1 làm A (slot 1), B (slot 2), **E (slot 3)**; R2 làm D, C.
4. Kiểm tra lịch: 6 dòng ✅. Đổi E sang ô (7,0) thì đi-về 12 + 12 = 24 phút, dài hơn mọi slot (16, 12,
   16), nên lịch vô nghiệm và chẩn đoán chỉ ra E.

## 6. Bằng chứng kiểm thử

### 6.1 Test tự động (31 test mới)

| Test | Kiểm tra điều gì | Kết quả / số liệu |
|---|---|---|
| `test_demo_depot_to_a_numbers_and_results_table` | 5 thuật toán depot → A, cột "Tối ưu" | số ở mục 5, BFS "✗ (+4 phút)" |
| `test_demo_depot_to_d_numbers` | depot → D | BFS 8 bước/16 phút (30 node); UCS 8/8 (22); A* 8/8 (15) |
| `test_random_route_case_matches_exp1_rows` (3 ca) | dựng lại ca Exp 1 từ seed | 100100, 201200, 501300 khớp từng số |
| `test_random_walled_case_unreachable_and_table` | ca vây kín seed 105000 | cả 5 "Không", mỗi thuật toán 68 node |
| `test_random_route_case_is_deterministic` | cùng tham số ra cùng ca (R5) | bằng nhau |
| `test_draw_search_case_10x10_and_50x50_large_grid_rules` | luật vẽ lưới lớn | 50 × 50: chỉ 2 chữ (S, G) |
| 13 test sửa task (`tests/test_ui_helpers.py`) | lưu rồi đọc lại; thêm E ba kiểu; xoá D; 4 lỗi loader; 2 lỗi đọc bảng | đúng như mục 5 |
| `test_base_checks_tampered_inputs_fail_exact_single_check` | 6 cách cố ý làm sai, mỗi cách hỏng **đúng một** dòng | ví dụ đặt slot 1 = 15 với lịch cũ thì chỉ dòng 6 ❌ |
| `test_validation_module_is_independent_of_csp_and_planner` | không import CSP/planner (đọc AST) | qua |
| `test_robot_positions_demo_default_verified_timestamps` | phút 0, 8, 20, 22, 44 | phút 8: R1 ở A, R2 ở D; phút 22 như hình |
| `test_route_panel_current_and_random_cases` (AppTest) | bấm trên trang: kho hiện tại, seed 100100, vây kín 105000 | A* 8, BFS 12; BFS 5 bước/44 node; 5 "Không" |
| `test_validation_slow_toggle_and_tab2_station_move` (AppTest) | 6 ✅; ô (7,6) thành ô chậm thì vô nghiệm do A; dời K tới (2,4) rồi thử dời vào depot | K ở (2,4) cả trước và sau lần dời bị từ chối |

### 6.2 Kiến trúc sư kiểm thêm

- **Đối chiếu toàn bộ Exp 1:** 3.150/3.150 dòng khớp (số bước, chi phí, node mở rộng, tìm thấy).
- **Bảng sửa task** trên 39 instance (4 bước demo, các file `data/`, 30 instance `base_instance(size=12)`):
  - lưu rồi đọc lại ra đúng instance cũ, kể cả khi thêm một dòng trống kiểu `data_editor` (NaN);
  - Kiểm tra lịch cho 6 ✅ đúng khi `plan_base` khả thi.
- **Thanh trượt:** từ phút 0 tới 44, mỗi phút robot đi tối đa 1 ô và không bao giờ đứng trên kệ.
- **Trình duyệt, cửa sổ 1440 × 900:**
  - Vòng 1: bảng 5 thuật toán bị cắt mất cột "Node mở rộng" và "Thời gian (ms)", phải sửa.
  - Vòng 2: bảng rộng 970 px, không còn thanh cuộn ngang.
  - Bảng sửa task, nút sinh kho, expander tab 2 đều chạy; console không có lỗi.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| Kho ngẫu nhiên dùng lại `search_case` / `walled_case`, không viết bộ sinh mới | số trên trang phải trùng số trong thí nghiệm | nói được "đây đúng là ca thứ … của Exp 1" khi bảo vệ |
| Kho ngẫu nhiên chỉ dùng cho tìm đường, không lập lịch | bộ sinh Exp 1 chỉ sinh lưới + 2 điểm, không có robot, slot, task | muốn lập lịch trên kho khác thì tải JSON lên |
| Sửa task qua `to_dict` → `from_dict`, không qua `with_task` | `with_task` không thêm/xoá được; Base đã đóng băng | mọi lỗi dữ liệu do loader báo, cùng thông báo với khi tải JSON |
| Kiểm tra lịch viết lại ràng buộc từ đầu | là bộ kiểm thứ hai, không dựa vào code cần kiểm | trên trang luôn ✅; giá trị nằm ở test cố ý làm sai |
| **Sai khác:** mọi hình ở cả hai tab được cache thành PNG (`figure_to_png_uri` + `st.cache_data`) | thêm hình mới làm bộ test từ 54,7 s lên 74,8 s, vì `st.pyplot` mã hoá lại PNG ở mỗi lần chạy lại | bộ test còn 30 s, trang phản hồi nhanh hơn; kết quả tìm đường vẫn không cache |
| **Sai khác:** `test_demo_steps_4a_and_4b_behave_as_expected` tìm bảng theo cột thay vì `at.dataframe[1]` | `st.data_editor` mới cũng được AppTest đếm là một bảng, làm lệch chỉ số | test giữ nguyên điều cần kiểm |

## 8. Hạn chế và việc để lại cho sau

- Không có thao tác bấm thẳng lên bản đồ: muốn đổi ô vẫn phải nhập hàng/cột. Làm được nhưng cần một gói
  component mới (luật R12), nên không làm.
- Thanh trượt chỉ có ở tab 1. Tab 2 có sạc pin giữa đường; vị trí robot khi sạc cần thêm thông tin từ
  `activity_segments`.
- Khung Kiểm tra lịch chỉ có ở tab 1. Lịch có pin đã có bộ kiểm riêng `tests/schedule_validator.py`, nhưng
  bộ đó nằm trong `tests/` nên giao diện không được dùng.
- Cột "Thời gian (ms)" đổi nhẹ mỗi lần trang chạy lại; số node và chi phí thì luôn giống nhau.
- Cache ảnh giữ tối đa 64 ảnh mỗi loại; chạy lâu với nhiều instance khác nhau thì ảnh cũ bị bỏ dần (không
  sai, chỉ vẽ lại).

## 9. Dành cho người phụ trách (TV1 phần tìm đường, TV5 phần giao diện)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Mọi đáp án dưới đây kiến trúc sư đã chạy lại. Có thể bấm trên trang, hoặc chạy đoạn lệnh ở mục 10.

| Thử | Dự đoán | Đáp án |
|---|---|---|
| 1. Kho ngẫu nhiên 20 × 20, mật độ 0,2, chi phí không đều, seed 0 (giá trị mặc định) | UCS và A* cùng chi phí; A* mở ít node hơn nhiều | BFS 13 bước/25 phút; UCS và A* 17/21; UCS mở 224 node, A* 46 |
| 2. Bấm "Seed kế tiếp" (seed 1) | có khi BFS vẫn tối ưu | seed 1: BFS, UCS, Greedy, A* đều 16 bước/20 phút ✓; DFS 126 bước/218 phút |
| 3. 50 × 50, mật độ 0,2, chi phí không đều, seed 0 | DFS rất tệ | DFS 813 bước/1.289 phút (+1.244); A* 231 node so với 1.130 của UCS |
| 4. Cùng ca 3: số bước của UCS và A* | có bằng nhau không? | **không**: UCS 41 bước, A* 45 bước, cùng 45 phút. Có nhiều đường rẻ nhất; hai thuật toán phá hòa khác nhau |
| 5. Vây kín, 10 × 10, seed 105000 | 5 thuật toán mở cùng số node? | có: mỗi thuật toán mở 68 node rồi kết luận không có đường (duyệt hết vùng tới được) |
| 6. Kho hiện tại, đích là "Ô tuỳ chọn" (0,0) | | (0,0) là kệ: cảnh báo, 5 thuật toán "Không", 0 node |
| 7. Đặt điểm đầu = đích = Depot | | cả 5 thuật toán: 0 bước, 0 phút, mở 1 node (C9) |
| 8. Đổi ô (7,6) thành ô chậm, xem lại depot → A | BFS có thành tối ưu không? | có: cả 5 đều 4 bước/12 phút ✓ (đường vòng giờ cũng tốn 12). Lịch thành vô nghiệm vì A đi-về 24 > 16 |
| 9. Task A → Task D trên kho hiện tại | | BFS, UCS, Greedy, A* 4 bước/4 phút; DFS 16 bước/24 phút |
| 10. Thêm E ở (4,8) với slot sớm nhất = muộn nhất = 1 | | vô nghiệm: D chỉ vừa slot 1 (cửa sổ [1,2] nhưng đi-về 16 > slot 2 dài 12), nên slot 1 phải chứa A, D và E mà chỉ có 2 robot |
| 11. Thêm E ở (7,0) | | vô nghiệm, chẩn đoán chỉ ra E: đi-về 24 phút > mọi slot |
| 12. Kéo thanh trượt tới phút 20 | | R1 ở (5,6) đang đi tới B; R2 đứng ở C (4,7) |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Kho ngẫu nhiên trên trang khác gì kho trong Exp 1?
  **Gợi ý:** Không khác. Trang gọi đúng hàm sinh của Exp 1 với cùng seed, nên nhập seed của một dòng CSV là
  ra đúng ca đó. Đã đối chiếu đủ 3.150 dòng.
- **Hỏi:** Vì sao A* và UCS cùng chi phí mà khác số bước (thử 4)?
  **Gợi ý:** Hai đường khác nhau nhưng cùng rẻ nhất. UCS mở theo g, A* mở theo f = g + h, nên khi có nhiều
  đường tối ưu, hai thuật toán có thể dừng ở hai đường khác nhau. Đề chỉ yêu cầu chi phí tối ưu, không yêu
  cầu số bước ít nhất.
- **Hỏi:** Vì sao A* mở ít node hơn UCS mà vẫn tối ưu?
  **Gợi ý:** h = Manhattan × τ nhỏ nhất không bao giờ đoán quá chi phí thật (chấp nhận được và nhất quán),
  nên A* không bỏ sót đường rẻ hơn. h kéo việc mở node về phía đích thay vì loang đều như UCS.
- **Hỏi:** Khung Kiểm tra lịch lúc nào cũng ✅, vậy để làm gì?
  **Gợi ý:** Nó là bộ kiểm độc lập, viết lại 6 ràng buộc mà không dùng code CSP. Nếu CSP có lỗi, khung sẽ
  ❌. Test cố ý làm sai lịch 6 kiểu và mỗi kiểu bị bắt đúng dòng.
- **Hỏi:** Thêm task mới thì thời gian đi-về lấy ở đâu?
  **Gợi ý:** Từ bộ tìm đường. Instance mới được dựng lại, `build_leg_table` tính chặng depot ↔ E bằng
  thuật toán ở thanh bên. Không có con số nào gõ tay (R2).
- **Hỏi:** Vì sao mục này không dùng thuật toán đang chọn ở thanh bên?
  **Gợi ý:** Mục đích là so sánh, nên luôn chạy cả 5 trên cùng một cặp điểm. Thanh bên chỉ chọn thuật
  toán dựng bảng chặng cho lập lịch.
- **Hỏi:** Robot "đứng yên" vài phút trên thanh trượt là sao?
  **Gợi ý:** Bước vào ô chậm mất 5 phút; robot được tính là còn ở ô trước cho tới khi vào hẳn ô chậm.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_route_panel.py tests/test_ui_helpers.py
```

```bash
uv run pytest tests/test_ui_smoke.py -k "route_panel or station_move"
```

```bash
uv run python -c "from ui.route_panel import random_route_case, run_all_algorithms, results_table; print(results_table(run_all_algorithms(random_route_case(50, 0.3, True, 501300))))"
```

```bash
uv run streamlit run app.py
```

**Kịch bản demo gợi ý (khoảng 2 phút, tab 1):**
1. Kéo xuống "Tìm đường — so sánh 5 thuật toán". Với Depot → Task A: BFS 4 bước/12 phút ✗, A* 8 bước/8
   phút ✓. Đây đúng là ví dụ của đề.
2. Chọn "Kho ngẫu nhiên", kích thước 50, mật độ 0,3, giữ chi phí không đều, seed 501300, bấm "Sinh kho
   ngẫu nhiên". Chỉ ra BFS rẻ bước nhưng đắt phút (63 so với 51), A* mở 167 node so với 475 của UCS. Nói
   thêm: "ca này nằm trong `results/exp1_search_raw.csv`".
3. Bấm "Seed kế tiếp" vài lần cho người xem thấy kết quả thay đổi theo bản đồ.
4. Bật "Đích bị vây kín", seed 105000: cả 5 thuật toán đều kết luận không có đường.
5. Lên mục "Chỉnh dữ liệu", thêm dòng E ở (4,8), bấm "Áp dụng thay đổi task": E vào slot 3, Kiểm tra lịch
   6 ✅. Đổi E sang (7,0): vô nghiệm, chẩn đoán chỉ ra E.
6. Mở "Vị trí robot theo thời gian", kéo từ 0 tới 44 để thấy hai robot đi lấy hàng.
