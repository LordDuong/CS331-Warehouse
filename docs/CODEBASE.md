# Bản đồ codebase

> Kiến trúc sư (Claude) cập nhật file này sau mỗi milestone được duyệt. Thiết kế đầy đủ:
> [`ARCHITECTURE.md`](ARCHITECTURE.md). Đặc tả: [`spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md).
> Hướng dẫn điều phối: [`antigravity/README.md`](antigravity/README.md).

## 1. Trạng thái milestone

| MS | Nội dung | Trạng thái | Mô tả chi tiết | Tag |
|---|---|---|---|---|
| MS00 | Khung dự án, models, instance_io, dữ liệu | ✅ đã duyệt | [MS00-bootstrap-models-io.md](milestones/MS00-bootstrap-models-io.md) | `ms00` |
| MS01 | Lưới, 5 thuật toán tìm đường, bảng chặng | ✅ đã duyệt | [MS01-grid-search-legs.md](milestones/MS01-grid-search-legs.md) | `ms01` |
| MS02 | Bộ giải CSP + global checks | ✅ đã duyệt | [MS02-csp-solver.md](milestones/MS02-csp-solver.md) | `ms02` |
| MS03 | CSP Base, plan_base, demo 4 bước | ✅ đã duyệt | [MS03-base-scheduling-planner.md](milestones/MS03-base-scheduling-planner.md) | `ms03` |
| MS04 | UI tab 1 | ✅ đã duyệt | [MS04-ui-tab-base.md](milestones/MS04-ui-tab-base.md) | `ms04` |
| MS05 | Sinh instance, Exp 1, Exp 2 → đóng băng Base | ⏳ chưa làm | — | — |
| MS06 | Energy map, mô hình pin | ⏳ chưa làm | — | — |
| MS07 | Tìm đường trên (ô, pin) | ⏳ chưa làm | — | — |
| MS08 | CSP có pin, duyệt vét cạn | ⏳ chưa làm | — | — |
| MS09 | plan_energy, chẩn đoán, validator | ⏳ chưa làm | — | — |
| MS10 | UI tab 2 | ⏳ chưa làm | — | — |
| MS11 | Exp 1+ … 4+ | ⏳ chưa làm | — | — |
| MS12 | Đóng gói, CHECKLIST, khung báo cáo | ⏳ chưa làm | — | — |
| MS13 | (tùy chọn) MAC/AC-3 | ⏳ chưa làm | — | — |

Trạng thái: ⏳ chưa làm · 🔨 đang làm · 🔍 đang review · ✅ đã duyệt.

## 2. Luồng tổng thể

```text
JSON → instance_io → Instance → grid/search → LegTable → scheduling | scheduling_energy (+ battery)
     → CSP → csp.solve → SolveResult → planner (Plan, TimetableRow, Diagnosis) → ui / experiments
Nhánh riêng: energy + search_energy (tìm đường có pin, lớp energy map, Exp 1+) — planner không gọi.
```

## 3. Module, file và người phụ trách (đặc tả §19)

| Module | File | Người phụ trách | Milestone |
|---|---|---|---|
| M0 Kiểu dữ liệu | `warehouse/models.py`, `warehouse/instance_io.py` | TV4 | MS00 |
| M1 Tìm đường | `warehouse/grid.py`, `warehouse/search.py` | TV1 | MS01 |
| M2 Tìm đường có pin | `warehouse/energy.py`, `warehouse/search_energy.py` | TV1 | MS06, MS07 |
| M3 Bộ giải CSP | `warehouse/csp.py` | TV2 | MS02 (MS13) |
| M4 Lịch Base | `warehouse/scheduling.py` | TV2 | MS03 |
| M5 Lịch có pin | `warehouse/battery.py`, `warehouse/scheduling_energy.py`, `tests/brute_force.py` | TV3 | MS06, MS08 |
| M6 Tích hợp, chẩn đoán | `warehouse/planner.py`, `warehouse/demo.py` | TV4 | MS03, MS09 |
| M7 Dữ liệu, thí nghiệm | `warehouse/generator.py`, `experiments/`, `data/` | TV4 (thí nghiệm theo TV) | MS05, MS11 |
| M8 Giao diện | `app.py`, `ui/` | TV5 | MS04, MS10 |

## 4. Mã nguồn hiện có

| File | Vai trò | API chính | Milestone |
|---|---|---|---|
| `warehouse/models.py` | kiểu dữ liệu dùng chung | `Instance` (`m`, `slot_start`, `slot_end`, `robot`, `task`, `energy_enabled`, `active_stations`, `point_cell`), `Robot`, `Task`, `Station`, `EnergyConfig`, các kiểu kết quả (`SearchResult`, `Leg`, `CSP`, `SolveResult`, `Plan`, …), `DIAGNOSIS_CODES` | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `warehouse/instance_io.py` | đọc, kiểm tra, ghi instance JSON | `load`, `loads`, `from_dict`, `validate`, `to_dict`, `dumps`, `save`, `InstanceError` | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `warehouse/grid.py` | lưới: loại ô, τ, e, ô kề lên/xuống/trái/phải | `NEIGHBOR_ORDER`, `Grid` (`from_instance`, `in_bounds`, `kind`, `passable`, `tau`, `energy`, `neighbors`, `min_tau`) | [MS01](milestones/MS01-grid-search-legs.md) |
| `warehouse/search.py` | 5 thuật toán tìm đường, bảng chặng | `search`, `bfs`, `dfs`, `ucs`, `greedy`, `astar`, `ALGORITHMS`, `manhattan`, `heuristic`, `path_cost`, `leg_points`, `build_leg_table` | [MS01](milestones/MS01-grid-search-legs.md) |
| `warehouse/csp.py` | bộ giải CSP tổng quát: `bt`, `bt_mrv`, `bt_mrv_fc`, ràng buộc toàn cục trên phép gán dở dang | `METHODS`, `solve(csp, method, time_limit_s=10)` | [MS02](milestones/MS02-csp-solver.md) |
| `warehouse/scheduling.py` | CSP Base: biến = task, giá trị = (robot, slot), U1/U2 lọc vào miền, C1/C2 | `round_trip`, `build_base_csp` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `warehouse/planner.py` (phần Base) | lập lịch Base, chẩn đoán, bảng đi-về, hàm sửa instance | `plan_base`, `explain_base_infeasibility`, `feasible_slots`, `round_trip_table`, `with_slot_length`, `with_cell`, `with_robot_availability`, `with_task` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `warehouse/demo.py` (phần Base) | kịch bản demo tab 1 | `DemoStep`, `base_default`, `BASE_STEPS` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `app.py` | điểm vào Streamlit: thanh bên chung + 2 tab | `main` | [MS04](milestones/MS04-ui-tab-base.md) |
| `ui/state.py` | thanh bên, `Context`, instance trong `st.session_state`, cache theo `dumps` | `Context`, `sidebar`, `get_instance`, `set_instance`, `reset_instance`, `cached_plan_base` | [MS04](milestones/MS04-ui-tab-base.md) |
| `ui/draw.py` | vẽ bản đồ và Gantt bằng matplotlib thuần (không import streamlit) | `draw_map`, `draw_gantt`, `task_color_map` | [MS04](milestones/MS04-ui-tab-base.md) |
| `ui/tab_base.py` | tab 1: kịch bản demo, chỉnh dữ liệu, kết quả, bản đồ, bảng, Gantt | `render(ctx)` | [MS04](milestones/MS04-ui-tab-base.md) |
| `ui/tab_energy.py` | tab 2 (tạm, MS10 làm tiếp) | `render(ctx)` | [MS04](milestones/MS04-ui-tab-base.md) |
| `data/*.json` | 4 instance: demo có pin, demo Base, Figure 2, bản đồ 10×10 cũ | — | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `tests/conftest.py` | fixture `energy_instance`, `base_instance`, `figure2_instance`, `legacy_instance` (MS00), `demo_grid` (MS01), `base_legs` (MS03) | — | [MS00](milestones/MS00-bootstrap-models-io.md), [MS01](milestones/MS01-grid-search-legs.md), [MS03](milestones/MS03-base-scheduling-planner.md) |
| `tests/test_models.py`, `test_instance_io.py`, `test_architecture.py` | 50 test: mô hình dữ liệu, loader, luật import | — | [MS00](milestones/MS00-bootstrap-models-io.md) |
| `tests/test_grid.py`, `test_search.py`, `test_leg_table.py` | 65 test: lưới, 5 thuật toán, bảng chặng | — | [MS01](milestones/MS01-grid-search-legs.md) |
| `tests/test_csp.py` | 47 test: số đếm tính tay, n-queens, tô màu, hết giờ, phạm vi ràng buộc toàn cục | — | [MS02](milestones/MS02-csp-solver.md) |
| `tests/base_checks.py`, `test_scheduling_base.py`, `test_planner_base.py`, `test_demo_base.py` | bộ kiểm lịch Base độc lập + 42 test: CSP Base, `plan_base`, chẩn đoán, hàm sửa, 5 bước demo | `assert_valid_base_plan` | [MS03](milestones/MS03-base-scheduling-planner.md) |
| `tests/test_draw.py`, `test_ui_smoke.py` | 9 test: hàm vẽ (backend Agg) và chạy app bằng `AppTest` | — | [MS04](milestones/MS04-ui-tab-base.md) |

## 5. Lệnh thường dùng

```bash
uv sync
uv run pytest
uv run pytest -m slow
uv run ruff check .
uv run streamlit run app.py
uv run python -m experiments.run_all --quick
```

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
