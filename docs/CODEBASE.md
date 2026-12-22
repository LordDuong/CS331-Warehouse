# Bản đồ codebase

> Kiến trúc sư (Claude) cập nhật file này sau mỗi milestone được duyệt. Thiết kế đầy đủ:
> [`ARCHITECTURE.md`](ARCHITECTURE.md). Đặc tả: [`spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md).
> Hướng dẫn điều phối: [`antigravity/README.md`](antigravity/README.md).
> Tài liệu học và họp nhóm: bài giảng lý thuyết [`BAI-GIANG-BASE-VA-BASE-PIN.md`](BAI-GIANG-BASE-VA-BASE-PIN.md),
> câu hỏi kiểm tra từng người [`CAU-HOI-HOP-NHOM.md`](CAU-HOI-HOP-NHOM.md), ôn tập bảo vệ
> [`ON-TAP-BAO-VE.md`](ON-TAP-BAO-VE.md), ôn thuyết trình TV3 (M5, Exp 4) [`ON-TAP-TV3-EXP3P-EXP5P.md`](ON-TAP-TV3-EXP3P-EXP5P.md).

## 1. Trạng thái milestone

| MS | Nội dung | Trạng thái | Mô tả chi tiết | Tag |
|---|---|---|---|---|
| MS00 | Khung dự án, models, instance_io, dữ liệu | ✅ đã duyệt | [MS00-bootstrap-models-io.md](milestones/MS00-bootstrap-models-io.md) | `ms00` |
| MS01 | Lưới, 5 thuật toán tìm đường, bảng chặng | ✅ đã duyệt | [MS01-grid-search-legs.md](milestones/MS01-grid-search-legs.md) | `ms01` |
| MS02 | Bộ giải CSP + global checks | ✅ đã duyệt | [MS02-csp-solver.md](milestones/MS02-csp-solver.md) | `ms02` |
| MS03 | CSP Base, plan_base, demo 4 bước | ✅ đã duyệt | [MS03-base-scheduling-planner.md](milestones/MS03-base-scheduling-planner.md) | `ms03` |
| MS04 | UI tab 1 | ✅ đã duyệt | [MS04-ui-tab-base.md](milestones/MS04-ui-tab-base.md) | `ms04` |
| MS05 | Sinh instance, Exp 1, Exp 2 → đóng băng Base | ✅ đã duyệt | [MS05-generator-exp1-exp2.md](milestones/MS05-generator-exp1-exp2.md) | `ms05`, `base-freeze` |
| MS06 | Energy map, mô hình pin | ✅ đã duyệt | [MS06-energy-battery-model.md](milestones/MS06-energy-battery-model.md) | `ms06` |
| MS07 | Tìm đường trên (ô, pin) | ✅ đã duyệt | [MS07-energy-search.md](milestones/MS07-energy-search.md) | `ms07` |
| MS08 | CSP có pin, duyệt vét cạn | ✅ đã duyệt | [MS08-energy-csp.md](milestones/MS08-energy-csp.md) | `ms08` |
| MS09 | plan_energy, chẩn đoán, validator | ✅ đã duyệt | [MS09-plan-energy-diagnosis.md](milestones/MS09-plan-energy-diagnosis.md) | `ms09` |
| MS10 | UI tab 2 | ✅ đã duyệt | [MS10-ui-tab-energy.md](milestones/MS10-ui-tab-energy.md) | `ms10` |
| MS11 | Exp 1+ … 4+ | ✅ đã duyệt | [MS11-energy-experiments.md](milestones/MS11-energy-experiments.md) | `ms11` |
| MS12 | Đóng gói, CHECKLIST, khung báo cáo | ✅ đã duyệt | [MS12-packaging-delivery.md](milestones/MS12-packaging-delivery.md) | `ms12` |
| MS13 | (tùy chọn) MAC/AC-3 | ⏳ chưa làm | — | — |
| MS14 | Giao diện: so sánh 5 thuật toán tìm đường, kho ngẫu nhiên, sửa task, Kiểm tra lịch | ✅ đã duyệt | [MS14-ui-route-panel-editing.md](milestones/MS14-ui-route-panel-editing.md) | `ms14` |
| MS15 | Trang web tương tác (HTML/JS + Pyodide), animation, giải thích, hỏi đáp bảo vệ | ✅ đã duyệt | [MS15-web-interactive-demo.md](milestones/MS15-web-interactive-demo.md) | `ms15` |
| MS16 | Cả 5 thuật toán tìm đường chạy thật ở Base + pin (bỏ tự chuyển A*, C12 sửa đổi), nhãn chặng không tối ưu, so sánh 5 thuật toán vẽ trên lưới, test riêng BFS (TV4) và DFS (TV5) | ✅ đã duyệt | [MS16-energy-all-algorithms-web.md](milestones/MS16-energy-all-algorithms-web.md) | `ms16` |
| MS17 | Exp 5+: cần bao nhiêu robot, trạm sạc, dung lượng pin; 1 trạm có đủ cho 2 robot không; đặt trạm ở đâu; ảnh hưởng của thuật toán tìm đường; ý nghĩa thực tiễn của Exp 3+/4+/5+ | ✅ đã duyệt | [MS17-exp5p-fleet-sizing.md](milestones/MS17-exp5p-fleet-sizing.md) | `ms17` |
| MS18 | Web, thông báo Python và biểu đồ sang tiếng Anh; đổi tên Standard/Extended, Exp 3/4; bỏ phần D, E của Exp 4, thuyết minh và hỏi đáp; thêm tốc độ chậm (Claude làm theo yêu cầu của nhóm) | chờ nhóm duyệt | mục 6, 22/12/2026 | — |

Trạng thái: ⏳ chưa làm · 🔨 đang làm · 🔍 đang review · ✅ đã duyệt.

## 2. Luồng tổng thể

```text
JSON → instance_io → Instance → grid/search → LegTable → scheduling | scheduling_energy (+ battery)
     → CSP → csp.solve → SolveResult → planner (Plan, TimetableRow, Diagnosis) → ui / experiments
Nhánh riêng: energy + search_energy (tìm đường có pin, lớp energy map) — planner không gọi.
```

## 3. Module, file và người phụ trách (đặc tả §19)

| Module | File | Người phụ trách | Milestone |
|---|---|---|---|
| M0 Kiểu dữ liệu | `warehouse/models.py`, `warehouse/instance_io.py` | TV4 | MS00 |
| M1 Tìm đường | `warehouse/grid.py`, `warehouse/search.py` | TV1 (UCS, Greedy, A*, heuristic, bảng chặng); **TV4: BFS**, **TV5: DFS** (từ 19/12/2026, đặc tả §19.3) | MS01 |
| M2 Tìm đường có pin | `warehouse/energy.py`, `warehouse/search_energy.py` | TV1 (khung trạng thái (ô, pin), cắt tỉa, UCS/Greedy/A*); **TV4: `_run_bfs`**, **TV5: `_run_dfs`** | MS06, MS07 |
| M3 Bộ giải CSP | `warehouse/csp.py` | TV2 | MS02 (MS13) |
| M4 Lịch Base | `warehouse/scheduling.py` | TV2 | MS03 |
| M5 Lịch có pin | `warehouse/battery.py`, `warehouse/scheduling_energy.py`, `tests/brute_force.py` | TV3 | MS06, MS08 |
| M6 Tích hợp, chẩn đoán | `warehouse/planner.py`, `warehouse/demo.py` | TV4 | MS03, MS09 |
| M7 Dữ liệu, thí nghiệm | `warehouse/generator.py`, `experiments/`, `data/` | TV4 (thí nghiệm theo TV; Exp 4 phần B của TV4, phần A, C của TV3) | MS05, MS11, MS17 |
| M8 Giao diện | `app.py`, `ui/`, `web/` | TV5 (mục so sánh 5 thuật toán và phát lại tìm đường: TV1; `ui/leg_quality.py`: TV1) | MS04, MS10, MS14, MS15, MS16 |

## 4. Mã nguồn hiện có

| File | Vai trò | API chính | Milestone |
|---|---|---|---|
| `warehouse/models.py` | kiểu dữ liệu dùng chung | `Instance` (`m`, `slot_start`, `slot_end`, `robot`, `task`, `energy_enabled`, `active_stations`, `point_cell`), `Robot`, `Task`, `Station`, `EnergyConfig`, các kiểu kết quả (`SearchResult`, `Leg`, `CSP`, `SolveResult`, `Plan`, …), `DIAGNOSIS_CODES` | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `warehouse/instance_io.py` | đọc, kiểm tra, ghi instance JSON | `load`, `loads`, `from_dict`, `validate`, `to_dict`, `dumps`, `save`, `InstanceError` | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `warehouse/grid.py` | lưới: loại ô, τ, e, ô kề lên/xuống/trái/phải | `NEIGHBOR_ORDER`, `Grid` (`from_instance`, `in_bounds`, `kind`, `passable`, `tau`, `energy`, `neighbors`, `min_tau`) | [MS01](milestones/MS01-grid-search-legs.md) |
| `warehouse/search.py` | 5 thuật toán tìm đường, bảng chặng | `search`, `bfs`, `dfs`, `ucs`, `greedy`, `astar` (MS15: tham số tuỳ chọn `trace`, sự kiện `push`/`expand`/`skip`, C16), `ALGORITHMS`, `manhattan`, `heuristic`, `path_cost`, `leg_points`, `build_leg_table` | [MS01](milestones/MS01-grid-search-legs.md), [MS15](milestones/MS15-web-interactive-demo.md) |
| `warehouse/csp.py` | bộ giải CSP tổng quát: `bt`, `bt_mrv`, `bt_mrv_fc`, ràng buộc toàn cục trên phép gán dở dang | `METHODS`, `solve(csp, method, time_limit_s=10)` | [MS02](milestones/MS02-csp-solver.md) |
| `warehouse/scheduling.py` | CSP Base: biến = task, giá trị = (robot, slot), U1/U2 lọc vào miền, C1/C2 | `round_trip`, `build_base_csp` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `warehouse/planner.py` (phần Base) | lập lịch Base, chẩn đoán, bảng đi-về, hàm sửa instance | `plan_base`, `explain_base_infeasibility`, `feasible_slots`, `round_trip_table`, `with_slot_length`, `with_cell`, `with_robot_availability`, `with_task` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `warehouse/demo.py` (phần Base) | kịch bản demo tab 1 | `DemoStep`, `base_default`, `BASE_STEPS` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `warehouse/planner.py` (phần pin) | lập lịch có pin (thời gian biểu có sạc, lộ trình có điểm sạc), chẩn đoán 5 bước, bảng chế độ, đoạn Gantt, hàm sửa pin/trạm | `plan_energy` (MS16: nhận cả 5 thuật toán, C12 sửa đổi), `diagnose_detail`, `diagnose`, `mode_table`, `activity_segments`, `with_battery`, `with_station_active`, `with_station_cell`, `with_refill`, `with_charge_params` | [MS09](milestones/MS09-plan-energy-diagnosis.md), [MS16](milestones/MS16-energy-all-algorithms-web.md) |
| `warehouse/demo.py` (phần pin) | 7 bước demo tab 2 và 5 mốc kiểm tra cho test, Exp 4; `DemoStep` thêm `expect_no_stations` | `energy_default`, `ENERGY_STEPS`, `ENERGY_CHECKPOINTS` | [MS09](milestones/MS09-plan-energy-diagnosis.md) |
| `app.py` | điểm vào Streamlit: thanh bên chung + 2 tab | `main` | [MS04](milestones/MS04-ui-tab-base.md) |
| `ui/state.py` | thanh bên, `Context`, instance trong `st.session_state`, cache theo `dumps`; instance riêng của tab 2, quy tắc C12 (MS10; từ MS16 `resolve_energy_algo` giữ nguyên thuật toán đã chọn, không tự chuyển sang A*) | `Context`, `sidebar`, `get_instance`, `set_instance`, `reset_instance`, `cached_plan_base`, `ENERGY_INSTANCE_KEY`, `resolve_energy_algo`, `cached_plan_energy`, `cached_energy_search`, `ALGO_ORDER`, `figure_to_png_uri` (MS14) | [MS04](milestones/MS04-ui-tab-base.md), [MS10](milestones/MS10-ui-tab-energy.md), [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `ui/draw.py` | vẽ bằng matplotlib thuần (không import streamlit): bản đồ (có trạm, lớp energy map, ⚡), Gantt (có đoạn sạc), biểu đồ pin, đường đi có pin | `draw_map` (MS14 thêm `robot_positions=`), `draw_gantt`, `task_color_map`, `draw_battery`, `draw_energy_path`, `draw_search_case` (MS14), `OUTCOME_LABELS_VI` | [MS04](milestones/MS04-ui-tab-base.md), [MS10](milestones/MS10-ui-tab-energy.md), [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `ui/tab_base.py` | tab 1: kịch bản demo, chỉnh dữ liệu, kết quả, bản đồ, bảng, Gantt; khung "Thí nghiệm (Exp 1, Exp 2)" (MS05); bảng sửa task, nút ô chậm, Kiểm tra lịch, thanh trượt thời gian, mục so sánh 5 thuật toán, ảnh vẽ được cache (MS14) | `render(ctx)` | [MS04](milestones/MS04-ui-tab-base.md), [MS05](milestones/MS05-generator-exp1-exp2.md), [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `ui/tab_energy.py` | tab 2 "Base + pin": 7 bước demo, thông số pin, kết quả và chẩn đoán, bản đồ, Gantt, biểu đồ pin, bảng chặng và chế độ, form tìm đường có pin; expander "Chỉnh trạm và dữ liệu" (dời trạm, nhập/xuất JSON) (MS14); cảnh báo chặng không tối ưu và expander "So sánh 5 thuật toán" (MS16) | `render(ctx)` | [MS10](milestones/MS10-ui-tab-energy.md), [MS14](milestones/MS14-ui-route-panel-editing.md), [MS16](milestones/MS16-energy-all-algorithms-web.md) |
| `ui/route_panel.py` | mục "Tìm đường — so sánh 5 thuật toán" ở tab 1: kho hiện tại hoặc kho ngẫu nhiên từ `search_case`/`walled_case` (cùng seed với Exp 1); bảng 7 cột, bản đồ | `RouteCase`, `instance_route_case`, `random_route_case`, `run_all_algorithms`, `results_table`, `render_route_panel` | [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `ui/task_editor.py` | đọc/ghi bảng task để thêm, sửa, xoá task (qua `instance_io.to_dict`/`from_dict`) | `TASK_COLUMNS`, `tasks_to_rows`, `instance_with_task_rows` | [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `ui/validation.py` | khung "Kiểm tra lịch" (Figure 1): 6 điều kiện, không gọi CSP/planner | `Check`, `base_checks` | [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `ui/timeline.py` | vị trí từng robot ở phút t (thanh trượt tab 1) | `robot_positions` | [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `ui/leg_quality.py` | đo độ lệch bảng chặng so với A* (C17): đi-về từng task, phút dư, vi phạm tam giác qua trạm; so sánh 5 thuật toán; module thuần, dùng chung cho `web/bridge.py` và tab 2 Streamlit (TV1) | `ALGO_ORDER`, `leg_quality`, `compare_plans`, `plan_summary_row` | [MS16](milestones/MS16-energy-all-algorithms-web.md) |
| `web/bridge.py` | cầu nối JSON chạy trong Pyodide: demo, kiểm instance, lập lịch (kèm `events` cho animation và câu `explain`), so sánh 5 thuật toán có trace, kho ngẫu nhiên, tìm đường có pin, energy map; MS16: `plan` trả `leg_quality` (bỏ `algo_fallback`), so sánh 5 thuật toán ở lập lịch và ở 1b | `demo_catalog`, `check_instance`, `plan`, `compare_plan_algorithms`, `compare_search`, `random_search_case`, `random_instance`, `energy_path`, `compare_energy_paths`, `energy_layer` | [MS15](milestones/MS15-web-interactive-demo.md), [MS16](milestones/MS16-energy-all-algorithms-web.md) |
| `web/build.py` | đóng gói tất định `web/bundle/py.zip` + `manifest.json` + `results/` (thư mục `web/bundle/` không đưa vào git) | `build_bundle`, `main` | [MS15](milestones/MS15-web-interactive-demo.md) |
| `web/index.html`, `web/js/*.js`, `web/css/style.css` | trang 4 màn hình tiếng Anh (Standard, Extended, Step-by-Step Search, Experiments): sửa kho bằng chuột, lập lịch, animation robot, phát lại tìm đường (0.5–2 bước/giây, mặc định 1), thí nghiệm (mỗi Exp một tab con); Pyodide chạy trong module worker; MS16: hộp cảnh báo chặng, bảng so sánh 5 thuật toán xem trên lưới, nhãn "không tối ưu thời gian" | `WarehouseWorkspace`, `RobotAnimator`, `SearchReplayView`, `PyodideClient`, `buildLegQualityAlert`, `renderAlgoCompareTable`, `renderEnergyPathCompareTable` | [MS15](milestones/MS15-web-interactive-demo.md), [MS16](milestones/MS16-energy-all-algorithms-web.md) |
| `web/content/*.json` | 53 thuật ngữ và bảng "thuật toán nào dùng được với pin" (`algo_matrix.json`, MS16), tiếng Anh từ MS18; ngân hàng 124 câu hỏi đáp chuyển sang `docs/report/qa-bao-ve.json` | — | [MS15](milestones/MS15-web-interactive-demo.md), [MS16](milestones/MS16-energy-all-algorithms-web.md) |
| `ui/experiments_view.py` | mục thí nghiệm: bảng tổng hợp và PNG từ `results/`, nút "Chạy bản nhanh" ghi vào `results/quick/` | `render_base_experiments` | [MS05](milestones/MS05-generator-exp1-exp2.md) |
| `warehouse/generator.py` | sinh lưới, ca tìm đường và instance Base theo seed; slot dài bằng chuyến đi-về dài nhất + 0..4 phút; instance có pin cỡ nhỏ để đối chiếu vét cạn (MS08); ca tìm đường có pin và instance có pin cho thí nghiệm (MS11) | `random_grid`, `largest_component`, `search_case`, `walled_case`, `base_instance`, `small_energy_instance`, `energy_search_case`, `energy_instance` | [MS05](milestones/MS05-generator-exp1-exp2.md), [MS08](milestones/MS08-energy-csp.md), [MS11](milestones/MS11-energy-experiments.md) |
| `experiments/common.py` | khung thí nghiệm: 12 cột CSV chung, thư mục kết quả, ghi CSV/PNG, `--quick`/`--seed`, kiểu vẽ | `COMMON_COLUMNS`, `REPO_ROOT`, `results_dir`, `ordered`, `write_csv`, `save_fig`, `parse_args`, `new_figure`, `style_axes`, `PALETTE`, `STATUS_COLORS` | [MS05](milestones/MS05-generator-exp1-exp2.md) |
| `experiments/exp1_search.py` | Exp 1: 5 thuật toán tìm đường, 630 bản đồ | `NAME`, `run`, `summarize`, `plot`, `main`, `ucs_astar_mismatches`, `unreachable_detection_rate` | [MS05](milestones/MS05-generator-exp1-exp2.md) |
| `experiments/exp2_csp.py` | Exp 2: 3 phương pháp CSP, 480 instance, mức `low`/`high` | `NAME`, `run`, `summarize`, `plot`, `main`, `status_disagreements`, `LEVEL_PARAMS` | [MS05](milestones/MS05-generator-exp1-exp2.md) |
| `warehouse/energy.py` | energy map: năng lượng nhỏ nhất từ mọi ô tới đích (`e_g`) hoặc trạm gần nhất (`e_K`), Dijkstra ngược nhiều nguồn | `reverse_dijkstra`, `energy_to_goal`, `energy_to_stations`, `energy_map_matrix` | [MS06](milestones/MS06-energy-battery-model.md) |
| `warehouse/battery.py` | mô hình pin một slot: chi phí 5 loại hoạt động, hàm chuyển pin `F_a`, cận trên, hoạt động ứng viên | `ActivityCost`, `Transition`, `activity_cost`, `transition`, `is_feasible`, `one_slot_upper_bound`, `start_upper_bound`, `task_activities`, `charge_activities` | [MS06](milestones/MS06-energy-battery-model.md) |
| `warehouse/search_energy.py` | tìm đường trên (ô, pin) có sạc, 5 thuật toán, cắt tỉa energy map và trội; kết luận `no_charge`/`with_charge`/`no_path`/`insufficient_battery` (planner không gọi) | `energy_search` | [MS07](milestones/MS07-energy-search.md) |
| `warehouse/scheduling_energy.py` | CSP có pin: biến `X_t` = (robot, slot, chế độ) và `Y_(r,j)` = không sạc / trạm; lọc U1–U4; ràng buộc C1–C4; C5 = kiểm tra pin theo chuỗi cho từng robot, đúng trên phép gán dở dang | `xvar`, `yvar`, `task_domains`, `activity_of`, `battery_ok`, `build_energy_csp` | [MS08](milestones/MS08-energy-csp.md) |
| `experiments/exp2p_energy_csp.py` | Exp 3: 3 phương pháp CSP có pin, 4 họ (task, robot, slot, trạm), kèm mã chẩn đoán | `NAME`, `run`, `summarize`, `plot`, `main`, `status_disagreements` | [MS11](milestones/MS11-energy-experiments.md) |
| `experiments/exp3p_battery.py` | Exp 4 (gộp 21/12/2026 từ Exp 3+ cũ và Exp 5+; bỏ phần D, E ngày 22/12/2026), một CSV có cột `part`: A quét α của B_max trên 30 instance Base-khả thi cùng các mốc demo; B quy mô đội `k × s × α` tối thiểu (quét α, cận trên khi timeout); C dùng chung trạm cho 2 robot theo N; 4 hình | `NAME`, `EXTRA_COLUMNS`, `CHART_NAMES`, `PARTS`, `PART_OFFSETS`, `run`, `summarize`, `plot`, `main`, `status_disagreements` | [MS11](milestones/MS11-energy-experiments.md), [MS17](milestones/MS17-exp5p-fleet-sizing.md) |
| `experiments/run_all.py` | chạy cả 4 thí nghiệm (Exp 1, 2, 3, 4), viết `results/README.md`; `--quick`, `--seed`, `--reuse-base`, `--only NAME[,…]` và `--readme-only` (MS17) | `main`, `write_results_readme` | [MS11](milestones/MS11-energy-experiments.md), [MS17](milestones/MS17-exp5p-fleet-sizing.md) |
| `experiments/make_report_tables.py` | biến 4 file `results/exp*_summary.csv` thành 4 bảng Markdown cho báo cáo (bảng Exp 4 có phần A và phần B) | `build_all_tables`, `format_exp…_table`, `main` | [MS12](milestones/MS12-packaging-delivery.md), [MS17](milestones/MS17-exp5p-fleet-sizing.md) |
| `Dockerfile`, `docker-compose.yml`, `.dockerignore` | image Python 3.12 + uv chạy app ở cổng 8501; đã build và chạy thử bằng podman | — | [MS12](milestones/MS12-packaging-delivery.md) |
| `docs/CHECKLIST.md` | đối chiếu 27 yêu cầu (§21 và đề) với bằng chứng: 22 ✅, 5 ⚠️ (việc của nhóm) | — | [MS12](milestones/MS12-packaging-delivery.md) |
| `docs/report/` | khung báo cáo theo §16.3, mã giả khớp code, 4 bảng số liệu | — | [MS12](milestones/MS12-packaging-delivery.md) |
| `ui/experiments_view.py` (MS11) | cache đọc CSV và ảnh; mục thí nghiệm của tab 2 (MS17: thêm Exp 5+; 21/12/2026: chỉ còn Exp 3, 4) | `render_energy_experiments` | [MS11](milestones/MS11-energy-experiments.md), [MS17](milestones/MS17-exp5p-fleet-sizing.md) |
| `results/` | CSV và PNG bản đầy đủ của Exp 1, 2 (MS05), Exp 3 (MS11) và Exp 4 (`exp3p_battery`, 3 phần, 4 hình), `README.md` tóm tắt (`results/quick/` không đưa vào git) | — | [MS05](milestones/MS05-generator-exp1-exp2.md), [MS11](milestones/MS11-energy-experiments.md), [MS17](milestones/MS17-exp5p-fleet-sizing.md) |
| `data/*.json` | 4 instance: demo có pin, demo Base, Figure 2, bản đồ 10×10 cũ | — | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `tests/conftest.py` | fixture `energy_instance`, `base_instance`, `figure2_instance`, `legacy_instance` (MS00), `demo_grid` (MS01), `base_legs` (MS03), `energy_legs`, `v1_regression_instance` (MS06), `v1_regression_legs` (MS08) | — | [MS00](milestones/MS00-bootstrap-models-io.md), [MS01](milestones/MS01-grid-search-legs.md), [MS03](milestones/MS03-base-scheduling-planner.md), [MS06](milestones/MS06-energy-battery-model.md), [MS08](milestones/MS08-energy-csp.md) |
| `tests/test_models.py`, `test_instance_io.py`, `test_architecture.py` | 50 test: mô hình dữ liệu, loader, luật import | — | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `tests/test_grid.py`, `test_search.py`, `test_leg_table.py` | 65 test: lưới, 5 thuật toán, bảng chặng | — | [MS01](milestones/MS01-grid-search-legs.md) |
| `tests/test_csp.py` | 47 test: số đếm tính tay, n-queens, tô màu, hết giờ, phạm vi ràng buộc toàn cục | — | [MS02](milestones/MS02-csp-solver.md) |
| `tests/base_checks.py`, `test_scheduling_base.py`, `test_planner_base.py`, `test_demo_base.py` | bộ kiểm lịch Base độc lập + 42 test: CSP Base, `plan_base`, chẩn đoán, hàm sửa, 5 bước demo | `assert_valid_base_plan` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `tests/schedule_validator.py` | bộ kiểm lịch độc lập cho lịch Base và lịch có pin: đi lại từng ô, kiểm thời gian, pin ≥ μ, sạc đúng trạm, độc quyền trạm (không import `battery`, `scheduling_energy`, `planner`) | `validate_plan` | [MS09](milestones/MS09-plan-energy-diagnosis.md) |
| `tests/test_schedule_validator.py`, `test_planner_energy.py`, `test_demo_energy.py` | 63 test: validator bắt từng kiểu lỗi, thời gian biểu bước 2, Base là trường hợp riêng, 5 bước chẩn đoán, hàm sửa, 7 bước demo × 3 phương pháp, 5 mốc | — | [MS09](milestones/MS09-plan-energy-diagnosis.md) |
| `tests/test_draw.py`, `test_ui_smoke.py` | 20 test: hàm vẽ (backend Agg) và chạy app bằng `AppTest`; MS10 thêm 4 test vẽ, 3 test tab 2 và tìm bảng theo cột; MS14 thêm 2 test vẽ, 2 test `AppTest` | — | [MS04](milestones/MS04-ui-tab-base.md), [MS10](milestones/MS10-ui-tab-energy.md), [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `tests/test_search_trace.py`, `test_web_bridge.py`, `test_web_bundle.py`, `test_web_static.py` | 52 test: số sự kiện trace, khớp 2.000 lượt có/không trace; 12 bước demo qua bridge, bất biến events; bundle tất định và chạy cô lập; luật URL, module worker, thuật ngữ, chữ trên web là tiếng Anh, 4 tab, tốc độ chậm; bundle 4 CSV / 14 PNG | — | [MS15](milestones/MS15-web-interactive-demo.md), [MS17](milestones/MS17-exp5p-fleet-sizing.md) |
| `tests/test_leg_quality.py` (TV1), `test_bfs.py` (TV4), `test_dfs.py` (TV5) | 16 test: số kho có vi phạm tam giác (BFS 15, DFS 19, Greedy 20, UCS 0); mỗi thuật toán: tìm đường Base, kế hoạch Base, 6 bước có pin, bảng L×B nới lỏng, R9, seed 0–19 qua validator, bảng 1b, `leg_quality` trên demo | — | [MS16](milestones/MS16-energy-all-algorithms-web.md) |
| `tests/test_route_panel.py`, `test_ui_helpers.py` | 27 test: số liệu 5 thuật toán trên kho demo, 3 ca Exp 1 dựng lại từ seed, ca vây kín; sửa task; 6 kiểm tra lịch với lịch cố ý làm sai; vị trí robot theo phút | — | [MS14](milestones/MS14-ui-route-panel-editing.md) |
| `tests/test_energy_map.py`, `test_battery.py` | 17 test: energy map so với UCS, số demo của hàm chuyển pin, instance hồi quy v1, ba tính chất; `conftest.py` thêm `energy_legs`, `v1_regression_instance` | — | [MS06](milestones/MS06-energy-battery-model.md) |
| `tests/test_search_energy.py` | 60 test: số demo (19/7, 17/5, 8), 5 thuật toán × 4 tổ hợp cắt tỉa, ca biên, 40 ca ngẫu nhiên | — | [MS07](milestones/MS07-energy-search.md) |
| `tests/brute_force.py` | bộ vét cạn và bộ kiểm lịch có pin độc lập (không import `battery`, `scheduling_energy`, `planner`; `test_architecture.py` kiểm) | `brute_force`, `check_schedule` | [MS08](milestones/MS08-energy-csp.md) |
| `tests/test_scheduling_energy.py`, `test_brute_force_agreement.py` | 22 test nhanh: miền demo, lỗi v1, Base là trường hợp riêng, 7 tình huống, các tham số; 3 test chậm: khớp vét cạn trên 320 seed × 3 phương pháp | — | [MS08](milestones/MS08-energy-csp.md) |
| `tests/test_generator.py`, `test_experiments.py` | 33 test: bộ sinh (tất định, hợp lệ, quy tắc slot, phần Base trùng `base_instance`), các thí nghiệm bản nhanh (cột, tất định, kiểm tra chéo), instance Base-khả thi của Exp 4, `run_all`, nút trong app; bất biến phần B–E của Exp 4, `--only` không ghi đè CSV khác, câu tóm tắt có `≤` và không viết cứng số | — | [MS05](milestones/MS05-generator-exp1-exp2.md), [MS11](milestones/MS11-energy-experiments.md), [MS17](milestones/MS17-exp5p-fleet-sizing.md) |

## 5. Lệnh thường dùng

```bash
uv sync
uv run pytest
uv run pytest -m slow
uv run ruff check .
uv run streamlit run app.py
uv run python -m experiments.exp1_search --quick
uv run python -m experiments.exp2_csp --quick
```

Chạy mọi thí nghiệm một lần: `uv run python -m experiments.run_all --quick` (bản nhanh, khoảng 4 giây)
hoặc không có `--quick` (bản đầy đủ; Exp 3+ riêng khoảng 12,6 phút, phần B chiếm 11,6 phút; ghi đè `results/`).
Chỉ chạy lại một thí nghiệm: `--only exp3p_battery`; chỉ viết lại `results/README.md` từ CSV có sẵn: `--readme-only`.

## 6. Nhật ký kiến trúc

- 15/12/2026 — Khởi tạo repo. Đã chuyển đề bài và đặc tả sang `docs/spec/`, viết `ARCHITECTURE.md`,
  `AGENTS.md` và prompt MS00–MS13. Có 15 điểm làm rõ hợp đồng (C1–C15, `ARCHITECTURE.md` §6) cần báo
  cả nhóm.
- 15/12/2026 — Duyệt MS00 sau 1 vòng sửa.
  - Siết luật loader: khi có mục `energy` thì luôn kiểm ρ (nguyên ≥ 1) và μ (nguyên ≥ 0), kể cả khi
    tắt pin; chỉ `B_max`, `b0` được bỏ qua (`ARCHITECTURE.md` §5.1).
  - ruff bỏ qua mọi file `*.md`, vì ruff 0.17 tự định dạng cả code Python trong Markdown.
  - Từ nay prompt sửa lỗi lưu ở `docs/antigravity/fixes/MSxx-fix-N.md`.
- 15/12/2026 — Duyệt MS01, không cần vòng sửa. Kiến trúc sư so 3.990 kết quả tìm đường với một bản cài
  đặt tham chiếu độc lập, không lệch kết quả nào. Lưu ý cho các milestone sau: `search` chỉ nhận toạ độ
  dạng tuple.
- 15/12/2026 — Duyệt MS02, không cần vòng sửa. Kiến trúc sư so 9.000 lần giải với một bộ giải tham chiếu
  và duyệt vét cạn, không lệch lần nào. Hết giờ kiểm bằng `>=` để `time_limit_s=0` luôn hết giờ ngay.
  Prompt MS13 ghi thêm: khi thêm `mac`, bỏ `"mac"` khỏi danh sách tên sai trong test của MS02.
- 15/12/2026 — Trả lời 2 câu hỏi của Antigravity khi lập plan MS03.
  - Slot 1 = 15 làm cả A và D hết slot (D đi-về 16 phút, cửa sổ [1, 2] chỉ có slot 15 và 12 phút), nên
    chẩn đoán Base liệt kê `("A", "D")`; prompt trước đó ghi nhầm `("A",)`. Đã sửa prompt MS03, MS04
    và ARCHITECTURE §11.
  - Khoá cột đi-về của `round_trip_table` là `"round_trip"`, khớp tên cột "Round trip" trong bảng của
    đề; đã sửa chú thích ở ARCHITECTURE §5.6 (trước ghi `total`).
- 15/12/2026 — Duyệt MS03 sau 1 vòng sửa (câu chẩn đoán thành nhiều dòng: tiêu đề + mỗi task một dòng
  `- Task …`). Kiến trúc sư so 1.500 instance ngẫu nhiên × 3 phương pháp với duyệt vét cạn, không lệch.
  Prompt MS04 ghi thêm: hiển thị câu chẩn đoán dạng Markdown để các dòng thành danh sách.
- 15/12/2026 — Duyệt MS04, không cần vòng sửa. Kiến trúc sư chạy app trong trình duyệt tích hợp, bấm qua
  đủ các bước demo và lưu ảnh chụp vào `docs/milestones/img/`. Thêm `.claude/launch.json` để chạy app
  khi review. Prompt MS10 ghi thêm: dựng lộ trình theo thứ tự task để màu trên bản đồ khớp Gantt.
- 15/12/2026 — Duyệt MS05 sau 1 vòng sửa; gắn tag `base-freeze`. Từ đây phần Base chỉ còn được sửa
  lỗi.
  - Lỗi nằm ở thiết kế thí nghiệm của kiến trúc sư: slot dài bằng chuyến đi-về của một task ngẫu nhiên
    làm 58,5% instance của Exp 2 vô nghiệm trước khi tìm kiếm.
  - Đã sửa: slot dài bằng chuyến dài nhất + 0..4 phút (`ARCHITECTURE.md` §5.8); mức `high` thành
    (0,25; 0,4; 0,3); thêm cột `empty_domains`, `share_trivial`, `mean_calls`, `max_calls`.
  - Kiến trúc sư so cả 480 instance với một bộ giải tham chiếu riêng, không lệch kết luận nào; chạy lại
    bản đầy đủ của Exp 1 và Exp 2 ra đúng số.
  - Prompt MS10 ghi thêm: sửa test đếm bảng của tab 1 khi tab 2 có bảng. Prompt MS11 ghi thêm:
    `energy_instance` dùng cùng quy tắc slot; Exp 2+ chọn số slot theo `ceil(n_tasks / n_robots) + 1`
    và tổng hợp thêm các cột như Exp 2.
- 15/12/2026 — Duyệt MS06, không cần vòng sửa. Kiến trúc sư so energy map với Dijkstra đi xuôi trên 120
  lưới ngẫu nhiên, và so hàm chuyển pin với bản thử mọi số phút sạc trên 2,48 triệu trường hợp; không
  lệch. Bổ sung `charge_activities` vào ARCHITECTURE §5.10.
- 15/12/2026 — Duyệt MS07, không cần vòng sửa.
  - Trong lúc làm, Antigravity hỏi về DFS; người dùng chọn miễn cho DFS yêu cầu "bật cắt tỉa thì sinh
    ít trạng thái hơn trên từng ca", vì DFS vi phạm thật ở 8/200 seed. Prompt MS07 đã sửa theo.
  - Kiến trúc sư so 7.980 lượt với bản tìm kiếm tham chiếu theo đúng chữ của prompt và với Dijkstra trên
    (ô, pin), không lệch.
  - ARCHITECTURE §5.11 ghi cách đếm `states_generated`; prompt MS11 thêm lưu ý cho Exp 1+.
- 15/12/2026 — Duyệt MS08, không cần vòng sửa.
  - Kiến trúc sư viết một bộ vét cạn riêng (thử mọi số phút sạc) và so trên 1.200 instance (có refill,
    trạm tắt) × 4 biến thể × 3 phương pháp = 14.400 lượt; không lệch, không hết giờ.
  - Gài lại lỗi v1 vào code: test nhanh của repo bắt được, nhưng bộ đối chiếu 320 seed thì không. Test
    hồi quy riêng cho lỗi v1 là bắt buộc, không được bỏ.
  - Các prompt sau (MS09–MS11) khớp với API thật, không cần sửa.
- 15/12/2026 — Duyệt MS09, không cần vòng sửa.
  - Kiến trúc sư so 4.800 lượt `plan_energy` (800 instance, có refill và trạm tắt) với một bộ vét cạn
    riêng: không lệch trạng thái; 3.684 chẩn đoán khớp cả mã, task và `no_stations`; 1.116 lịch giải
    được qua cả validator của repo lẫn bộ phát lại riêng. Validator bắt được mọi lỗi thật khi phá lịch
    theo 10 kiểu.
  - ARCHITECTURE §5.7 ghi thêm trường `DemoStep.expect_no_stations` và `ENERGY_CHECKPOINTS`; §5.6 ghi
    các điểm "As built in MS09". Prompt MS10 ghi thêm cách hiển thị `mode_table` và cột kỳ vọng
    `no_stations`.
- 15/12/2026 — Duyệt MS10, không cần vòng sửa. Kiến trúc sư bấm qua tab 2 trong trình duyệt tích hợp
  và lưu 8 ảnh `docs/milestones/img/MS10-*`.
  - Bộ test nhanh tăng lên khoảng 59 giây, vì `AppTest` chạy cả tab 2. Prompt MS11 ghi thêm: cache
    việc đọc CSV trong `ui/experiments_view.py` (khoảng 0,7 giây mỗi lần chạy lại app) và giữ bộ test
    nhanh dưới 60 giây.
- 15/12/2026 — Duyệt MS11 sau 1 vòng sửa. Lỗi nằm ở thiết kế thí nghiệm của kiến trúc sư.
  - Exp 4+ với hệ số pin 1,0 không bao giờ thiếu pin: mọi instance vô nghiệm đều vô nghiệm do Base, nên
    refill và C4 không đổi được tỷ lệ khả thi. Antigravity phát hiện và hỏi trong hand-off.
  - Đã sửa: Exp 3+ và Exp 4+ chỉ dùng instance mà Base giải được (ARCHITECTURE §8); Exp 4+ dùng hệ số
    0,7. Kiến trúc sư đo thử trước, bản chạy đầy đủ sau sửa ra đúng từng con số: refill nâng tỷ lệ khả
    thi từ 33,3% lên 100%; Exp 3+ lên đủ 100% từ α = 2,5.
  - Prompt MS13 ghi thêm: Exp 2+, 3+, 4+ lấy danh sách phương pháp từ `csp.METHODS`, nên thêm `mac` thì
    phải chạy lại cả ba.
- 15/12/2026 — Duyệt MS12, không cần vòng sửa.
  - Kiến trúc sư so kết quả chạy lại với bản MS11 (trùng trừ cột thời gian), kiểm mọi tên test dẫn trong
    CHECKLIST và README, so mã giả với code, và tra phiên bản Action trên GitHub.
  - Máy không có Docker: kiến trúc sư build và chạy image bằng podman (health `ok`, app đủ 2 tab) và ghi
    vào CHECKLIST. Với podman không cần root, dùng `127.0.0.1` thay `localhost`.
  - Còn lại là việc của nhóm: viết phần phân tích của báo cáo, quay video 2 phút, ôn module, thuyết
    trình. MS13 (MAC/AC-3) là tuỳ chọn.
- 16/12/2026 — Viết prompt MS14 (bổ sung giao diện, chỉ sửa `ui/`) sau khi đối chiếu app với đề: còn thiếu
  đầu ra từng truy vấn của Module 1, sửa task trên trang, khung Validation của Figure 1. Thêm nút sinh kho
  ngẫu nhiên bằng bộ sinh của Exp 1 thay cho việc vẽ tay kho lớn.
- 16/12/2026 — Duyệt MS14 sau 1 vòng sửa (bảng 5 thuật toán bị cắt 2 cột ở màn hình 1440 px; test dời
  trạm kiểm quá lỏng).
  - Kiến trúc sư dựng lại cả 630 ca của Exp 1 qua `random_route_case`: 3.150/3.150 dòng khớp CSV. Bảng sửa
    task và Kiểm tra lịch đúng trên 39 instance; thanh trượt mỗi phút dịch tối đa 1 ô.
  - Antigravity cache mọi hình thành PNG; bộ test từ 55,6 s còn 30 s dù thêm 31 test.
  - `docs/ON-TAP-BAO-VE.md` (tài liệu ôn tập, không thuộc MS14) để ngoài commit MS14.
- 16/12/2026 — Viết prompt MS15: trang web HTML/JS chạy chính `warehouse/` trong trình duyệt bằng Pyodide
  314.0.8. Cho phép một ngoại lệ R11 (C16): thêm tham số tuỳ chọn `trace` vào `search.py` để phát lại từng
  bước tìm đường; mọi kết quả cũ giữ nguyên.
  - Kiến trúc sư thử trước: hook nháp khớp 2.000/2.000 lượt tìm đường; các bước demo chạy đúng trên
    Python 3.15; khung hình pin khớp `battery_end` trên 67 lịch có pin.
- 16/12/2026 — Duyệt MS15 (2 phase, 2 vòng sửa, cả hai do đặc tả của kiến trúc sư).
  - Vòng 1: Pyodide 314 không chạy trong classic worker; chuyển sang module worker, thêm test hồi quy.
  - Vòng 2: bộ đếm frontier dư vì chưa trừ phần tử cũ bị bỏ qua → thêm sự kiện `skip` vào C16;
    thời gian dưới 0,1 ms hiện "< 0,1 ms".
  - Kiến trúc sư chạy trang thật: 12 bước demo đúng trên Python 3.14.2, Pyodide tải 1,2–1,65 s; hỏi đáp
    đủ 114/114 câu của các mục 9.2, mọi con số có trong nguồn.
  - Prompt MS13 ghi thêm: thêm `mac` vào danh sách phương pháp của `web/index.html` và build lại bundle.
- 16/12/2026 — Nhóm chọn trang web `web/` làm giao diện demo chính khi bảo vệ; Streamlit thành dự phòng
  (đề của thầy không bắt dùng Streamlit, ràng buộc đó do đặc tả nhóm tự đặt). Đã sửa đặc tả §1, §15, §16.4,
  README, ARCHITECTURE §9, CHECKLIST D4 và danh sách việc trong `docs/report/README.md`.
- 19/12/2026 — Duyệt MS16 ngay lần đầu (không có vòng sửa). 513 test nhanh xanh (MS15 là 494).
  - Kiến trúc sư chạy trang thật: tab 2 với BFS vô nghiệm (A, D), cảnh báo A 24′/16′, D 24′/16′; "Chạy cả 5"
    cho UCS/A* khả thi, xem được lộ trình DFS trên lưới; 1b b0 = 12 ra BFS 12′, DFS 21′ có sạc, A* 8′.
  - Hai lỗi trong prompt (agent xử lý đúng): thiếu `web/build.py` trong danh sách file được sửa;
    `plan_base(demo, "bfs")` có mã `task_domain_empty`, không phải `task_time_or_base`. Đã sửa prompt MS16.
- 19/12/2026 — Duyệt MS17 sau 1 vòng sửa. 517 test nhanh xanh (MS16 là 513).
  - Trong lúc làm, kiến trúc sư đổi bảng bản nhanh (prompt §4.6): Phần A α ∈ {1,0; 1,25; 3,0; 4,0}, Phần B
    N ∈ {2, 4}. Lý do: với giới hạn 1 s, vùng khó α ≈ 1,75–2,0 bị timeout. Bản đầy đủ giữ nguyên.
  - Vòng sửa 1: README, `ms17-q1`, hình `fleet` và câu tóm tắt của `run_all` ghi `≤` cho 80 lần quét là
    cận trên (timeout 3 s); bỏ "6 task / 4 slot" và "α=1.5" viết cứng; thêm `--readme-only`.
  - Kiến trúc sư kiểm tra lại CSV bản đầy đủ: Phần D UCS = A\* trên mọi (kho, α). Phần A không có ca nào
    cấu hình nhiều robot/trạm hơn bị chứng minh vô nghiệm ở α mà cấu hình ít hơn giải được; 12 ca trông
    như ngược đều là cận trên.
  - Việc nhỏ để lại: vài nhãn của hình `fleet` đè lên điểm; cây thư mục trong `README.md` còn ghi
    "6 script Exp 1..4+".
- 21/12/2026 — Gọn bộ thí nghiệm theo yêu cầu người dùng (kiến trúc sư tự làm, không qua Antigravity).
  - Bỏ Exp 1+ (tìm đường trên (ô, pin)) và Exp 4+ (bật/tắt ràng buộc). Tìm đường có pin vẫn là truy vấn
    độc lập ở tab 2 và được `tests/test_search_energy.py` kiểm.
  - Gộp Exp 3+ cũ (ngưỡng pin) và Exp 5+ thành `experiments/exp3p_battery.py`: phần A = Exp 3+ cũ, phần
    B–E = Exp 5+ phần A–D. Seed giữ nguyên công thức cũ (offset theo phần), nên phần A trùng từng con số
    bản cũ; phần B–E chỉ khác ở các ca timeout (số lời gọi lúc hết 3 s tùy tốc độ máy; 1 ca lần này kịp
    kết luận vô nghiệm). Câu tóm tắt trong `results/README.md` không đổi.
  - Bộ thí nghiệm còn Exp 1, 2, 2+, 3+: 4 bảng tóm tắt, 16 hình. Đặc tả §16.2, §17, §19, §21 và Phụ lục D,
    ARCHITECTURE §8, §11.2, giao diện Streamlit, trang web, README và tài liệu ôn tập đã cập nhật. Bản ghi
    MS11, MS17 giữ nguyên làm lịch sử.
- **22/12/2026, MS18 (Claude viết code theo yêu cầu của nhóm):**
  - Tên hiển thị: Base → **Standard**, Base + pin → **Extended**, Exp 2+ → **Exp 3**, Exp 3+ → **Exp 4**. Tên file,
    hàm, giá trị mode và cột CSV giữ nguyên (`exp2p_energy_csp` là Exp 3, `exp3p_battery` là Exp 4). Các mục nhật ký
    phía trên, đặc tả và write-up cũ vẫn dùng tên cũ.
  - Chữ trên web, thông báo của `warehouse/` và biểu đồ là tiếng Anh; docstring, comment và Streamlit vẫn tiếng Việt.
    Trong các file đã đóng băng chỉ đổi nội dung chuỗi (ngoại lệ ghi ở AGENTS.md R11).
  - Exp 4 bỏ phần D, E: lọc CSV thô còn A–C (3.324 dòng) rồi tổng hợp lại, số liệu A–C trùng bản cũ. Không chạy lại.
  - Tab tìm đường từng bước: khi máy lag, mỗi khung hình bù tối đa 1 giây nên phát lại vẫn đúng nhịp.
