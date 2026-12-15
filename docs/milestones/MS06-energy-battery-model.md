# MS06 — Energy map và mô hình pin một slot: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV1 học sâu energy map (dùng lại ở MS07), TV3 học sâu mô hình pin (dùng lại ở MS08,
> MS09); cả nhóm đọc để hiểu pin thay đổi thế nào trong một slot.
> Commit: tag `ms06` · Prompt:
> [`MS06-energy-maps-battery-model.md`](../antigravity/prompts/MS06-energy-maps-battery-model.md) ·
> Hand-off: [`MS06-handoff.md`](MS06-handoff.md)

## 1. Tóm tắt

- `warehouse/energy.py` tính **energy map**: năng lượng nhỏ nhất để đi từ mọi ô tới một đích (`e_g`)
  hoặc tới trạm sạc gần nhất (`e_K`). Cách tính: chạy Dijkstra một lần trên đồ thị ngược.
- `warehouse/battery.py` là mô hình pin của **một slot**, viết thuần (không đọc hay ghi trạng thái nào):
  - chi phí thời gian và năng lượng của 5 loại hoạt động (`direct`, `pre`, `post`, `charge`, `idle`);
  - hàm chuyển pin `F_a` cho biết pin đầu slot `b` thành bao nhiêu ở cuối slot;
  - hai cận trên dùng để lọc miền ở MS08;
  - danh sách hoạt động ứng viên của mỗi task.
- Hai module này là nền cho phần pin: MS07 dùng energy map để cắt tỉa khi tìm đường có pin; MS08 và
  MS09 dùng hàm chuyển pin để xếp lịch và lập thời gian biểu.
- Không có vòng sửa. 17 test mới, tổng cộng 246 test. Không file nào của phần Base đã đóng băng bị sửa.

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 42 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 246 passed (khoảng 27 giây) |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đặc tả §) | Hiện thực ở đâu (file:hàm) | Bằng chứng (test) |
|---|---|---|
| §7: `e_g(c)`, `e_K(c)` tính bằng Dijkstra ngược, dùng để cắt tỉa khi tìm đường có pin | `energy.py`: `reverse_dijkstra`, `energy_to_goal`, `energy_to_stations` | `test_energy_to_goal_matches_ucs_for_every_passable_cell`, `test_energy_to_stations_matches_min_ucs_and_reference_values` |
| §15: lớp "pin cần để tới trạm gần nhất" trên bản đồ tab 2 | `energy.py:energy_map_matrix` | `test_energy_map_matrix_shape_shelves_and_values` |
| §8.1: 5 loại hoạt động, `τ_a`, `E₁`, `E₂` | `battery.py:activity_cost` | `test_demo_direct_and_station_modes`, `test_activity_cost_respects_directed_asymmetric_legs` |
| §8.2: hàm chuyển pin, sạc nguyên phút, kiểm `≥ μ` ở hai mốc | `battery.py:transition`, `is_feasible` | `test_demo_charge_k_slot2`, `test_integer_ceiling_with_rho_4`, `test_reserve_mu_2_and_infeasible_intermediate_fields` |
| §8.2: Tính chất 1, 2, 3 | `transition`, `one_slot_upper_bound` | `test_transition_properties_p1_p2_p3_and_duration` |
| §8.4: cận trên pin đầu slot `b̄_j(r)` | `battery.py:start_upper_bound` | `test_upper_bounds` |
| §8.3: hoạt động ứng viên chỉ dùng trạm đang bật | `task_activities`, `charge_activities` | `test_task_and_charge_activities_use_active_stations_in_order` |
| §8.6 và ARCHITECTURE §11: instance hồi quy lỗi v1 | fixture `v1_regression_instance` | `test_v1_regression_instance_transitions` |

## 3. Cây thư mục thay đổi

```text
+ warehouse/energy.py           energy map (Dijkstra ngược nhiều nguồn)
+ warehouse/battery.py          chi phí hoạt động, hàm chuyển pin F_a, cận trên, hoạt động ứng viên
~ tests/conftest.py             thêm fixture energy_legs, v1_regression_instance
+ tests/test_energy_map.py      6 test
+ tests/test_battery.py         11 test
+ docs/milestones/MS06-handoff.md
```

Kiến trúc sư thêm file này, cập nhật `docs/CODEBASE.md` và bổ sung `charge_activities` vào
ARCHITECTURE §5.10.

## 4. Giải thích từng file

### 4.1 Mô hình "chi phí đi vào ô" (đọc trước)

- Bước đi từ ô `u` sang ô kề `v` tốn thời gian `τ(v)` và năng lượng `e(v)` **của ô được đi vào**
  (đặc tả §4). Ở đồ án này `e(c) = τ(c)`: ô thường 1, ô chậm 5.
- Vì vậy năng lượng từ `c` tới đích **không tính ô `c`**, mà tính mọi ô đi vào sau đó, kể cả ô đích.
- Ví dụ trên bản đồ demo: ô (6, 4) là ô chậm nằm ngay trên ô lấy hàng A (7, 4).
  - Đứng ở (6, 4) đi xuống A chỉ tốn 1 (đi vào ô thường A).
  - Đứng ở A đi lên (6, 4) tốn 5.

  Chiều đi và chiều về khác nhau, nên code luôn tra đúng chiều của từng chặng.

### 4.2 `warehouse/energy.py`

| Hàm | Dòng | Làm gì |
|---|---|---|
| `reverse_dijkstra(grid, targets)` | 17 | Dijkstra nhiều nguồn trên đồ thị ngược: mọi ô đích đi được bắt đầu với 0; lấy ra ô `v` có khoảng cách `d` thì cập nhật mọi ô kề đi được `u` bằng `d + e(v)` |
| `energy_to_goal(grid, goal)` | 61 | `e_g`: gọi hàm trên với một đích |
| `energy_to_stations(grid, cells)` | 66 | `e_K`: gọi hàm trên với các ô trạm; không có trạm thì trả `{}` |
| `energy_map_matrix(grid, cells)` | 74 | ma trận hàng × cột của `e_K`; kệ và ô không tới được trạm nào là `None` |

**Vì sao chạy ngược?**
- Câu hỏi "từ mọi ô tới đích tốn bao nhiêu" nếu chạy xuôi phải chạy Dijkstra một lần cho mỗi ô.
- Chạy ngược từ đích thì một lần là đủ cho mọi ô.
- Trên đồ thị ngược, cạnh `v → u` mang trọng số `e(v)`: bước xuôi `u → v` phải trả chi phí đi vào `v`.

**Nhiều nguồn:** mọi trạm cùng bắt đầu với khoảng cách 0. Khi đó mỗi ô nhận khoảng cách tới **trạm
gần nhất**, không cần chạy riêng cho từng trạm rồi lấy nhỏ nhất.

**Chi tiết cài đặt:**
- Hàng đợi ưu tiên chứa `(khoảng cách, số thứ tự chèn, ô)`. Số thứ tự chèn phá hòa theo kiểu FIFO
  (R4).
- Tập `done` đánh dấu ô đã chốt. Ô lấy ra lần hai (bản cũ còn sót trong hàng đợi) thì bỏ qua.
- Ô đích là kệ hoặc nằm ngoài lưới bị bỏ qua.
- Ô không tới được đích nào thì **không có** trong kết quả. MS07 dùng `e_g.get(n, ∞)` nên ô đó bị cắt
  tỉa ngay.
- Độ phức tạp `O(N log N)` với `N` là số ô.

### 4.3 `warehouse/battery.py`: chi phí hoạt động

`ActivityCost(tau, e1, e2)` (dòng 27) là dataclass frozen, gồm:
- `tau`: thời gian di chuyển `τ_a`;
- `e1`: năng lượng trước khi tới trạm (`None` nếu không ghé trạm);
- `e2`: năng lượng sau trạm. Với `direct` là năng lượng cả chuyến; với `idle` bằng 0.

`activity_cost(activity, legs)` (dòng 83) tính chi phí từ bảng chặng, với `d` là depot, `p` là task,
`k` là trạm (đặc tả §8.1):

| Hoạt động | Lộ trình | `tau` | `e1` | `e2` |
|---|---|---|---|---|
| `direct(t)` | d → p → d | T(d,p) + T(p,d) | `None` | E(d,p) + E(p,d) |
| `pre(t, k)` | d → k → [sạc] → p → d | T(d,k) + T(k,p) + T(p,d) | E(d,k) | E(k,p) + E(p,d) |
| `post(t, k)` | d → p → k → [sạc] → d | T(d,p) + T(p,k) + T(k,d) | E(d,p) + E(p,k) | E(k,d) |
| `charge(k)` | d → k → [sạc] → d | T(d,k) + T(k,d) | E(d,k) | E(k,d) |
| `idle` | ở depot | 0 | `None` | 0 |

- Một chặng không tới được thì trả `None`. MS08 dùng điều này để loại giá trị khỏi miền (U2).
- Sai dạng hoạt động thì báo `ValueError`, ví dụ `direct` có trạm, hay `charge` có task.

### 4.4 `warehouse/battery.py`: hàm chuyển pin `F_a`

`transition(activity, cost, b, L, B, rho, mu)` (dòng 155) trả về `Transition(feasible, b_end,
b_station, charge_minutes, b_after_charge, duration)` (dòng 43). Các bước theo đúng đặc tả §8.2:

1. `tau > L` thì không khả thi: chuyến đi không vừa slot.
2. `idle`: khả thi, pin giữ nguyên, `duration = 0`.
3. `direct`: `b_end = b − e2`; khả thi khi `b_end ≥ μ`; `duration = tau`.
4. Hoạt động có ghé trạm (`pre`, `post`, `charge`):
   - `b₁ = b − e1` là pin lúc tới trạm, cần `b₁ ≥ μ`;
   - số phút sạc `Δ = min(⌈(B − b₁) / ρ⌉, L − tau)`. Phép làm tròn lên viết bằng số nguyên:
     `(B − b₁ + ρ − 1) // ρ`;
   - `b₂ = min(B, b₁ + ρ·Δ)` là pin sau khi sạc;
   - `b_end = b₂ − e2`, cần `≥ μ`;
   - `duration = tau + Δ`, không bao giờ vượt `L`.
5. Không khả thi thì `feasible=False`, `charge_minutes = 0`, `duration = tau`. Các giá trị trung gian đã
   tính được vẫn giữ lại; giá trị chưa tính là `None`.

**Vì sao chỉ cần kiểm `≥ μ` ở hai mốc?** Năng lượng mỗi bước không âm, nên trên một đoạn đường pin chỉ
giảm. Mức thấp nhất của đoạn trước trạm là lúc tới trạm; của đoạn sau trạm là lúc về depot. Kiểm hai mốc
đó là đủ để pin `≥ μ` ở mọi ô (giả định A7).

**Ba tính chất (đặc tả §8.2), là lý do mô hình đơn giản được:**
- **Tính chất 1 (đơn điệu):** pin đầu slot nhiều hơn thì pin cuối slot không ít hơn, và đã khả thi thì
  vẫn khả thi. Mỗi bước chỉ trừ hằng số hoặc lấy `min` với hằng số.
- **Tính chất 2 (sạc tối đa là trội):** sạc ít hơn `Δ` chỉ làm pin cuối slot thấp hơn, không nới ràng
  buộc nào: không có ràng buộc nào cần pin thấp, và trạm đã bị giữ cả slot (A6). Vì vậy CSP không cần
  biến "sạc bao nhiêu phút".
- **Tính chất 3 (cận trên một slot):** `F_a(b) ≤ min(B, b + ρ·L)`, vì pin chỉ tăng khi sạc, sạc tối đa
  `L` phút và không vượt `B`.

### 4.5 `warehouse/battery.py`: cận trên và hoạt động ứng viên

| Hàm | Dòng | Làm gì |
|---|---|---|
| `is_feasible(...)` | 264 | `transition(...).feasible` |
| `one_slot_upper_bound(b, L, B, rho)` | 277 | `min(B, b + ρ·L)` (Tính chất 3). MS08 dùng cho slot chưa biết hoạt động trong `BATTERY_OK` |
| `start_upper_bound(b0, B, rho, T_j, refill)` | 290 | `b̄_j = min(B, b0 + ρ·T_j)`, hoặc `B` nếu nạp đầy mỗi slot (§8.4); `T_j` là thời điểm bắt đầu slot `j`. MS08 dùng để lọc miền U3, U4 |
| `task_activities(instance, task_id)` | 305 | `[direct(t)]`, rồi `pre(t, k)`, `post(t, k)` cho từng trạm **đang bật**, theo thứ tự khai báo |
| `charge_activities(instance)` | 318 | `[charge(k)]` cho từng trạm đang bật |

**Vì sao `b̄_j` là cận trên đúng?** Trước slot `j` có `T_j` phút. Dù robot làm gì, pin tăng nhiều nhất
`ρ·T_j` và không vượt `B`. Nếu một hoạt động không khả thi ngay cả với `b̄_j`, thì theo Tính chất 1 nó
không khả thi với bất kỳ mức pin thật nào. Vì vậy loại nó khỏi miền trước khi tìm kiếm là an toàn.

## 5. Luồng dữ liệu và một lần chạy tay

```text
Grid ─► energy_to_goal / energy_to_stations ─► dict ô → năng lượng ─► MS07 (cắt tỉa), MS10 (lớp bản đồ)
LegTable ─► activity_cost(activity) ─► ActivityCost ─► transition(b, L, B, ρ, μ) ─► Transition
                                                    └► MS08 (lọc miền, BATTERY_OK), MS09 (thời gian biểu)
```

### 5.1 Energy map tới trạm K trên bản đồ demo

`energy_map_matrix(grid, [(1, 4)])` trên `data/assignment_energy.json` (dấu `.` là `None`). Depot ở
(3, 4), A ở (7, 4); hai ô chậm là (5, 4) và (6, 4):

```text
 .  .  .  .  .  .  .  .  .
 .  .  .  .  0  .  .  .  .
 .  .  .  .  1  .  .  .  .
 .  .  4  3  2  .  .  .  .
 .  .  .  .  3  4  5  6  7
16 15 14  .  4  .  6  7  8
15 14 13  .  9  .  7  8  9
14 13 12 11 10  9  8  9 10
```

- Depot cần 2 đơn vị pin để tới K, đúng số trong ARCHITECTURE §11.
- Ô chậm (5, 4) cần 4: đứng trên nó không tốn gì, chỉ trả 4 ô thường đi lên.
- Ô chậm (6, 4) cần 9: đi vào (5, 4) tốn 5, rồi thêm 4.
- A (7, 4) cần 10, không phải 1 + 9 = 14: đi vòng qua bên phải (10 ô thường) rẻ hơn đi vào hai ô chậm.

### 5.2 Kịch bản 2 của demo: R1 làm A, sạc ở K, rồi làm B

Bản đồ demo, B = 26, ρ = 1, μ = 0, ba slot dài 16, 12, 16 phút. R1 bắt đầu với 26 pin.

| Slot | Hoạt động | Chi phí `(tau, e1, e2)` | Tính | Pin cuối slot |
|---|---|---|---|---|
| 1 (16 phút) | `direct(A)` | (16, —, 16) | 16 ≤ 16; 26 − 16 = 10 ≥ 0 | 10 |
| 2 (12 phút) | `charge(K)` | (4, 2, 2) | `b₁` = 10 − 2 = 8; cần ⌈18 / 1⌉ = 18 phút, slot dư 12 − 4 = 8 nên `Δ = 8`; `b₂` = 16; về depot 16 − 2 | 14 |
| 3 (16 phút) | `direct(B)` | (12, —, 12) | 12 ≤ 16; 14 − 12 = 2 ≥ 0 | 2 |

- Nếu bỏ sạc và làm B ngay ở Slot 2: 10 − 12 = −2, không khả thi.
- Lịch này chính là ví dụ "R1: A → chỉ sạc K (10→8→16→14) → B" của ARCHITECTURE §11. Test
  `test_demo_charge_k_slot2` kiểm đúng từng số của Slot 2.

### 5.3 Instance hồi quy lỗi v1

Lưới 1 × 9, depot (0, 0), task t ở (0, 1), trạm k ở (0, 2), B = 20, b0 = 5, slot 20 phút.

- `post(t, k)` có `(tau, e1, e2) = (4, 2, 2)`:
  - `b₁` = 5 − 2 = 3;
  - cần ⌈17⌉ = 17 phút, slot dư 16 nên `Δ = 16`;
  - `b₂` = 19, về depot còn **17**.
- `pre(t, k)` cũng cho 17. `direct(t)` chỉ còn 3.

Với 17 pin, Slot 2 làm được `direct(u)` (tốn 14) và còn 3. MS08 sẽ dùng instance này để bắt lỗi của
`BATTERY_OK` bản v1.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_energy_to_goal_matches_ucs_for_every_passable_cell` | `e_g` tới A bằng chi phí UCS từ mọi ô | qua |
| `test_energy_to_stations_matches_min_ucs_and_reference_values` | `e_K` với K, L bằng UCS nhỏ nhất tới hai trạm; depot = 2; chỉ K thì K = 0 | qua |
| `test_energy_to_stations_empty_returns_empty_dict_and_all_none_matrix` | không có trạm thì `{}` và ma trận toàn `None` | qua |
| `test_energy_map_matrix_shape_shelves_and_values` | kích thước ma trận, kệ là `None` | qua |
| `test_walled_off_region_absent_from_maps_and_none_in_matrix` | vùng bị chặn kín không có trong map | qua |
| `test_weighted_entering_cost_and_special_targets` | chi phí đi vào ô chậm; đích lặp, đích là kệ hoặc ngoài lưới bị bỏ qua; không sửa danh sách đầu vào | qua |
| `test_demo_charge_k_slot2`, `test_demo_direct_and_station_modes` | các số demo ở mục 5.2; `pre`/`post(A, K)` dài 20 phút nên không vừa slot 16; `post(B, K)` | qua |
| `test_v1_regression_instance_transitions` | mục 5.3 | qua |
| `test_integer_ceiling_with_rho_4` | ρ = 4: thiếu 17 pin cần 5 phút; slot chỉ dư 2 phút thì sạc 2 phút lên 11 | qua |
| `test_reserve_mu_2_and_infeasible_intermediate_fields` | dự trữ μ = 2; giá trị trung gian khi không khả thi | qua |
| `test_idle_always_feasible_and_unreachable_legs`, `test_activity_cost_respects_directed_asymmetric_legs` | idle; chặng không tới được; chặng hai chiều khác nhau | qua |
| `test_upper_bounds`, `test_task_and_charge_activities_use_active_stations_in_order`, `test_validation_errors` | hai cận trên; chỉ trạm đang bật; tham số sai báo lỗi | qua |
| `test_transition_properties_p1_p2_p3_and_duration` | Tính chất 1, 3, `duration ≤ L` trên lưới tham số (chi phí lấy mẫu tất định), khoảng 1 giây | qua |

**Kiến trúc sư kiểm độc lập:**

| Việc | Kết quả |
|---|---|
| So energy map với Dijkstra đi xuôi tự viết, chạy từ từng ô, trên 120 lưới ngẫu nhiên (2.087 ô, 0–3 đích) | không sai ô nào, cả `e_g`, `e_K` và ma trận |
| So `transition` với bản tham chiếu thử **mọi** số phút sạc từ 0 tới `L − τ` rồi lấy pin cuối lớn nhất: 2.480.576 trường hợp (5 loại hoạt động, ρ 1–5, μ 0–3, nhiều B, L, τ, E₁, E₂, b) | không lệch: kết luận khả thi, pin cuối, Tính chất 2, Tính chất 3, `duration ≤ L`, và Δ dừng đúng khi pin đầy |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| Δ là số phút nhỏ nhất đủ để đầy pin, không phải toàn bộ thời gian dư | đặc tả §8.2: "chỉ dừng sớm khi pin đầy" | `charge_minutes` và `duration` trong thời gian biểu (MS09) đúng với thực tế |
| Không khả thi thì `duration = tau`, `charge_minutes = 0` | prompt yêu cầu giữ giá trị trung gian nhưng không sạc | chỉ dùng để hiển thị; mọi nơi đều xét `feasible` trước |
| Chặng vắng mặt trong bảng chặng được coi như không tới được | tránh `KeyError` khi bảng chặng thiếu điểm | `activity_cost` trả `None` |
| Kiểm tham số (`ρ ≥ 1`, `μ, B, L ≥ 0`) và dạng hoạt động, sai thì `ValueError` | lỗi lộ sớm, thông báo tiếng Việt | không ảnh hưởng tới lời giải |
| Energy map bỏ ô không tới được thay vì ghi vô cùng | dict gọn; người gọi dùng `.get(ô, ∞)` | MS07 viết đúng theo cách này |

Không có sai khác nào so với prompt.

## 8. Hạn chế và việc để lại cho sau

- Ở đồ án này `e(c) = τ(c)`, nên energy map trùng với bản đồ thời gian và chặng có năng lượng bằng thời
  gian. Code vẫn tách riêng `time` và `energy`; muốn đổi hệ số năng lượng chỉ cần sửa `Grid`.
- `transition` không kiểm `b ≤ B`. Người gọi (MS08, MS09) luôn giữ pin trong `[0, B]`.
- Test tính chất trong repo lấy mẫu chi phí cho nhanh; phần vét cạn do kiến trúc sư chạy (mục 6).
- `charge_activities` có trong prompt nhưng trước đây chưa có trong ARCHITECTURE §5.10; kiến trúc sư đã
  bổ sung.

## 9. Dành cho người phụ trách (TV1, TV3)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

1. Bật thêm trạm L ở (3, 2). Năng lượng tới trạm gần nhất của depot (3, 4), ô (3, 3) và ô (3, 2) thay
   đổi thế nào?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.grid import Grid; from warehouse.energy import energy_to_stations
   i = load('data/assignment_energy.json'); g = Grid.from_instance(i)
   for cells in ([(1, 4)], [(1, 4), (3, 2)]):
       e = energy_to_stations(g, cells); print(cells, e[(3, 4)], e[(3, 3)], e[(3, 2)])"
   ```

2. Đứng ở ô chậm (6, 4): cần bao nhiêu năng lượng để xuống A (7, 4), và để lên trạm K? Từ A lên K thì
   sao?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.grid import Grid
   from warehouse.energy import energy_to_goal, energy_to_stations
   i = load('data/assignment_energy.json'); g = Grid.from_instance(i)
   print(g.kind((6, 4)), energy_to_goal(g, (7, 4))[(6, 4)], energy_to_stations(g, [(1, 4)])[(6, 4)], energy_to_stations(g, [(1, 4)])[(7, 4)])"
   ```

3. Chạy lại chuỗi ba slot của mục 5.2 bằng `transition`.

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.search import build_leg_table
   from warehouse.battery import activity_cost, transition; from warehouse.models import Activity
   i = load('data/assignment_energy.json'); legs = build_leg_table(i, 'astar')
   b = 26
   for a, L in ((Activity('direct', task='A'), 16), (Activity('charge', station='K'), 12), (Activity('direct', task='B'), 16)):
       t = transition(a, activity_cost(a, legs), b, L, 26, 1, 0); print(a.kind, a.task or a.station, b, '->', t.b_end, t.feasible); b = t.b_end"
   ```

4. Tăng tốc độ sạc ρ lên 2 rồi 3 cho `charge(K)` ở Slot 2 (pin 10, slot 12 phút). Số phút sạc và pin
   cuối slot là bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.battery import ActivityCost, transition; from warehouse.models import Activity
   a = Activity('charge', station='K'); c = ActivityCost(tau=4, e1=2, e2=2)
   for rho in (1, 2, 3):
       t = transition(a, c, 10, 12, 26, rho, 0); print(rho, t.b_station, t.charge_minutes, t.b_after_charge, t.b_end)"
   ```

5. `direct(B)` từ pin 14 về còn 2. Với mức dự trữ μ = 0, 2, 3, hoạt động này còn khả thi không?

   ```bash
   uv run python -c "
   from warehouse.battery import ActivityCost, transition; from warehouse.models import Activity
   a = Activity('direct', task='B'); c = ActivityCost(tau=12, e1=None, e2=12)
   for mu in (0, 2, 3):
       print(mu, transition(a, c, 14, 16, 26, 1, mu).feasible)"
   ```

6. Tính chất 2 bằng tay: với `charge(K)` ở mục 5.2 (`b₁ = 8`, slot dư 8 phút), liệt kê pin cuối slot
   nếu chỉ sạc 0, 1, …, 8 phút.

   ```bash
   uv run python -c "
   b1, B, rho, E2, slack = 8, 26, 1, 2, 8
   print([min(B, b1 + rho * d) - E2 for d in range(slack + 1)])"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | chỉ K: `2 3 4`; thêm L: `2 1 0` | depot cách cả K lẫn L 2 bước nên không đổi; ô gần L được lợi; trạm L tự nó bằng 0 |
| 2 | `slow 1 9 10` | đứng ở ô chậm không tốn gì: xuống A chỉ trả 1. Lên K phải đi vào (5, 4) chậm (5) rồi 4 ô thường. Từ A đi vòng 10 ô thường rẻ hơn đi vào hai ô chậm (14) |
| 3 | `direct A 26 -> 10`, `charge K 10 -> 14`, `direct B 14 -> 2`, cả ba `True` | mục 5.2 |
| 4 | ρ = 1: `8 8 16 14`; ρ = 2: `8 8 24 22`; ρ = 3: `8 6 26 24` | ρ = 3 cần ⌈18/3⌉ = 6 phút là đầy, nên dừng sớm dù slot còn dư 8 phút |
| 5 | `0 True`, `2 True`, `3 False` | pin về depot là 2; cần `≥ μ` |
| 6 | `[6, 7, …, 14]` | sạc càng lâu pin cuối càng cao; ràng buộc nào cũng thích pin cao, nên luôn sạc tối đa (Tính chất 2) |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Energy map dùng để làm gì?
  **Gợi ý:** `e_g(c)` là pin tối thiểu để từ `c` tới đích, `e_K(c)` là pin tối thiểu để tới trạm gần
  nhất. Khi tìm đường có pin (MS07), một trạng thái `(c, b)` có `b − μ` nhỏ hơn cả hai thì chắc chắn
  không cứu được: không tới đích, cũng không tới trạm để sạc. Ta cắt nó ngay. Tab 2 còn vẽ `e_K` thành
  một lớp trên bản đồ.
- **Hỏi:** Vì sao chạy Dijkstra ngược mà không chạy xuôi?
  **Gợi ý:** Cần khoảng cách từ **mọi** ô tới một đích (hoặc tập trạm). Chạy ngược từ đích một lần cho đủ
  mọi ô; chạy xuôi phải chạy từ từng ô. Với nhiều trạm, cho mọi trạm cùng bắt đầu ở 0 là có ngay khoảng
  cách tới trạm gần nhất.
- **Hỏi:** Vì sao ở ô chậm (6, 4) đi xuống A chỉ tốn 1?
  **Gợi ý:** Mô hình tính chi phí của **ô được đi vào**, không phải ô đang đứng. A là ô thường nên tốn 1.
  Chiều ngược lại, từ A đi lên (6, 4) tốn 5.
- **Hỏi:** Vì sao không có biến "sạc bao nhiêu phút" trong CSP?
  **Gợi ý:** Tính chất 2: sạc nhiều hơn chỉ làm pin cuối slot cao hơn. Không ràng buộc nào cần pin thấp,
  và trạm đã bị giữ cả slot. Vì vậy luôn sạc tối đa, và miền của CSP vẫn hữu hạn và nhỏ.
- **Hỏi:** Vì sao chỉ kiểm pin `≥ μ` ở lúc tới trạm và lúc về depot, không kiểm từng ô?
  **Gợi ý:** Mỗi bước tốn năng lượng không âm, nên trên một đoạn đường pin chỉ giảm. Điểm thấp nhất của
  mỗi đoạn là điểm cuối đoạn: tới trạm, hoặc về depot.
- **Hỏi:** Số phút sạc có thể lẻ không?
  **Gợi ý:** Không. Sạc tính theo phút nguyên: `Δ = min(⌈(B − b₁)/ρ⌉, L − τ)`. Code làm tròn lên bằng
  `(B − b₁ + ρ − 1) // ρ`, không dùng số thực. Pin sau sạc lấy `min` với `B` nên không vượt dung lượng.
- **Hỏi:** `start_upper_bound` và `one_slot_upper_bound` khác nhau ở đâu?
  **Gợi ý:** `start_upper_bound` là pin lạc quan nhất ở **đầu** slot `j`, tính từ `b0` cộng mọi phút
  trước đó (hoặc `B` nếu nạp đầy mỗi slot); dùng để lọc miền trước khi giải. `one_slot_upper_bound` là pin
  lạc quan nhất sau **một** slot chưa biết làm gì; dùng trong `BATTERY_OK` khi lịch mới gán một phần.
  Cả hai đúng nhờ Tính chất 1 và 3.
- **Hỏi:** `pre(A, K)` trên bản đồ demo có dùng được không?
  **Gợi ý:** Không ở slot 16 phút: chuyến đi qua K rồi tới A rồi về mất 20 phút, lớn hơn 16. Đây là ràng
  buộc thời gian (U2), không liên quan tới pin.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_energy_map.py tests/test_battery.py
```

Milestone này chưa có giao diện. Lớp energy map và biểu đồ pin sẽ xuất hiện ở tab 2 (MS10). Khi thuyết
trình phần mô hình pin, nên dùng bảng ở mục 5.2: nó giải thích trọn một lần sạc chỉ bằng phép cộng trừ.
