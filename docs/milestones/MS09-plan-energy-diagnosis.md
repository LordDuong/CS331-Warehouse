# MS09 — Lập lịch có pin, thời gian biểu có sạc, chẩn đoán 5 bước, bộ kiểm lịch độc lập: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV4 học sâu phần này, TV3 học phần chẩn đoán; cả nhóm đọc để biết lịch có pin được
> trình bày và giải thích ra sao.
> Commit: tag `ms09` · Prompt:
> [`MS09-plan-energy-diagnosis.md`](../antigravity/prompts/MS09-plan-energy-diagnosis.md) ·
> Hand-off: [`MS09-handoff.md`](MS09-handoff.md)

## 1. Tóm tắt

- `warehouse/planner.py` có thêm phần "Base + pin":
  - `plan_energy` biến lời giải CSP thành thời gian biểu. Mỗi (robot, slot) có đúng một dòng, ghi số
    phút sạc, pin đầu và cuối slot, kèm lộ trình từng ô và vị trí sạc trên lộ trình;
  - `diagnose_detail` / `diagnose` giải thích vì sao vô nghiệm theo 5 bước nới lỏng của đặc tả §9;
  - `mode_table`, `activity_segments` phục vụ bảng chế độ và biểu đồ Gantt của tab 2 (MS10);
  - 5 hàm sửa instance cho pin và trạm, đều thuần và kiểm lại bằng loader.
- `warehouse/demo.py` có thêm `energy_default`, 7 bước demo tab 2 (`ENERGY_STEPS`) và 5 mốc kiểm tra
  (`ENERGY_CHECKPOINTS`) cho test và Exp 3+.
- `tests/schedule_validator.py` là bộ kiểm lịch độc lập. Nó đi lại từng ô của lộ trình để kiểm thời
  gian, pin, trạm sạc, cho cả lịch Base lẫn lịch có pin.
- 7 bước demo ra đúng trạng thái và đúng mã chẩn đoán với cả 3 phương pháp CSP.
- Không có vòng sửa. Thêm 64 test nhanh; tổng cộng 393.

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 52 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 393 passed, 3 deselected (khoảng 25 giây) |
| `uv run pytest -m slow` | 3 passed (khoảng 2 giây) |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đặc tả §) | Hiện thực ở đâu | Bằng chứng (test) |
|---|---|---|
| §9, §14.3: `plan_energy`, thời gian biểu có sạc và pin | `plan_energy`, `_build_energy_route` | `test_step_2_exact_timetable_and_activity_segments`, `test_solved_demo_steps_pass_validator_all_methods` |
| C4: `Route(cells, charge_at)` | `_build_energy_route` | `test_validator_catches_charging_at_non_station_cell` và mọi test qua validator |
| C11: mỗi (robot, slot) một dòng, kể cả nghỉ | `plan_energy` | `validate_plan`, mục 1 |
| C12: `plan_energy` chỉ nhận `ucs`, `astar` | `plan_energy` | `test_plan_energy_validation_ucs_and_timeout` |
| §9: chẩn đoán 5 bước, không gọi `search_energy`; C3: `diagnose_detail` | `diagnose_detail`, `diagnose` | `test_all_five_diagnosis_steps_and_timeout`, `test_planner_does_not_import_search_energy` |
| §3, R9: Base là trường hợp riêng, ở mức kế hoạch | `plan_energy` | `test_base_equivalence_at_plan_level` |
| §12.2: 7 tình huống và các mốc ngưỡng | `ENERGY_STEPS`, `ENERGY_CHECKPOINTS` | `tests/test_demo_energy.py` |
| §15: bảng chế độ, Gantt có đoạn sạc, các nút sửa | `mode_table`, `activity_segments`, `with_*` | `test_mode_table_on_demo_and_unreachable`, `test_activity_segments_pre_and_zero_charge_omitted`, `test_battery_edit_helpers_are_pure_and_revalidated` |
| ARCHITECTURE §7: oracle kiểm lịch độc lập | `tests/schedule_validator.py` | `test_schedule_validator_is_independent`, `tests/test_schedule_validator.py` |
| Checklist §21: "pin không dưới μ ở mọi ô, mỗi trạm tối đa 1 robot mỗi slot" | `validate_plan`, mục 3–4 | mọi lịch giải được trong test |

## 3. Cây thư mục thay đổi

```text
~ warehouse/planner.py                 thêm phần pin (không sửa hàm Base nào)
~ warehouse/demo.py                    thêm energy_default, ENERGY_STEPS, ENERGY_CHECKPOINTS;
                                       DemoStep có thêm trường expect_no_stations
+ tests/schedule_validator.py          bộ kiểm lịch độc lập
+ tests/test_schedule_validator.py     10 test
+ tests/test_planner_energy.py         25 test
+ tests/test_demo_energy.py            28 test
~ tests/test_architecture.py           kiểm schedule_validator.py không import code đang được kiểm
+ docs/milestones/MS09-handoff.md
```

Kiến trúc sư thêm file này, cập nhật `docs/CODEBASE.md`, ARCHITECTURE §5.6–§5.7 và prompt MS10.

## 4. Giải thích từng file

### 4.1 `plan_energy(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10)`

1. Báo `ValueError` nếu `algo` không phải `ucs` hay `astar` (C12), hoặc instance chưa bật pin.
2. Dựng bảng chặng (đo giờ riêng vào `legs_time_ms`), dựng CSP có pin (MS08) và giải.
3. **Giải được:** duyệt slot tăng dần, trong mỗi slot duyệt robot theo thứ tự trong instance. Với mỗi
   (robot, slot):
   - hoạt động là task gán vào đó nếu có; không thì `charge(k)` nếu `Y = k`; không thì nghỉ;
   - pin đầu slot là pin cuối slot trước (slot 1 là `b0`; refill thì luôn là `B_max`);
   - áp `battery.transition` (MS06) để có thời lượng, số phút sạc `Δ` và pin cuối. CSP đã kiểm pin chính
     xác trên phép gán đủ (MS08, mục 4.4), nên bước này không bao giờ thất bại; code dùng `assert` để
     chắc chắn;
   - ghi một `TimetableRow` và một `Route`.

   | Hoạt động | `activity` | `mode` | `station` |
   |---|---|---|---|
   | direct / pre / post của task t | `"task"` | `direct` / `pre` / `post` | trạm hoặc `None` |
   | sạc ở trạm k | `"charge"` | `"none"` | k |
   | nghỉ | `"idle"` | `"none"` | `None` |

4. **Vô nghiệm:** `diagnosis = diagnose_detail(...)` (mục 4.3).
5. **Hết giờ:** `Diagnosis("inconclusive", None, (), …)`.

`stats` có các khoá như Base (`algo`, `method`, `calls`, `backtracks`, `time_ms`, `legs_time_ms`,
`n_variables`, `n_values`), thêm `n_x_vars` (số task) và `n_y_vars` (số robot × số slot).

### 4.2 Lộ trình và vị trí sạc (`_build_energy_route`)

Lộ trình được ghép từ đường đi của các chặng trong bảng chặng. `P(u, v)` là đường từ u tới v; khi ghép
thì bỏ ô đầu của chặng sau để không lặp ô nối. `charge_at` là chỉ số của ô trạm trong danh sách ô.

| Hoạt động | Ghép | `charge_at` |
|---|---|---|
| direct | `P(d,p) + P(p,d)` | `None` |
| pre | `P(d,k) + P(k,p) + P(p,d)` | `len(P(d,k)) − 1` (cuối chặng 1) |
| post | `P(d,p) + P(p,k) + P(k,d)` | `len(P(d,p)) + len(P(p,k)) − 2` (cuối chặng 2) |
| charge | `P(d,k) + P(k,d)` | `len(P(d,k)) − 1` |
| idle | rỗng | `None` |

Ví dụ ở demo: R1 sạc ở K trong Slot 2 có lộ trình `(3,4) → (2,4) → (1,4) → (2,4) → (3,4)` và
`charge_at = 2`, tức ô (1, 4) của K.

### 4.3 Chẩn đoán 5 bước (`diagnose_detail`)

Mỗi bước giải một bài toán **nới lỏng**, tức bỏ bớt một phần ràng buộc. Bước đầu tiên khớp là câu trả
lời:

| Bước | Kiểm tra | `code` | `tasks` |
|---|---|---|---|
| 1 | có task rỗng miền chỉ với U1–U2 (chưa xét pin) | `task_time_or_base` | mọi task như vậy |
| 2 | có task rỗng miền khi thêm U3 (pin ở cận trên) | `task_battery` | mọi task như vậy |
| 3 | CSP Base (bỏ hẳn pin) vô nghiệm | `base_infeasible` | `()` |
| 4 | CSP có pin bỏ C4 (`drop_station=True`) giải được | `station_shortage` | `()` |
| 5 | còn lại | `chain_battery`; `no_stations` = không có trạm nào bật | `()` |

- Hết giờ ở bước 3 hoặc 4 thì trả `inconclusive`.
- Chẩn đoán không gọi `search_energy` (đặc tả §9); `test_architecture.py` kiểm điều này.
- Khi không có trạm nào bật, C4 không sinh ràng buộc nào, nên bước 4 sẽ giải lại đúng CSP vừa vô
  nghiệm. Code bỏ qua bước 4 trong trường hợp này và đi thẳng tới bước 5. Kết quả không đổi, chỉ đỡ một
  lần giải.

**Vì sao bước 3 hợp lệ?** Một lịch có pin, nếu bỏ phần pin đi, có còn là lịch Base đúng không? Có, vì
chuyến `direct` là cách nhanh nhất để làm một task. Ghé thêm trạm (`pre`/`post`) chỉ làm chuyến dài
hơn, vì bảng chặng tính bằng UCS hoặc A* nên là đường ngắn nhất (bất đẳng thức tam giác). Vậy task nào
vừa slot với `pre`/`post` thì cũng vừa slot với `direct`. Nếu Base vô nghiệm thì bài có pin chắc chắn vô
nghiệm, và nguyên nhân không nằm ở pin. Đây là một lý do C12 chỉ cho `ucs`/`astar`.

**Câu chẩn đoán** (tiếng Việt, theo §9):

| Bước | Câu |
|---|---|
| 1 | "Bước 1 — Thiếu thời gian hoặc vi phạm ràng buộc Base của riêng task (A, D): …" |
| 2 | "Bước 2 — Task A, D cần nhiều pin hơn khả năng dù có sạc …" |
| 3 | "Bước 3 — Nguyên nhân thuộc Base …" |
| 4 | "Bước 4 — Thiếu trạm sạc …" |
| 5 | "Bước 5 — Thiếu pin theo chuỗi slot …", thêm "không có trạm sạc nào đang hoạt động" khi `no_stations` |

`diagnose(...)` trả đúng `diagnose_detail(...).message`.

### 4.4 `mode_table` và `activity_segments`

- `mode_table(instance, legs)`: mỗi task × mỗi hoạt động của `battery.task_activities` (direct, rồi
  pre/post qua từng trạm đang bật) cho một dòng gồm `task, mode, station, tau, E1, E2, fits_slots`:
  - `fits_slots` là các slot trong cửa sổ có `tau ≤ L_j`;
  - dòng `direct` có `E1 = None`, vì không có chặng tới trạm;
  - chế độ có chặng không tới được thì `tau`, `E1`, `E2` đều là `None` và `fits_slots = []`.
- `activity_segments(instance, legs, row)` tách một dòng thời gian biểu thành các đoạn `travel` /
  `charge` để vẽ Gantt:

  | Hoạt động | Các đoạn |
  |---|---|
  | direct | một đoạn đi |
  | pre | đi `T(d,k)`, sạc `Δ`, đi phần còn lại |
  | post | đi `T(d,p) + T(p,k)`, sạc `Δ`, đi `T(k,d)` |
  | charge | đi `T(d,k)`, sạc `Δ`, đi `T(k,d)` |
  | idle | không có đoạn nào |

  Đoạn sạc dài 0 phút được bỏ đi.

### 4.5 Hàm sửa instance cho pin

`with_battery`, `with_station_active`, `with_station_cell`, `with_refill`, `with_charge_params`. Cả năm
hàm:
- trả instance **mới**, không sửa instance cũ;
- kiểm lại toàn bộ luật của loader và báo `InstanceError` khi không hợp lệ.

`with_battery(B_max=…)` không kèm `b0` thì đặt luôn `b0 = B_max`, theo §12.2 ("b0 = B_max trừ khi ghi
khác"). Không truyền `robot_id` thì áp cho mọi robot.

### 4.6 `warehouse/demo.py`

`DemoStep` có thêm trường `expect_no_stations: bool = False`. Trường này có giá trị mặc định nên các bước
của tab 1 không đổi.

| Bước | Thay đổi so với mặc định (B = 26, K bật) | Kỳ vọng |
|---|---|---|
| `energy-1` | B = 30 | khả thi |
| `energy-2` | không đổi | khả thi |
| `energy-3` | B = 15 | vô nghiệm, bước 2, task A, D |
| `energy-4` | tắt K | vô nghiệm, bước 5, không có trạm |
| `energy-5` | tắt K, bật refill | khả thi |
| `energy-6a` | pin đầu R2 = 22 | vô nghiệm, bước 4 |
| `energy-6b` | như 6a, bật thêm L | khả thi |

Năm mốc trong `ENERGY_CHECKPOINTS`, đều với B = 26 trừ khi ghi khác (dùng cho test và Exp 3+, không thành
nút trên UI):

| Mốc | Thiết lập | Kỳ vọng |
|---|---|---|
| `no-station-27` | tắt K, B = 27 | vô nghiệm, bước 5 |
| `no-station-28` | tắt K, B = 28 | khả thi |
| `station-x1` | K ở (2, 4), cách depot 1 phút | khả thi |
| `station-x2` | K ở (1, 4) như mặc định, cách 2 phút | khả thi |
| `station-x3` | mở ô (0, 4), đặt K ở đó, cách 3 phút | vô nghiệm, bước 5 |

### 4.7 `tests/schedule_validator.py`: bộ kiểm lịch độc lập

`validate_plan(instance, plan)` trả danh sách lỗi tiếng Việt; danh sách rỗng nghĩa là lịch đúng.

- **Độc lập:** chỉ import `warehouse.models`, `warehouse.grid`, `warehouse.instance_io`. Không dùng
  `battery`, `scheduling_energy`, `planner`, nên không tin vào bất kỳ con số nào mà planner tính ra.
- Kiểm theo 5 nhóm:
  1. mỗi (robot, slot) đúng một dòng; mỗi task đúng một lần; robot được phép làm, sẵn sàng, đúng cửa
     sổ, đúng thứ tự;
  2. lộ trình đi từ depot về depot, mỗi bước sang ô kề và đi được; tổng `τ` của các ô đi vào cộng số phút
     sạc bằng `end − start`; không vượt cuối slot; có ghé ô lấy hàng (sau điểm sạc với `pre`, trước điểm
     sạc với `post`);
  3. lịch có pin: pin đầu slot khớp pin cuối slot trước (hoặc `b0`, hoặc `B_max` khi refill); đi từng ô,
     trừ `e(ô)`, tới `charge_at` thì cộng `min(B_max − b, ρ · charge_minutes)` (ô đó phải là trạm của
     dòng và trạm phải đang bật); pin không dưới μ sau mọi bước; pin cuối khớp `battery_end`;
  4. không hai robot dùng chung một trạm trong một slot;
  5. lịch Base: các trường pin là `None`, không sạc, không trạm, mọi task là `direct`.

## 5. Luồng dữ liệu và một lần chạy tay

```text
Instance (có pin) → build_leg_table (ucs/astar) → build_energy_csp → solve
  ├─ solved     → mỗi (r, j): hoạt động → transition (pin, Δ) → TimetableRow + Route
  ├─ infeasible → diagnose_detail: U1–U2 → U3 → Base → bỏ C4 → chuỗi pin
  └─ timeout    → inconclusive
Plan → (MS10) bảng, bản đồ, Gantt có đoạn sạc, biểu đồ pin;  validate_plan kiểm mọi lịch trong test
```

### Bước 2 của demo (B = 26, K bật), tính tay

Slot dài 16, 12, 16 phút, bắt đầu ở phút 0, 16, 28.

| Slot | Robot | Hoạt động | Phút | Sạc | Pin |
|---:|---|---|---|---:|---|
| 1 | R1 | A (direct) | 0–16 | 0 | 26 → 10 |
| 1 | R2 | D (direct) | 0–16 | 0 | 26 → 10 |
| 2 | R1 | sạc ở K | 16–28 | 8 | 10 → 14 |
| 2 | R2 | C (direct) | 16–24 | 0 | 10 → 2 |
| 3 | R1 | B (direct) | 28–40 | 0 | 14 → 2 |
| 3 | R2 | nghỉ | 28–28 | 0 | 2 → 2 |

**Vì sao B không nằm ở Slot 2?** Sau Slot 1 cả hai robot còn 10 pin, mà B đi thẳng tốn 12. Ghé K
(`pre`/`post`) thì mất 16 phút, quá Slot 2 (12 phút). Vì vậy robot làm B phải dùng cả Slot 2 để sạc.

**Dòng sạc của R1** (công thức `F_a` của MS06, ρ = 1):
1. đi depot → K tốn 2: `10 − 2 = 8`;
2. số phút sạc `Δ = min(⌈(26 − 8)/1⌉, 12 − 4) = 8`, pin lên `min(26, 8 + 8) = 16`;
3. đi K → depot tốn 2: còn 14;
4. thời lượng `2 + 8 + 2 = 12` phút, kết thúc ở phút 28.

`activity_segments` của dòng này là: đi [16, 18], sạc [18, 26], đi [26, 28].

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_solved_demo_steps_pass_validator_all_methods` | bước 1, 2, 5, 6b × 3 phương pháp qua validator; có `n_x_vars`, `n_y_vars` | qua |
| `test_v1_regression_plan_energy_passes_validator` | instance hồi quy v1 (MS06, MS08) giải được, qua validator | qua |
| `test_50_small_energy_instances_solved_plans_pass_validator` | 50 seed của `small_energy_instance` | qua |
| `test_step_2_exact_timetable_and_activity_segments` | bảng ở mục 5 và các đoạn Gantt, 3 phương pháp | qua |
| `test_activity_segments_pre_and_zero_charge_omitted` | `pre`, `post`, đoạn sạc 0 phút bị bỏ | qua |
| `test_base_equivalence_at_plan_level` | pin 10⁶, không trạm: cùng kết quả với `plan_base` trên demo, Figure 2, bản đồ cũ | qua |
| `test_plan_energy_validation_ucs_and_timeout` | `bfs` và instance tắt pin bị từ chối; `time_limit_s=0` cho `timeout` + `inconclusive` | qua |
| `test_mode_table_on_demo_and_unreachable` | các dòng của bảng chế độ (bài tập 3); chặng không tới được | qua |
| `test_all_five_diagnosis_steps_and_timeout` | đủ 5 bước (bước 1: Slot 1 = 15; bước 3: 1 robot, 1 slot, 2 task; bước 5 cả có và không có trạm) và hết giờ | qua |
| `test_battery_edit_helpers_are_pure_and_revalidated` | không sửa đầu vào; giá trị sai bị loader từ chối | qua |
| `tests/test_schedule_validator.py` (10 test) | lịch đúng qua; mỗi kiểu phá đều bị bắt: pin cuối sai, pin không liên tục, đi qua kệ, hai robot một trạm, thiếu task, sai thứ tự, sạc ngoài trạm, trạm tắt, pin dưới μ, sai thứ tự `pre`/`post`, lịch Base có trường pin | qua |
| `tests/test_demo_energy.py` (28 test) | 7 bước × 3 phương pháp; 5 mốc; `diagnose() == diagnose_detail().message` | qua |

**Kiến trúc sư kiểm độc lập** (không dùng `battery`, `scheduling_energy`, `brute_force.py` của repo):

| Việc | Kết quả |
|---|---|
| Bộ vét cạn riêng (thử mọi số phút sạc). Chạy trên 300 `small_energy_instance` và 500 instance tự sinh (có refill, trạm tắt, robot nghỉ, μ tới 2, ρ tới 3, 1–3 slot); mỗi instance chạy `plan_energy` với 2 thuật toán × 3 phương pháp | 4.800 lượt: 0 lệch trạng thái, 0 hết giờ |
| Tự tính mã chẩn đoán kỳ vọng (dùng vét cạn cho Base và cho bản bỏ C4) | 3.684 lượt vô nghiệm: khớp cả mã, task và `no_stations`. Phân bố mã: `task_time_or_base` 1.812, `chain_battery` 696, `task_battery` 624, `base_infeasible` 534, `station_shortage` 18 |
| 1.116 lịch giải được kiểm bằng validator của repo và bằng bộ phát lại từng ô của kiến trúc sư | 0 lỗi |
| Phá lịch đúng theo 10 kiểu để thử validator | bắt được mọi lỗi thật (bảng dưới) |
| 200 `base_instance`: lịch `plan_base` qua validator; bản có pin 10⁶, không trạm cho cùng trạng thái và cùng thời gian biểu | 0 lệch |

| Kiểu phá | Bị bắt / thử | Ghi chú |
|---|---|---|
| pin cuối + 1 | 779 / 779 | |
| pin đầu slot sau − 1 | 440 / 440 | |
| dời `charge_at` một ô | 122 / 122 | |
| bỏ `charge_at` | 61 / 61 | |
| đổi sang trạm khác | 40 / 40 | |
| bớt 1 phút sạc | 61 / 61 | |
| đổi `pre`/`post` thành `direct` | 57 / 57 | |
| task thành nghỉ | 322 / 322 | |
| đổi `pre` ↔ `post` | 54 / 57 | 3 ca lọt: ô lấy hàng nằm trên đường cả trước lẫn sau trạm, nên lịch vẫn đúng |
| đảo ngược lộ trình | 26 / 322 | chuyến đi-về thẳng đảo ngược vẫn là chuyến hợp lệ; các ca có trạm thì bị bắt |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| `DemoStep` thêm `expect_no_stations: bool = False` | test cần so cả `no_stations`; giá trị mặc định giữ nguyên tab 1 | ARCHITECTURE §5.7 đã cập nhật |
| Bỏ qua bước 4 khi không có trạm nào bật | khi đó bỏ C4 không đổi CSP | kết quả như nhau, bớt một lần giải |
| Số phút sạc là `Δ` tối đa theo `transition` | Tính chất 2 (MS06): sạc tối đa không bao giờ thua | thời gian biểu có thể sạc nhiều hơn mức cần (bài tập 4) |
| `time_limit_s` áp cho **từng** lần giải | đơn giản, giống Base | một lần `plan_energy` vô nghiệm có thể giải tới 3 lần (lịch chính, bước 3, bước 4) |
| Instance hồi quy v1 ra `pre(t, k)` | `pre` và `post` cùng chi phí; `pre` đứng trước trong miền | đúng, qua validator |

Không có sai khác nào với đặc tả.

## 8. Hạn chế và việc để lại cho sau

- Chẩn đoán chỉ nêu **bước đầu tiên** khớp, không liệt kê mọi nguyên nhân. Ví dụ, một instance vừa
  thiếu trạm vừa có task không vừa slot chỉ được báo ở bước 1.
- `station_shortage` hiếm trên instance ngẫu nhiên (18 / 3.684 lượt). Demo 6a là ví dụ chính để trình bày.
- Lịch trả về là lời giải **đầu tiên** bộ giải tìm được, không tối ưu theo tiêu chí nào (ít sạc nhất, xong
  sớm nhất…). Đề bài không yêu cầu hàm mục tiêu.
- Validator chấp nhận nhãn `pre`/`post` đổi chỗ khi ô lấy hàng nằm cả trước lẫn sau trạm (mục 6). Lịch
  vẫn đúng về vật lý nên không phải lỗi.
- Giao diện của phần này làm ở MS10, thí nghiệm ở MS11.

## 9. Dành cho người phụ trách (TV4, TV3)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

1. In thời gian biểu của demo và lộ trình sạc của R1 ở Slot 2. Đoán trước `charge_at`.

   ```bash
   uv run python -c "
   from warehouse.demo import energy_default
   from warehouse.planner import plan_energy
   p = plan_energy(energy_default())
   for r in p.timetable:
       print(r.slot, r.robot, r.activity, r.task_id, r.mode, r.station, f'{r.start}-{r.end}', r.charge_minutes, f'{r.battery_start}->{r.battery_end}')
   rt = p.routes[('R1', 2)]; print(rt.cells, rt.charge_at)"
   ```

2. Bảy bước demo dừng ở bước chẩn đoán nào?

   ```bash
   uv run python -c "
   from warehouse.demo import ENERGY_STEPS, energy_default
   from warehouse.planner import plan_energy
   for s in ENERGY_STEPS:
       d = plan_energy(s.apply(energy_default())).diagnosis
       print(s.id, '-' if d is None else (d.step, d.code, d.tasks, d.no_stations))"
   ```

3. Bảng chế độ của demo: chế độ nào của A, B vừa slot nào?

   ```bash
   uv run python -c "
   from warehouse.demo import energy_default
   from warehouse.planner import mode_table
   from warehouse.search import build_leg_table
   i = energy_default()
   for row in mode_table(i, build_leg_table(i, 'astar')):
       print(row)"
   ```

4. Tăng tốc độ sạc lên ρ = 2. R1 vẫn sạc 8 phút không? Pin sau khi sạc là bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.demo import energy_default
   from warehouse.planner import plan_energy, with_charge_params
   p = plan_energy(with_charge_params(energy_default(), rho=2))
   for r in p.timetable:
       print(r.slot, r.robot, r.activity, r.task_id, r.mode, r.station, f'{r.start}-{r.end}', r.charge_minutes, f'{r.battery_start}->{r.battery_end}')"
   ```

5. Slot 1 = 15 và B = 15 đều làm A, D không làm được. Chẩn đoán phân biệt hai trường hợp ra sao?

   ```bash
   uv run python -c "
   from warehouse.demo import energy_default
   from warehouse.planner import plan_energy, with_battery, with_slot_length
   for name, inst in (('Slot 1 = 15', with_slot_length(energy_default(), 1, 15)), ('B_max = 15', with_battery(energy_default(), B_max=15))):
       d = plan_energy(inst).diagnosis; print(name, d.step, d.code, d.tasks); print('  ', d.message)"
   ```

6. Tắt K, quét B từ 24 tới 30. Ngưỡng khả thi là bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.demo import energy_default
   from warehouse.planner import plan_energy, with_battery, with_station_active
   for B in range(24, 31):
       p = plan_energy(with_battery(with_station_active(energy_default(), 'K', False), B_max=B))
       print(B, p.status, p.diagnosis.code if p.diagnosis else '-')"
   ```

7. Sửa pin cuối của dòng sạc thành 15 rồi đưa cho validator. Nó báo những lỗi nào?

   ```bash
   uv run python -c "
   import sys; sys.path.insert(0, '.')
   from dataclasses import replace
   from tests.schedule_validator import validate_plan
   from warehouse.demo import energy_default
   from warehouse.planner import plan_energy
   i = energy_default(); p = plan_energy(i)
   print(validate_plan(i, p))
   rows = list(p.timetable); rows[2] = replace(rows[2], battery_end=15)
   for e in validate_plan(i, replace(p, timetable=tuple(rows))): print(e)"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | bảng ở mục 5; lộ trình `((3, 4), (2, 4), (1, 4), (2, 4), (3, 4))`, `charge_at = 2` | chặng depot → K có 3 ô, nên K ở chỉ số 2 |
| 2 | 1, 2, 5, 6b: `-`; 3: `(2, 'task_battery', ('A', 'D'), False)`; 4: `(5, 'chain_battery', (), True)`; 6a: `(4, 'station_shortage', (), False)` | mục 4.3; bước 4 chỉ có một trạm nên tranh trạm; tắt K thì không có trạm nào |
| 3 | A: `direct` τ 16 vừa [1]; `pre`/`post` τ 20 không vừa slot nào. B: `direct` τ 12 vừa [1, 2, 3]; `pre`/`post` τ 16 vừa [1, 3]. C: mọi chế độ vừa [1, 2, 3]; D như A | Slot 2 dài 12 < 16; dòng `direct` có `E1 = None` |
| 4 | vẫn 8 phút; pin 10 → 22; B ở Slot 3 còn 10 | `Δ = min(⌈(26 − 8)/2⌉, 12 − 4) = min(9, 8) = 8`, nên pin lên 8 + 16 = 24 rồi về depot còn 22. Sạc tối đa nên dư pin (mục 7) |
| 5 | Slot 1 = 15: bước 1 `task_time_or_base`; B = 15: bước 2 `task_battery`; cả hai đều A, D | thiếu thời gian thì miền đã rỗng ở U2; thiếu pin thì chỉ rỗng ở U3 |
| 6 | 24–27: vô nghiệm `chain_battery`; 28–30: khả thi | A và D đều chỉ làm được ở Slot 1 nên mỗi robot làm một. C chỉ R2 làm được. Nếu R1 làm B: R1 cần 16 + 12 = 28. Nếu R2 làm cả B và C: R2 cần 16 + 8 + 12 = 36. Nên ngưỡng là 28 |
| 7 | `[]` cho lịch gốc; lịch bị sửa có 2 lỗi: pin cuối của (R1, slot 2) ghi 15 nhưng đi lại ra 14, và pin đầu của (R1, slot 3) là 14 không khớp 15 | validator tự đi lại từng ô, không tin con số của planner |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Từ lời giải CSP ra thời gian biểu thế nào?
  **Gợi ý:** Lời giải cho biết mỗi (robot, slot) làm gì. Planner đi lần lượt từng slot, áp hàm chuyển pin
  `F_a` để có số phút sạc và pin cuối, rồi ghép lộ trình từ đường đi của các chặng.
- **Hỏi:** Vì sao chẩn đoán đi theo thứ tự 5 bước như vậy?
  **Gợi ý:** Từ nguyên nhân rẻ và cụ thể tới đắt và chung. Bước 1–2 chỉ cần lọc miền, không phải tìm
  kiếm, và nêu được tên task. Bước 3–4 phải giải CSP. Bước 5 là phần còn lại: từng chuyến đều làm được
  nhưng pin không đủ cho cả chuỗi slot.
- **Hỏi:** "Nới lỏng" là gì, và tại sao bỏ ràng buộc mà vẫn kết luận được?
  **Gợi ý:** Bỏ bớt ràng buộc thì bài dễ hơn. Bài dễ hơn mà vẫn vô nghiệm thì nguyên nhân nằm ở phần còn
  lại (bước 3). Bỏ C4 mà giải được thì chính C4 gây vô nghiệm (bước 4).
- **Hỏi:** Chẩn đoán có dùng tìm đường có pin (`search_energy`) không?
  **Gợi ý:** Không. Tìm đường có pin trả lời câu hỏi khác: một robot đi từ A tới B với một mức pin. Chẩn
  đoán chỉ dùng bảng chặng và CSP. Test kiến trúc cấm `planner` import `search_energy`.
- **Hỏi:** Làm sao biết thời gian biểu đúng?
  **Gợi ý:** Bộ kiểm lịch độc lập đi lại từng ô: kiểm ô kề, kệ, thời gian, pin không dưới μ, sạc đúng
  trạm đang bật, mỗi trạm một robot mỗi slot. Nó không import code tính pin của planner. Kiến trúc sư
  còn so thêm 4.800 lượt với một bộ vét cạn khác, không lệch lần nào.
- **Hỏi:** Vì sao thời gian biểu đôi khi sạc nhiều hơn mức cần?
  **Gợi ý:** Mô hình luôn sạc tối đa có thể trong slot (Tính chất 2, MS06), vì sạc thêm không bao giờ làm
  hỏng các slot sau. Đề không yêu cầu tối ưu thời gian sạc.
- **Hỏi:** `charge_at` dùng để làm gì?
  **Gợi ý:** Nó chỉ ra robot dừng sạc ở ô nào trên lộ trình. Validator cần biết vị trí này để cộng pin
  đúng lúc; bản đồ ở MS10 đánh dấu ⚡ tại đó.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_planner_energy.py tests/test_schedule_validator.py tests/test_demo_energy.py
```

```bash
uv run python -c "
from warehouse.demo import ENERGY_STEPS, energy_default
from warehouse.planner import plan_energy
for s in ENERGY_STEPS:
    p = plan_energy(s.apply(energy_default()))
    print(s.id, p.status, p.diagnosis.code if p.diagnosis else '-', p.diagnosis.tasks if p.diagnosis else '')"
```

Milestone này chưa có giao diện. Tab 2 (MS10) sẽ có nút cho 7 bước demo, bảng thời gian biểu, Gantt có
đoạn sạc và biểu đồ pin.
