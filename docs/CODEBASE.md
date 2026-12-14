# Bản đồ codebase

> Kiến trúc sư (Claude) cập nhật file này sau mỗi milestone được duyệt. Thiết kế đầy đủ:
> [`ARCHITECTURE.md`](ARCHITECTURE.md). Đặc tả: [`spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md).
> Hướng dẫn điều phối: [`antigravity/README.md`](antigravity/README.md).

## 1. Trạng thái milestone

| MS | Nội dung | Trạng thái | Mô tả chi tiết | Tag |
|---|---|---|---|---|
| MS00 | Khung dự án, models, instance_io, dữ liệu | ⏳ chưa làm | — | — |
| MS01 | Lưới, 5 thuật toán tìm đường, bảng chặng | ⏳ chưa làm | — | — |
| MS02 | Bộ giải CSP + global checks | ⏳ chưa làm | — | — |
| MS03 | CSP Base, plan_base, demo 4 bước | ⏳ chưa làm | — | — |
| MS04 | UI tab 1 | ⏳ chưa làm | — | — |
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

## 4. Lệnh thường dùng

```bash
uv sync
uv run pytest
uv run pytest -m slow
uv run ruff check .
uv run streamlit run app.py
uv run python -m experiments.run_all --quick
```

## 5. Nhật ký kiến trúc

- 15/12/2026 — Khởi tạo repo. Đã chuyển đề bài và đặc tả sang `docs/spec/`, viết `ARCHITECTURE.md`,
  `AGENTS.md` và prompt MS00–MS13. Có 15 điểm làm rõ hợp đồng (C1–C15, `ARCHITECTURE.md` §6) cần báo
  cả nhóm.
