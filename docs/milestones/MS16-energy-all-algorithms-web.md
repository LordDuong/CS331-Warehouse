# MS16 — Cả 5 thuật toán tìm đường ở Base + pin, nói thật về chặng không tối ưu: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc:
> - TV1 học `ui/leg_quality.py` và phần Streamlit;
> - TV4 học BFS (`tests/test_bfs.py`, câu hỏi `ms16-q1`–`q4`);
> - TV5 học DFS (`tests/test_dfs.py`, câu hỏi `ms16-q5`–`q8`) và phần trang web.
>
> Cả nhóm đọc mục 5 và mục 10 để demo.
> Commit: tag `ms16` · Prompt: [`MS16-energy-all-algorithms-web.md`](../antigravity/prompts/MS16-energy-all-algorithms-web.md) ·
> Hand-off: [`MS16-handoff.md`](MS16-handoff.md) · Vòng sửa: không có (PASS ngay lần đầu)

## 1. Tóm tắt

- **Bỏ quy tắc "tự chuyển sang A\*" (C12 cũ).** [`plan_energy`](../../warehouse/planner.py) giờ chạy đúng
  thuật toán người dùng chọn, cả 5: BFS, DFS, UCS, Greedy, A\*.
  - Bộ giải CSP có pin chỉ đọc bảng chặng `LegTable`, nên chạy với bảng chặng nào cũng đúng.
  - Kết luận "vô nghiệm" khi đó đúng *với bảng chặng của thuật toán đó*, chưa chắc kho vô nghiệm thật.
- **Module mới [`ui/leg_quality.py`](../../ui/leg_quality.py)** đo độ lệch của chặng so với chặng tối ưu
  (C17). Module thuần: chỉ dùng thư viện chuẩn và `warehouse`. Trang web và Streamlit dùng chung module này.
  Nó trả về:
  - thời gian đi-về từng task so với A\*;
  - tổng số phút dư;
  - số lần vi phạm bất đẳng thức tam giác qua trạm sạc.
- **Trang web**, ở cả tab 1 và tab 2:
  - hộp cảnh báo chặng không tối ưu;
  - nút "Chạy cả 5 thuật toán", bấm một dòng thì xem ngay lộ trình của thuật toán đó trên lưới;
  - bảng "Thuật toán nào dùng được với pin?";
  - nút "Chạy cả 5" cho truy vấn tìm đường có pin (1b);
  - nhãn vàng "không tối ưu thời gian" cạnh ô chọn thuật toán ở thanh đỉnh.
- **Streamlit, tab 2:** thông báo "đã tự động dùng A\*" đổi thành `st.warning` kèm bảng các task bị dài
  hơn, và thêm khung mở rộng "So sánh 5 thuật toán".
- **Bộ test riêng cho từng người:**
  - TV4: `tests/test_bfs.py`;
  - TV5: `tests/test_dfs.py`;
  - TV1: `tests/test_leg_quality.py`.

  Có thêm 8 câu hỏi đáp bảo vệ và 2 thuật ngữ mới.

Trạng thái Definition of Done (kiến trúc sư chạy lại khi review):

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 75 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 513 passed, 3 deselected (khoảng 35 giây; MS15 là 494) |
| `uv run pytest -m slow` | 3 passed |
| `uv run python web/build.py` | đóng gói 23 file vào `py.zip` (thêm `ui/leg_quality.py`) |
| Trình duyệt (kiểm tra 1–4 của prompt §7) | đều đạt, console không có lỗi |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu | Hiện thực ở đâu | Bằng chứng |
|---|---|---|
| Đề, Module 1: so sánh BFS, DFS, UCS, Greedy, A\* | `compare_plans`, [`compare_plan_algorithms`](../../web/bridge.py#L508), [`compare_energy_paths`](../../web/bridge.py#L777) | `test_compare_plan_algorithms_on_energy_demo`, `test_compare_energy_paths_reproduces_1b_table` |
| C12 sửa đổi: Base + pin chạy đúng thuật toán đã chọn | [`plan_energy`](../../warehouse/planner.py), `ui/state.resolve_energy_algo`, `bridge.plan` | `test_plan_energy_validation_ucs_and_timeout`, `test_plan_energy_keeps_requested_algo` |
| C17: `leg_quality` (đi-về, phút dư, vi phạm tam giác) | [`leg_quality`](../../ui/leg_quality.py#L22) | `tests/test_leg_quality.py` (4 test) |
| Đặc tả §6: bất đẳng thức tam giác chỉ được bảo đảm với chặng tối ưu | đếm trong `leg_quality` | seed 0–39: BFS 15, DFS 19, Greedy 20, UCS 0 kho có vi phạm |
| R9: pin vô hạn và không có trạm thì cho đúng kết quả Base, với *mỗi* thuật toán | — | `test_bfs_energy_steps_relaxed_table_and_r9`, `test_dfs_energy_steps_relaxed_table_and_r9` |
| R1, R7: JS không tự tính; bridge chỉ import thư viện chuẩn, `warehouse` và 3 module `ui` thuần | `web/js/*.js` chỉ gọi bridge | `tests/test_architecture.py` (AST), `test_worker_allow_list_only_names_bridge_functions` |
| Bảng "thuật toán nào dùng được" | [`web/content/algo_matrix.json`](../../web/content/algo_matrix.json) | `test_algo_matrix_json_schema` |

## 3. Cây thư mục thay đổi

```text
+ ui/leg_quality.py                 (mới, TV1)
+ web/content/algo_matrix.json      (mới)
+ tests/test_leg_quality.py         (mới, TV1)
+ tests/test_bfs.py                 (mới, TV4)
+ tests/test_dfs.py                 (mới, TV5)
~ warehouse/planner.py              (chỉ phần chặn thuật toán và docstring của plan_energy)
~ ui/state.py, ui/tab_energy.py
~ web/bridge.py, web/build.py
~ web/js/worker.js, web/js/results.js, web/js/editor.js, web/css/style.css
~ web/content/glossary.json (51 → 53), web/content/qa.json (122 câu)
~ tests/test_architecture.py, test_planner_energy.py, test_ui_smoke.py, test_web_bridge.py, test_web_static.py
~ README.md
```

## 4. Giải thích từng file

### 4.1 `warehouse/planner.py` — chỉ đổi phần chặn thuật toán

- Trước MS16, `plan_energy` báo lỗi nếu `algo ∉ {"ucs", "astar"}` (`_ENERGY_ALGOS`).
- Giờ nó chấp nhận mọi tên trong `search.ALGORITHMS` và vẫn báo `ValueError` cho tên lạ. Docstring nói rõ
  kết luận chỉ đúng với bảng chặng của thuật toán đã chọn.
- Code Base và phần còn lại của `plan_energy` không đổi.
- **Vì sao sửa ít vậy mà vẫn đúng?** Bộ giải CSP có pin (`scheduling_energy`, `battery`) chỉ cộng các
  chặng có hướng trong `LegTable`. Với mỗi chế độ, nó cộng đúng các chặng của chế độ đó:

  | Chế độ | Các chặng được cộng |
  |---|---|
  | `direct` | (d, p) + (p, d) |
  | `pre` | (d, k) + (k, p) + (p, d) |
  | `post` | (d, p) + (p, k) + (k, d) |
  | `charge` | (d, k) + (k, d) |

  Không chỗ nào giả định `T(u, k) + T(k, v) ≥ T(u, v)`. Hand-off của agent có bản rà soát chi tiết điều
  này trong `battery.py`, `scheduling_energy.py` và `diagnose_detail`. Kiến trúc sư đã đọc lại và đồng ý.

### 4.2 `ui/leg_quality.py` — đo độ lệch của bảng chặng (TV1)

Module thuần, được `web/bridge.py` (trong Pyodide) và `ui/tab_energy.py` (Streamlit) dùng chung, nên
hai giao diện không bao giờ tính lệch nhau.

| Tên | Làm gì |
|---|---|
| `ALGO_ORDER` | `("bfs", "dfs", "ucs", "greedy", "astar")`, thứ tự dòng trong mọi bảng so sánh |
| `leg_quality(instance, legs, algo, optimal_legs=None)` | so `legs` với bảng chặng A\* (tự dựng nếu không truyền) |
| `compare_plans(instance, mode, method, time_limit_s)` | gọi `plan_base` hoặc `plan_energy` cho cả 5 thuật toán, trả về dict theo `ALGO_ORDER` |
| `plan_summary_row(instance, mode, algo, plan, quality)` | một dòng phẳng, an toàn để chuyển sang JSON, cho bảng so sánh |

Kết quả của `leg_quality` gồm:

- `round_trips`: với mỗi task, `{task, algo_minutes, optimal_minutes}`, trong đó đi-về = (depot, p) + (p, depot).
- `extra_minutes`: tổng `algo_minutes − optimal_minutes` trên các task mà cả hai bảng đều tới được.
- **Vi phạm tam giác:** đếm mọi bộ ba `(u, k, v)` thỏa đủ các điều kiện sau:
  - `u ≠ v`, cả hai thuộc `{depot} ∪ tasks`;
  - `k` là một trạm sạc, đang bật hay tắt đều tính;
  - cả 3 chặng đều tới được;
  - `T(u, k) + T(k, v) < T(u, v)`.

  Chỉ giữ 20 bộ ba đầu tiên theo thứ tự `leg_points` để hiển thị.

**Chi tiết dễ bị hỏi:**

- **Vì sao vi phạm tam giác quan trọng?** Khi `T(d, k) + T(k, p) < T(d, p)`, đi vòng qua trạm lại
  *nhanh hơn* đi thẳng. Lúc đó chế độ `pre` có thể ngắn hơn `direct`: robot "ghé sạc" chỉ để đi nhanh hơn.
  - Bộ giải vẫn đúng, vì nó tính từng chế độ riêng.
  - Nhưng người xem dễ hiểu sai lịch. Và đó là dấu hiệu bảng chặng không phải đường ngắn nhất.
  - Với UCS và A\*, điều này không bao giờ xảy ra: đường tối ưu thỏa bất đẳng thức tam giác.
- **`n_charges`:** số dòng thời gian biểu có `activity == "charge"` hoặc chế độ `pre`/`post`.
- **`travel_minutes`:** Σ(end − start − charge_minutes) trên các dòng không `idle`. Vì `e = τ`, số phút
  này cũng là năng lượng di chuyển. Khi kế hoạch không `solved`, ba chỉ số này là `None`.

### 4.3 `web/bridge.py` và `web/build.py`

- `plan(...)` bỏ hẳn `algo_fallback` và `_OPTIMAL_ALGOS`. Kết quả trả về thêm khóa `leg_quality`.
  Phần chuyển bảng thời gian, lộ trình và đường chiều đi sang JSON được tách thành 3 hàm
  `_serialize_*`, để dùng chung với hàm so sánh.
- `compare_plan_algorithms(instance_json, mode, method, time_limit_s)` trả về:
  - `rows`: mỗi thuật toán một `plan_summary_row`;
  - `routes`, `timetables`, `outward_paths` theo từng thuật toán;
  - `optimal_round_trips`.

  `timetables` và `outward_paths` là phần agent thêm, ngoài prompt. Nhờ chúng, trang web vẽ được lộ trình
  của thuật toán vô nghiệm (đường chiều đi) mà không phải gọi `plan` lần nữa. Bảng chặng tối ưu lấy luôn
  từ kế hoạch A\*, không dựng lại.
- `compare_energy_paths(...)` chạy `energy_search` cho cả 5 thuật toán, dùng chung hàm
  `_run_energy_path_entry` với `energy_path`.
- `web/build.py` thêm `leg_quality.py` vào `_UI_PURE_FILES`. Thiếu dòng này, Pyodide báo
  `ModuleNotFoundError`. Prompt quên liệt kê file này; agent sửa đúng và ghi rõ trong hand-off.
- `web/js/worker.js` cho phép gọi thêm `compare_plan_algorithms` và `compare_energy_paths`.

### 4.4 Trang web (`results.js`, `editor.js`, `style.css`, `algo_matrix.json`)

- [`buildLegQualityAlert`](../../web/js/results.js#L172) dựng hộp cảnh báo (`#energy-leg-quality`,
  `#base-leg-quality`) từ `plan.leg_quality`. Hộp này:
  - chỉ liệt kê các task bị dài hơn;
  - ghi số vi phạm tam giác;
  - ở tab 2 nhắc thêm: `e = τ`, nên chặng dài cũng tốn pin.
- [`renderAlgoCompareTable`](../../web/js/results.js#L656) dựng bảng so sánh 5 thuật toán
  (`#energy-algo-compare`, `#base-algo-compare`). Bấm "Xem trên lưới":
  - lưới vẽ lộ trình của thuật toán đó và hiện nhãn "Đang xem lộ trình của: …";
  - nút "Quay về kế hoạch hiện tại" trả lại lưới cũ;
  - sửa kho thì bảng chuyển sang trạng thái cũ (stale) và tắt chế độ xem trước.
- [`renderEnergyPathCompareTable`](../../web/js/results.js#L788): bảng 1b của nút "Chạy cả 5".
- `#energy-algo-matrix` là một khối `<details>`, đọc từ `content/algo_matrix.json`.
  - Bảng có 8 dòng: 5 thuật toán tìm đường, 3 phương pháp CSP.
  - Bảng có 6 cột: dùng cho Base, Base + pin, 1b; chặng nhanh nhất; ảnh hưởng tới pin; ghi chú.
  - Dòng đang chọn ở thanh đỉnh được tô nhấn (`row-selected`).
- `#global-algo-nonopt-badge` là nhãn vàng "không tối ưu thời gian" khi chọn BFS, DFS hoặc Greedy.

### 4.5 Streamlit (`ui/state.py`, `ui/tab_energy.py`)

- `resolve_energy_algo` vẫn giữ tên và chữ ký, nhưng luôn trả về `(algo, False)`. Tên lạ thì báo `ValueError`.
- Tab 2 gọi `leg_quality` sau khi lập kế hoạch. Nếu thuật toán không tối ưu, tab hiện `st.warning` và bảng
  các task bị dài hơn.
- Khung mở rộng "So sánh 5 thuật toán" dùng `_cached_compare_energy_rows`, được cache theo JSON kho.

### 4.6 Test và nội dung

- `tests/test_bfs.py` (TV4) và `tests/test_dfs.py` (TV5), mỗi file 6 test, cùng một khung:
  1. tìm đường Base và trace;
  2. kế hoạch Base;
  3. 6 bước demo có pin, bảng L×B nới lỏng, R9;
  4. seed 0–19 qua `validate_plan`;
  5. bảng 1b;
  6. `leg_quality` trên kho demo.
- `tests/test_leg_quality.py` (TV1) có 4 test:
  - UCS/A\* có 0 phút dư, 0 vi phạm;
  - số kho có vi phạm khớp §11.1;
  - `compare_plans` đúng thứ tự;
  - `plan_summary_row` cho `None` khi vô nghiệm.
- `qa.json`:
  - viết lại `ms10-q1`, vì câu cũ giải thích việc tự chuyển sang A\*;
  - thêm `ms16-q1`–`q4` (TV4, BFS) và `ms16-q5`–`q8` (TV5, DFS), tổng 122 câu.
- `glossary.json`: thêm `leg_quality` và `triangle_violation`.

## 5. Luồng dữ liệu và một lần chạy tay

Kho demo có pin (`energy_default`, trạm K bật, B_max = 26), chọn BFS ở thanh đỉnh:

1. **Bảng chặng.** `build_leg_table(…, "bfs")` cho:

   | Task | Đi-về với BFS | Đi-về với A\* |
   |---|---|---|
   | A | 24′ | 16′ |
   | B | 12′ | 12′ |
   | C | 8′ | 8′ |
   | D | 24′ | 16′ |

   BFS đi ít bước nhất nên xuyên qua hai ô chậm `~` ở cột 4.
2. **`leg_quality`:** `extra_minutes = 16`, 0 vi phạm tam giác (kho demo không có bộ ba nào).
3. **`plan_energy`:** infeasible ở bước 1, mã `task_time_or_base`, task (A, D). Đi-về 24′ dài hơn mọi slot
   trong cửa sổ của A và D (slot dài 16, 12, 16).
4. **"Chạy cả 5 thuật toán":**

   | Thuật toán | Trạng thái | Di chuyển | Sạc | Phút dư so với A\* |
   |---|---|---|---|---|
   | BFS | vô nghiệm (A, D) | — | — | +16′ |
   | DFS | vô nghiệm (A, B, C, D) | — | — | +72′ |
   | UCS | khả thi | 56′ | 8′ (1 lần) | 0′ |
   | Greedy | vô nghiệm (A, D) | — | — | +16′ |
   | A\* | khả thi | 56′ | 8′ (1 lần) | 0′ |

   Bấm DFS thì lưới vẽ đường chiều đi vòng rất xa của DFS.
5. **1b, depot → A, b0 = 12, "Chạy cả 5":**

   | Thuật toán | Kết quả |
   |---|---|
   | BFS | 12′, không sạc, 4 bước |
   | DFS | 21′, sạc 5′ |
   | UCS, A\* | 8′, không sạc, 8 bước |
   | Greedy | 12′, không sạc |

   Đường ít bước nhất (4 bước, 12′) chậm hơn đường 8 bước né ô chậm (8′).

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả / số liệu |
|---|---|---|
| `test_leg_quality.py::…violation counts…` | số kho có ≥ 1 vi phạm, seed 0–39, 2 trạm | BFS 15, DFS 19, Greedy 20, UCS 0 |
| `test_bfs_leg_quality_on_demo`, `test_dfs_leg_quality_on_demo` | phút dư trên demo | BFS 16, DFS 72 (DFS: A 24/16, B 36/12, C 28/8, D 36/16) |
| `test_dfs_energy_steps_relaxed_table_and_r9` | bảng L×B nới lỏng | (24, 26), (24, 40): `task_time_or_base` (B, C, D); (36, 26): `task_battery`; (36, 40): `station_shortage` |
| `test_bfs_energy_search_1b_demo_table`, `test_dfs_…` | bảng 1b | khớp ARCHITECTURE §11.1 |
| `test_*_energy_plans_pass_validator_on_seeds_0_19` | mọi kế hoạch giải được đều qua bộ kiểm tra độc lập | 0 lỗi |
| `test_compare_plan_algorithms_on_energy_demo` | 5 dòng đúng thứ tự, UCS/A\* khả thi | ✓ |
| `test_tab2_battery_edits_energy_layer_and_c12_warning` | Streamlit tab 2 với BFS: có `st.warning`, không có câu "đã tự động dùng" | ✓ |
| Trình duyệt (kiến trúc sư) | kiểm tra 1–4 của prompt §7 | đều đạt (mục 5) |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| Bỏ tự chuyển sang A\* (C12 sửa đổi) | người dùng muốn thấy thật thuật toán mình chọn làm được gì với pin | "vô nghiệm" có thể chỉ do bảng chặng; giao diện luôn kèm cảnh báo |
| Bảng chặng tối ưu tham chiếu là A\* (C17) | UCS = A\* về chi phí; A\* nhanh hơn | `leg_quality` dựng thêm một bảng A\* khi không truyền `optimal_legs` |
| Sửa `web/build.py` dù prompt không cho phép | thiếu thì Pyodide không import được `ui.leg_quality` | lỗi của prompt; đã bổ sung vào prompt |
| `compare_plan_algorithms` trả thêm `timetables`, `outward_paths` | vẽ được kế hoạch vô nghiệm mà không gọi `plan` lần hai | JSON lớn hơn, chạy vẫn khoảng 8 ms (CPython) |
| `plan_base(demo, "bfs")` có mã `task_domain_empty`, không phải `task_time_or_base` | Base dùng `explain_base_infeasibility` (đã đóng băng), mã khác với chẩn đoán 5 bước của Base + pin | prompt viết nhầm; test dùng mã đúng, prompt đã sửa |

## 8. Hạn chế và việc để lại cho sau

- Streamlit tab 2 gọi `leg_quality` mỗi lần chạy lại mà không truyền `optimal_legs`, nên mỗi lần dựng thêm
  một bảng chặng A\* không qua cache. Trên kho demo việc này rất nhanh; trên kho lớn có thể thấy chậm.
- Khung mở rộng "So sánh 5 thuật toán" của Streamlit vẫn chạy phần thân khi đang đóng (Streamlit luôn làm
  vậy). Kết quả có cache theo JSON kho nên chỉ tốn ở lần đầu.
- Cột thời gian trên trang web hiển thị lẫn hai kiểu số thập phân ("< 0,1 ms" và "1.40 ms").
- Ở cửa sổ khoảng 1000 px, trang bị tràn ngang. Nguyên nhân không phải nhãn mới của MS16.
- Thời gian chạy `compare_plan_algorithms` trong Pyodide trên kho demo: khoảng 0,2 s, đo cả lượt đi-về qua worker.

## 9. Dành cho người phụ trách (TV1, TV4, TV5)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

| Thử | Dự đoán | Lệnh kiểm tra |
|---|---|---|
| Tab 2, chọn Greedy | giống BFS: vô nghiệm (A, D), +16′ | trang web, "Chạy cả 5 thuật toán" |
| Tab 2, bước 1 (B_max = 30), chọn DFS | vẫn vô nghiệm: DFS đi-về B 36′ dài hơn mọi slot | `uv run pytest tests/test_dfs.py -k energy_steps` |
| Xoá hai ô chậm ở cột 4 rồi chọn BFS | BFS cho đúng đi-về như A\*, phút dư 0, kế hoạch khả thi | trang web, tab 2 |
| Kho ngẫu nhiên `energy_instance(seed, 2)`, BFS | khoảng 1/3 số kho có vi phạm tam giác | `uv run pytest tests/test_leg_quality.py` |
| 1b, b0 = 8 | BFS 8′ không sạc; DFS 17′, sạc 5′ | `uv run pytest tests/test_bfs.py tests/test_dfs.py -k 1b` |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Trước đây tab có pin tự dùng A\*, giờ lại cho chạy BFS. Kết quả "vô nghiệm" của BFS có sai không?
  **Gợi ý:** Không sai, nhưng phạm vi hẹp hơn. Bộ giải CSP chỉ dùng số phút và năng lượng trong bảng chặng,
  nên lời giải đúng với bảng chặng BFS. "Vô nghiệm" nghĩa là robot đi theo đường BFS thì không kịp, chưa
  chứng minh kho vô nghiệm. Đó là lý do giao diện luôn hiện bảng đi-về BFS so với A\* bên cạnh.
- **Hỏi (TV4):** Vì sao BFS ít bước nhất mà vẫn chậm hơn A\*?
  **Gợi ý:** BFS coi mọi bước như nhau, còn ô chậm `~` tốn 2 phút. Trên demo, đường BFS tới A có 4 bước
  nhưng xuyên ô chậm, mất 12′; A\* đi 8 bước vòng qua, mất 8′. Vì `e = τ`, đường BFS cũng tốn pin hơn.
- **Hỏi (TV5):** Vì sao DFS tệ nhất ở Base + pin?
  **Gợi ý:** DFS dừng ở đường đầu tiên tìm thấy theo thứ tự lên, xuống, trái, phải, nên thường đi vòng rất
  xa: B đi-về 36′ thay vì 12′. Mọi task đều dài hơn slot, nên ngay bước 1 đã vô nghiệm với cả 4 task.
  Trên kho ngẫu nhiên, 19/40 kho có vi phạm tam giác.
- **Hỏi (TV1):** Vi phạm bất đẳng thức tam giác là gì, có làm bộ giải sai không?
  **Gợi ý:** Là khi đi u → trạm k → v nhanh hơn đi thẳng u → v theo cùng bảng chặng. Nó chỉ xảy ra với
  chặng không tối ưu. Bộ giải không sai, vì nó cộng chặng của từng chế độ riêng và không giả định tam giác.
  Nhưng lịch có thể chọn "ghé sạc" chỉ vì đường vòng nhanh hơn, và đó là dấu hiệu bảng chặng có vấn đề.
- **Hỏi:** Đổi Backtracking sang MRV+FC có làm BFS giải được không?
  **Gợi ý:** Không. Phương pháp CSP chỉ đổi số lời gọi và số lần quay lui, không đổi tập nghiệm. Muốn giải
  được thì phải đổi bảng chặng (thuật toán tìm đường) hoặc đổi kho.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_leg_quality.py tests/test_bfs.py tests/test_dfs.py
uv run python web/build.py
uv run python -m http.server 8600 --directory web
```

Kịch bản demo khoảng 2 phút trên trang web (`http://localhost:8600`):

1. Thanh đỉnh chọn BFS, thấy nhãn vàng. Sang tab 2 Base + pin: vô nghiệm, hộp cảnh báo A 24′/16′, D 24′/16′.
2. Bấm "⚖ Chạy cả 5 thuật toán", rồi bấm "Xem trên lưới" ở dòng DFS để thấy đường vòng. Bấm "Quay về kế
   hoạch hiện tại".
3. Mở "Thuật toán nào dùng được với pin?" để nói về cột "Ảnh hưởng tới pin".
4. Ở "Tìm đường có pin", đặt pin đầu 12 rồi bấm "Chạy cả 5": BFS 12′, DFS 21′ có sạc, A\* 8′.
