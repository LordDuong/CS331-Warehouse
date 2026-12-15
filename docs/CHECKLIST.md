# Bảng đối chiếu tiêu chí hoàn thành — Smart Warehouse Robot Simulator (Base + pin)

> Đối chiếu đầy đủ mọi hạng mục trong **Checklist Base** và **Checklist Base + pin**
> ([`docs/spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md) §21) cùng các **Acceptance tests** và
> **Deliverables** của đề bài ([`docs/spec/ASSIGNMENT.md`](spec/ASSIGNMENT.md)). Mọi lệnh kiểm
> chứng đều đã được chạy trực tiếp ở cột mốc **MS12** (ngày `2026-12-15`).

## Tóm tắt trạng thái

| Nhóm tiêu chí | Tổng mục | ✅ Đạt | ⚠️ Ghi chú (việc của nhóm) | ❌ Không đạt |
|---|---:|---:|---:|---:|
| Checklist Base (đặc tả §21) | 6 | 5 | 1 | 0 |
| Checklist Base + pin (đặc tả §21) | 11 | 9 | 2 | 0 |
| Acceptance tests & Deliverables (`ASSIGNMENT.md`) | 10 | 8 | 2 | 0 |
| **Tổng cộng** | **27** | **22** | **5** | **0** |

---

## 1. Checklist Base (`SPEC-base-pin.md` §21)

| # | Yêu cầu (đặc tả §21) | Bằng chứng (test node ID / lệnh / tệp kết quả) | Trạng thái |
|---|---|---|---|
| B1 | 5 thuật toán search qua hết acceptance test; UCS và A* cùng chi phí trên mọi bản đồ test | `tests/test_grid.py` (10 test); `tests/test_search.py` (46 test, gồm `test_start_equals_goal_expands_once[bfs..astar]`, `test_unreachable_goal_walled_in[bfs..astar]`, `test_weighted_terrain_bfs_vs_ucs_astar`, `test_ucs_and_astar_same_cost_on_random_maps` trên 60 bản đồ ngẫu nhiên); `uv run python -m experiments.exp1_search` → [`results/exp1_search_summary.csv`](../results/exp1_search_summary.csv) (`ucs_astar_mismatches = 0` trên 630 bản đồ, nhận diện không tới được `100.0%`). | ✅ |
| B2 | 3 phương pháp CSP ra cùng kết luận khả thi/vô nghiệm; phân biệt được timeout | `tests/test_csp.py` (47 test, gồm `test_hand_traced_triangle_2_coloring`, `test_n_queens_1_to_8_all_methods_agree`, `test_pigeonhole_infeasible_vs_timeout`, `test_zero_time_limit_times_out_immediately[bt..bt_mrv_fc]`, `test_random_graph_coloring_agreement_across_methods` trên 120 đồ thị); `tests/test_planner_base.py::test_plan_base_time_limit_zero_returns_timeout`; [`results/exp2_csp_summary.csv`](../results/exp2_csp_summary.csv) (`status_disagreements = 0` trên 480 instance, `2` timeout ở `12T low`). | ✅ |
| B3 | Instance demo cho đúng round trip `16/12/8/16`, BFS `4 bước / 12 phút` và A* `8 bước / 8 phút` tới A, và một lịch khả thi | [`data/assignment_instance.json`](../data/assignment_instance.json), [`data/figure2_instance.json`](../data/figure2_instance.json); `tests/test_search.py::test_demo_map_depot_to_task_a`, `tests/test_search.py::test_figure2_map_depot_to_task_a`, `tests/test_leg_table.py::test_energy_demo_leg_table_matches_architecture_reference`, `tests/test_leg_table.py::test_round_trips_across_reference_instances`, `tests/test_scheduling_base.py::test_round_trip_demo_astar`, `tests/test_planner_base.py::test_plan_base_demo_solved_all_methods[bt..bt_mrv_fc]`, `tests/test_planner_base.py::test_round_trip_table_demo`. | ✅ |
| B4 | Tab 1 chạy đủ 4 bước, kể cả ca `Slot 1 = 15 phút` báo vô nghiệm | `tests/test_demo_base.py::test_base_steps_match_expectations_all_methods` (15 ca `base-1`..`base-4b` × 3 phương pháp); `tests/test_planner_base.py::test_slot_1_15_infeasible_all_methods[bt..bt_mrv_fc]` (`tasks=("A", "D")`); `tests/test_ui_smoke.py::test_app_loads_with_both_tabs_solved_and_tables`, `test_demo_steps_1_through_3_and_reset`, `test_demo_steps_4a_and_4b_behave_as_expected`, `test_sidebar_warnings_and_manual_edits_preserve_validity`; `uv run streamlit run app.py --server.headless=true` → `/_stcore/health` trả về `ok`. | ✅ |
| B5 | Exp 1 và Exp 2 đầy đủ, chạy lại bằng seed ra đúng số | `tests/test_generator.py` (`test_search_case_properties_and_determinism`, `test_base_instance_determinism_validation_and_reachability`); `tests/test_experiments.py::test_exp1_quick_schema_determinism_optimality_and_plots`, `test_exp2_quick_schema_determinism_agreement_and_plots`; `uv run python -m experiments.run_all` → [`results/exp1_search_raw.csv`](../results/exp1_search_raw.csv), [`results/exp1_search_summary.csv`](../results/exp1_search_summary.csv), 3 hình `exp1_search_*.png`, [`results/exp2_csp_raw.csv`](../results/exp2_csp_raw.csv), [`results/exp2_csp_summary.csv`](../results/exp2_csp_summary.csv), 3 hình `exp2_csp_*.png`, [`docs/report/tables/exp1_search.md`](report/tables/exp1_search.md), [`docs/report/tables/exp2_csp.md`](report/tables/exp2_csp.md). | ✅ |
| B6 | Báo cáo có formulation, pseudocode, kết quả và phân tích | Khung báo cáo [`docs/report/README.md`](report/README.md), mã giả khớp code [`docs/report/pseudocode.md`](report/pseudocode.md), 6 bảng số liệu [`docs/report/tables/`](report/tables/), 17 biểu đồ [`results/`](../results/) và đặc tả nguồn [`docs/spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md) Phần II. | ⚠️ Khung, mã giả, bảng và biểu đồ đã xong; phần văn bản phân tích và biên tập báo cáo hoàn chỉnh do nhóm điền theo đặc tả §19. |

---

## 2. Checklist Base + pin (`SPEC-base-pin.md` §21)

| # | Yêu cầu (đặc tả §21) | Bằng chứng (test node ID / lệnh / tệp kết quả) | Trạng thái |
|---|---|---|---|
| P1 | Pin vô hạn và không có trạm thì cho đúng kết quả của Base trên mọi instance test | `tests/test_scheduling_energy.py::test_base_equivalence_named_and_50_random_instances` (demo, demo `Slot 1=15`, Figure-2, legacy, legacy kệ `(9, 3)` và 50 seed `base_instance`); `tests/test_planner_energy.py::test_base_equivalence_at_plan_level`. | ✅ |
| P2 | Mọi lịch trả về: pin không xuống dưới `μ` ở bất kỳ chặng nào (có test kiểm tra độc lập) | `tests/test_architecture.py::test_schedule_validator_is_independent`; `tests/test_schedule_validator.py` (10 test, gồm `test_validator_catches_battery_below_mu_and_base_corruptions`); `tests/test_planner_energy.py::test_solved_demo_steps_pass_validator_all_methods` (12 ca), `test_v1_regression_plan_energy_passes_validator[bt..bt_mrv_fc]`, `test_50_small_energy_instances_solved_plans_pass_validator`; `tests/test_battery.py::test_reserve_mu_2_and_infeasible_intermediate_fields`. | ✅ |
| P3 | Không có 2 robot dùng chung 1 trạm trong cùng slot | `tests/test_scheduling_energy.py::test_c4_xx_and_xy_station_conflicts_and_drop_station`, `test_drop_station_makes_step6a_solved[bt..bt_mrv_fc]`; `tests/test_schedule_validator.py::test_validator_catches_two_robots_on_one_station_same_slot`; `tests/test_demo_energy.py::test_energy_steps_match_expectations_all_methods[energy-6a-*]` & `[energy-6b-*]`. | ✅ |
| P4 | 3 phương pháp CSP ra cùng kết luận trên instance có pin; kiểm tra dở dang không cắt mất lời giải (so với duyệt vét cạn đủ 5 loại hoạt động, gồm sạc trước và sạc sau, trên ít nhất 300 instance nhỏ) | `tests/test_architecture.py::test_brute_force_oracle_is_independent`; `uv run pytest -m slow` → `tests/test_brute_force_agreement.py::test_brute_force_agreement_320_seeds_and_kind_coverage` (**320 seed** × 3 phương pháp = 960 lượt giải, 0 sai lệch, phủ đủ 5 loại `direct`/`pre`/`post`/`charge`/`idle`), `test_brute_force_agreement_100_seeds_partial_check_false`, `test_brute_force_agreement_100_seeds_drop_station`; `status_disagreements = 0` trên Exp 2+ và Exp 3+. | ✅ |
| P5 | Có test riêng cho trường hợp biến sạc = không sạc nhưng task gán sau ở chế độ sạc sau (ví dụ ở mục 8.6) | `tests/test_scheduling_energy.py::test_v1_bug_regression_unit`, `tests/test_scheduling_energy.py::test_v1_bug_regression_end_to_end[bt..bt_mrv_fc]`; `tests/test_battery.py::test_v1_regression_instance_transitions`; `tests/test_planner_energy.py::test_v1_regression_plan_energy_passes_validator[bt..bt_mrv_fc]`. | ✅ |
| P6 | Tìm đường có pin: 5 thuật toán qua test; A* và UCS cùng chi phí; phân biệt "không có đường" với "thiếu pin" | `tests/test_energy_map.py` (6 test); `tests/test_search_energy.py` (60 test, gồm `test_demo_b5_to_a_ucs_and_astar[ucs|astar]`, `test_demo_b5_to_a_all_five_algorithms`, `test_demo_b5_no_active_station_insufficient_battery[bfs..astar]`, `test_demo_goal_walled_in_no_path[bfs..astar]`, `test_random_seeded_cases_properties` trên 40 seed); [`results/exp1p_energy_search_summary.csv`](../results/exp1p_energy_search_summary.csv) (`ucs_astar_mismatches = 0` trên 2.160 cặp `(instance, pruning)`). | ✅ |
| P7 | Chẩn đoán vô nghiệm đúng nguyên nhân trên 7 tình huống của instance demo (mục 12.2) | `tests/test_demo_energy.py::test_energy_steps_match_expectations_all_methods` (21 ca: `energy-1`..`energy-6b` × 3 phương pháp); `tests/test_demo_energy.py::test_energy_checkpoints_match_bt_mrv_fc` (5 mốc `no-station-27/28`, `station-x1/x2/x3`); `tests/test_planner_energy.py::test_all_five_diagnosis_steps_and_timeout`; `tests/test_architecture.py::test_planner_does_not_import_search_energy`. | ✅ |
| P8 | Tab 2 chạy đủ 6 bước | `tests/test_ui_smoke.py::test_tab2_energy_demo_steps_and_reset`, `test_tab2_energy_path_form_defaults_and_no_station`, `test_tab2_battery_edits_energy_layer_and_c12_fallback`; `tests/test_draw.py` (9 test gồm `energy_layer`, `segments`, `draw_battery`, `draw_energy_path`); `uv run streamlit run app.py --server.headless=true` → `/_stcore/health` trả về `ok`. | ✅ |
| P9 | Exp 1+ đến Exp 4+ đầy đủ, chạy lại bằng seed ra đúng số | `tests/test_generator.py` (`test_energy_search_case_*`, `test_energy_instance_*`); `tests/test_experiments.py` (`test_exp1p_*`, `test_exp2p_*`, `test_exp3p_*`, `test_exp4p_*`, `test_run_all_quick_*`, `test_exp3p_and_exp4p_*`, `test_exp4p_quick_toggle_*`); `uv run python -m experiments.run_all` → [`results/README.md`](../results/README.md), 8 CSV & 11 PNG trong [`results/`](../results/), 4 bảng Markdown [`docs/report/tables/exp{1p,2p,3p,4p}_*.md`](report/tables/). | ✅ |
| P10 | README, Docker, video demo 2 phút | [`README.md`](../README.md) (tiếng Việt đầy đủ), [`Dockerfile`](../Dockerfile), [`docker-compose.yml`](../docker-compose.yml), [`.dockerignore`](../.dockerignore); kiến trúc sư build và chạy image bằng podman 6.2.1 khi duyệt MS12 (mục 4). | ⚠️ README ✅; Docker ✅ (image build được, `/_stcore/health` trả `ok`, app chạy đủ 2 tab); còn **video demo 2 phút** (TV5, đặc tả §16.4 & §19). |
| P11 | Mỗi thành viên giảng lại được module của mình | Tài liệu ôn tập sẵn có: [`docs/CODEBASE.md`](CODEBASE.md), 12 bản ghi cột mốc [`docs/milestones/`](milestones/), hướng dẫn học & phân vai trong [`docs/spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md) (§19–§20). | ⚠️ Hoạt động ôn tập và thuyết trình trực tiếp của 5 thành viên (TV1–TV5) trước buổi demo, không thể kiểm tự động bằng test. |

---

## 3. Acceptance tests & Deliverables theo đề bài (`ASSIGNMENT.md`)

| # | Yêu cầu trong `ASSIGNMENT.md` | Bằng chứng (test node ID / lệnh / tệp) | Trạng thái |
|---|---|---|---|
| A1 | Module 1 Acceptance: chấp nhận nhiều bản đồ khác nhau | [`data/`](../data/) (4 file JSON chuẩn) + bộ sinh ngẫu nhiên; `tests/test_instance_io.py::test_load_all_four_data_files`, `tests/test_leg_table.py::test_round_trips_across_reference_instances`, `tests/test_search.py::test_ucs_and_astar_same_cost_on_random_maps`. | ✅ |
| A2 | Module 1 Acceptance: xử lý đúng `start = goal` | `tests/test_search.py::test_start_equals_goal_expands_once[bfs..astar]` (`path=(start,)`, `moves=0`, `cost=0`, `expanded=1`); `tests/test_search_energy.py::test_start_equals_goal[bfs..astar]`. | ✅ |
| A3 | Module 1 Acceptance: báo `"no path"` khi đích không tới được | `tests/test_search.py::test_unreachable_goal_walled_in[bfs..astar]`, `test_impassable_or_out_of_bounds_endpoints_expand_zero`; `results/exp1_search_summary.csv` (nhận diện `100.0%` trên 90 bản đồ bị tường chắn). | ✅ |
| A4 | Module 1 Acceptance: địa hình có trọng số & UCS = A* cùng chi phí tối ưu | `tests/test_search.py::test_weighted_terrain_bfs_vs_ucs_astar`, `test_ucs_and_astar_same_cost_on_random_maps`, `test_demo_map_depot_to_task_a`, `test_figure2_map_depot_to_task_a`; `results/exp1_search_summary.csv` (`0` sai lệch). | ✅ |
| A5 | Tích hợp: không hard-code đồ thị/thời gian/lịch; scheduler dùng chi phí từ path planner và tính lại khi sửa bản đồ/task/robot | `tests/test_planner_base.py::test_durations_come_from_legs_not_hardcoded`, `test_edits_are_pure_and_validate_rules`, `tests/test_planner_energy.py::test_battery_edit_helpers_are_pure_and_revalidated`, `tests/test_demo_base.py::test_base_steps_match_expectations_all_methods`. | ✅ |
| A6 | Ràng buộc cài đặt: tự cài thuật toán search & CSP (không dùng thư viện cấm); lõi `warehouse/` chỉ dùng stdlib Python | `tests/test_architecture.py` (6/6 kiểm tra AST đạt: `test_warehouse_only_imports_stdlib_or_warehouse`, `test_no_forbidden_libraries_anywhere`, `test_planner_does_not_import_search_energy`, `test_warehouse_does_not_import_upper_layers`, `test_brute_force_oracle_is_independent`, `test_schedule_validator_is_independent`). | ✅ |
| D1 | Deliverable 1: Mã nguồn Python hoàn chỉnh, định dạng và lint sạch | `warehouse/` (13 module), `ui/` (5 module), `app.py`, `experiments/` (9 module), `tests/` (22 bộ test + 3 oracle/helper); `uv run ruff format --check .` (`58 files already formatted`), `uv run ruff check .` (`All checks passed!`), `uv run pytest` (`414 passed`), `uv run pytest -m slow` (`3 passed`), CI [`.github/workflows/ci.yml`](../.github/workflows/ci.yml). | ✅ |
| D2 | Deliverable 2: Dữ liệu test tái lập được và bộ sinh theo seed | [`data/`](../data/) (`assignment_instance.json`, `assignment_energy.json`, `figure2_instance.json`, `legacy_10x10.json`), `warehouse/generator.py`, `tests/test_generator.py` (17 test), [`results/`](../results/) (`exp*_{raw,summary}.csv`, [`results/README.md`](../results/README.md)). | ✅ |
| D3 | Deliverable 3: Báo cáo (formulation, pseudocode, kết quả thí nghiệm, phân tích) | [`docs/report/README.md`](report/README.md), [`docs/report/pseudocode.md`](report/pseudocode.md), [`docs/report/tables/`](report/tables/) (6 bảng Markdown tái lập bằng `uv run python -m experiments.make_report_tables`), 17 biểu đồ PNG trong [`results/`](../results/). | ⚠️ Toàn bộ khung, mã giả, bảng và biểu đồ đã sẵn sàng; nhóm viết văn bản phân tích và xuất bản nộp cuối. |
| D4 | Deliverable 4: Demo trực tiếp & thuyết trình | `app.py` (2 tab Streamlit), `tests/test_ui_smoke.py` (7 bộ `AppTest`), [`README.md`](../README.md) (hướng dẫn chạy kịch bản 4 bước & 6 bước), kiểm tra khởi chạy headless `/_stcore/health` → `ok`. | ⚠️ Ứng dụng đã kiểm thử chạy ổn định; phần demo trực tiếp và thuyết trình trước giảng viên do nhóm thực hiện. |

---

## 4. Nhật ký lệnh kiểm chứng đã chạy (MS12)

| Lệnh kiểm chứng | Kết quả thực tế | Trạng thái |
|---|---|---|
| `uv run python -m experiments.run_all` | Hoàn thành cả 6 thí nghiệm bản đầy đủ sau `454.75 s`; ghi 12 CSV, 17 PNG và `results/README.md` (`0` sai lệch UCS/A*, `0` mâu thuẫn CSP). | ✅ |
| `uv run python -m experiments.make_report_tables` | Sinh 6 bảng Markdown vào `docs/report/tables/`; chạy lại lần 2 cho mã băm SHA-256 giống hệt (`IDEMPOTENT_OK 6`). | ✅ |
| `uv run ruff format --check .` | `58 files already formatted` | ✅ |
| `uv run ruff check .` | `All checks passed!` | ✅ |
| `uv run pytest` | `414 passed, 3 deselected in 53.51s` | ✅ |
| `uv run pytest -m slow` | `3 passed, 414 deselected in 2.37s` | ✅ |
| `uv run streamlit run app.py --server.headless=true` + `/_stcore/health` | Khởi chạy sạch trên cổng `8501`, endpoint `/_stcore/health` trả về `ok`, dừng sạch tiến trình. | ✅ |
| `podman build -t ai-warehouse:ms12-check .` + `podman run -d -p 8502:8501 …` + `curl -fsS http://127.0.0.1:8502/_stcore/health` (kiến trúc sư, khi duyệt MS12) | Máy không có Docker; podman đọc cùng Dockerfile. Build thành công sau 31 giây (image 1,19 GB); health trả `ok`; mở app thấy đủ 2 tab, bước 6a ra chẩn đoán bước 4 ✓. Với podman không cần root, dùng `127.0.0.1` thay `localhost` (IPv6 `::1` không được chuyển vào container). | ✅ |
