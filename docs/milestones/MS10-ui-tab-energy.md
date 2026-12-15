# MS10 — Tab 2 "Base + pin": mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV5 học sâu phần này; cả nhóm đọc để biết cách demo tab 2.
> Commit: tag `ms10` · Prompt: [`MS10-ui-tab-energy.md`](../antigravity/prompts/MS10-ui-tab-energy.md) ·
> Hand-off: [`MS10-handoff.md`](MS10-handoff.md)

## 1. Tóm tắt

- `ui/tab_energy.py` thay phần giữ chỗ của MS04 bằng tab "Base + pin" đầy đủ:
  - 7 nút demo và nút khôi phục, kèm dòng đối chiếu kỳ vọng / thực tế;
  - expander "Thông số pin" để sửa B_max, b0, ρ, μ, bật tắt trạm và refill;
  - kết quả lịch: trạng thái, chẩn đoán 5 bước, số liệu, thời gian biểu 10 cột;
  - bản đồ có trạm sạc, điểm sạc ⚡ và lớp energy map; Gantt có đoạn sạc; biểu đồ pin theo robot;
  - ma trận chặng và bảng chế độ;
  - form "Tìm đường có pin" chạy độc lập với bộ lập lịch.
- `ui/draw.py` thêm `draw_battery`, `draw_energy_path` và mở rộng `draw_map`, `draw_gantt`. File vẫn chỉ
  dùng matplotlib, không import streamlit.
- `ui/state.py` thêm instance riêng của tab 2, hai hàm có cache và quy tắc C12 (tab 2 chỉ dùng UCS/A*).
- Thêm 7 test: 4 cho hàm vẽ, 3 chạy app bằng `AppTest`. Sửa test tải app của MS04 để tìm bảng theo cột
  thay vì đếm tổng số bảng.
- Không có vòng sửa. Kiến trúc sư đã bấm qua tab 2 trong trình duyệt (mục 6).

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 52 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 400 passed, 3 deselected (khoảng 59 giây) |
| `uv run streamlit run app.py` | chạy được; kiến trúc sư thử bước 2, 3, 4, 6a và các thao tác ở mục 6; `AppTest` phủ đủ 7 bước |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đặc tả §) | Hiện thực ở đâu | Bằng chứng |
|---|---|---|
| §15 Tab 2: điều khiển pin và trạm | `_render_battery_editor` | `test_tab2_battery_edits_energy_layer_and_c12_fallback`, ảnh ở mục 6 |
| §15: kịch bản 6 bước (7 tình huống) | phần "Kịch bản demo" của `render` | `test_tab2_energy_demo_steps_and_reset` |
| §15: bản đồ có trạm và lớp energy map | `draw_map(..., energy_layer=..., charge_points=...)` | `test_draw_map_energy_layer_and_charge_points_step2_and_infeasible` |
| §15: Gantt có đoạn sạc, biểu đồ pin | `draw_gantt(..., segments=...)`, `draw_battery` | `test_draw_gantt_with_segments_step2_pre_post_and_infeasible`, `test_draw_battery_step2_refill_pre_post_and_infeasible` |
| §15, §7: ô "Tìm đường có pin", độc lập với lập lịch | `_render_energy_path_query`, `draw_energy_path` | `test_tab2_energy_path_form_defaults_and_no_station`, `test_draw_energy_path_all_four_outcomes` |
| §9: hiện chẩn đoán 5 bước | phần "Kết quả lịch" | `test_tab2_energy_demo_steps_and_reset` |
| C12: tab 2 chỉ lập lịch bằng UCS/A* | `resolve_energy_algo` | `test_tab2_battery_edits_energy_layer_and_c12_fallback` |
| ARCHITECTURE §9: `ui/draw.py` không import streamlit | — | `test_ui_draw_does_not_import_streamlit` |

## 3. Cây thư mục thay đổi

```text
~ ui/tab_energy.py          tab 2 đầy đủ (thay phần giữ chỗ của MS04)
~ ui/draw.py                draw_battery, draw_energy_path; draw_map, draw_gantt có thêm tham số
~ ui/state.py               instance tab 2, cached_plan_energy, cached_energy_search, C12
~ tests/test_draw.py        +4 test
~ tests/test_ui_smoke.py    +3 test; test tải app tìm bảng theo cột
~ README.md                 mục giao diện
+ docs/milestones/MS10-handoff.md
```

Kiến trúc sư thêm file này, 8 ảnh `docs/milestones/img/MS10-*`, cập nhật `docs/CODEBASE.md` và prompt
MS11.

## 4. Giải thích từng file

### 4.1 `ui/state.py`

| Thành phần | Làm gì |
|---|---|
| `ENERGY_INSTANCE_KEY = "energy_instance"` | instance của tab 2 nằm riêng trong `st.session_state`; sửa tab 2 không đụng tới tab 1 |
| `resolve_energy_algo(algo)` | trả `(thuật toán dùng thật, có phải đổi không)`. BFS, DFS, Greedy bị đổi sang A* (C12), vì lịch có pin cần bảng chặng là đường ngắn nhất (MS09, mục 4.3) |
| `cached_plan_energy(instance_json, algo, method, time_limit_s)` | `plan_energy` có cache. Khoá là chuỗi JSON của instance, nên cùng instance thì không giải lại |
| `cached_energy_search(instance_json, start, b_start, goal, algo, …, b_max)` | `energy_search` có cache. Toạ độ luôn được ép về tuple `(row, col)` trước khi gọi, vì list làm hỏng phép so sánh ô và khoá từ điển (MS01, mục 8) |

### 4.2 `ui/draw.py`

Mọi hàm trả một `Figure` của matplotlib, không gọi `plt.show()`, không import streamlit.

- **`draw_map(..., energy_layer=None, charge_points=None)`**: hai tham số mới đều có mặc định, nên tab 1
  vẫn gọi như cũ.
  - trạm đang bật: ô tím viền liền; trạm tắt: ô xám viền đứt, ghi "(tắt)";
  - `energy_layer` (ma trận từ `energy_map_matrix`, MS06): mỗi ô đi được ghi số năng lượng tới trạm
    gần nhất, nền màu nhiệt nhạt; ô không tới được trạm nào ghi "∞";
  - `charge_points`: ô có ký hiệu ⚡.
- **`draw_gantt(instance, plan, segments=None)`**: không truyền `segments` thì vẽ như Base (mỗi task một
  thanh). Có `segments` (`{(robot, slot): activity_segments(...)}`, MS09) thì:
  - đoạn đi tô đặc, đoạn sạc vàng gạch chéo `///`;
  - nhãn `"<task> (<chế độ>)"`, hoặc `"Sạc <k>"` cho slot chỉ sạc.
- **`draw_battery(instance, plan, legs)`**: mỗi robot một đường. Với mỗi dòng thời gian biểu, đường đi
  qua các điểm:
  1. `(bắt đầu, pin đầu)`;
  2. nếu có ghé trạm: `(lúc tới trạm, pin khi tới)` rồi `(lúc rời trạm, pin sau sạc)`. Hai mức này lấy
     từ `battery.transition` (MS06);
  3. `(kết thúc, pin cuối)`, rồi đi ngang tới hết slot.

  Ngoài ra: đường đứt đỏ ở μ, đường chấm ở B_max, vạch dọc ở biên slot, nhãn task cùng màu với bản đồ
  và Gantt, nhãn `⚡K (+8′)` ở đoạn sạc. Lịch vô nghiệm thì hiện một dòng thông báo.
- **`draw_energy_path(instance, result)`**: vẽ bản đồ với đường đi của `energy_search` và ⚡ ở ô sạc. Ô
  sạc được tìm trong `result.states`: chỗ ô không đổi mà pin tăng. Tiêu đề ghi kết luận tiếng Việt,
  tổng phút và phút sạc.
- `OUTCOME_LABELS_VI`: `no_charge` "Tới được, không cần sạc", `with_charge` "Tới được nhờ sạc",
  `no_path` "Không có đường", `insufficient_battery` "Có đường nhưng không đủ pin".

### 4.3 `ui/tab_energy.py` — `render(ctx)`

Bố cục từ trên xuống:

| Phần | Nội dung | Gọi tới |
|---|---|---|
| 1. Tiêu đề | giải thích ngắn mô hình pin; thông báo C12 nếu thanh bên chọn BFS/DFS/Greedy | `resolve_energy_algo` |
| 2. Kịch bản demo | 7 nút `energy_step_<id>` và nút `energy_reset`, xếp 2 hàng × 4 cột; nút đang chọn tô đỏ. Bên dưới là ghi chú của bước và dòng "Kỳ vọng … • Thực tế … ✓/✗" (so trạng thái, mã chẩn đoán, task, `no_stations`) | `step.apply(energy_default())` |
| 3. Thông số pin (expander) | B_max cho mọi robot (đặt luôn b0), b0 từng robot, ρ, μ, một ô chọn cho mỗi trạm, ô refill | `with_battery`, `with_charge_params`, `with_station_active`, `with_refill` (MS09) |
| 4. Kết quả lịch | trạng thái; chẩn đoán "Bước n/5" kèm task và "không có trạm sạc"; 4 số liệu (lời gọi, backtrack, thời gian CSP, thời gian bảng chặng); số biến X, Y; thời gian biểu 10 cột | `cached_plan_energy` |
| 5. Bản đồ, Gantt, pin | bản đồ bên trái (ô chọn "Lớp energy map"); Gantt và biểu đồ pin bên phải, cùng trục thời gian | `draw_map`, `draw_gantt`, `draw_battery` |
| 6. Bảng chặng | ma trận `thời gian′ / năng lượng p` giữa depot, task, trạm; bảng chế độ, `None` hiện "—" | `mode_table` |
| 7. Tìm đường có pin | form `energy_path_form`: điểm đầu, điểm đích (depot / task / trạm / toạ độ tự nhập), robot (lấy B_max), pin đầu (mặc định 5), thuật toán (cả 5), hai ô cắt tỉa | `cached_energy_search`, `draw_energy_path` |
| 8. Thí nghiệm | expander giữ chỗ "Có ở MS11." | — |

**Sửa thông số an toàn.** Mỗi ô nhập gọi một callback. Callback dựng instance mới bằng hàm sửa của MS09:
- hợp lệ thì lưu instance mới, bỏ đánh dấu bước demo đang chọn (vì instance đã khác bước đó);
- không hợp lệ (`InstanceError`) thì ghi lỗi, đưa mọi ô nhập về giá trị của instance cũ, và mở sẵn
  expander để người dùng thấy lỗi.

**Form tìm đường** lưu truy vấn vào `st.session_state`. Khi đổi instance (ví dụ tắt K), kết quả được
tính lại với instance mới mà không cần bấm lại.

## 5. Luồng dữ liệu

```text
thanh bên (thuật toán, phương pháp, giới hạn giờ) ─┐
nút demo / thông số pin → session["energy_instance"] → dumps → cached_plan_energy → Plan
   Plan → bảng thời gian biểu, chẩn đoán
        → _build_map_routes_and_charges (theo thứ tự task) → draw_map
        → activity_segments mỗi dòng → draw_gantt(segments)
        → draw_battery (transition cho mức pin trung gian)
form tìm đường → session["energy_path_query"] → cached_energy_search → draw_energy_path
```

**Vì sao màu khớp nhau?** `draw_gantt` và `draw_battery` tô màu theo `task_color_map(instance)`, tức thứ
tự task trong instance. `draw_map` tô màu theo thứ tự trong dict lộ trình. Tab 2 dựng dict đó theo thứ
tự task, rồi mới thêm các chuyến chỉ sạc. Nhờ vậy task A luôn màu xanh dương ở cả ba hình.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_draw_map_energy_layer_and_charge_points_step2_and_infeasible` | bản đồ có lớp energy map và ⚡; lịch vô nghiệm; trạm tắt | qua |
| `test_draw_gantt_with_segments_step2_pre_post_and_infeasible` | đoạn sạc gạch chéo; `pre`, `post`; lịch vô nghiệm | qua |
| `test_draw_battery_step2_refill_pre_post_and_infeasible` | đường pin bước 2, refill, `pre`/`post`, vô nghiệm | qua |
| `test_draw_energy_path_all_four_outcomes` | đủ 4 kết luận của tìm đường có pin | qua |
| `test_app_loads_with_both_tabs_solved_and_tables` | app tải được; tìm các bảng của tab 1 và tab 2 theo tên cột | qua |
| `test_tab2_energy_demo_steps_and_reset` | 7 nút demo: bước 3 "Vô nghiệm" có A và D; bước 4, 6a đúng bước chẩn đoán; bước 6b "Khả thi"; nút khôi phục | qua |
| `test_tab2_energy_path_form_defaults_and_no_station` | form mặc định ra "Tới được nhờ sạc" và 19 phút; tắt K ra "Có đường nhưng không đủ pin" | qua |
| `test_tab2_battery_edits_energy_layer_and_c12_fallback` | sửa hợp lệ và không hợp lệ; lớp energy map; BFS chuyển sang A* | qua |

**Kiến trúc sư thử trong trình duyệt tích hợp** (1440 × 900):

| Thao tác | Kết quả | Ảnh |
|---|---|---|
| Bước 2 | thời gian biểu đúng từng dòng như MS09; ✓ | [MS10-step2-timetable.jpg](img/MS10-step2-timetable.jpg) |
| Bước 2, phần hình | bản đồ có ⚡ ở K; Gantt có đoạn sạc của R1 ở Slot 2; đường pin 10 → 8 → 16 → 14 | [MS10-step2-map-gantt-battery.jpg](img/MS10-step2-map-gantt-battery.jpg), [MS10-step2-battery.png](img/MS10-step2-battery.png) |
| Bước 3 | vô nghiệm, bước 2, task A, D; ✓ | [MS10-step3-banner.jpg](img/MS10-step3-banner.jpg) |
| Bước 4 | vô nghiệm, bước 5, "không có trạm sạc"; ✓ | — |
| Bước 6a, bật lớp energy map | vô nghiệm, bước 4; bản đồ có số năng lượng; Gantt và biểu đồ pin báo không có lịch | [MS10-step6a-energy-layer.jpg](img/MS10-step6a-energy-layer.jpg) |
| Đang ở 6a, bật trạm L | khả thi: R1 sạc ở K, R2 sạc ở L (giống bước 6b); bỏ đánh dấu bước 6a | [MS10-step6b-gantt.png](img/MS10-step6b-gantt.png) (Gantt của 6b) |
| Form tìm đường mặc định | "Tới được nhờ sạc", 19 phút, sạc 7, 12 bước, 58 node mở rộng | [MS10-path-query.jpg](img/MS10-path-query.jpg) |
| Đặt μ = 30 | báo lỗi tiếng Việt cho cả R1, R2; ô μ về 0; instance giữ nguyên | [MS10-editor-error.jpg](img/MS10-editor-error.jpg) |
| Thanh bên chọn BFS | thông báo C12; bảng chặng dùng A* | — |

Hai ảnh `.png` là hình xuất ra ở độ phân giải đầy đủ. Các ảnh `.jpg` là ảnh chụp màn hình đã bị thu nhỏ.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| Instance tab 2 riêng trong `session_state` | hai tab có dữ liệu mặc định khác nhau | sửa tab này không ảnh hưởng tab kia |
| Kết quả có cache theo chuỗi JSON của instance | bấm qua lại các bước không phải giải lại | lần đầu mỗi bước giải thật, sau đó lấy từ cache |
| Mức pin trên biểu đồ nối thẳng giữa các mốc | prompt yêu cầu 4 mốc mỗi dòng | đường thật giảm theo từng ô; biểu đồ là xấp xỉ giữa các mốc |
| Sửa thông số thì bỏ đánh dấu bước demo | instance không còn là bước đó nữa | không hiện dòng ✓/✗ sai |
| Truy vấn tìm đường được lưu lại | đổi instance thì kết quả tự cập nhật | không cần bấm lại nút |

Không có sai khác nào với prompt.

## 8. Hạn chế và việc để lại cho sau

- **Thời gian chạy test:** bộ test nhanh tăng từ 25 lên khoảng 59 giây, vì `AppTest` giờ chạy cả tab 2 ở
  mỗi lần chạy lại. Một lần chạy lại app mất khoảng 1,1 giây. Phần tốn nhất (khoảng 0,7 giây) là mục thí
  nghiệm của tab 1 (MS05), vì nó đọc lại CSV mỗi lần. Prompt MS11 đã ghi: cache việc đọc CSV và giữ bộ test
  nhanh dưới 60 giây.
- **Nút demo bị cắt chữ:** tiêu đề trên nút bị cắt ngay cả ở 1440 px, ví dụ "Bước 1: B_max = 30 (lịch
  Base vẫ…". Tiêu đề đầy đủ hiện trong banner sau khi bấm.
- **Chú thích cố định:** trước khi chạy truy vấn, chú thích của form luôn ghi "19 phút, sạc 7 phút". Câu
  này chỉ đúng với instance mặc định.
- **Test MS04 lấy bảng theo vị trí:** `test_demo_steps_4a_and_4b_behave_as_expected` vẫn dùng
  `at.dataframe[1]`. Hiện vẫn đúng vì tab 1 được vẽ trước, nhưng dễ vỡ nếu thứ tự thay đổi.
- **Màu gần giống nhau:** đoạn đi của chuyến chỉ sạc màu xanh ngọc, gần với màu task C.

## 9. Dành cho người phụ trách (TV5)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Chạy app (`uv run streamlit run app.py`), mở tab "Base + pin":

1. Bấm bước 2, mở biểu đồ pin. Đoán trước: R1 tới K lúc phút mấy, rời K lúc phút mấy, pin lúc đó bao
   nhiêu?
2. Bấm bước 6a rồi bật trạm L trong "Thông số pin". Kết quả có giống bước 6b không? Banner ✓/✗ còn
   không?
3. Mở "Thông số pin", đặt ρ = 2 (ở instance mặc định). R1 sạc bao nhiêu phút, pin sau Slot 2 bao nhiêu?
   (So với bài 4 của MS09.)
4. Bật "Lớp energy map" ở instance mặc định. Đoán số ở depot, ở ô A (7, 4), và ở ô chậm (5, 4).
5. Trong form tìm đường: pin đầu 7, rồi 26, rồi tắt K và để pin 5. Kết luận và số phút là gì?

Câu 4 và 5 kiểm bằng lệnh:

```bash
uv run python -c "
from warehouse.demo import energy_default
from warehouse.energy import energy_map_matrix
from warehouse.grid import Grid
i = energy_default()
for row in energy_map_matrix(Grid.from_instance(i), [s.cell for s in i.active_stations()]):
    print(' '.join('  .' if v is None else f'{v:3d}' for v in row))"
```

```bash
uv run python -c "
from warehouse.demo import energy_default
from warehouse.planner import with_station_active
from warehouse.search_energy import energy_search
i = energy_default(); A = i.point_cell('A')
for name, inst, b in (('K bật, pin 5', i, 5), ('K bật, pin 7', i, 7), ('K bật, pin 26', i, 26), ('K tắt, pin 5', with_station_active(i, 'K', False), 5)):
    r = energy_search(inst, inst.depot, b, A, 'astar'); print(name, r.outcome, r.cost, r.charge_minutes)"
```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | tới K lúc phút 18 với pin 8; rời lúc phút 26 với pin 16; về depot lúc 28 còn 14 | `activity_segments` của dòng sạc là đi [16, 18], sạc [18, 26], đi [26, 28] (MS09, mục 5) |
| 2 | khả thi, R1 sạc ở K và R2 sạc ở L như bước 6b; banner biến mất, nút 6a hết tô đỏ | sửa thông số thì instance không còn là bước 6a nữa |
| 3 | vẫn 8 phút; pin 10 → 22, rồi B còn 10 | thời gian sạc bị giới hạn bởi slot: `12 − 4 = 8` phút (MS09, bài 4) |
| 4 | depot 2, A 10, ô chậm (5, 4) là 4 | số ở mỗi ô là năng lượng **đi vào** các ô tiếp theo trên đường tới K, không tính ô đang đứng. Từ A, đi vòng qua cột 6 (10 ô thường) rẻ hơn đi qua hai ô chậm (5 + 5 + 4 = 14) |
| 5 | pin 5: nhờ sạc, 19 phút, sạc 7; pin 7: nhờ sạc, 17 phút, sạc 5; pin 26: không cần sạc, 8 phút; K tắt: có đường nhưng không đủ pin | đi thẳng depot → A tốn 8; pin thiếu bao nhiêu thì phải ghé K sạc thêm, mất thêm 4 phút đi-về K |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Vì sao chọn BFS ở thanh bên thì tab 2 vẫn dùng A*?
  **Gợi ý:** Lịch có pin cần bảng chặng là đường ngắn nhất (C12). Nếu chặng không ngắn nhất, chuyến ghé
  trạm có thể "rẻ hơn" chuyến đi thẳng và chẩn đoán bước 3 sai. App báo rõ việc đổi này.
- **Hỏi:** Ô "Tìm đường có pin" có liên quan tới lịch không?
  **Gợi ý:** Không. Đó là bài toán con 1b: một robot đi từ điểm này tới điểm kia với một mức pin, trên
  không gian (ô, pin). Lịch dùng bảng chặng và CSP; chẩn đoán cũng không gọi tìm đường có pin.
- **Hỏi:** Biểu đồ pin lấy số ở đâu?
  **Gợi ý:** Pin đầu và cuối slot lấy từ thời gian biểu. Mức pin lúc tới trạm và sau khi sạc lấy từ hàm
  chuyển pin `F_a` của MS06. Giữa các mốc thì nối thẳng.
- **Hỏi:** Nhập sai thông số (ví dụ μ lớn hơn b0) thì sao?
  **Gợi ý:** Hàm sửa của MS09 kiểm lại bằng loader và báo lỗi. App hiện lỗi, giữ instance cũ và đưa ô
  nhập về giá trị cũ, nên kết quả trên màn hình luôn khớp với một instance hợp lệ.
- **Hỏi:** Lớp energy map là gì?
  **Gợi ý:** Mỗi ô ghi năng lượng nhỏ nhất để đi từ ô đó tới trạm đang bật gần nhất, tính bằng Dijkstra
  ngược từ các trạm (MS06). Tìm đường có pin dùng chính bảng này để cắt tỉa: còn ít pin hơn số đó thì
  không bao giờ tới được trạm (MS07).

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_draw.py tests/test_ui_smoke.py
```

```bash
uv run streamlit run app.py
```

Kịch bản demo tab 2 (khoảng 5 phút):
1. Bấm bước 1 rồi bước 2: cùng 4 task, nhưng ở bước 2 robot phải dành Slot 2 để sạc. Chỉ đoạn gạch chéo
   trên Gantt và đỉnh 16 trên biểu đồ pin.
2. Bấm bước 3: chẩn đoán bước 2, A và D cần nhiều pin hơn B_max. Bấm bước 4: tắt K, chẩn đoán bước 5.
   Bấm bước 5: bật refill thì lại khả thi.
3. Bấm bước 6a: hai robot tranh K, chẩn đoán bước 4. Bấm bước 6b: bật L, mỗi robot sạc một trạm.
4. Bật "Lớp energy map" và chạy form tìm đường với pin 5: robot ghé K sạc 7 phút rồi mới tới A.
