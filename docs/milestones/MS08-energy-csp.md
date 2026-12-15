# MS08 — CSP có pin, bộ vét cạn độc lập: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV3 học sâu phần này, TV2 học phần dùng bộ giải CSP; cả nhóm đọc để hiểu lịch có pin
> được mô hình hoá thế nào.
> Commit: tag `ms08` · Prompt:
> [`MS08-energy-csp-brute-force.md`](../antigravity/prompts/MS08-energy-csp-brute-force.md) ·
> Hand-off: [`MS08-handoff.md`](MS08-handoff.md)

## 1. Tóm tắt

- `warehouse/scheduling_energy.py` mô hình hoá bài toán "Base + pin" thành CSP để bộ giải của MS02 giải:
  - biến task `X_t` có giá trị `(robot, slot, chế độ)`;
  - biến sạc `Y_(r, j)` có giá trị "không sạc" hoặc một trạm;
  - lọc miền U1–U4, ràng buộc đôi C1–C4;
  - ràng buộc pin theo chuỗi C5 viết thành kiểm tra toàn cục `BATTERY_OK`, đúng cả trên phép gán dở dang
    (quy tắc đã sửa lỗi v1 của đặc tả §8.6).
- `generator.small_energy_instance(seed)` sinh instance có pin cỡ nhỏ để đối chiếu với vét cạn.
- `tests/brute_force.py` là bộ giải vét cạn độc lập: tự tính lại chi phí và hàm chuyển pin, không import
  code đang được kiểm. CSP khớp với bộ vét cạn trên 320 instance × 3 phương pháp.
- Bảy tình huống demo (ARCHITECTURE §11) ra đúng trạng thái. Với pin "vô hạn" và không có trạm, CSP có
  pin cho đúng kết quả của CSP Base (R9).
- Không có vòng sửa. 23 test nhanh và 3 test chậm mới; tổng cộng 329 test nhanh.

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 48 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 329 passed, 3 deselected (khoảng 25 giây) |
| `uv run pytest -m slow` | 3 passed (khoảng 2 giây) |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đặc tả §) | Hiện thực ở đâu | Bằng chứng (test) |
|---|---|---|
| §8.3: biến `X_t`, `Y_(r,j)`; C14: tên biến `("X", t)`, `("Y", r, j)` | `xvar`, `yvar`, `build_energy_csp` | `test_demo_csp_shape_bmax26` |
| §8.4: lọc miền U1–U4 | `_build_task_domains_with_costs`, phần miền Y trong `build_energy_csp` | `test_demo_csp_shape_bmax26`, `test_demo_csp_shape_bmax15` |
| §8.5: ràng buộc C1–C4 | `_c1_…`, `_c2_…`, `_make_c3`, `_c4_…` | `test_c4_xx_and_xy_station_conflicts_and_drop_station`, `test_binary_constraints_omit_non_conflicting_pairs_and_do_not_mutate` |
| §8.6, §10: C5 `BATTERY_OK` và `ACTIVITY` đúng trên phép gán dở dang | `activity_of`, `battery_ok`, `_make_battery_check` | `test_v1_bug_regression_unit`, `test_v1_bug_regression_end_to_end` |
| §3, R9: Base là trường hợp riêng | `build_energy_csp` với pin rất lớn, không trạm | `test_base_equivalence_named_and_50_random_instances` |
| §12.2: 7 tình huống demo | — | `test_seven_demo_cases_statuses`, `test_drop_station_makes_step6a_solved` |
| C2: `drop_battery`, `drop_station`, `modes`, `partial_check` | `build_energy_csp` | `test_drop_battery_returns_base_csp`, `test_partial_check_false_agrees_on_demo_and_50_small_instances`, `test_modes_always_includes_direct_and_rejects_unknown` |
| §9 (cho MS09): miền trước và sau lọc pin | `task_domains(battery_filter=…)` | `test_demo_csp_shape_bmax15` |
| ARCHITECTURE §7: oracle độc lập | `tests/brute_force.py` | `test_brute_force_oracle_is_independent`, 3 test chậm |
| Checklist Base + pin §21: "lịch có pin đúng, đối chiếu vét cạn" | — | 320 instance, 0 lệch |

## 3. Cây thư mục thay đổi

```text
+ warehouse/scheduling_energy.py      CSP có pin
~ warehouse/generator.py              thêm small_energy_instance (không sửa hàm Base nào)
+ tests/brute_force.py                bộ vét cạn và bộ kiểm lịch độc lập
+ tests/test_scheduling_energy.py     22 test
+ tests/test_brute_force_agreement.py 3 test chậm (@pytest.mark.slow)
~ tests/test_architecture.py          kiểm brute_force.py không import code đang được kiểm
~ tests/conftest.py                   thêm fixture v1_regression_legs
+ docs/milestones/MS08-handoff.md
```

Kiến trúc sư thêm file này và cập nhật `docs/CODEBASE.md`.

## 4. Giải thích từng file

### 4.1 Hai loại biến (đặc tả §8.3)

| Biến | Tên | Giá trị | Ý nghĩa |
|---|---|---|---|
| task | `("X", t)` | `(robot, slot, Activity)` với chế độ `direct`, `pre(t, k)` hoặc `post(t, k)` | robot nào làm t, ở slot nào, có ghé trạm nào không |
| sạc | `("Y", r, j)` | `None` hoặc mã trạm `k` | slot `j` của robot `r` có dùng **cả slot** để sạc ở `k` không |

- Thứ tự biến: mọi X theo thứ tự task, rồi mọi Y theo robot và slot.
- `Y = None` **không** có nghĩa là robot nghỉ: slot đó có thể đang làm một task. Cặp `(r, j)` chỉ nghỉ khi
  `Y = None` và không task nào gán vào đó (mục 4.4).

### 4.2 Lọc miền U1–U4 (`_build_task_domains_with_costs`, dòng 110; miền Y ở dòng 486)

Miền của `X_t` gồm mọi `(r, j, a)` thoả:
- **U1** (như Base): robot được phép làm t, sẵn sàng ở slot j, và j nằm trong cửa sổ của t;
- **U2**: thời gian đi `τ_a ≤ L_j`, và mọi chặng của hoạt động đều tới được;
- **U3**: hoạt động khả thi về pin ngay tại cận trên `b̄_j(r) = min(B, b0 + ρ·T_j)`, hoặc `B` nếu refill
  (MS06). Không khả thi ngay cả ở mức pin lạc quan nhất thì chắc chắn không khả thi.

Thứ tự giá trị: robot, rồi slot tăng dần, rồi thứ tự của `battery.task_activities` (direct, pre, post
theo từng trạm đang bật). `modes` cho phép chỉ giữ một số chế độ; `"direct"` luôn có.

Miền của `Y_(r, j)`: `[None]`, rồi các trạm đang bật `k` sao cho robot sẵn sàng ở slot j và `charge(k)`
qua U2, U3 (**U4**).

Chi phí của mọi hoạt động được tính **một lần** lúc dựng và giữ trong `cost_cache`; kiểm tra pin trong lúc
tìm kiếm chỉ tra bảng.

`task_domains(instance, legs, battery_filter=…)` (dòng 177) trả miền X theo mã task: chỉ U1–U2, hoặc
U1–U3. MS09 dùng nó để chẩn đoán: task rỗng miền ngay từ U1–U2 thì thiếu thời gian hay vi phạm điều kiện
Base; rỗng chỉ sau U3 thì thiếu pin.

### 4.3 Ràng buộc đôi C1–C4 (`build_energy_csp`, dòng 424)

| Ràng buộc | Giữa | Nội dung |
|---|---|---|
| C1 | X–X | hai task không cùng `(robot, slot)` |
| C2 | X–X | `u` trong `after` của `t` thì `slot(u) < slot(t)` |
| C3 | Y–X | `Y_(r, j)` là một trạm thì không task nào gán vào `(r, j)` |
| C4 | X–X, X–Y, Y–Y | hai robot **khác nhau** trong cùng slot không dùng chung một trạm (bỏ qua nếu `drop_station=True`) |

Như CSP Base, ràng buộc chỉ được thêm giữa những cặp biến có thể xung đột thật. Ví dụ: C2 chỉ thêm khi
slot lớn nhất của `u` không nhỏ hơn slot nhỏ nhất của `t`; C4 X–X chỉ thêm khi hai task có thể dùng cùng
trạm, cùng slot, với hai robot khác nhau. Trên demo, CSP có 10 biến và 31 ràng buộc đôi.

### 4.4 C5: `BATTERY_OK` trên phép gán dở dang

Pin mang từ slot này sang slot sau, nên đúng hay sai về pin phụ thuộc **cả chuỗi slot** của một robot.
Mỗi robot có một kiểm tra toàn cục (`_make_battery_check`, dòng 371). Phạm vi của nó là mọi `Y_(r, ·)` và
mọi X có giá trị thuộc robot đó. Bộ giải của MS02 gọi kiểm tra này cả khi phép gán **chưa đủ**, để cắt
nhánh sớm.

`ACTIVITY` (`_activity_for_robot_slot`, dòng 246) xác định `(r, j)` đang làm gì:
1. có X đã gán vào `(r, j)` → hoạt động của task đó;
2. `Y_(r, j)` đã gán trạm `k` → `charge(k)`;
3. `Y_(r, j) = None` **và** không còn X chưa gán nào có giá trị trên `(r, j)` trong miền hiện tại → nghỉ;
4. còn lại → **chưa biết** (`None`).

`BATTERY_OK` đi từ `b = b0` qua từng slot (refill thì đặt lại `b = B` đầu mỗi slot):
- hoạt động đã biết → áp `F_a(b)` của MS06; không khả thi thì trả `False`;
- chưa biết → thay bằng cận trên `min(B, b + ρ·L_j)` (Tính chất 3).

**Vì sao vẫn không mất lời giải?** Theo Tính chất 3, pin thật sau một slot chưa biết không vượt cận trên.
Theo Tính chất 1, pin đầu slot cao hơn chỉ giúp. Nếu chuỗi đã hỏng ngay cả khi các slot chưa biết được
tính lạc quan nhất, thì mọi cách gán tiếp đều hỏng. Khi gán đủ, mọi slot đều đã biết, nên kiểm tra là
chính xác.

**Lỗi của bản v1 (đặc tả §8.6) và vì sao có quy tắc 3:**
- Bản v1 coi `Y = None` là nghỉ ngay.
- Nhưng một task chưa gán vẫn có thể rơi vào slot đó với chế độ `pre` hoặc `post`, và những chế độ này có
  thể **tăng** pin (sạc trên đường).
- Nghỉ không phải cận trên, nên coi sớm là nghỉ sẽ cắt mất lời giải đúng (ví dụ ở mục 5.2).

### 4.5 `generator.small_energy_instance(seed)`

Lưới 6 × 6 (mật độ kệ 0,15, ô chậm 0,1). Depot, ô lấy hàng và trạm là các ô thường khác nhau trong thành
phần lớn nhất. Các tham số khác:
- 2 robot, 2–3 slot, 2–3 task, 1–2 trạm đang bật;
- ρ ∈ {1, 2}, μ ∈ {0, 0, 1}, refill luôn tắt;
- từ bảng chặng UCS: `L_j` trong `[min_rt, max_rt + 6]`; mỗi robot có `B_max` riêng trong
  `[max(1, max_rt // 2), Σ rt + 4]` và `b0` trong `[μ, B_max]`;
- mỗi cặp (robot, slot) nghỉ với xác suất 0,1; cửa sổ, thứ tự, giới hạn robot mỗi thứ với xác suất 0,2.

Khoảng giá trị được chọn để bộ vét cạn còn chạy nổi mà lời giải vẫn dùng đủ 5 loại hoạt động.

### 4.6 `tests/brute_force.py`: bộ vét cạn độc lập

- **Độc lập:** chỉ import `warehouse.models` và dùng bảng chặng được đưa vào. Chi phí hoạt động và hàm
  chuyển pin được viết lại theo đặc tả §8.1–§8.2. `test_architecture.py` kiểm bằng AST rằng file này không
  import `battery`, `scheduling_energy`, `planner`.
- `brute_force(instance, legs, drop_station=False)`:
  1. với mỗi robot, liệt kê mọi dãy hoạt động qua các slot: nghỉ, sạc ở một trạm, hoặc làm một task với
     một chế độ. Chỉ giữ dãy hợp lệ: slot không sẵn sàng thì chỉ nghỉ; đúng cửa sổ; mỗi task tối đa một
     lần; pin không dưới μ; có tính refill;
  2. ghép dãy của các robot sao cho mỗi task xuất hiện đúng một lần, đúng thứ tự, và (trừ khi
     `drop_station`) không hai robot dùng chung trạm trong một slot;
  3. trả `("solved", lịch)` cho cách ghép đầu tiên hợp lệ, hoặc `("infeasible", None)`.
- Chỉ dùng cho instance nhỏ (≤ 2 robot, ≤ 3 slot, ≤ 3 task, ≤ 2 trạm).
- `check_schedule(instance, legs, lịch)` kiểm từng điều kiện của một lịch và trả danh sách lỗi; mọi lời
  giải của CSP đều được kiểm bằng hàm này.

## 5. Luồng dữ liệu và một lần chạy tay

```text
Instance (có pin) + LegTable
  → U1–U4 (dùng battery.activity_cost, transition, start_upper_bound) → miền X, Y
  → C1–C4 → ràng buộc đôi;  C5 (mỗi robot một BATTERY_OK) → kiểm tra toàn cục
  → csp.solve (bt / bt_mrv / bt_mrv_fc) → phép gán → (MS09) thời gian biểu, chẩn đoán
```

### 5.1 Demo (B = 26, K bật)

Miền sau lọc (slot dài 16, 12, 16 phút):

| Biến | Cỡ miền | Giải thích |
|---|---|---|
| `X_A` | 2 | cửa sổ [1, 1]; `pre`/`post` qua K mất 20 phút > 16, chỉ còn `direct` cho R1 hoặc R2 |
| `X_B` | 14 | 2 robot × 3 slot × 3 chế độ = 18, trừ `pre`/`post` ở Slot 2 (16 phút > 12), còn 14 |
| `X_C` | 9 | chỉ R2; 3 slot × 3 chế độ |
| `X_D` | 2 | cửa sổ [1, 2]; Slot 2 dài 12 < 16, chỉ còn `direct` ở Slot 1 |
| mọi `Y` | `[None, "K"]` | `charge(K)` mất 4 phút, khả thi ở mọi slot |

Với B = 15, U3 làm rỗng `X_A` và `X_D` (cần 16 pin), còn `X_B` có 6 giá trị. Đây là tình huống 3:
vô nghiệm ngay khi lọc miền, 0 lời gọi.

MRV + FC giải trong 15 lời gọi, 4 lần quay lui, ra lịch của kịch bản 2:

| Robot | Slot 1 (16 phút) | Slot 2 (12 phút) | Slot 3 (16 phút) |
|---|---|---|---|
| R1 | A (direct), pin 26 → 10 | sạc ở K, 10 → 14 | B (direct), 14 → 2 |
| R2 | D (direct), 26 → 10 | C (direct), 10 → 2 | nghỉ |

### 5.2 Instance hồi quy lỗi v1

Lưới 1 × 9, depot (0, 0). Task t ở (0, 1) chỉ được làm ở Slot 1; trạm k ở (0, 2); task u ở (0, 7) chỉ ở
Slot 2. Một robot, B = 20, pin đầu 5, hai slot 20 phút.

- Làm u (đi-về 14) ở Slot 2 cần pin đầu Slot 2 ≥ 14.
- `direct(t)` ở Slot 1 chỉ còn 3 pin, nên phải dùng `pre(t, k)` hoặc `post(t, k)`: sạc 16 phút, về depot
  còn 17 (MS06, mục 5.3).

Xét phép gán dở dang `Y_(R1, 1) = None`, `X_u = (R1, 2, direct)`, `X_t` **chưa gán**:
- **quy tắc đúng:** `X_t` còn giá trị trên `(R1, 1)`, nên Slot 1 là "chưa biết", cận trên `min(20, 5 + 20)
  = 20 ≥ 14`. `BATTERY_OK` trả `True` và tìm kiếm đi tiếp;
- **bản v1:** coi Slot 1 là nghỉ, pin vẫn 5 < 14, trả `False`, cắt mất lời giải duy nhất.

Kiến trúc sư thử gài lại lỗi v1 vào code. Test nhanh của repo bắt được ngay (3 test hỏng). Bộ đối chiếu
ngẫu nhiên 320 seed thì **không** bắt được: lỗi chỉ lộ ra khi MRV hoặc FC gán Y trước X. Trên 14.400 lượt
của kiến trúc sư, nó chỉ lộ 2 lần. Vì vậy test hồi quy riêng là cần thiết.

### 5.3 Số lời gọi trên 7 tình huống demo (từ hand-off)

Mỗi ô ghi `lời gọi / backtrack`.

| Tình huống | Thiết lập | Trạng thái | `bt` | `bt_mrv` | `bt_mrv_fc` |
|---|---|---|---|---|---|
| 1 | B = 30 | khả thi | 14 / 3 | 11 / 0 | 11 / 0 |
| 2 | B = 26, K bật | khả thi | 14 / 3 | 20 / 9 | 15 / 4 |
| 3 | B = 15 | vô nghiệm | 0 / 0 | 0 / 0 | 0 / 0 |
| 4 | B = 26, không trạm | vô nghiệm | 28 / 27 | 13 / 12 | 11 / 10 |
| 5 | như 4, bật refill | khả thi | 12 / 1 | 11 / 0 | 11 / 0 |
| 6a | B = 26, pin đầu R2 = 22, chỉ K | vô nghiệm | 106 / 105 | 45 / 44 | 19 / 18 |
| 6b | như 6a, bật thêm L | khả thi | 21 / 10 | 32 / 21 | 13 / 2 |

Ở tình huống 2, MRV (20 lời gọi) tốn hơn Backtracking (14): heuristic không phải lúc nào cũng giúp. Ở 6a,
FC chứng minh vô nghiệm nhanh gấp 5 lần Backtracking.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_demo_csp_shape_bmax26`, `test_demo_csp_shape_bmax15` | cỡ miền ở mục 5.1; miền rỗng ở B = 15 chỉ do U3 | qua |
| `test_v1_bug_regression_unit` | mục 5.2: `True` khi `X_t` còn giá trị trên Slot 1; `False` khi bỏ các giá trị đó; gán đủ với `post` thì `True`, với `direct` thì `False` | qua |
| `test_v1_bug_regression_end_to_end` (3 phương pháp) | giải được và `X_t` dùng `pre` hoặc `post`; chỉ cho `direct` thì vô nghiệm | qua |
| `test_base_equivalence_named_and_50_random_instances` | demo (và Slot 1 = 15), Figure 2, bản đồ cũ (và kệ ở (9, 3)), 50 `base_instance`: pin 10⁶, không trạm thì mọi Y chỉ có `None`, mọi X là `direct`, và kết luận bằng CSP Base | qua |
| `test_seven_demo_cases_statuses`, `test_drop_station_makes_step6a_solved` | 7 tình huống; bỏ C4 thì 6a khả thi | qua |
| `test_partial_check_false_agrees_on_demo_and_50_small_instances` | tắt kiểm tra dở dang không đổi kết luận | qua |
| `test_c4_xx_and_xy_station_conflicts_and_drop_station`, `test_binary_constraints_omit_non_conflicting_pairs_and_do_not_mutate` | C4 đủ 3 dạng; không thêm ràng buộc thừa; không sửa đầu vào | qua |
| `test_unreachable_station_and_pickup_and_refill_agreement` | chặng không tới được; refill; khớp vét cạn | qua |
| `test_drop_battery_returns_base_csp`, `test_modes_always_includes_direct_and_rejects_unknown`, `test_missing_or_disabled_energy_raises_value_error`, `test_small_energy_instance_determinism_and_validation`, `test_check_schedule_detects_deliberate_violations` | các tham số, lỗi đầu vào, bộ sinh, bộ kiểm lịch | qua |
| `test_brute_force_agreement_320_seeds_and_kind_coverage` (chậm) | seed 0–319, 3 phương pháp: không hết giờ, cùng kết luận với vét cạn (76 khả thi, 244 vô nghiệm), mọi lời giải qua `check_schedule`, lời giải vét cạn dùng đủ 5 loại hoạt động | qua |
| `test_brute_force_agreement_100_seeds_partial_check_false`, `…_drop_station` (chậm) | seed 0–99 với hai biến thể | qua |

**Kiến trúc sư kiểm độc lập:**

| Việc | Kết quả |
|---|---|
| Viết bộ vét cạn riêng (thử mọi số phút sạc, không dùng code của repo kể cả `brute_force.py`). Chạy trên 500 `small_energy_instance` và 700 instance tự sinh (có refill, trạm tắt, μ tới 2, ρ tới 3, 1–2 robot, 1–3 slot); mỗi instance 4 biến thể (mặc định, bỏ C4, chỉ `direct`, tắt kiểm tra dở dang) × 3 phương pháp | 14.400 lượt: 0 lệch kết luận, 0 hết giờ, mọi lời giải qua bộ kiểm lịch riêng |
| Gài lại lỗi v1 | test nhanh của repo bắt được; bộ đối chiếu 320 seed không bắt được (mục 5.2) |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| Mỗi robot một kiểm tra pin toàn cục, phạm vi gồm Y của robot và mọi X có thể thuộc robot | pin chỉ phụ thuộc chuỗi slot của chính robot đó | bộ giải chỉ gọi kiểm tra khi biến liên quan thay đổi |
| Chi phí hoạt động tính sẵn khi dựng (`cost_cache`) | prompt yêu cầu; kiểm tra pin được gọi rất nhiều lần | `battery_ok` công khai vẫn tự tính, để dùng riêng khi cần |
| Chỉ thêm ràng buộc đôi giữa cặp có thể xung đột | giống CSP Base; MRV đếm bậc chính xác hơn | 31 ràng buộc trên demo |
| `small_energy_instance` có lịch nghỉ (0,1) và `B_max`, `b0` riêng cho từng robot | phủ thêm trường hợp khi đối chiếu | đúng khoảng prompt cho |
| `check_schedule` có thêm tham số tuỳ chọn `drop_station` | để kiểm cả lời giải khi bỏ C4 | mặc định giữ nguyên |

Không có sai khác nào với prompt.

## 8. Hạn chế và việc để lại cho sau

- Bộ sinh nhỏ luôn tắt refill và cho ra 76% instance vô nghiệm. `post` chỉ xuất hiện trong 6 lời giải.
  Refill được kiểm qua tình huống 5, test `test_unreachable_station_and_pickup_and_refill_agreement` và
  phần kiểm độc lập của kiến trúc sư.
- Vét cạn chỉ chạy được với instance rất nhỏ. Với instance lớn hơn, sự đúng đắn dựa vào lập luận ở mục 4.4
  và vào MS09: bộ kiểm lịch độc lập sẽ kiểm mọi lịch giải được, từng ô một.
- Kiểm tra pin duyệt lại cả chuỗi slot mỗi lần được gọi. Với ít slot thì nhanh; nếu MS11 dùng nhiều slot và
  thấy chậm thì đó là chỗ nên tối ưu.
- Bộ đối chiếu ngẫu nhiên không đủ mạnh để bắt lỗi v1; test hồi quy riêng giữ vai trò đó (mục 5.2).

## 9. Dành cho người phụ trách (TV3, TV2)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

1. Với B = 30, 26, 15 (pin đầu bằng B), miền của `X_A`, `X_B`, `X_C`, `X_D` có bao nhiêu giá trị?

   ```bash
   uv run python -c "
   from dataclasses import replace
   from warehouse.instance_io import load; from warehouse.search import build_leg_table
   from warehouse.scheduling_energy import build_energy_csp
   i = load('data/assignment_energy.json'); legs = build_leg_table(i, 'astar')
   for B in (30, 26, 15):
       j = replace(i, robots=tuple(replace(r, B_max=B, b0=B) for r in i.robots))
       csp = build_energy_csp(j, legs)
       print(B, [len(csp.domains[('X', t)]) for t in 'ABCD'])"
   ```

2. Tình huống 6a (pin đầu R2 = 22, chỉ K): vô nghiệm. Bỏ ràng buộc trạm (C4) thì sao?

   ```bash
   uv run python -c "
   from dataclasses import replace
   from warehouse.instance_io import load; from warehouse.search import build_leg_table
   from warehouse.scheduling_energy import build_energy_csp; from warehouse.csp import solve
   i = load('data/assignment_energy.json'); legs = build_leg_table(i, 'astar')
   j = replace(i, robots=(i.robots[0], replace(i.robots[1], b0=22)))
   for ds in (False, True):
       r = solve(build_energy_csp(j, legs, drop_station=ds), 'bt_mrv_fc'); print('drop_station', ds, r.status, r.calls)"
   ```

3. Tắt mọi trạm, rồi bật refill. Kết luận thay đổi thế nào?

   ```bash
   uv run python -c "
   from dataclasses import replace
   from warehouse.instance_io import load; from warehouse.search import build_leg_table
   from warehouse.scheduling_energy import build_energy_csp; from warehouse.csp import solve
   i = load('data/assignment_energy.json'); legs = build_leg_table(i, 'astar')
   no_k = replace(i, energy=replace(i.energy, stations=tuple(replace(s, active=False) for s in i.energy.stations)))
   for name, inst in (('K bật', i), ('không trạm', no_k), ('không trạm + refill', replace(no_k, energy=replace(no_k.energy, refill=True)))):
       print(name, solve(build_energy_csp(inst, legs), 'bt_mrv_fc').status)"
   ```

4. Instance hồi quy v1: giải với đủ chế độ, rồi chỉ cho `direct`.

   ```bash
   uv run python -c "
   from warehouse.instance_io import from_dict; from warehouse.search import build_leg_table
   from warehouse.scheduling_energy import build_energy_csp; from warehouse.csp import solve
   i = from_dict({'name': 'v1', 'grid': ['.........'], 'depot': [0, 0], 'slots': [20, 20],
     'robots': [{'id': 'R1', 'B_max': 20, 'b0': 5}],
     'tasks': [{'id': 't', 'pickup': [0, 1], 'window': [1, 1]}, {'id': 'u', 'pickup': [0, 7], 'window': [2, 2]}],
     'energy': {'enabled': True, 'rho': 1, 'mu': 0, 'stations': [{'id': 'k', 'cell': [0, 2]}]}})
   legs = build_leg_table(i, 'ucs')
   for modes in (('direct', 'pre', 'post'), ('direct',)):
       r = solve(build_energy_csp(i, legs, modes=modes), 'bt_mrv_fc')
       print(modes, r.status, {v[1]: (x[1], x[2].kind) for v, x in (r.assignment or {}).items() if v[0] == 'X'})"
   ```

5. Phép gán dở dang của mục 5.2: `BATTERY_OK` trả gì khi `X_t` còn giá trị trên Slot 1, và khi miền của
   `X_t` rỗng?

   ```bash
   uv run python -c "
   from warehouse.instance_io import from_dict; from warehouse.search import build_leg_table
   from warehouse.scheduling_energy import battery_ok, build_energy_csp, xvar, yvar
   from warehouse.models import Activity
   i = from_dict({'name': 'v1', 'grid': ['.........'], 'depot': [0, 0], 'slots': [20, 20],
     'robots': [{'id': 'R1', 'B_max': 20, 'b0': 5}],
     'tasks': [{'id': 't', 'pickup': [0, 1], 'window': [1, 1]}, {'id': 'u', 'pickup': [0, 7], 'window': [2, 2]}],
     'energy': {'enabled': True, 'rho': 1, 'mu': 0, 'stations': [{'id': 'k', 'cell': [0, 2]}]}})
   legs = build_leg_table(i, 'ucs'); doms = build_energy_csp(i, legs).domains
   a = {yvar('R1', 1): None, xvar('u'): ('R1', 2, Activity('direct', task='u'))}
   print(battery_ok(i, legs, 'R1', a, doms))
   print(battery_ok(i, legs, 'R1', a, {**doms, xvar('t'): []}))"
   ```

6. Tình huống 6a: số lời gọi khi bật và tắt kiểm tra trên phép gán dở dang.

   ```bash
   uv run python -c "
   from dataclasses import replace
   from warehouse.instance_io import load; from warehouse.search import build_leg_table
   from warehouse.scheduling_energy import build_energy_csp; from warehouse.csp import solve
   i = load('data/assignment_energy.json'); legs = build_leg_table(i, 'astar')
   j = replace(i, robots=(i.robots[0], replace(i.robots[1], b0=22)))
   for pc in (True, False):
       for m in ('bt', 'bt_mrv_fc'):
           r = solve(build_energy_csp(j, legs, partial_check=pc), m); print('partial_check', pc, m, r.status, r.calls, r.backtracks)"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | 30: `[2, 14, 9, 2]`; 26: `[2, 14, 9, 2]`; 15: `[0, 6, 9, 0]` | B = 15 < 16 nên A, D không làm được (U3); B chỉ còn 6 giá trị đủ pin |
| 2 | `drop_station False infeasible 19`; `drop_station True solved 11` | 6a vô nghiệm vì hai robot cùng cần K trong một slot; bỏ C4 thì giải được. Đây là chẩn đoán bước 4 "thiếu trạm" của MS09 |
| 3 | `K bật solved`, `không trạm infeasible`, `không trạm + refill solved` | tình huống 2, 4, 5: không trạm thì thiếu pin theo chuỗi; refill nạp đầy mỗi slot |
| 4 | đủ chế độ: `solved`, `t` ở Slot 1 với `pre`, `u` ở Slot 2; chỉ `direct`: `infeasible` | `direct(t)` chỉ còn 3 pin, không đủ cho u (cần 14) |
| 5 | `True`, rồi `False` | quy tắc 3 của `ACTIVITY`: còn task có thể rơi vào Slot 1 thì Slot 1 là "chưa biết", cận trên 20; hết task thì là nghỉ, pin 5 < 14 |
| 6 | bật: `bt` 106 / 105, FC 19 / 18; tắt: `bt` 495 / 494, FC 43 / 42 | cùng kết luận; kiểm tra dở dang cắt nhánh sớm nên ít lời gọi hơn 2–5 lần |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Vì sao cần thêm biến Y mà không chỉ có X như Base?
  **Gợi ý:** Robot có thể dùng cả một slot chỉ để sạc, không gắn với task nào. Sạc kiểu đó phải là một lựa
  chọn của CSP, nên cần biến riêng cho từng (robot, slot).
- **Hỏi:** Vì sao không có biến "sạc bao nhiêu phút"?
  **Gợi ý:** Tính chất 2 (MS06): sạc tối đa không bao giờ thua sạc ít hơn. Số phút sạc vì vậy được tính
  ra từ hoạt động, không phải chọn.
- **Hỏi:** U3 lọc theo mức pin nào? Có làm mất lời giải không?
  **Gợi ý:** Theo cận trên `b̄_j(r)`: pin đầu cộng mọi phút trước slot `j` nhân ρ, không vượt B. Pin thật
  không thể cao hơn, và Tính chất 1 nói nhiều pin hơn chỉ giúp. Không khả thi ở cận trên thì chắc chắn
  không khả thi, nên không mất lời giải.
- **Hỏi:** `BATTERY_OK` làm gì với slot chưa biết?
  **Gợi ý:** Thay bằng cận trên `min(B, b + ρ·L)`. Đây là mức lạc quan nhất (Tính chất 3), nên nếu chuỗi
  hỏng cả khi lạc quan nhất thì chắc chắn hỏng.
- **Hỏi:** Lỗi v1 là gì?
  **Gợi ý:** Coi `Y = None` là nghỉ ngay, trong khi một task chưa gán vẫn có thể rơi vào slot đó với
  `pre`/`post` và sạc trên đường. Nghỉ không phải cận trên nên bị cắt nhầm. Instance 1 × 9 ở mục 5.2 cho
  thấy lời giải duy nhất bị mất.
- **Hỏi:** Làm sao biết CSP có pin đúng?
  **Gợi ý:** So với bộ vét cạn độc lập trên 320 instance × 3 phương pháp (test chậm), cộng 14.400 lượt của
  kiến trúc sư với một bộ vét cạn khác. Không lệch lần nào. Thêm nữa, khi pin vô hạn và không có trạm, kết
  quả trùng CSP Base (R9).
- **Hỏi:** Vì sao bộ vét cạn không được import `battery.py`?
  **Gợi ý:** Nếu dùng chung code, một lỗi trong `battery.py` sẽ xuất hiện ở cả hai bên và hai bên vẫn khớp.
  Oracle phải tự tính để bắt được lỗi.
- **Hỏi:** `drop_station`, `modes`, `partial_check` dùng để làm gì?
  **Gợi ý:** Bật tắt từng phần của mô hình để đo ảnh hưởng: bỏ C4, chỉ cho một số chế độ, hay chỉ kiểm pin
  khi gán đủ. MS09 dùng `drop_station` để chẩn đoán "thiếu trạm"; Exp 4+ (MS11) dùng cả ba.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_scheduling_energy.py
```

```bash
uv run pytest -m slow tests/test_brute_force_agreement.py
```

Milestone này chưa có giao diện. Lịch có pin sẽ hiện ở tab 2 (MS10), sau khi MS09 thêm `plan_energy`,
thời gian biểu và chẩn đoán.
