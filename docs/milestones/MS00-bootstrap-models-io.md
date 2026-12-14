# MS00 — Khung dự án, mô hình dữ liệu, đọc/ghi instance: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV4 học sâu phần này; cả nhóm đọc để hiểu luồng.
> Commit: tag `ms00` · Prompt: [`MS00-bootstrap-models-io.md`](../antigravity/prompts/MS00-bootstrap-models-io.md) ·
> Hand-off: [`MS00-handoff.md`](MS00-handoff.md) · Vòng sửa: [`MS00-fix-1.md`](../antigravity/fixes/MS00-fix-1.md)

## 1. Tóm tắt

- Dựng khung dự án Python 3.12 quản lý bằng `uv`: khai báo thư viện, cấu hình pytest và ruff, CI
  GitHub Actions, README tiếng Việt.
- `warehouse/models.py` định nghĩa mọi kiểu dữ liệu dùng chung (15 dataclass, các alias kiểu, 8 mã
  chẩn đoán), khớp từng trường với ARCHITECTURE §4. Các milestone sau chỉ dùng lại, không tự định nghĩa
  kiểu riêng.
- `warehouse/instance_io.py` đọc file JSON instance (đặc tả §14.1), điền giá trị mặc định, kiểm tra
  mọi ràng buộc và báo **tất cả** lỗi trong một lần, bằng tiếng Việt. Chiều ngược lại, nó ghi instance
  ra JSON dạng chuẩn.
- Bốn file dữ liệu trong `data/`: demo có pin, demo không pin, bản đồ Figure 2 của đề, bản đồ 10×10
  chuyển từ code cũ.
- 50 test: mô hình dữ liệu, loader (gồm 25 kiểu đầu vào sai và 4 test hồi quy của vòng sửa 1), và test
  kiến trúc chặn thư viện cấm.

Trạng thái Definition of Done (sau vòng sửa 1):

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 8 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 50 passed (khoảng 0,2 giây) |
| Lệnh acceptance (mục 10) | `3 28 ['K']` |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đề bài / đặc tả §, checklist §21) | Hiện thực ở đâu (file:hàm) | Bằng chứng (test) |
|---|---|---|
| Định dạng JSON instance, toạ độ [hàng, cột] (§14.1) | `instance_io.load`, `from_dict` | `test_load_all_four_data_files`, `test_round_trip_and_canonical_dumps` |
| Mặc định `window`, `available`, `after` (§14.1); `eligible`, `terrain`, `cost` (ARCHITECTURE §5.1) | `instance_io._parse_and_validate` | `test_defaults_applied_to_minimal_dict` |
| Ô depot, ô lấy hàng, ô trạm phải là ô thường (§14.1) | `instance_io._check_cell` | `test_reject_depot_on_shelf`, `test_reject_pickup_on_slow_cell`, `test_reject_station_on_shelf` |
| `energy` vắng hoặc `enabled: false` thì chạy Base, bỏ qua `B_max`, `b0` (§14.1) | `_parse_and_validate` bước 6–7 | `test_energy_disabled_without_robot_battery_loads_fine` |
| ρ nguyên dương, μ ≥ 0 (§4), kiểm cả khi tắt pin (vòng sửa 1) | `_parse_and_validate` bước 6 | `test_reject_rho_zero`, `test_reject_mu_negative`, 4 test `..._when_energy_disabled` |
| Kiểu dữ liệu chung (§14.2, ARCHITECTURE §4) | `warehouse/models.py` | `tests/test_models.py` |
| T_j = L_1 + … + L_{j−1} (§4) | `Instance.slot_start`, `slot_end` | `test_slot_start_and_end_on_demo` |
| C10: μ ≤ b0 ≤ B_max, trạm không đặt trên depot, id không trùng | `_parse_and_validate` bước 7–9 | `test_reject_b0_*`, `test_reject_station_on_depot`, `test_reject_task_id_*` |
| C15: thêm bản đồ Figure 2 | `data/figure2_instance.json` | `test_load_all_four_data_files` |
| Ví dụ của đề ("Module 2 → Example input"): 2 robot, 3 slot 16/12/16, 4 task A–D | `data/assignment_instance.json` | `test_load_all_four_data_files` |
| Checklist §21: instance demo cho đúng round trip 16/12/8/16 | dữ liệu `data/assignment_*.json`; phần tìm đường kiểm ở MS01 | kiến trúc sư kiểm bằng Dijkstra độc lập (mục 6) |
| R1, R7: lõi chỉ dùng thư viện chuẩn, không thư viện cấm, đúng phân lớp | `tests/test_architecture.py` | 4 test kiến trúc |

## 3. Cây thư mục thay đổi

```text
+ pyproject.toml                    khai báo dự án, pytest, ruff
+ uv.lock                           (sinh tự động) khoá phiên bản thư viện
+ README.md                         cài đặt, lệnh thường dùng, cấu trúc thư mục
+ .github/workflows/ci.yml          CI: kiểm format, lint, test
+ results/.gitkeep                  giữ thư mục kết quả thí nghiệm trong git
+ data/assignment_energy.json       demo Base + pin, đúng nguyên văn JSON §14.1
+ data/assignment_instance.json     demo Base, không có mục energy
+ data/figure2_instance.json        bản đồ 5×5 của Figure 2 trong đề
+ data/legacy_10x10.json            bản đồ 10×10 chuyển từ code cũ
+ warehouse/__init__.py
+ warehouse/models.py               kiểu dữ liệu dùng chung
+ warehouse/instance_io.py          đọc, kiểm tra, ghi instance
+ tests/__init__.py
+ tests/conftest.py                 fixture cho 4 instance
+ tests/test_models.py              8 test
+ tests/test_instance_io.py         38 test
+ tests/test_architecture.py        4 test
+ docs/milestones/MS00-handoff.md   ghi chú bàn giao của Antigravity
```

Tài liệu kiến trúc sư sửa trong milestone này: `docs/ARCHITECTURE.md` §5.1 (luật ρ, μ), prompt MS00,
`CLAUDE.md`, `docs/antigravity/README.md`, `docs/antigravity/FIX_PROMPT_TEMPLATE.md`, thêm
`docs/antigravity/fixes/MS00-fix-1.md`, file này và `docs/CODEBASE.md`.

## 4. Giải thích từng file

### 4.1 `pyproject.toml`, `uv.lock`, CI, README

- **Vai trò:** mô tả môi trường để mọi máy chạy ra cùng kết quả. `uv sync` đọc `pyproject.toml` và
  `uv.lock`, tạo `.venv` với đúng phiên bản đã khoá.
- **Thư viện:**
  - Chạy: streamlit, pandas, matplotlib. Chúng chỉ dành cho `ui/` và `experiments/`; lõi `warehouse/`
    không dùng (luật R1, R7).
  - Phát triển: pytest, ruff.
  - Phiên bản khoá trong `uv.lock`: streamlit 1.68.0, pandas 3.1.2, matplotlib 3.11.2 (kéo theo numpy
    2.5.5), pytest 9.2.0, ruff 0.17.7.
- **Chi tiết cấu hình:**
  - `[tool.uv] package = false`: dự án không cài như một gói; pytest tìm thấy `warehouse` nhờ
    `pythonpath = ["."]`.
  - `addopts = "-q -m 'not slow'"`: mặc định bỏ qua test đánh dấu `slow`; muốn chạy chúng thì dùng
    `uv run pytest -m slow`.
  - ruff: dòng tối đa 100 ký tự, bộ luật E, F, W, I, B, UP, SIM, bỏ qua `legacy/` và mọi file `*.md`.
    Lý do bỏ `*.md`: ruff 0.17 tự định dạng cả đoạn code Python trong file Markdown, nên nếu không loại
    thì lệnh `uv run ruff format .` sẽ sửa nhầm tài liệu của kiến trúc sư.
- **CI** (`.github/workflows/ci.yml`): mỗi lần push hoặc mở pull request, chạy `uv sync --locked`,
  `ruff format --check`, `ruff check`, `pytest`. Repo chưa có remote nên CI chưa chạy lần nào.
- **README:** tiếng Việt; cách cài bằng `uv` hoặc bằng `venv` + `pip`, các lệnh test và lint, cấu trúc
  thư mục, link tới đặc tả và kiến trúc. Mục giao diện và thí nghiệm để trống, bổ sung ở MS04 và MS05.

### 4.2 `warehouse/models.py`

- **Vai trò:** lớp dưới cùng của kiến trúc. Mọi module import kiểu dữ liệu từ đây. File chỉ dùng thư
  viện chuẩn (`dataclasses`, `typing`, `collections.abc`).
- **Alias kiểu** (dòng 9–14): `Cell = tuple[int, int]` là (hàng, cột). `Algo`, `Method`, `Status`,
  `Outcome`, `ActivityKind` là các `Literal` liệt kê đúng từ vựng của luật R8, ví dụ
  `Status = Literal["solved", "infeasible", "timeout"]`.

**Nhóm dữ liệu đầu vào** (dùng ngay ở MS00):

| Kiểu | Trường | Ghi chú |
|---|---|---|
| `Robot` | `id`, `available: frozenset[int]`, `B_max`, `b0` | `B_max`, `b0` là `None` khi không có pin |
| `Task` | `id`, `pickup`, `eligible: frozenset[str]`, `window: (e_t, l_t)`, `after: tuple[str, ...]` | slot đánh số từ 1; window gồm cả hai đầu |
| `Station` | `id`, `cell`, `active = True` | |
| `EnergyConfig` | `enabled`, `rho = 1`, `mu = 0`, `refill = False`, `stations` | |
| `Instance` | `name`, `grid`, `terrain`, `cost`, `depot`, `slots`, `robots`, `tasks`, `energy` | `energy` là `None` khi không có pin |

**Phương thức của `Instance`** (dòng 72–123). Cột cuối là giá trị trên demo `assignment_energy.json`:

| Thành viên | Trả về | Trên demo |
|---|---|---|
| `m` | số slot | 3 |
| `slot_start(j)` | T_j = L_1 + … + L_{j−1}; `ValueError` nếu j ngoài [1, m] | 0, 16, 28 |
| `slot_end(j)` | T_j + L_j | 16, 28, 44 |
| `robot(id)`, `task(id)` | robot / task có id đó; `KeyError` tiếng Việt nếu không có | `task("C").eligible` là `{"R2"}` |
| `energy_enabled` | `energy is not None and energy.enabled` | True |
| `active_stations()` | các trạm đang bật; không phụ thuộc `enabled` | `(K,)` |
| `point_cell(id)` | ô của `"depot"`, của một task (ô lấy hàng) hoặc của một trạm | `"depot"` → (3, 4), `"L"` → (3, 2) |

**Nhóm kết quả** (định nghĩa sẵn để các module sau dùng chung một hợp đồng):

| Kiểu | Module tạo ra | Milestone |
|---|---|---|
| `SearchResult`, `Leg`, `LegTable` | `search.py` | MS01 |
| `CSP`, `SolveResult`, `Var`, `BinaryConstraint`, `GlobalCheck` | `scheduling.py`, `csp.py` | MS02, MS03 |
| `TimetableRow`, `Route`, `Diagnosis`, `DIAGNOSIS_CODES`, `Plan` | `planner.py` | MS03, MS09 |
| `Activity` | `battery.py` | MS06 |
| `EnergySearchResult` | `search_energy.py` | MS07 |

**Chi tiết dễ bị hỏi:**

- Mọi dataclass đều `frozen=True`, trừ `CSP`. Đối tượng bất biến thì chia sẻ an toàn giữa các module,
  và mọi thay đổi phải tạo đối tượng mới bằng `dataclasses.replace`. Nhờ vậy các bước demo "sửa bản đồ
  rồi giải lại" không làm hỏng instance gốc.
- Các tập dùng `frozenset`, các dãy dùng `tuple`, để đối tượng hash được (dùng làm khoá dict, khoá cache).
- `terrain`, `cost` khai báo `field(hash=False)`: hai trường này là dict, không hash được. Dataclass
  frozen tự sinh `__hash__` từ các trường; loại hai trường này ra thì `hash(instance)` vẫn chạy, còn
  phép so sánh `==` vẫn so cả hai.
- `CSP` không frozen vì là sản phẩm trung gian chứa list, dict và hàm ràng buộc. Theo quy ước, bộ giải
  chỉ đọc, không sửa nó.
- `Leg.found` là property tính từ `time`, không lưu riêng. Chặng không tới được là
  `Leg(None, None, ())` (C6).
- `DIAGNOSIS_CODES` có 8 mã: 2 mã cho Base (`task_domain_empty`, `pairwise_conflict`), 5 mã cho 5 bước
  chẩn đoán có pin, và `inconclusive` khi một lần giải bị hết giờ.

### 4.3 `warehouse/instance_io.py`

- **Vai trò:** cửa vào duy nhất của dữ liệu. UI, thí nghiệm và test đều nạp instance qua module này, nên
  phía sau không module nào phải tự kiểm tra dữ liệu thô.

**API public:**

| Tên | Làm gì |
|---|---|
| `load(path)` | đọc file UTF-8 rồi gọi `loads` |
| `loads(text)` | `json.loads`; JSON hỏng thì ném `InstanceError` |
| `from_dict(data)` | điền mặc định, kiểm tra, trả `Instance`; có lỗi thì ném `InstanceError` liệt kê mọi lỗi, mỗi lỗi một dòng |
| `validate(data)` | như `from_dict` nhưng trả danh sách lỗi (rỗng nếu hợp lệ) thay vì ném lỗi |
| `to_dict(instance)` | dict dạng chuẩn: ghi rõ mọi giá trị mặc định, `available` và `eligible` sắp xếp, bỏ `energy` khi là `None` |
| `dumps(instance)` | chuỗi JSON một dòng, khoá sắp xếp; dùng làm khoá cache ở UI (MS04) |
| `save(instance, path)` | ghi JSON thụt lề 2 dấu cách, giữ nguyên tiếng Việt, kết thúc bằng dòng mới |
| `InstanceError` | lớp con của `ValueError` |
| `DEFAULT_TERRAIN`, `DEFAULT_COST` | `{"#": "shelf", ".": "normal", "~": "slow"}` và `{"normal": 1, "slow": 5}` |

**Cách kiểm tra.** Hàm nội bộ `_parse_and_validate` (dòng 63) đi qua 9 bước theo thứ tự. Mỗi lỗi được
thêm vào một danh sách thay vì dừng ở lỗi đầu tiên:

| Bước | Dòng | Kiểm tra gì |
|---|---|---|
| 1. name | 70 | là chuỗi; mặc định `""` |
| 2. terrain, cost | 78 | mỗi ký tự ánh xạ sang shelf, normal hoặc slow; chi phí là số nguyên ≥ 1; loại ô đi được nào cũng phải có chi phí |
| 3. grid | 122 | danh sách chuỗi khác rỗng, các hàng dài bằng nhau, mọi ký tự có trong `terrain` |
| 4. depot | 156 | bắt buộc có; là ô hợp lệ (xem `_check_cell`) |
| 5. slots | 163 | danh sách khác rỗng các số nguyên ≥ 1; m = số slot |
| 6. energy | 176 | là dict; `enabled`, `refill` là bool; `rho` nguyên ≥ 1 (mặc định 1), `mu` nguyên ≥ 0 (mặc định 0), kiểm cả khi tắt pin |
| 7. robots | 229 | id là chuỗi, không trùng; `available ⊆ [1, m]`, mặc định mọi slot; khi bật pin: `B_max` nguyên ≥ 1, `b0` nguyên, μ ≤ b0 ≤ B_max |
| 8. stations | 328 | id không trùng và khác `"depot"`; ô hợp lệ và không trùng depot; `active` là bool |
| 9. tasks | 374 | lượt 1 gom id (không trùng, khác `"depot"`, khác id trạm); lượt 2 kiểm `pickup`, `eligible` (mặc định mọi robot; khác rỗng; robot phải tồn tại), `window` (mặc định [1, m]; 1 ≤ e_t ≤ l_t ≤ m), `after` (task phải tồn tại, không tự tham chiếu) |

Không có lỗi thì dựng `Instance`, đổi list thành `tuple` hoặc `frozenset` theo kiểu của model.

Hai hàm phụ:

- `_check_cell` (dòng 26): toạ độ phải là list hoặc tuple đúng 2 số nguyên, nằm trong lưới, và ô đó có
  loại `normal`.
- `_is_int` (dòng 21): số nguyên nhưng **không** phải bool. Trong Python `isinstance(True, int)` là
  True, nên nếu không loại riêng thì `true` trong JSON sẽ được hiểu là số 1.

**Độ phức tạp:** tuyến tính theo kích thước dữ liệu. Mỗi ô lưới, mỗi robot, task, trạm và mỗi phần tử
danh sách được xét một lần; tra id dùng `set` nên mỗi lần tra là O(1).

**Chi tiết dễ bị hỏi:**

- Bước 6 (energy) chạy trước robot và trạm, vì kiểm tra pin của robot cần biết `enabled` và `mu`.
- Task được duyệt 2 lượt vì `after` có thể nhắc tới task khai báo phía sau trong file.
- Id của depot, task và trạm phải khác nhau (C10) vì cả ba là "điểm" trên bản đồ: chúng là khoá của
  bảng chặng (`("depot", "A")`, `("K", "B")`, …) và của `point_cell`. Trùng tên thì một khoá chỉ hai
  chỗ. Robot không phải điểm nên có không gian tên riêng.
- Chu trình `after` (A sau B, B sau A) cố ý không bị loader chặn. Đó là dữ liệu đúng cú pháp nhưng vô
  nghiệm; CSP ở MS03 sẽ chứng minh vô nghiệm.
- Với `enabled: false`, loader vẫn giữ `EnergyConfig` (không mất danh sách trạm) và bỏ qua `B_max`,
  `b0` theo §14.1. `rho`, `mu` và các trạm vẫn bị kiểm.
- Dict đầu vào không bị sửa. `terrain`, `cost` mặc định được chép ra (`dict(DEFAULT_TERRAIN)`), nên sửa
  một instance không làm hỏng hằng số của module.
- `dumps` khác `save`: `dumps` cho chuỗi chuẩn và ổn định (hai instance bằng nhau luôn cho cùng chuỗi)
  để làm khoá cache; `save` ghi file thụt lề cho người đọc. Cả hai giữ tiếng Việt
  (`ensure_ascii=False`).
- Round trip: `from_dict(to_dict(x)) == x` với mọi instance hợp lệ; test kiểm điều này trên cả 4 file.

### 4.4 Bốn file dữ liệu

| File | Bản đồ | Depot | Slot | Ghi chú |
|---|---|---|---|---|
| `assignment_energy.json` | 8×9 của §12.1 | (3, 4) | 16/12/16 | đúng nguyên văn JSON §14.1; B_max = b0 = 26; trạm K (1, 4) bật, L (3, 2) tắt |
| `assignment_instance.json` | như trên | (3, 4) | 16/12/16 | cùng lưới, depot, slot, task; robot không có pin; không có mục `energy` |
| `figure2_instance.json` | 5×5 của Figure 2 | (0, 0) | 16/12/16 | A (0, 4), B (2, 4), C (4, 0), D (4, 4); ràng buộc task như demo |
| `legacy_10x10.json` | 10×10 của code cũ | (9, 0) | 16/20 | A (2, 1), B (7, 4), C (9, 9), D (7, 5) |

Ràng buộc task ở 3 file đầu đúng ví dụ của đề: A phải làm ở Slot 1 (`window` [1, 1]); B làm sau A
(`after` ["A"]); chỉ R2 làm được C (`eligible` ["R2"]); D xong trước hết Slot 2 (`window` [1, 2]).

Bản đồ demo (§12.1) với vị trí các điểm. Trong JSON, lưới chỉ chứa `#`, `.`, `~`; các ký hiệu K, L, 0,
A–D được thay bằng `.` và khai báo riêng bằng toạ độ.

```text
        cột 0 1 2 3 4 5 6 7 8
hàng 0      # # # # # # # # #
hàng 1      # # # # K # # # #     K (1, 4)
hàng 2      # # # # . # # # #
hàng 3      # # L . 0 # # # #     L (3, 2), depot (3, 4)
hàng 4      # # # # . . . C .     C (4, 7)
hàng 5      . . . # ~ # . . B     B (5, 8); ~ là ô chậm, 5 phút
hàng 6      . . . # ~ # . . .
hàng 7      . . . . A . . . D     A (7, 4), D (7, 8)
```

Chuyển bản đồ cũ sang `legacy_10x10.json`: code cũ dùng (x, y) = (cột, hàng), nên mỗi toạ độ [x, y]
thành [hàng = y, cột = x]. Ví dụ depot [0, 9] thành [9, 0], A [1, 2] thành [2, 1]. Ký tự `s` (ô chậm)
thành `~`, ký tự `D` (depot) thành `.`. Ràng buộc `deadline_slot: "Slot 1"` của A thành
`window: [1, 1]`.

### 4.5 Test

- `tests/conftest.py`: hằng `REPO_ROOT`, `DATA_DIR` và 4 fixture `energy_instance`, `base_instance`,
  `figure2_instance`, `legacy_instance`. Prompt của các milestone sau dùng lại các tên này.
- `tests/test_models.py` (8 test): slot, tra cứu, trạm đang bật, `point_cell`, 14 kiểu frozen không gán
  lại được, `hash(instance)`, `Leg.found`, đủ 8 mã chẩn đoán.
- `tests/test_instance_io.py` (38 test): nạp 4 file; round trip, `save` rồi `load`, `dumps` ổn định
  (4 file); mặc định; `enabled: false`; chu trình `after` được chấp nhận; 25 kiểu đầu vào sai, mỗi kiểu
  một test; nhiều lỗi trong cùng một `InstanceError`; 4 test hồi quy của vòng sửa 1.
- `tests/test_architecture.py` (4 test): đọc mã nguồn bằng `ast` (cây cú pháp), không import module
  được quét, rồi kiểm:
  1. `warehouse/` chỉ import thư viện chuẩn (`sys.stdlib_module_names`) hoặc chính `warehouse`;
  2. không file nào (trừ `.venv/`, `legacy/`) import networkx, constraint, ortools, simpleai, igraph,
     pyswip, aima*, scipy.sparse.csgraph hay `legacy`;
  3. `warehouse/planner.py` (khi có) không import `search_energy`;
  4. `warehouse/` không import streamlit, pandas, matplotlib, numpy, `ui`, `experiments`.

## 5. Luồng dữ liệu và một lần chạy tay

Lần theo `load("data/assignment_energy.json")`:

1. `load` đọc file UTF-8, `loads` gọi `json.loads` và được một dict.
2. `from_dict` gọi `_parse_and_validate`:
   - Bước 2: file có sẵn `terrain` và `cost`, giống mặc định.
   - Bước 3: lưới 8 hàng, mỗi hàng 9 ký tự, chỉ gồm `#`, `.`, `~`. Hợp lệ.
   - Bước 4: depot (3, 4) nằm trong lưới, ký tự `.`, loại normal. Hợp lệ.
   - Bước 5: slots (16, 12, 16), nên m = 3.
   - Bước 6: `enabled` = true, `rho` = 1, `mu` = 0.
   - Bước 7: R1 và R2 có available {1, 2, 3} ⊆ [1, 3]; B_max = 26 ≥ 1; 0 ≤ b0 = 26 ≤ 26.
   - Bước 8: K (1, 4) và L (3, 2) đều là ô `.`, khác depot, id khác nhau.
   - Bước 9: id A, B, C, D không trùng nhau, khác K, L và `"depot"`; mọi ô lấy hàng là `.`;
     `eligible` ⊆ {R1, R2}; `window` nằm trong [1, 3]; B nhắc tới A, mà A tồn tại.
   - Không có lỗi, nên hàm dựng `Instance` với `slots = (16, 12, 16)`,
     `robots = (Robot("R1", frozenset({1, 2, 3}), 26, 26), Robot("R2", …))`, …
3. Lệnh acceptance in `3 28 ['K']`: `i.m` = 3; `i.slot_start(3)` = 16 + 12 = 28; `active_stations()`
   chỉ có K vì L đang tắt.

Khi dữ liệu sai, mọi lỗi được báo cùng lúc. Ví dụ đặt depot lên ô kệ (0, 0), cho Slot 1 dài 0 phút và
`window` của A là [3, 1] (lệnh ở mục 10):

```text
Ô depot tại (0, 0) thuộc loại 'shelf', bắt buộc phải là ô thường ('normal').
Độ dài slot 1 phải là số nguyên ≥ 1, nhận được 0.
Cửa sổ 'window' [3, 1] của task 'A' không hợp lệ (yêu cầu 1 ≤ e_t ≤ l_t ≤ 3).
```

Chuỗi `dumps` của demo Base bắt đầu như sau (khoá theo thứ tự chữ cái, không khoảng trắng):

```text
{"cost":{"normal":1,"slow":5},"depot":[3,4],"grid":["#########","####.####",…
```

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_slot_start_and_end_on_demo` | T = 0, 16, 28; kết thúc 16, 28, 44; `ValueError` với j = 0 và j = 4 | qua |
| `test_robot_and_task_lookup` | tra cứu đúng; `KeyError` khi không có | qua |
| `test_active_stations_and_energy_enabled` | demo pin cho (K,); demo Base cho (); tắt `enabled` vẫn cho (K,) | qua |
| `test_point_cell_lookup` | depot (3, 4), A (7, 4), K (1, 4), L (3, 2) | qua |
| `test_frozen_dataclasses_raise_frozen_error` | 14 kiểu frozen không gán lại được | qua |
| `test_instance_hashable`, `test_leg_found_property`, `test_diagnosis_codes_complete` | hash, `Leg.found`, 8 mã chẩn đoán | qua |
| `test_load_all_four_data_files` | 4 file nạp được; đúng tên, số slot, pin 26, K bật, L tắt | qua |
| `test_round_trip_and_canonical_dumps` (×4 file) | `from_dict(to_dict(x)) == x`; `save` rồi `load` cho lại đúng instance; `dumps` ổn định | qua |
| `test_defaults_applied_to_minimal_dict` | đủ 6 giá trị mặc định; dict đầu vào không bị sửa | qua |
| `test_energy_disabled_without_robot_battery_loads_fine` | `enabled: false`, robot không có pin vẫn nạp được | qua |
| `test_precedence_cycle_is_allowed_by_loader` | chu trình `after` không bị chặn | qua |
| 25 test `test_reject_*` | mỗi kiểu đầu vào sai bị từ chối với thông báo nhận ra được | qua |
| `test_multiple_errors_reported_together` | 4 lỗi nằm trong một `InstanceError` | qua |
| 4 test `..._when_energy_disabled` (vòng sửa 1) | khi tắt pin: `rho` 0, `mu` −1, `rho` "x" bị từ chối; `rho` 2, `mu` 1 được giữ | qua |
| 4 test kiến trúc | xem mục 4.5 | qua |

Kiểm chứng độc lập của kiến trúc sư (script riêng, không dùng code của dự án):

- `assignment_energy.json` bằng đúng JSON trong đặc tả §14.1 (so sánh hai dict).
- Dijkstra viết riêng trên 3 bản đồ cho round trip A/B/C/D = 16/12/8/16 (demo và Figure 2) và
  16/12/18/14 (legacy), khớp ARCHITECTURE §11.
- So 15 dataclass với ARCHITECTURE §4 bằng AST: khớp tên trường, thứ tự, giá trị mặc định, `frozen`.
- 43 kiểu đầu vào hỏng (sai kiểu, thiếu trường, lồng sai cấp): không ca nào làm crash; `validate` và
  `from_dict` luôn cùng kết luận.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| `eligible` mặc định là mọi robot | đặc tả không nêu; ARCHITECTURE §5.1 chọn | file JSON có thể bỏ `eligible` |
| Loader kiểm thêm μ ≤ b0 ≤ B_max, trạm không trên depot, id không trùng (C10) | §14.1 chỉ nêu ô phải là `.`; các lỗi kia nếu lọt qua sẽ gây lỗi khó hiểu ở bước sau | file sai bị chặn ngay khi nạp |
| Thêm `figure2_instance.json` (C15) | cần bản đồ nhỏ đúng Figure 2 của đề để kiểm BFS 4 bước, 12 phút | dùng ở MS01 |
| Khi có `energy` thì luôn kiểm ρ, μ, kể cả khi tắt pin (vòng sửa 1) | §14.1 chỉ cho bỏ qua `B_max`, `b0`; §4 định nghĩa ρ, μ không kèm điều kiện. Trước khi sửa, giá trị sai bị giữ nguyên hoặc âm thầm đổi thành 1 | ARCHITECTURE §5.1 và prompt MS00 đã cập nhật |
| Trạm luôn bị kiểm, kể cả khi tắt pin | trạm vẫn được giữ trong `EnergyConfig` nên phải hợp lệ | — |
| Ô hợp lệ là ô có loại `normal`, không bắt buộc đúng ký tự `.` | §14.1 cho phép tự khai báo `terrain` | ký tự tự định nghĩa ánh xạ sang normal vẫn đặt depot được |
| ruff bỏ qua `*.md` (prompt chỉ ghi `legacy`) | ruff 0.17 định dạng cả code trong Markdown, sẽ sửa tài liệu của kiến trúc sư (R10) | ruff chỉ xử lý file `.py`; prompt MS00 đã cập nhật |
| Import `Callable`, `Hashable`, `Mapping` từ `collections.abc` thay vì `typing` | luật UP035 của ruff | không đổi ngữ nghĩa |

## 8. Hạn chế và việc để lại cho sau

- Khi tắt pin, `B_max` và `b0` không được kiểm, đúng câu "bị bỏ qua" của §14.1: số nguyên được giữ
  nguyên kể cả số âm, giá trị không phải số nguyên bị đổi thành `None`. Hiện vô hại vì không hàm sửa
  nào bật lại pin. Nếu sau này thêm nút bật/tắt pin thì phải kiểm lại khi bật.
- Loader không chặn các trường hợp đặc tả không cấm: hai trạm chung một ô, ô lấy hàng trùng depot hoặc
  trùng ô trạm, phần tử lặp trong `after` (`["A", "A"]` được giữ nguyên), robot có `available` rỗng.
- `Instance.terrain`, `cost` là `dict` thường nằm trong dataclass frozen, nên về kỹ thuật vẫn sửa được
  tại chỗ. Quy ước: không sửa; mọi thay đổi đi qua các hàm `with_*` (MS03).
- Test kiến trúc chỉ bắt câu lệnh import viết trực tiếp. Nó không bắt `importlib.import_module(...)`,
  `__import__`, cũng không bắt import gián tiếp (planner → module X → search_energy).
- Hand-off ghi `test_load_all_four_data_files` là bằng chứng cho round trip 16/12/8/16, nhưng test đó
  chỉ nạp file. Số liệu đúng (đã kiểm bằng Dijkstra độc lập); test tìm đường thật có ở MS01.
- CI chưa chạy lần nào vì repo chưa có remote. Phiên bản action (`actions/checkout@v4`,
  `astral-sh/setup-uv@v6`) sẽ được nâng ở MS12 (prompt MS12 §4.6).
- Chưa có file `.python-version`, nên `uv` chọn bản Python ≥ 3.12 có trên máy (máy kiến trúc sư dùng
  3.12.16). MS12 sẽ thêm file này với giá trị `3.12`.

## 9. Dành cho người phụ trách (TV4)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Mỗi lệnh lấy một instance, đổi một chỗ trong bản dict rồi gọi `validate` (trả danh sách lỗi) hoặc
`from_dict`. Đoán kết quả trước khi chạy, rồi so với bảng đáp án ở cuối mục.

1. Đặt depot lên ô (0, 0):

   ```bash
   uv run python -c "from warehouse.instance_io import load, to_dict, validate; d = to_dict(load('data/assignment_instance.json')); d['depot'] = [0, 0]; print(validate(d))"
   ```

2. Đổi `window` của A thành [2, 4]:

   ```bash
   uv run python -c "from warehouse.instance_io import load, to_dict, validate; d = to_dict(load('data/assignment_instance.json')); d['tasks'][0]['window'] = [2, 4]; print(validate(d))"
   ```

3. Xoá `eligible` của C rồi xem C được giao cho những robot nào:

   ```bash
   uv run python -c "from warehouse.instance_io import load, to_dict, from_dict; d = to_dict(load('data/assignment_instance.json')); del d['tasks'][2]['eligible']; print(sorted(from_dict(d).task('C').eligible))"
   ```

4. Tính T_2 và thời điểm kết thúc Slot 2 của bản đồ 10×10:

   ```bash
   uv run python -c "from warehouse.instance_io import load; i = load('data/legacy_10x10.json'); print(i.slot_start(2), i.slot_end(2))"
   ```

5. Dời trạm L lên ô depot (3, 4):

   ```bash
   uv run python -c "from warehouse.instance_io import load, to_dict, validate; d = to_dict(load('data/assignment_energy.json')); d['energy']['stations'][1]['cell'] = [3, 4]; print(validate(d))"
   ```

6. Tắt pin và xoá `B_max` của mọi robot:

   ```bash
   uv run python -c "from warehouse.instance_io import load, to_dict, from_dict; d = to_dict(load('data/assignment_energy.json')); d['energy']['enabled'] = False; [r.pop('B_max') for r in d['robots']]; i = from_dict(d); print(i.energy_enabled, [s.id for s in i.active_stations()])"
   ```

7. Đổi id của task D thành `"K"`:

   ```bash
   uv run python -c "from warehouse.instance_io import load, to_dict, validate; d = to_dict(load('data/assignment_energy.json')); d['tasks'][3]['id'] = 'K'; print(validate(d))"
   ```

8. Cho độ dài Slot 1 là `True`:

   ```bash
   uv run python -c "from warehouse.instance_io import load, to_dict, validate; d = to_dict(load('data/assignment_instance.json')); d['slots'][0] = True; print(validate(d))"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | 1 lỗi: ô depot thuộc loại `shelf` | (0, 0) là `#` |
| 2 | 1 lỗi `window` [2, 4] | m = 3 nên l_t ≤ 3 |
| 3 | `['R1', 'R2']` | `eligible` mặc định là mọi robot |
| 4 | `16 36` | T_2 = 16; kết thúc 16 + 20 = 36 |
| 5 | 1 lỗi: trạm L trùng ô depot | luật C10 |
| 6 | `False ['K']` | tắt pin thì bỏ qua `B_max`; trạm vẫn được giữ |
| 7 | 1 lỗi: id task trùng id trạm K | depot, task, trạm dùng chung không gian tên |
| 8 | 1 lỗi: độ dài slot 1 nhận được `True` | `_is_int` loại bool |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Vì sao các kiểu dữ liệu đều là frozen dataclass?
  **Gợi ý:** Đối tượng bất biến thì dùng chung an toàn giữa các module và làm khoá cache được. Muốn
  thay đổi phải tạo đối tượng mới bằng `dataclasses.replace`, nên các bước demo "sửa bản đồ rồi giải
  lại" không làm hỏng instance gốc.
- **Hỏi:** Vì sao `terrain` và `cost` có `field(hash=False)`?
  **Gợi ý:** Chúng là dict, không hash được. Loại chúng khỏi hash thì `hash(instance)` vẫn chạy, còn
  `==` vẫn so sánh cả hai.
- **Hỏi:** Loader báo một lỗi hay nhiều lỗi?
  **Gợi ý:** Tất cả, trong một `InstanceError`, mỗi lỗi một dòng, để người dùng sửa file một lần. UI sẽ
  hiện cả danh sách.
- **Hỏi:** Vì sao `True` không được coi là số 1?
  **Gợi ý:** Trong Python `bool` là lớp con của `int`, nên `_is_int` phải loại riêng bool. Gặp `true` ở
  chỗ cần số là lỗi nhập liệu.
- **Hỏi:** Vì sao id của depot, task và trạm không được trùng nhau, còn id robot thì không bị ràng buộc
  với chúng?
  **Gợi ý:** Depot, task, trạm là các điểm trên bản đồ và là khoá của bảng chặng, ví dụ
  `("depot", "A")`, `("K", "B")`. Trùng tên thì một khoá chỉ hai chỗ khác nhau. Robot không phải điểm.
- **Hỏi:** Loader có phát hiện chu trình `after` không?
  **Gợi ý:** Không, có chủ đích. Chu trình đúng cú pháp nhưng vô nghiệm; CSP ở MS03 sẽ chứng minh vô
  nghiệm. Có test khẳng định loader chấp nhận nó.
- **Hỏi:** Không có mục `energy` khác gì `enabled: false`?
  **Gợi ý:** Không có mục `energy` thì `Instance.energy` là `None`. Với `enabled: false`, `EnergyConfig`
  vẫn được giữ (trạm, ρ, μ) nhưng bài toán chạy như Base, `B_max` và `b0` bị bỏ qua. Cả hai trường hợp
  `energy_enabled` đều là False.
- **Hỏi:** `dumps` và `save` khác nhau thế nào?
  **Gợi ý:** `dumps` cho chuỗi chuẩn, ổn định (khoá và danh sách sắp xếp, không khoảng trắng) để làm
  khoá cache. `save` ghi file thụt lề cho người đọc.
- **Hỏi:** Toạ độ là (hàng, cột) hay (x, y)? File 10×10 cũ được chuyển thế nào?
  **Gợi ý:** (hàng, cột), hàng 0 ở trên cùng (§14.1). Code cũ dùng (x, y) = (cột, hàng), nên đổi chỗ
  hai số: depot [0, 9] thành [9, 0].
- **Hỏi:** Test kiến trúc để làm gì?
  **Gợi ý:** Đề bắt tự cài thuật toán. Test đọc cây cú pháp của mọi file và đánh trượt nếu có import
  thư viện tìm đường hay CSP có sẵn, hoặc nếu lõi import thư viện ngoài. Nó chạy mỗi lần chạy `pytest`,
  không phụ thuộc người review.
- **Hỏi:** Độ phức tạp của loader là bao nhiêu?
  **Gợi ý:** Tuyến tính theo kích thước dữ liệu: mỗi ô lưới và mỗi phần tử được xét một lần, tra id
  bằng `set`.

## 10. Cách chạy lại và demo

```bash
uv sync
```

```bash
uv run pytest tests/test_models.py tests/test_instance_io.py tests/test_architecture.py
```

Lệnh acceptance, kết quả mong đợi `3 28 ['K']`:

```bash
uv run python -c "from warehouse.instance_io import load; i = load('data/assignment_energy.json'); print(i.m, i.slot_start(3), [s.id for s in i.active_stations()])"
```

Demo báo nhiều lỗi cùng lúc (in 3 dòng như ở mục 5):

```bash
uv run python -c "from warehouse.instance_io import load, to_dict, validate; d = to_dict(load('data/assignment_instance.json')); d['depot'] = [0, 0]; d['slots'][0] = 0; d['tasks'][0]['window'] = [3, 1]; print('\n'.join(validate(d)))"
```
