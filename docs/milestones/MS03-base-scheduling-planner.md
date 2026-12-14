# MS03 — CSP Base, plan_base, kịch bản demo 4 bước: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV2 học sâu `scheduling.py`; TV4 học sâu `planner.py` và `demo.py`; cả nhóm đọc để
> hiểu luồng.
> Commit: tag `ms03` · Prompt: [`MS03-base-scheduling-planner.md`](../antigravity/prompts/MS03-base-scheduling-planner.md) ·
> Hand-off: [`MS03-handoff.md`](MS03-handoff.md) · Vòng sửa: [`MS03-fix-1.md`](../antigravity/fixes/MS03-fix-1.md)

## 1. Tóm tắt

- `warehouse/scheduling.py` biến bài toán xếp lịch Base thành một CSP. Mỗi task là một biến, mỗi giá trị
  là một cặp (robot, slot). Ràng buộc một biến được lọc sẵn vào miền; hai ràng buộc hai biến là C1 (mỗi
  robot làm một task mỗi slot) và C2 (thứ tự trước sau).
- `warehouse/planner.py` (phần Base) nối mọi thứ lại:
  - `plan_base`: bảng chặng → CSP → giải → thời gian biểu và lộ trình, hoặc chẩn đoán khi vô nghiệm;
  - bảng đi-về và cột "slot khả thi" như bảng trong đề;
  - 4 hàm sửa instance, mỗi hàm trả về instance mới đã được kiểm tra lại.
- `warehouse/demo.py` mã hoá kịch bản demo trực tiếp 4 bước của đề thành 5 bước có kết quả kỳ vọng
  (bước 4 có hai biến thể). UI (MS04) và test dùng chung các bước này.
- 42 test mới, tổng cộng 204 test, kèm một bộ kiểm lịch độc lập `tests/base_checks.py`.
- Trong lúc lập plan, Antigravity hỏi hai câu (bước Slot 1 = 15 báo task nào; khoá cột đi-về tên gì).
  Kiến trúc sư sửa tài liệu và trả lời. Sau review có một vòng sửa câu chẩn đoán.

Trạng thái Definition of Done (sau vòng sửa 1):

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 22 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 204 passed (khoảng 0,4 giây) |
| Lệnh acceptance (mục 10) | `solved 5 0` và lịch ở mục 5 |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đề bài / đặc tả §, checklist §21) | Hiện thực ở đâu (file:hàm) | Bằng chứng (test) |
|---|---|---|
| Đặc tả B2, đề Module 2: mỗi task là một biến, giá trị là (robot, slot); ràng buộc slot, cửa sổ, robot đủ điều kiện và sẵn sàng, 1 task/robot/slot, thứ tự | `scheduling.build_base_csp` | `test_build_base_csp_demo_domains`, `test_build_base_csp_c1_only_between_overlapping_domains`, `test_build_base_csp_c2_links_a_to_b` |
| Đề, bảng "Feasible slots" của ví dụ: A [1], B [2, 3], C [1, 2, 3], D [1] | `planner.feasible_slots`, `round_trip_table` | `test_round_trip_table_demo` |
| Đặc tả B3, đề "Integration": thời gian đi-về do B1 tính, B2 chỉ dùng con số đó; đổi bản đồ thì tính lại | `plan_base` gọi `build_leg_table`; `build_base_csp` chỉ đọc `LegTable` | `test_durations_come_from_legs_not_hardcoded` |
| Đề "Worked demonstration": in được một thời gian biểu khả thi | `plan_base` | `test_plan_base_demo_solved_all_methods` + `assert_valid_base_plan` |
| Đặc tả B4, §15, đề "Live demonstration sequence": kịch bản 4 bước | `demo.BASE_STEPS` | `tests/test_demo_base.py` (20 test) |
| Đề: Slot 1 = 15 phút thì báo vô nghiệm vì A cần 16 phút | `explain_base_infeasibility` | `test_slot_1_15_infeasible_all_methods` |
| §9 "Trạng thái": solved, infeasible, timeout | `plan_base` | `test_plan_base_time_limit_zero_returns_timeout` |
| C3 (`Diagnosis`), C4 (`Route`), C11 (một dòng cho mỗi (robot, slot)), C12 (`plan_base` nhận cả 5 thuật toán), C14 (tên biến là id task) | `plan_base`, `build_base_csp` | `tests/base_checks.py`, `test_plan_base_with_bfs_is_infeasible_on_demo` |
| Checklist §21: instance demo cho một lịch khả thi; tab 1 chạy đủ 4 bước, kể cả Slot 1 = 15 | `plan_base`, `BASE_STEPS` (UI ở MS04) | các test trên |

## 3. Cây thư mục thay đổi

```text
+ warehouse/scheduling.py           CSP Base
+ warehouse/planner.py              phần Base: plan_base, chẩn đoán, bảng đi-về, hàm sửa instance
+ warehouse/demo.py                 phần Base: DemoStep, base_default, BASE_STEPS
~ tests/conftest.py                 thêm fixture base_legs
+ tests/base_checks.py              bộ kiểm lịch Base độc lập
+ tests/test_scheduling_base.py     8 test
+ tests/test_planner_base.py        14 test
+ tests/test_demo_base.py           20 test
+ docs/milestones/MS03-handoff.md   ghi chú bàn giao của Antigravity
```

Tài liệu kiến trúc sư sửa trong milestone này:
- `docs/ARCHITECTURE.md`: §5.6 (tên khoá `round_trip`), §11 (số liệu Slot 1 = 15 và bảng chặng BFS);
- prompt MS03 và MS04;
- thêm `docs/antigravity/fixes/MS03-fix-1.md`;
- file này và `docs/CODEBASE.md`.

## 4. Giải thích từng file

### 4.1 `warehouse/scheduling.py` (TV2)

**Vai trò.** Chuyển dữ liệu kho thành một `CSP` để `csp.solve` (MS02) giải. File không tự tìm đường:
mọi thời lượng đều đọc từ bảng chặng (`LegTable`) mà MS01 dựng ra (luật R2).

**Phát biểu CSP** (đặc tả B2, §14.3):

| Thành phần | Trong code |
|---|---|
| Biến | id các task, theo thứ tự trong instance (C14) |
| Giá trị | cặp `(robot_id, slot)`, xếp theo robot trước, slot tăng dần |
| U1 (lọc vào miền) | robot thuộc `eligible` của task và robot sẵn sàng ở slot đó |
| U2 (lọc vào miền) | `e_t ≤ slot ≤ l_t` và thời gian đi-về ≤ độ dài slot `L_j` |
| C1 (ràng buộc đôi) | hai task khác nhau không được lấy cùng một cặp (robot, slot); chỉ thêm giữa hai task có miền giao nhau |
| C2 (ràng buộc đôi) | với mỗi `u` trong `t.after`: slot của u nhỏ hơn hẳn slot của t |

**Hàm:**

| Hàm | Dòng | Làm gì |
|---|---|---|
| `round_trip(legs, task_id)` | 20 | `T(depot, t) + T(t, depot)` từ bảng chặng; một trong hai chặng không tới được thì trả `None` |
| `build_base_csp(instance, legs)` | 32 | dựng miền (dòng 41–63), C1 (dòng 67–78), C2 (dòng 80–83) |
| `_different_robot_slot`, `_strictly_earlier_slot` | 10, 15 | hàm ràng buộc C1 và C2 |

**CSP của demo** (bảng chặng A*): 4 biến; miền A 2 giá trị, B 6, C 3, D 2 (tổng 13); 7 ràng buộc đôi
gồm 6 ràng buộc C1 (mọi cặp task đều có miền giao nhau) và 1 ràng buộc C2 (A trước B).

| Task | Đi-về | Cửa sổ | Miền |
|---|---|---|---|
| A | 16 | [1, 1] | (R1, 1), (R2, 1) |
| B | 12 | [1, 3] | (R1, 1), (R1, 2), (R1, 3), (R2, 1), (R2, 2), (R2, 3) |
| C | 8 | [1, 3], chỉ R2 | (R2, 1), (R2, 2), (R2, 3) |
| D | 16 | [1, 2] | (R1, 1), (R2, 1); Slot 2 chỉ dài 12 phút nên bị loại |

Miền của B vẫn có slot 1: ràng buộc "B sau A" là ràng buộc hai biến (C2), không lọc vào miền. Bộ giải sẽ
loại slot 1 của B khi đã gán A.

**Chi tiết dễ bị hỏi:**

- **Vì sao lọc U1, U2 vào miền thay vì để thành ràng buộc?** Chúng chỉ dính một biến, nên lọc một lần lúc
  dựng là đủ và miền nhỏ hơn ngay từ đầu. Nếu một task hết giá trị, bộ giải thấy miền rỗng và trả vô
  nghiệm với `calls = 0` (C7). Chẩn đoán vì thế chỉ ra được task nào gây ra.
- **Vì sao C1 chỉ thêm giữa hai task có miền giao nhau?** Hai task không bao giờ tranh cùng một cặp
  (robot, slot) thì C1 giữa chúng luôn đúng. Bỏ đi thì CSP gọn hơn, và heuristic bậc (MRV phá hoà) phản
  ánh đúng xung đột thật.
- **Chiều của C2:** ràng buộc lưu là `(u, t, fn)` với `fn(giá trị của u, giá trị của t)` =
  `slot(u) < slot(t)`. Bộ giải MS02 tự đảo chiều khi cần.
- **Thời lượng lấy từ đâu?** Chỉ từ `LegTable`. Đặt thêm kệ ở (6, 6) thì chặng tới A dài ra, đi-về thành
  20 phút, miền của A thay đổi theo mà không phải sửa dòng code nào.

### 4.2 `warehouse/planner.py` — phần Base (TV4)

**`plan_base(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10)`** (dòng 184):

1. Dựng bảng chặng bằng `algo`, đo thời gian riêng (`stats["legs_time_ms"]`). Nhận cả 5 thuật toán
   (C12); với BFS, demo thành vô nghiệm vì A và D đi-về 24 phút (UI sẽ cảnh báo).
2. Dựng CSP bằng `build_base_csp`, giải bằng `solve(csp, method, time_limit_s)`.
3. Có lời giải:
   - thời gian biểu có đúng một dòng cho mỗi (slot, robot), xếp theo slot rồi theo thứ tự robot (C11);
   - dòng làm task: `activity="task"`, `mode="direct"`, `start = T_j`, `end = T_j + đi-về`, không sạc,
     pin để `None`;
   - dòng nghỉ: `activity="idle"`, `mode="none"`, `end = start`;
   - lộ trình (C4): `Route` = đường đi + đường về (bỏ ô depot trùng ở giữa); dòng nghỉ có `Route(())`.
4. Vô nghiệm: thời gian biểu rỗng, chẩn đoán bằng `explain_base_infeasibility`.
5. Hết giờ: chẩn đoán `inconclusive` với câu "Hết giới hạn thời gian (…); chưa kết luận …".
6. `stats` gồm `algo`, `method`, `calls`, `backtracks`, `time_ms`, `legs_time_ms`, `n_variables`,
   `n_values` (tổng kích thước các miền).

**`explain_base_infeasibility(instance, legs, csp)`** (dòng 124) trả về một `Diagnosis` (C3):

- Có task hết giá trị (miền rỗng): mã `task_domain_empty`, liệt kê **mọi** task như vậy theo thứ tự
  instance. Câu chẩn đoán gồm một dòng tiêu đề và mỗi task một dòng, với một trong ba lý do:
  không có đường đi; không có robot đủ điều kiện nào sẵn sàng trong cửa sổ; hoặc đi-về dài hơn mọi slot
  dùng được trong cửa sổ (slot dùng được là slot có ít nhất một robot đủ điều kiện sẵn sàng).
- Ngược lại: mã `pairwise_conflict`. Câu chẩn đoán nói rằng task nào cũng có ứng viên, nhưng C1 và C2
  không thể cùng thỏa.

Câu chẩn đoán của bước Slot 1 = 15:

```text
Không thể xếp lịch: có task không còn cặp (robot, slot) hợp lệ.
- Task A: cần 16 phút đi-về, dài hơn mọi slot dùng được trong cửa sổ [1, 1]: Slot 1 (15 phút).
- Task D: cần 16 phút đi-về, dài hơn mọi slot dùng được trong cửa sổ [1, 2]: Slot 1 (15 phút), Slot 2 (12 phút).
```

**`feasible_slots(instance, legs)`** (dòng 43) chỉ dùng để hiển thị, khớp cột "Feasible slots" trong
bảng của đề:

1. Với mỗi task: `fits` = các slot trong cửa sổ mà đi-về ≤ độ dài slot; khoảng ban đầu là
   [min fits, max fits].
2. Lan truyền thứ tự trước sau tới khi không đổi nữa: nếu t phải làm sau u thì cận dưới của t ≥ cận dưới
   của u + 1, và cận trên của u ≤ cận trên của t − 1. Khoảng rỗng được chuẩn hoá thành (m + 1, 0) nên
   vòng lặp luôn dừng, kể cả khi `after` có chu trình.
3. Trả `fits` ∩ khoảng cuối cùng.

Demo: A [1], B [2, 3], C [1, 2, 3], D [1]. Ví dụ lan truyền rõ hơn là bản đồ 10×10 cũ: D phải sau B, nên
B chỉ còn [1] và D chỉ còn [2].

**`round_trip_table(instance, legs)`** (dòng 101): mỗi task một dict với các khoá `task`, `outward`,
`return`, `round_trip`, `feasible_slots`; chặng không tới được có giá trị `None`.

**Bốn hàm sửa instance** (dòng 306–420): `with_slot_length(instance, slot, minutes)`,
`with_cell(instance, cell, char)`, `with_robot_availability(instance, robot_id, slots)`,
`with_task(instance, task_id, **changes)` (chỉ nhận `pickup`, `eligible`, `window`, `after`).

- Mỗi hàm tạo bản mới bằng `dataclasses.replace`, rồi chạy `from_dict(to_dict(...))` (`_revalidate`,
  dòng 38). Nhờ vậy mọi luật của loader (MS00) được kiểm lại: đặt kệ lên depot, slot dài 0 phút, cửa sổ
  ngược… đều ném `InstanceError`.
- Khoá lạ trong `with_task` ném `ValueError`. Instance gốc không bao giờ bị sửa.

**Chi tiết dễ bị hỏi:**

- **Vì sao liệt kê mọi task hết giá trị?** Để chẩn đoán đúng sự thật. Khi Slot 1 = 15, cả A lẫn D đều
  không còn slot nào; nếu chỉ báo task đầu tiên thì sửa A xong người dùng vẫn gặp vô nghiệm vì D.
- **`feasible_slots` khác miền CSP thế nào?** Miền CSP chỉ lọc ràng buộc một biến, nên B còn 6 giá trị,
  kể cả slot 1. `feasible_slots` lan truyền thêm thứ tự trước sau, nên B chỉ còn [2, 3]. Nó vẫn bỏ qua
  C1 (số robot có hạn): ở ví dụ R2 chỉ làm Slot 1 trong mục 9.1, bảng vẫn hiện slot khả thi cho mọi task
  dù bài toán vô nghiệm.
- **Vì sao thời gian biểu có cả dòng nghỉ?** Để mỗi (robot, slot) đúng một dòng (C11): UI vẽ bảng robot
  × slot như phần "Worked demonstration" của đề mà không phải đoán ô trống, và tab pin (MS09) sẽ dùng
  cùng dạng bảng.
- **Vì sao bước Slot 1 = 15 có `calls = 0`?** Miền A và D rỗng ngay sau khi dựng CSP, bộ giải kết luận
  vô nghiệm mà không cần tìm kiếm (C7).

### 4.3 `warehouse/demo.py` (TV4)

- `DemoStep` (dòng 17): `id`, `title` (tiếng Việt), `apply` (hàm áp lên instance **mặc định**),
  `expect_status`, `expect_code`, `expect_tasks`, `note` (giải thích tiếng Việt).
- `base_default()` (dòng 29): nạp `data/assignment_instance.json`, đường dẫn tính từ vị trí file nên chạy
  từ thư mục nào cũng được.
- `BASE_STEPS` (dòng 54). Bước nào cũng áp lên instance mặc định, không cộng dồn:

| id | Thao tác | Kỳ vọng | `(calls, backtracks)` với bt / bt_mrv / bt_mrv_fc |
|---|---|---|---|
| `base-1` | giữ nguyên | khả thi | (6, 1) / (5, 0) / (5, 0) |
| `base-2` | giữ nguyên (hiện lịch và vẽ từng chuyến) | khả thi | như base-1 |
| `base-3` | Slot 1 = 15 phút | vô nghiệm, `task_domain_empty`, ("A", "D") | (0, 0) cả ba |
| `base-4a` | R1 nghỉ Slot 2 | khả thi; B dời sang Slot 3 | (6, 1) / (5, 0) / (5, 0) |
| `base-4b` | kệ tại (6, 6) | vô nghiệm, `task_domain_empty`, ("A",) | (0, 0) cả ba |

Các con số kỳ vọng chỉ nằm trong `DemoStep` và test, không nằm trong code thuật toán (R2).

### 4.4 Test

- `tests/base_checks.py`: hàm `assert_valid_base_plan(instance, plan)`, không import `scheduling` hay
  `planner`. Hàm tự kiểm:
  - có đúng một dòng cho mỗi (slot, robot), đúng thứ tự, và đủ khoá trong `routes`;
  - mỗi task được làm đúng một lần; mỗi cặp (robot, slot) chỉ một task;
  - robot đủ điều kiện, sẵn sàng; slot nằm trong cửa sổ; thứ tự trước sau đúng;
  - đường đi và về hợp lệ từng bước;
  - `end − start` bằng tổng τ tính lại bằng `Grid.tau`, và không vượt cuối slot;
  - dòng nghỉ và các trường pin, sạc đúng quy ước Base.
- `tests/test_scheduling_base.py` (8 test): đi-về của demo, chặng không tới được, miền demo, C2 nối A → B,
  C1 chỉ giữa miền giao nhau, task không tới được có miền rỗng, bảng chặng BFS làm rỗng A và D, `after`
  trùng được gộp.
- `tests/test_planner_base.py` (14 test): demo giải được với 3 phương pháp; bảng đi-về; chu trình trong
  `feasible_slots`; Slot 1 = 15 (đúng từng chữ của câu chẩn đoán); thời lượng lấy từ chặng; Figure 2 và
  bản đồ 10×10 cũ; BFS; hết giờ; ba loại lý do chẩn đoán và `pairwise_conflict`; các hàm sửa instance.
- `tests/test_demo_base.py` (20 test): `base_default`, thông tin các bước, 5 bước × 3 phương pháp, bước
  base-4a để R1 trống ở Slot 2.

## 5. Luồng dữ liệu và một lần chạy tay

```text
Instance → build_leg_table (MS01) → LegTable → build_base_csp → CSP → solve (MS02) → SolveResult
         → giải mã: TimetableRow + Route (hoặc Diagnosis) → Plan → UI (MS04)
```

**Chạy tay `bt_mrv_fc` trên demo** (5 lời gọi, 0 backtrack):

| Lời gọi | Kích thước miền lúc chọn | Biến chọn và lý do | Gán | Forward checking lọc |
|---|---|---|---|---|
| 1 | A 2, B 6, C 3, D 2 | A: hoà kích thước với D, nhưng bậc của A là 4 (3 ràng buộc C1 + 1 C2) so với 3 của D | A = (R1, 1) | B bỏ mọi giá trị slot 1 (C1 và C2) → 4 giá trị; D bỏ (R1, 1) → [(R2, 1)]; C giữ nguyên |
| 2 | B 4, C 3, D 1 | D: miền nhỏ nhất | D = (R2, 1) | C bỏ (R2, 1) → [(R2, 2), (R2, 3)] |
| 3 | B 4, C 2 | C: miền nhỏ nhất | C = (R2, 2) | B bỏ (R2, 2) → [(R1, 2), (R1, 3), (R2, 3)] |
| 4 | B 3 | B: biến cuối | B = (R1, 2) | — |
| 5 | — | đã gán đủ 4 biến: trả lời giải | — | — |

`bt` cần (6, 1): nó gán theo thứ tự A, B, C, D, chọn C = (R2, 1) trước, rồi mới thấy D không còn chỗ ở
Slot 1 nên phải quay lui một lần.

Thời gian biểu tìm được (lệnh acceptance), viết lại dạng robot × slot như phần "Worked demonstration" của
đề:

| | Slot 1 (0–16) | Slot 2 (16–28) | Slot 3 (28–44) |
|---|---|---|---|
| R1 | A, 0 → 16 | B, 16 → 28 | nghỉ |
| R2 | D, 0 → 16 | C, 16 → 24 | nghỉ |

Lộ trình của A (R1, Slot 1) có 17 ô: 8 bước đi và 8 bước về.

**Bước Slot 1 = 15:** `with_slot_length` tạo instance mới với slots (15, 12, 16) và kiểm lại bằng loader.
Bảng chặng không đổi, nhưng A (đi-về 16, cửa sổ [1, 1]) và D (đi-về 16, cửa sổ [1, 2], hai slot 15 và 12)
mất hết giá trị. CSP còn 9 giá trị; `solve` thấy miền rỗng và trả vô nghiệm với `calls = 0`;
`explain_base_infeasibility` trả câu ba dòng ở mục 4.2.

## 6. Bằng chứng kiểm thử

| Nhóm test | Số test | Kết quả |
|---|---|---|
| `tests/test_scheduling_base.py` | 8 | qua |
| `tests/test_planner_base.py` | 14 | qua |
| `tests/test_demo_base.py` | 20 | qua |
| Toàn bộ bộ test | 204 | qua |

**Kiểm chứng độc lập của kiến trúc sư.** Mình viết script riêng, dựng 1.500 instance ngẫu nhiên (lưới
3–7 ô, 1–5 task, 1–3 robot, 1–4 slot, cửa sổ, quyền làm task, lịch sẵn sàng và thứ tự trước sau ngẫu
nhiên, thỉnh thoảng có chu trình), dựng bảng chặng bằng A*, UCS hoặc BFS, rồi chạy cả 3 phương pháp:

- miền CSP khớp miền mình tự lọc;
- kết luận giải được hay vô nghiệm khớp với duyệt vét cạn mọi cách gán;
- 654 lịch tìm được đều qua bộ kiểm riêng của mình (gồm cả kiểm từng bước đi, ô lấy hàng có trên lộ
  trình, thời lượng bằng tổng τ);
- chẩn đoán đúng mã và đúng danh sách task: 1.095 ca có task hết giá trị, 187 ca `pairwise_conflict`;
- `feasible_slots` khớp bản mình tự cài, kể cả khi có chu trình.

Sau vòng sửa, mình chạy lại trên 400 instance, thêm luật kiểm định dạng câu chẩn đoán, và kiểm đủ cả
ba loại lý do.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| Slot 1 = 15 báo ("A", "D"), không chỉ ("A",) | D cũng hết slot; prompt ban đầu ghi thiếu, kiến trúc sư sửa khi Antigravity hỏi | ARCHITECTURE §11, prompt MS03, MS04 đã cập nhật |
| Khoá cột đi-về là `round_trip` | khớp tên cột "Round trip" trong bảng của đề | ARCHITECTURE §5.6 sửa chú thích cũ (`total`) |
| Câu chẩn đoán nhiều dòng: tiêu đề + mỗi task một dòng `- Task …` | dễ đọc khi demo; bản đầu nối bằng `; ` và có `.;` thừa (vòng sửa 1) | UI hiển thị như Markdown thì các dòng thành danh sách |
| Ràng buộc một biến (U1, U2) lọc vào miền | miền nhỏ ngay từ đầu; miền rỗng cho chẩn đoán tức thì | `calls = 0` ở các bước vô nghiệm của demo |
| C1 chỉ giữa hai task có miền giao nhau | bớt ràng buộc thừa, heuristic bậc đúng hơn | demo có 6 ràng buộc C1 thay vì kiểm mọi cặp |
| `after` trùng được gộp khi dựng C2 | tránh ràng buộc lặp | không đổi kết quả |
| Hàm sửa instance kiểm lại bằng loader | mọi luật của MS00 áp dụng cho dữ liệu sửa trên UI | sửa sai thì `InstanceError`, instance cũ giữ nguyên |
| Chỉ số slot sai trong `with_slot_length` cũng ném `InstanceError` | UI chỉ cần bắt một loại lỗi | — |

## 8. Hạn chế và việc để lại cho sau

- Lý do "dài hơn mọi slot dùng được" chỉ liệt kê các slot có robot sẵn sàng. Nếu một slot đủ dài nhưng
  không có robot nào, câu chẩn đoán không nhắc tới slot đó. Câu vẫn đúng nhưng chưa đủ ý.
- `pairwise_conflict` không chỉ ra những task nào xung đột với nhau (chưa tìm tập xung đột nhỏ nhất).
- `feasible_slots` chỉ để hiển thị: lan truyền thứ tự trước sau nhưng bỏ qua C1, nên có thể hiện slot
  khả thi cho một bài toán thực ra vô nghiệm.
- `plan_base` dựng lại bảng chặng mỗi lần gọi. UI ở MS04 sẽ cache kết quả theo `instance_io.dumps`.
- Kế hoạch Base bỏ qua pin, kể cả khi instance có mục `energy` (đúng thiết kế của tab 1).
- Trong `plan_base` có một câu `assert` (đi-về không thể là `None` cho task đã được gán). Câu này luôn
  đúng vì miền đã lọc, nhưng chạy Python với `-O` thì bị bỏ qua.

## 9. Dành cho người phụ trách (TV2, TV4)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Đoán kết quả trước khi chạy, rồi so với bảng đáp án ở cuối mục.

1. Demo với cả 3 phương pháp: `(calls, backtracks)` là bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base; from warehouse.csp import METHODS
   for m in METHODS:
       p = plan_base(base_default(), method=m); print(m, p.status, p.stats['calls'], p.stats['backtracks'])"
   ```

2. Slot 1 = 15: bộ giải gọi đệ quy bao nhiêu lần, và CSP còn bao nhiêu giá trị?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_slot_length
   p = plan_base(with_slot_length(base_default(), 1, 15)); print(p.status, p.stats['calls'], p.stats['n_values'])"
   ```

3. Bước base-4a (R1 nghỉ Slot 2): task B được xếp vào đâu?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_robot_availability
   p = plan_base(with_robot_availability(base_default(), 'R1', [1, 3]))
   print([(r.slot, r.robot, r.task_id) for r in p.timetable])"
   ```

4. Thêm "A phải làm sau B" (cùng với "B sau A" đã có): mã chẩn đoán và số lời gọi?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_task
   p = plan_base(with_task(base_default(), 'A', after=['B']))
   print(p.status, p.diagnosis.code, p.diagnosis.tasks, p.stats['calls'], p.stats['backtracks'])"
   ```

5. Cho R2 chỉ sẵn sàng ở Slot 1:

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_robot_availability
   p = plan_base(with_robot_availability(base_default(), 'R2', [1]))
   print(p.status, p.diagnosis.code, p.stats['n_values'], p.stats['calls'], p.stats['backtracks'])"
   ```

6. Cho R1 cũng được làm C: tổng số giá trị và lịch mới?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_task
   p = plan_base(with_task(base_default(), 'C', eligible=['R1', 'R2']))
   print(p.status, p.stats['n_values'], [(r.slot, r.robot, r.task_id) for r in p.timetable if r.task_id])"
   ```

7. Mở cửa sổ của D thành [1, 3]: cột "slot khả thi" của D?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import feasible_slots, with_task; from warehouse.search import build_leg_table
   i = with_task(base_default(), 'D', window=(1, 3)); print(feasible_slots(i, build_leg_table(i)))"
   ```

8. Bảng đi-về của bản đồ 10×10 cũ (D phải làm sau B):

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.planner import round_trip_table; from warehouse.search import build_leg_table
   i = load('data/legacy_10x10.json')
   for row in round_trip_table(i, build_leg_table(i)): print(row)"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | bt (6, 1); bt_mrv (5, 0); bt_mrv_fc (5, 0) | MRV chọn A rồi D (hai task chỉ có slot 1) trước, nên không phải quay lui |
| 2 | `infeasible 0 9` | A và D rỗng miền ngay khi dựng CSP; còn B 6 + C 3 = 9 giá trị; miền rỗng cho `calls = 0` (C7) |
| 3 | B vào Slot 3 với R1; Slot 2 của R1 trống | R1 nghỉ Slot 2; R2 ở Slot 2 đã làm C |
| 4 | `infeasible pairwise_conflict () 1 0` | miền nào cũng còn giá trị; FC thấy ngay A và B không thể cùng đứng trước nhau, nên gốc thất bại chỉ với 1 lời gọi |
| 5 | `infeasible pairwise_conflict 9 2 1` | A, C, D đều chỉ làm được ở Slot 1, mà Slot 1 chỉ có 2 robot (C1) |
| 6 | `solved 16`; C chuyển sang R1 ở Slot 3 | miền C có thêm 3 giá trị của R1 (13 + 3 = 16) |
| 7 | D [1, 3] | Slot 3 dài 16 phút, vừa chuyến 16 phút của D; Slot 2 (12 phút) vẫn bị loại |
| 8 | A [1], B [1], C [2], D [2] | C đi-về 18 > 16 nên chỉ vào Slot 2; D phải sau B nên lan truyền đẩy B về [1] và D sang [2] |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Phát biểu bài toán xếp lịch Base thành CSP?
  **Gợi ý:** Biến là các task; giá trị là cặp (robot, slot); U1 (robot đủ điều kiện, sẵn sàng) và U2
  (trong cửa sổ, đi-về ≤ độ dài slot) lọc vào miền; C1 (mỗi robot một task mỗi slot) và C2 (thứ tự trước
  sau) là ràng buộc hai biến.
- **Hỏi:** Thời gian đi-về của mỗi task lấy từ đâu? Có hard-code không?
  **Gợi ý:** Từ bảng chặng do thuật toán tìm đường tính (B3). Đặt kệ ở (6, 6) thì A thành 20 phút và
  lịch thay đổi theo; test `test_durations_come_from_legs_not_hardcoded` kiểm điều này.
- **Hỏi:** Vì sao Slot 1 = 15 phút thì vô nghiệm? (đặc tả §20 liệt kê sẵn câu này)
  **Gợi ý:** A đi-về 16 phút và bắt buộc ở Slot 1. D cũng đi-về 16 phút, cửa sổ [1, 2], nhưng Slot 1 chỉ
  còn 15 và Slot 2 dài 12. Hai task này hết giá trị, nên bộ giải kết luận ngay, không cần tìm kiếm.
- **Hỏi:** `task_domain_empty` và `pairwise_conflict` khác nhau thế nào?
  **Gợi ý:** Loại đầu là có task không còn cặp (robot, slot) nào sau khi lọc ràng buộc một biến; chỉ ra
  được tên task và lý do. Loại sau là task nào cũng còn ứng viên, nhưng chúng tranh nhau robot (C1) hoặc
  vướng thứ tự (C2), và bộ giải đã duyệt hết cây mà không có lời giải.
- **Hỏi:** Vì sao bảng "slot khả thi" của B là [2, 3] trong khi miền CSP của B có cả slot 1?
  **Gợi ý:** Bảng lan truyền thêm "B sau A" (A chỉ ở slot 1) để khớp bảng của đề. Miền CSP chỉ lọc ràng
  buộc một biến; ràng buộc C2 do bộ giải xử lý.
- **Hỏi:** Vì sao MRV và FC giải demo không cần quay lui còn backtracking thuần thì phải quay lui?
  **Gợi ý:** MRV chọn trước các task "khó" (A, D chỉ có slot 1); FC lọc miền ngay sau mỗi phép gán. `bt`
  đi theo thứ tự A, B, C, D, để C chiếm (R2, 1) rồi mới thấy D hết chỗ.
- **Hỏi:** Thời gian biểu có bao nhiêu dòng?
  **Gợi ý:** Đúng một dòng cho mỗi (robot, slot), kể cả dòng nghỉ (C11): demo có 2 robot × 3 slot = 6 dòng.
- **Hỏi:** Sửa dữ liệu trên UI có thể làm hỏng instance không?
  **Gợi ý:** Không. Mọi hàm `with_*` tạo instance mới rồi kiểm lại bằng loader; dữ liệu sai thì
  `InstanceError` và instance cũ giữ nguyên.
- **Hỏi:** Vì sao dùng BFS thì demo vô nghiệm?
  **Gợi ý:** BFS ít bước nhất nhưng đi thẳng qua ô chậm, nên A và D đi-về 24 phút, quá mọi slot cho phép.
  Vì vậy UI cảnh báo khi chọn thuật toán không tối ưu thời gian (C12).
- **Hỏi:** Hết giờ thì sao?
  **Gợi ý:** Trạng thái `timeout`, chẩn đoán `inconclusive`: chưa kết luận khả thi hay vô nghiệm.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_scheduling_base.py tests/test_planner_base.py tests/test_demo_base.py
```

Lệnh acceptance (lịch của demo):

```bash
uv run python -c "
from warehouse.demo import base_default
from warehouse.planner import plan_base
p = plan_base(base_default()); print(p.status, p.stats['calls'], p.stats['backtracks'])
for r in p.timetable: print(r.slot, r.robot, r.activity, r.task_id, r.start, r.end)"
```

Chạy cả 5 bước demo và in câu chẩn đoán:

```bash
uv run python -c "
from warehouse.demo import BASE_STEPS, base_default; from warehouse.planner import plan_base
for s in BASE_STEPS:
    p = plan_base(s.apply(base_default())); print(s.id, p.status, p.diagnosis.tasks if p.diagnosis else '')
    if p.diagnosis: print(p.diagnosis.message)"
```
