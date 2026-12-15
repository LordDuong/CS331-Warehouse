# MS15 — Trang web tương tác (HTML/JS + Pyodide): mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV5 học phần trang web; TV1 học phần hook `trace` và mục phát lại thuật toán. Cả
> nhóm đọc mục 10 để demo và ôn bảo vệ.
> Commit: tag `ms15` · Prompt: [`MS15-web-interactive-demo.md`](../antigravity/prompts/MS15-web-interactive-demo.md) ·
> Hand-off: [`MS15-handoff.md`](MS15-handoff.md) · Vòng sửa:
> [`MS15-fix-1.md`](../antigravity/fixes/MS15-fix-1.md), [`MS15-fix-2.md`](../antigravity/fixes/MS15-fix-2.md)

## 1. Tóm tắt

- **Trang web tĩnh `web/`** (HTML + JavaScript thuần, không npm, không framework) chạy **chính code
  Python của dự án** ngay trong trình duyệt. Code chạy nhờ [Pyodide](https://pyodide.org) 314.0.8, tức
  CPython 3.14 biên dịch sang WebAssembly. JavaScript không tự cài thuật toán nào: nó chỉ sửa dữ liệu,
  gọi Python, vẽ và phát lại kết quả (luật R1).
- **Năm màn hình:**
  1. Kho & lịch Base: vẽ kho bằng chuột, lập lịch.
  2. Base + pin: thêm trạm, pin, tìm đường có pin.
  3. Tìm đường từng bước: phát lại thuật toán, hai thuật toán đặt cạnh nhau.
  4. Thí nghiệm: bảng và biểu đồ của 6 thí nghiệm.
  5. Hỏi đáp bảo vệ: 114 câu.
- **Animation robot** chạy theo lịch: thanh pin, đoạn sạc, dấu ✓ khi lấy hàng; vạch thời gian chạy đồng
  bộ trên Gantt và biểu đồ pin.
- **Giải thích cho người không chuyên:**
  - 51 thuật ngữ: rê chuột thì hiện một câu, bấm thì mở ngăn chi tiết;
  - khung "Vì sao?" do Python sinh;
  - chế độ thuyết minh 12 bước demo;
  - 114 câu hỏi đáp lấy đúng từ mục 9.2 của 14 bản mô tả milestone.
- **Ngoại lệ R11 (C16):** `warehouse/search.py` có thêm tham số tuỳ chọn `trace`. Thuật toán báo lại từng
  lần đẩy ô vào frontier (`push`), mở ô (`expand`) và bỏ qua phần tử cũ (`skip`). Khi không truyền
  `trace`, mọi kết quả giữ nguyên.
- Streamlit vẫn là sản phẩm chính thức nộp cho thầy; `web/` là công cụ demo và ôn tập thêm.
- **Hai phase, hai vòng sửa, cả hai do đặc tả của kiến trúc sư:**
  - Phase 1: prompt bắt chạy Pyodide trong *classic* worker, nhưng Pyodide 314 không hỗ trợ.
  - Phase 2: bộ đếm "Frontier" quên trừ phần tử bị bỏ qua; đồng hồ trình duyệt hiện `0.000 ms`.

Trạng thái Definition of Done (sau vòng sửa cuối):

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 71 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 494 passed, 3 deselected (khoảng 33 giây; MS14 là 445) |
| `uv run pytest -m slow` | 3 passed |
| `uv run python web/build.py` | đóng gói 22 file vào `py.zip`, 23 file kết quả vào `bundle/results/` |
| Trình duyệt, cửa sổ 1440 × 900 | Pyodide tải từ CDN mất 1,2–1,65 s; 12 bước demo ✓; mỗi lần lập lịch 1–11 ms |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu | Hiện thực ở đâu | Bằng chứng |
|---|---|---|
| Đề, Module 1: đường đi, số bước, chi phí, node mở rộng, thời gian | [`compare_search`](../../web/bridge.py#L541), màn hình 3 | `test_compare_search_numbers_and_trace_counts` |
| Đề: "change the map, tasks or robot availability and recalculate" | trình sửa kho trong `web/js/editor.js`, kiểm lỗi bằng [`check_instance`](../../web/bridge.py#L111) | ảnh ở mục 4.4; `test_check_instance_rejects_pickup_on_shelf` |
| Đặc tả §12: 4 bước Base, 7 tình huống có pin | [`demo_catalog`](../../web/bridge.py#L89), [`plan`](../../web/bridge.py#L346) | `test_plan_reproduces_all_base_demo_steps_and_invariants` (3 phương pháp), `test_plan_reproduces_all_energy_demo_steps_and_invariants` |
| Đặc tả §9: lịch có sạc, pin ≥ μ ở mọi ô | `_build_events` trong `bridge.py` | `test_events_invariants_on_random_energy_instances_seeds_0_to_29`, `test_events_spot_values_and_base_timeline_agreement` |
| Đề, Figure 1: khung Validation | `checks` trong `plan` (dùng lại `ui/validation.py`) | `test_plan_reproduces_all_base_demo_steps_and_invariants` |
| C12: tab có pin chỉ dùng UCS/A* | `plan(..., mode="energy")` | `test_plan_c12_algo_fallback_flag` |
| C16: hook `trace` | [`search.py`](../../warehouse/search.py) | 20 test trong `tests/test_search_trace.py` |
| R1, R7: JS không cài thuật toán; `bridge.py` chỉ import thư viện chuẩn, `warehouse`, `ui.validation`, `ui.timeline` | — | `tests/test_architecture.py` (AST), `test_worker_allow_list_only_names_bridge_functions` |
| R13: chỉ tải đúng Pyodide đã ghim | `web/js/worker.js` | `test_web_references_only_allowed_urls`, `test_module_worker_loads_pyodide_mjs_without_import_scripts` |

## 3. Cây thư mục thay đổi

```text
~ warehouse/search.py           + tham số trace (push / expand / skip), ngoại lệ R11
+ web/__init__.py
+ web/bridge.py                 8 hàm JSON vào / JSON ra, chạy trong Pyodide
+ web/build.py                  đóng gói web/bundle/py.zip (tất định) + manifest + results/
+ web/index.html, web/css/style.css
+ web/js/worker.js              module worker: nạp Pyodide, giải nén bundle, gọi bridge
+ web/js/pyodide_client.js      gọi worker kiểu Promise, nút "Dừng"
+ web/js/app.js                 khởi động, chuyển màn hình, phím tắt
+ web/js/editor.js              trình sửa kho dùng chung cho màn hình 1 và 2
+ web/js/results.js             trạng thái, chẩn đoán, "Vì sao?", bảng, Kiểm tra lịch
+ web/js/charts.js              bản đồ SVG, Gantt, biểu đồ pin, lớp robot
+ web/js/anim.js                phát animation robot từ events
+ web/js/search_replay.js       màn hình 3: phát lại trace trên canvas
+ web/js/explain.js             chú thích khi rê chuột và ngăn giải thích thuật ngữ
+ web/js/qa_view.js             màn hình 5: hỏi đáp
+ web/js/experiments_view.js    màn hình 4: bảng và ảnh thí nghiệm
+ web/content/glossary.json     51 thuật ngữ
+ web/content/tour.json         12 bước thuyết minh
+ web/content/qa.json           114 câu hỏi đáp
+ tests/test_search_trace.py (20), test_web_bridge.py (16), test_web_bundle.py (2), test_web_static.py (10)
~ tests/test_architecture.py    +1 test (luật import của web/)
~ .gitignore                    web/bundle/, web/vendor/
~ README.md                     mục "Trang web tương tác"
```

Kiến trúc sư thêm file này, 4 ảnh `docs/milestones/img/MS15-*.jpg`, cấu hình `web` trong
`.claude/launch.json`, và cập nhật `AGENTS.md` (R1, R7, R11, R13), `CLAUDE.md`, `docs/ARCHITECTURE.md`
(C16, mục Web demo), `docs/CODEBASE.md`, `docs/CHECKLIST.md`, prompt MS13.

## 4. Giải thích từng file

### 4.1 Hook `trace` trong `warehouse/search.py` (C16)

Năm hàm `bfs`, `dfs`, `ucs`, `greedy`, `astar` và `search` nhận thêm `*, trace=None`. Khi có `trace`,
hàm được gọi với ba loại sự kiện:

| Sự kiện | Lúc nào |
|---|---|
| `("push", start)` | một lần, ngay sau `expanded = 0` |
| `("push", ô)` | sau mỗi lần đưa ô vào frontier: BFS `append`, DFS `append` (kể cả trùng), UCS/Greedy/A* `heappush` |
| `("expand", ô)` | ngay sau `expanded += 1`, trước khi kiểm tra đích |
| `("skip", ô)` | ngay trước `continue` khi lấy ra một phần tử đã đóng hoặc đã thăm (DFS, UCS, Greedy, A*; BFS không bao giờ bỏ) |

**Hệ quả, đều có test:**
- số `expand` = `expanded`;
- tìm thấy thì sự kiện cuối là `("expand", đích)`;
- **kích thước frontier = số push − số expand − số skip**;
- duyệt hết mà không thấy đích thì push = expand + skip.

**Chi tiết dễ bị hỏi:** vì sao lại có `skip`? UCS và A* có thể đẩy một ô hai lần khi tìm được đường rẻ hơn.
Bản cũ vẫn nằm trong heap, đến lúc lấy ra mới bị bỏ. DFS cũng đẩy trùng. Nếu không đếm các lần bỏ này,
bộ đếm frontier sẽ dư: trên kho seed 201200, DFS hiện 162 trong khi thực tế còn 131. Lỗi này được phát
hiện khi review Phase 2.

### 4.2 `web/bridge.py` — cầu nối JSON

**Vai trò:** file Python duy nhất mà trang gọi. Trong trình duyệt nó là module `bridge`; trong test là
`web.bridge`.
- Mọi hàm nhận tham số đơn giản và trả **chuỗi JSON** có `"ok": true/false`.
- Hàm không bao giờ ném lỗi sang JS: lỗi trả về dạng `{"ok": false, "error": "<tiếng Việt>"}`.

| Hàm | Làm gì |
|---|---|
| `demo_catalog()` | kho demo Base và có pin, mỗi bước kèm instance sau khi áp dụng và kết quả kỳ vọng |
| `check_instance(json)` | chạy loader; trả câu báo lỗi tiếng Việt của loader (kiểm tra ngay khi sửa) |
| `plan(json, mode, algo, method, time_limit_s)` | gọi `plan_base` hoặc `plan_energy`; trả trạng thái, số liệu, chẩn đoán, thời gian biểu, lộ trình, đoạn Gantt, bảng chặng, bảng đi-về hoặc bảng chế độ, 6 kiểm tra, **events**, **explain** |
| `compare_search(case, with_trace)` | 5 thuật toán; `time_ms` lấy từ lượt chạy không trace; lượt có trace phải ra đúng cùng kết quả |
| `random_search_case(...)` | gọi đúng `search_case` / `walled_case` của Exp 1 (cùng seed thì ra cùng ca) |
| `random_instance(kind, ...)` | `generator.base_instance` hoặc `energy_instance` |
| `energy_path(...)`, `energy_layer(json)` | tìm đường có pin (M2) và lớp energy map |

**`events`, dữ liệu cho animation** (hàm `_build_events`). Với mỗi robot và mỗi slot j (bắt đầu ở phút
`T_j`):
1. sự kiện `start` ở depot với `battery_start`;
2. đi từng ô của lộ trình: cộng τ(ô) vào thời gian, trừ e(ô) khỏi pin. Sự kiện là `move`, hoặc `pickup` ở
   lần đầu tới ô lấy hàng;
3. tới ô sạc (`charge_at`) thì mỗi phút một sự kiện `charge`, pin += ρ, tối đa B_max;
4. sự kiện `end` ở depot.

Test kiểm: sự kiện `end` có đúng `row.end` và `battery_end`; pin không bao giờ < μ; các ô liên tiếp kề
nhau. Phép kiểm chạy trên 12 bước demo và 60 bài có pin sinh ngẫu nhiên. Với lịch Base, vị trí tra từ
`events` trùng `ui/timeline.robot_positions` ở mọi phút 0…44.

**`explain`, câu cho khung "Vì sao?"** (hàm `_build_explain`). Hàm chỉ trình bày lại số mà planner đã
tính, không thêm logic mới:
- một câu tóm tắt;
- một câu cho mỗi phân công, ví dụ "A → R1, slot 1: đi-về 16 phút ≤ slot 16 phút; cửa sổ [1, 1]";
- khi vô nghiệm thì có lý do, ví dụ "A: đi-về 20 phút, nhưng Slot 1 chỉ dài 16 phút".

### 4.3 `web/build.py` và cách trang nạp Python

`uv run python web/build.py` ghi `web/bundle/` (không đưa vào git):
- **`py.zip`:** `warehouse/*.py`, `ui/__init__.py`, `ui/validation.py`, `ui/timeline.py`, `bridge.py` và
  `data/*.json`. `data/` nằm cạnh `warehouse/` vì `demo.py` tìm dữ liệu theo đường dẫn tương đối. Zip
  được ghi tất định: sắp xếp file, mốc thời gian cố định 1980-01-01, nên build hai lần ra byte giống
  hệt.
- **`manifest.json`:** danh sách file, sha256, phiên bản Pyodide.
- **`results/`:** 6 file `*_summary.csv` và 17 ảnh PNG cho màn hình Thí nghiệm.

**Luồng khởi động** (`web/js/worker.js`, một **module** worker):
1. `import("../vendor/pyodide/pyodide.mjs")` (bản offline). Nếu lỗi thì
   `import("https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs")`.
2. `loadPyodide({ indexURL })`.
3. Tải `bundle/py.zip`, `unpackArchive` vào `/home/pyodide/app`, thêm thư mục đó vào `sys.path`, rồi
   `import bridge`.
4. Nhận tin `{id, fn, args}`; chỉ gọi 8 hàm trong danh sách cho phép; trả `{id, ok, result | error}`.

Python chạy trong worker nên giao diện không bị đứng khi giải CSP lâu. Nút "Dừng" huỷ worker và tạo
worker mới; dữ liệu đang sửa nằm bên JS nên không mất.

**Chi tiết dễ bị hỏi:** Pyodide 314 **không chạy trong classic worker** (thư viện tự ném lỗi "Classic web
workers are not supported"). Đây là lỗi của vòng sửa 1, có test hồi quy.

### 4.4 Màn hình 1 và 2 — sửa kho, lập lịch, animation

![Màn hình 1: trình sửa kho, lịch Base ở phút 0](img/MS15-tab1-editor.jpg)

- **Trình sửa** (`editor.js`, lớp `WarehouseWorkspace`):
  - Công cụ Kệ / Ô thường / Ô chậm (kéo chuột để tô), Depot, Task, Trạm sạc (màn hình 2), Xoá điểm.
  - Đổi cỡ 2–30; "Kho mới trống"; "Sinh kho ngẫu nhiên".
  - Bảng slot, robot, task ở bên phải.
  - Mỗi lần sửa, sau khoảng 200 ms trang gọi `check_instance`. Dữ liệu sai thì hiện đúng câu báo lỗi của
    loader và khoá nút "Lập lịch".
  - Hoàn tác / làm lại (Ctrl+Z / Ctrl+Y), tải và nạp JSON, các nút bước demo kèm dòng "Kỳ vọng / Thực tế
    ✓".
- **Kết quả** (`results.js`, `charts.js`): nhãn trạng thái, chẩn đoán (task liên quan được khoanh đỏ trên
  bản đồ), số liệu CSP, "Vì sao?", Gantt (đoạn sạc gạch chéo), biểu đồ pin, thời gian biểu, bảng chặng,
  6 dòng Kiểm tra lịch.
- **Animation** (`anim.js`, `RobotAnimator`):
  - Có chạy / dừng, ±1 phút, tốc độ ×0,5–×8, thanh kéo.
  - `sampleRobotStates` tìm sự kiện cuối cùng có `t ≤ phút` rồi nội suy toạ độ tới sự kiện kế tiếp cho
    mượt. Phần nội suy chỉ để nhìn; số liệu vẫn từ Python.
  - Thanh pin chuyển màu cam khi sạc và đỏ khi ≤ μ + 2.

![Màn hình 2, bước energy-2, phút 22](img/MS15-energy-animation-t22.jpg)

Phút 22 của bước energy-2: R1 đang sạc tại K, 12 pin (tới K ở phút 18 với 8 pin, mỗi phút +1). R2 vừa
lấy C và đang về, còn 4 pin. A, D, C đã có dấu ✓. Vạch đỏ trên Gantt và biểu đồ pin nằm ở phút 22.

### 4.5 Màn hình 3 — "Tìm đường từng bước" (`search_replay.js`)

- **Nguồn:** kho của màn hình 1 (chọn depot, task, hoặc bấm vào ô), hoặc kho ngẫu nhiên của Exp 1
  (10/20/50, mật độ, chi phí, vây kín, seed).
- **Hiển thị:** một hoặc hai thuật toán cạnh nhau trên `<canvas>`; điều khiển chạy, ±1 bước, về đầu, tới
  cuối, tốc độ.
- `buildFrameState(trace, k)` đọc k sự kiện đầu. Màu: xanh nhạt là frontier, xanh đậm là đã mở, viền cam
  là ô vừa mở; khi xong thì vẽ đường đi.
- **Bộ đếm:** số đã mở, frontier = push − expand − skip.
- Bên dưới là bảng 5 thuật toán giống MS14. Thời gian dưới 0,1 ms hiện "< 0,1 ms", vì đồng hồ trình duyệt
  chỉ chính xác tới 0,1 ms.

![Phát lại BFS (trái) và A* (phải), seed 201200, bước 200](img/MS15-search-replay.jpg)

Seed 201200, sau 200 sự kiện:
- BFS đã mở 94 ô, loang đều quanh S;
- A* đã mở 86 ô, kéo dài về phía G;
- về cuối, BFS mở 287 ô, A* chỉ 119, cùng chi phí 27 phút.

### 4.6 Màn hình 4 và 5, giải thích thuật ngữ, thuyết minh

- **Thuật ngữ** (`explain.js`, `glossary.json`, 51 mục):
  - Phần tử nào có `data-explain="<khoá>"` thì rê chuột hiện câu ngắn, bấm mở ngăn bên phải với giải
    thích dài và ví dụ có số trên kho demo.
  - Đủ các nhóm: tìm đường, CSP, pin, 5 bước chẩn đoán, 4 kết quả tìm đường có pin, 2 kiểu cắt tỉa,
    6 kiểm tra.
- **Thuyết minh** (`tour.json`, 12 bước): nút "Thuyết minh" ở màn hình 1 và 2 đi qua từng bước demo. Mỗi
  bước có tóm tắt và câu "Chỉ vào đâu trên màn hình".
- **Hỏi đáp bảo vệ** (`qa_view.js`, `qa.json`, 114 câu):
  - Mỗi câu có người phụ trách (TV1 29 · TV2 21 · TV3 17 · TV4 29 · TV5 18), nguồn (bản mô tả + mục 9.2)
    và có thể có nút "Xem trên trang" (52 câu), nút này chuyển tới đúng màn hình hoặc bước demo.
  - Có ô tìm kiếm không phân biệt dấu và lọc theo người.
- **Thí nghiệm** (`experiments_view.js`): 6 thẻ, mỗi thẻ có câu "nên nhìn gì" lấy từ `results/README.md`,
  bảng tóm tắt sắp xếp được và ảnh phóng to được.

![Màn hình 5: hỏi đáp, lọc "A*"](img/MS15-qa.jpg)

## 5. Luồng dữ liệu và một lần chạy tay

**Bấm "Bước Pin 2" ở màn hình 2:**
1. `editor.js` lấy `instance` của bước energy-2 từ `demo_catalog` (B_max = 26, chỉ trạm K bật).
2. `pyodide_client.call("plan", [json, "energy", "astar", "bt_mrv_fc", 10])` gửi sang worker; worker gọi
   `bridge.plan`.
3. Python: `plan_energy` dựng bảng chặng A*, giải CSP có pin (15 lời gọi, 4 lần quay lui) → khả thi:
   - R1: A (slot 1), chỉ sạc ở K (slot 2), B (slot 3);
   - R2: D (slot 1), C (slot 2), nghỉ (slot 3).
4. `_build_events` cho R1 slot 2: `start` (16, depot, 10); `move` tới (2,4) phút 17 pin 9; `move` tới K
   (1,4) phút 18 pin 8; 8 sự kiện `charge` từ phút 19 (9) tới phút 26 (16); đi về: (2,4) phút 27 pin 15,
   depot phút 28 pin 14; `end` (28, depot, 14). Đúng chuỗi 10 → 8 → 16 → 14 trong đặc tả §12.2.
5. `explain`: "R1, slot 2: chỉ sạc tại trạm K (sạc 8 phút, tổng 12 phút ≤ slot 12 phút; pin 10 → 14)".
6. JS vẽ bản đồ, Gantt, biểu đồ pin. Kéo thanh thời gian tới 22 thì `sampleRobotStates` đặt R1 ở K với
   12 pin.

**Phát lại depot → A ở màn hình 3** (`compare_search(..., true)`): A* có 19 push, 14 expand, 0 skip. Khi
xong, frontier còn 19 − 14 − 0 = 5 phần tử. Thứ tự mở của A*: (3,4) (4,4) (2,4) (3,3) (4,5) (5,4) (1,4)
(3,2) (4,6) (5,6) (6,6) (7,6) (7,5) (7,4).

## 6. Bằng chứng kiểm thử

### 6.1 Test tự động (49 test mới)

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_demo_depot_to_a_trace_counts_and_prefix` (5 thuật toán) | số push/expand, 3 ô mở đầu tiên | BFS 13/11, DFS 9/7, UCS 23/21, Greedy 8/5, A* 19/14 |
| `test_demo_depot_to_a_full_expand_order_bfs_and_astar` | thứ tự mở đầy đủ | như mục 5 |
| `test_skip_counts_on_reference_exp1_seeds` | số push/expand/skip | seed 201200: DFS 423/261/31, A* 150/119/4; seed 501300: DFS 191/130/11, A* 211/167/4 |
| `test_walled_case_105000_all_algos_exhaust_frontier` | duyệt hết thì push = expand + skip | DFS 101 = 68 + 33; A* 72 = 68 + 4 |
| `test_trace_agrees_with_plain_run_on_2000_random_cases` | có trace hay không ra cùng kết quả | 2.000/2.000 |
| `test_plan_reproduces_all_*_demo_steps_and_invariants` | 12 bước demo qua `bridge.plan` | trạng thái, mã, task, `no_stations` đều đúng |
| `test_events_*` | bất biến của events, số mẫu, khớp `ui/timeline` | R1 tới K phút 18 pin 8; về phút 28 pin 14 |
| `test_extracted_bundle_runs_isolated_like_pyodide` | giải nén zip, chạy `python -I` chỉ với thư mục đó | `demo_catalog()` chạy được |
| `test_build_bundle_entries_and_determinism` | build hai lần | byte giống hệt |
| `test_module_worker_loads_pyodide_mjs_without_import_scripts` | hồi quy lỗi vòng 1 | worker là module, không còn `importScripts` |
| `test_glossary_has_all_required_keys_and_matches_all_data_explain_attrs` | mọi `data-explain` có trong thuật ngữ | 51 khoá |
| `test_qa_json_schema_sources_and_members` | nguồn tồn tại, người TV1–TV5, cấm lấy từ hand-off | 114 câu |

### 6.2 Kiến trúc sư kiểm thêm

- **Trên Pyodide thật** (trình duyệt tích hợp): Python 3.14.2.
  - 12 bước demo đúng; mỗi lần `plan` mất 1–11 ms (energy-6a lâu nhất);
  - trace của 5 thuật toán khớp `expanded`;
  - tải Pyodide từ CDN 1,2–1,65 s.
- **Giao diện ở 1440 × 900:**
  - vẽ kệ ở (6,6) bằng chuột thì "Vô nghiệm", A khoanh đỏ;
  - "Dừng" rồi lập lịch lại được;
  - animation phút 22 như ảnh;
  - phát lại seed 201200 tới cuối thì frontier DFS 131, A* 27, đúng số thật;
  - sinh kho ngẫu nhiên 15 × 15 được.
- **Nội dung:**
  - `qa.json` có đủ 114/114 câu trong mục 9.2 của 14 bản mô tả;
  - mọi con số trong hỏi đáp, thuật ngữ và thuyết minh đều có trong tài liệu nguồn (kiểm tự động);
  - đọc ngẫu nhiên 6 câu: diễn đạt lại nhưng đúng ý.
- **Hook `skip`:** 1.500 lượt tìm đường ngẫu nhiên, không ca nào có frontier âm hay `expand` lệch.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| Chạy Python thật bằng Pyodide, không viết lại thuật toán bằng JS | số trên trang trùng số trong test và thí nghiệm; nhóm chỉ phải bảo vệ một bản cài đặt | lần đầu mở cần tải khoảng 7 MB |
| Ngoại lệ R11 cho `search.py` (C16) | muốn phát lại từng bước thì phải biết thứ tự đẩy và mở ô | chỉ thêm lời gọi `trace` khi được truyền; test chứng minh kết quả cũ không đổi |
| Thêm sự kiện `skip` (vòng sửa 2) | không có nó thì bộ đếm frontier dư | frontier hiện đúng bằng độ dài hàng đợi, ngăn xếp hoặc heap |
| Module worker thay vì classic worker (vòng sửa 1) | Pyodide 314 không chạy trong classic worker | cần Chrome, Edge hoặc Firefox bản hiện hành |
| Dùng lại `ui/validation.py` và `ui/timeline.py` trong bundle | hai file này thuần, chỉ import `warehouse` | Kiểm tra lịch trên web và Streamlit là cùng một code |
| `plan` trả thêm `segments`, `outward_paths` (ngoài đặc tả) | để JS vẽ đoạn sạc và đường đi khi vô nghiệm mà không phải tự tính | không đổi các khoá bắt buộc |
| Thời gian < 0,1 ms hiện "< 0,1 ms" (vòng sửa 2) | đồng hồ trình duyệt bị làm thô | muốn so tốc độ thì dùng Exp 1/Exp 2 (CPython) |

## 8. Hạn chế và việc để lại cho sau

- **Cần mạng** lần đầu để tải Pyodide từ CDN. Phòng bảo vệ không có mạng thì phải chuẩn bị bản offline
  trước (mục 10).
- **Không chạy bằng `file://`:** phải mở qua một server, ví dụ `python -m http.server`.
- **Thời gian chạy** đo trong trình duyệt chỉ chính xác tới 0,1 ms, không dùng để so tốc độ.
- **Màu ô ở DFS:** một ô bị đẩy trùng rồi bị `skip` sẽ mất màu frontier dù bản trùng khác vẫn còn trên
  ngăn xếp. Bộ đếm vẫn đúng; chỉ màu ô có thể lệch nhẹ.
- **Không có animation cho CSP** (backtracking từng bước): `csp.py` vẫn đóng băng, ngoại lệ chỉ dành cho
  `search.py`.
- **Không có animation cho tìm đường có pin:** `search_energy.py` chưa có hook `trace`.
- **Nếu làm MS13 (thêm phương pháp `mac`):** danh sách phương pháp trong `web/index.html` đang viết cứng 3
  giá trị, phải thêm `mac` (đã ghi vào prompt MS13).
- Không có Docker cho trang web; Docker hiện chỉ chạy Streamlit.

## 9. Dành cho người phụ trách (TV5 phần trang web, TV1 phần trace)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Đáp án đều do kiến trúc sư chạy lại.

| Thử | Dự đoán | Đáp án |
|---|---|---|
| 1. Màn hình 3, kho hiện tại, depot → A, BFS cạnh A*, bấm "Cuối" | ai mở nhiều hơn? | A* mở 14, BFS 11. A* vẫn tối ưu (8 phút) còn BFS tốn 12 phút. Mở ít hơn chưa chắc tối ưu |
| 2. Cùng ca, frontier lúc kết thúc của A* | | 19 push − 14 expand − 0 skip = 5 |
| 3. Seed 201200 (20 × 20, mật độ 0,2, chi phí không đều), DFS cạnh A*, tới cuối | DFS có skip không? | có: DFS 31 skip (frontier 131), A* 4 skip (frontier 27), UCS 0 |
| 4. Bật "Đích bị vây kín", seed 105000, DFS | | không tìm thấy; 101 push = 68 expand + 33 skip, frontier về 0 |
| 5. Màn hình 2, "Bước Pin 2", kéo tới phút 18 rồi 26 | | phút 18: R1 tới K, 8 pin; phút 26: 16 pin (sạc 8 phút × ρ = 1) |
| 6. Kéo tới phút 44 | | R1 về depot còn 2 pin, R2 còn 2; đủ 4 dấu ✓ |
| 7. Màn hình 1, vẽ kệ ở (6,6) | | Vô nghiệm; "Vì sao?": A đi-về 20 phút > Slot 1 dài 16 phút |
| 8. Bảng slot: đổi Slot 1 từ 16 thành 15 | | Vô nghiệm, chẩn đoán chỉ ra A và D (cùng kết quả với bước 3 của demo Base) |
| 9. Hỏi đáp, gõ "heuristic" | | còn 5 câu |
| 10. Rê chuột lên "Số lời gọi CSP" | | hiện câu ngắn; bấm thì mở ngăn "Số lời gọi CSP (calls)" |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Trang web có tự viết lại thuật toán bằng JavaScript không?
  **Gợi ý:** Không. Trình duyệt chạy chính file Python trong `warehouse/` nhờ Pyodide (Python biên dịch sang
  WebAssembly). JS chỉ vẽ và phát lại kết quả Python trả về. Có test kiểm worker chỉ được gọi 8 hàm của
  `bridge.py`.
- **Hỏi:** Sửa `search.py` sau khi đã đóng băng Base có làm sai kết quả cũ không?
  **Gợi ý:** Chỉ thêm tham số tuỳ chọn `trace`. Không truyền thì không có dòng nào khác chạy. Test so 2.000
  lượt có trace và không trace: kết quả giống hệt. Thí nghiệm Exp 1 không cần chạy lại.
- **Hỏi:** Frontier trên màn hình tính thế nào?
  **Gợi ý:** Số lần đẩy − số lần mở − số lần bỏ qua phần tử cũ. UCS/A* có thể đẩy một ô hai lần; bản cũ bị
  bỏ khi lấy ra. Con số đúng bằng số phần tử đang nằm trong hàng đợi, ngăn xếp hoặc heap.
- **Hỏi:** Robot chạy mượt giữa các ô, vậy vị trí có chính xác không?
  **Gợi ý:** Vị trí và pin ở mỗi mốc là sự kiện do Python tính từ lộ trình và τ, e của từng ô. JS chỉ nối
  mượt giữa hai mốc cho dễ nhìn. Với lịch Base, vị trí ở mọi phút được test so với `ui/timeline.py`.
- **Hỏi:** Vì sao thời gian ở trang web khác với kết quả thí nghiệm?
  **Gợi ý:** Python chạy trong WebAssembly chậm hơn, và trình duyệt làm thô đồng hồ tới 0,1 ms. Số liệu tốc
  độ chính thức là của Exp 1/Exp 2, chạy bằng CPython.
- **Hỏi:** Không có mạng thì sao?
  **Gợi ý:** Tải trước `pyodide-core-314.0.8.tar.bz2` (6,8 MB) và giải nén vào `web/vendor/pyodide/`. Trang
  thử bản offline trước rồi mới dùng CDN.
- **Hỏi:** Câu trả lời trong trang hỏi đáp lấy ở đâu?
  **Gợi ý:** Từ mục 9.2 của 14 bản mô tả milestone, có ghi nguồn từng câu. Kiến trúc sư đã kiểm mọi con số
  đều có trong nguồn.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_search_trace.py tests/test_web_bridge.py tests/test_web_bundle.py tests/test_web_static.py
```

```bash
uv run python web/build.py
```

```bash
uv run python -m http.server 8600 --directory web
```

Mở `http://localhost:8600` bằng Chrome, Edge hoặc Firefox bản mới. Lần đầu cần mạng để tải Pyodide.

**Chuẩn bị chạy offline** (làm một lần trước buổi bảo vệ, cần mạng lúc tải):

```bash
curl -L -o /tmp/pyodide-core.tar.bz2 https://github.com/pyodide/pyodide/releases/download/314.0.8/pyodide-core-314.0.8.tar.bz2
```

```bash
mkdir -p web/vendor && tar -xjf /tmp/pyodide-core.tar.bz2 -C web/vendor && ls web/vendor/pyodide/pyodide.mjs
```

Nếu lệnh `ls` báo không thấy file, đổi tên thư mục vừa giải nén trong `web/vendor/` thành `pyodide`. Mở
lại trang: thanh trạng thái góc phải phải hiện "Pyodide 314.0.8 · bản offline".

**Kịch bản demo gợi ý** (khoảng 3 phút):
1. Màn hình 1: bấm "Thuyết minh", đi qua 5 bước Base. Ở bước 4b, chỉ ô (6,6) và câu "Vì sao?".
2. Vẽ thêm một kệ bằng chuột để người xem thấy lịch đổi ngay.
3. Màn hình 2, "Bước Pin 2": bấm Chạy để xem robot đi, R1 sạc ở K, thanh pin lên xuống, vạch thời gian
   chạy trên Gantt và biểu đồ pin.
4. Màn hình 3: kho ngẫu nhiên 20 × 20 seed 201200, BFS cạnh A*, bấm Chạy. BFS loang đều còn A* nhắm
   về đích; cùng 27 phút nhưng A* mở 119 ô so với 287.
5. Khi bị hỏi: mở màn hình 5, gõ từ khoá, bấm "Xem trên trang".
