# MS02 — Bộ giải CSP tổng quát với ràng buộc toàn cục: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV2 học sâu phần này; cả nhóm đọc để hiểu luồng.
> Commit: tag `ms02` · Prompt: [`MS02-csp-solver.md`](../antigravity/prompts/MS02-csp-solver.md) ·
> Hand-off: [`MS02-handoff.md`](MS02-handoff.md)

## 1. Tóm tắt

- `warehouse/csp.py` là bộ giải CSP không biết gì về kho hàng: nhận biến, miền, ràng buộc đôi và ràng
  buộc toàn cục, trả về `SolveResult`. Cả CSP Base (MS03) và CSP có pin (MS08) đều giải bằng nó.
- Ba phương pháp tự cài: `bt` (quay lui), `bt_mrv` (quay lui + chọn biến ít giá trị hợp lệ nhất),
  `bt_mrv_fc` (thêm forward checking).
- Hỗ trợ **ràng buộc toàn cục** (`global_checks`): một hàm xét nhiều biến cùng lúc trên phép gán dở
  dang. Đây là chỗ để ràng buộc pin xuyên slot (C5, `BATTERY_OK`) cắm vào ở MS08.
- Phân biệt rõ ba kết luận: `solved`, `infeasible` (đã chứng minh vô nghiệm), `timeout` (hết giờ, chưa
  kết luận).
- 47 test mới, tổng cộng 162 test. Kiến trúc sư so độc lập 9.000 lần giải với một bộ giải tham chiếu và
  duyệt vét cạn, không lệch lần nào.

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 15 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 162 passed (khoảng 0,35 giây) |

Số `(calls, backtracks)` tính tay (prompt §5.1), code cho ra đúng từng số:

| Bài | `bt` | `bt_mrv` | `bt_mrv_fc` | Kết luận |
|---|---|---|---|---|
| Tam giác tô 2 màu | (5, 4) | (5, 4) | (3, 2) | vô nghiệm |
| Tổng ≤ 3, miền [3, 2, 1] | (8, 4) | (8, 4) | (5, 1) | a = b = c = 1 |
| Tổng ≤ 2, miền [3, 2, 1] | (4, 3) | (4, 3) | (2, 1) | vô nghiệm |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đề bài / đặc tả §, checklist §21) | Hiện thực ở đâu (file:hàm) | Bằng chứng (test) |
|---|---|---|
| Đề Module 2: tự cài Backtracking, + MRV, + MRV + Forward Checking | `csp.solve`, `_select_variable`, `_forward_check` | 47 test trong `tests/test_csp.py`; `test_architecture.py` chặn thư viện CSP có sẵn |
| Đề: báo được vô nghiệm, không chỉ "không tìm thấy" | `solve` trả `infeasible` khi duyệt hết cây | `test_pigeonhole_infeasible_vs_timeout`, `test_australia_map_coloring_3_and_2_colors` |
| §8.6: ràng buộc nhiều biến kiểm trên phép gán dở dang; FC lọc cả trên chúng | `_is_consistent`, `_forward_check` | `test_hand_traced_global_sum_le_3`, `test_global_check_observes_pruned_domains_in_forward_check` |
| §14.3: `solve(csp, method, time_limit_s=10)`; `binary_constraints`; `global_checks` | `csp.solve` | các test trên |
| §14.4: đếm `calls` mỗi lần vào hàm đệ quy, `backtracks` mỗi lần lời gọi con thất bại | `_recurse` | 9 ca đếm tay |
| C7: thất bại ở gốc không tính backtrack; miền rỗng ban đầu cho `calls = 0` | `_recurse` (dòng 260–262), `solve` (dòng 121–131) | `test_empty_initial_domain_returns_zero_calls_and_backtracks` |
| C8: `bt_mrv` đếm giá trị **hợp lệ** so với phép gán hiện tại | `_select_variable` | `test_bt_mrv_counts_legal_values_not_raw_domain_size` |
| Phân biệt hết giờ với vô nghiệm | `_Timeout`, `solve` | `test_pigeonhole_infeasible_vs_timeout`, `test_zero_time_limit_times_out_immediately` |

## 3. Cây thư mục thay đổi

```text
+ warehouse/csp.py                  bộ giải CSP
+ tests/test_csp.py                 47 test
+ docs/milestones/MS02-handoff.md   ghi chú bàn giao của Antigravity
```

## 4. Giải thích từng file

### 4.1 `warehouse/csp.py`

**Vai trò.** Tầng giữa của kiến trúc: `scheduling.py` (MS03) và `scheduling_energy.py` (MS08) dựng một
`CSP` rồi gọi `solve`; `planner.py` đọc `SolveResult`. File chỉ import thư viện chuẩn và
`warehouse.models`, và không chứa kiến thức gì về kho, robot hay pin.

**Dữ liệu vào** (kiểu `CSP` trong `models.py`):

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `variables` | list | thứ tự khai báo; dùng để phá hoà |
| `domains` | dict biến → list | thứ tự giá trị trong list là thứ tự thử |
| `binary_constraints` | list `(x, y, fn(val_x, val_y))` | nhiều ràng buộc có thể nối cùng một cặp |
| `global_checks` | list `(scope, fn(assignment, domains))` | `scope` là frozenset biến; `fn` nhận phép gán **dở dang** và chỉ được trả False khi chắc chắn không có cách gán tiếp nào thỏa |

**API public:** `METHODS = ("bt", "bt_mrv", "bt_mrv_fc")` (dòng 33) và
`solve(csp, method, time_limit_s=10) -> SolveResult` (dòng 83). `time_limit_s=None` là không giới hạn.

**Các bước của `solve`:**

1. `_validate_csp` (dòng 53): phương pháp phải thuộc `METHODS`; không có biến trùng; biến nào cũng có
   miền; mọi biến nhắc tới trong ràng buộc phải có trong `variables`. Sai thì `ValueError` tiếng Việt.
2. Có biến nào miền rỗng thì trả ngay `infeasible`, `calls = 0`, `backtracks = 0` (C7).
3. Lập chỉ mục:
   - `arcs[v]` (dòng 134–142): mọi ràng buộc đôi chạm v, cả hai chiều. Với chiều ngược (y, x), hàm được
     đảo đối số bằng `_flip`, để lúc dùng luôn gọi `fn(giá trị của v, giá trị của biến kia)`.
   - `global_checks_by_var[v]` (dòng 146–152): các ràng buộc toàn cục có v trong scope, kèm scope sắp
     theo thứ tự khai báo. Nhờ chỉ mục này, gán một biến ngoài scope không bao giờ gọi tới hàm kiểm.
4. Chép miền đầu vào thành list mới rồi gọi `_recurse({}, miền, depth=0)`. Nếu `_Timeout` được ném ra
   thì trả `timeout` với phép gán rỗng.

**Các hàm bên trong `solve`:**

| Hàm | Dòng | Làm gì |
|---|---|---|
| `_is_consistent(var, val, assignment, domains)` | 159 | mọi ràng buộc đôi giữa var và biến **đã gán** đều đúng, và mọi ràng buộc toàn cục có var trong scope trả True trên `assignment ∪ {var: val}` |
| `_degree(var, assignment)` | 179 | số ràng buộc đôi nối var với biến **chưa gán** |
| `_select_variable(assignment, domains)` | 182 | chọn biến kế tiếp (bảng dưới) |
| `_forward_check(var, val, assignment, domains)` | 203 | lọc miền các biến chưa gán sau khi gán var = val; có miền rỗng thì trả `None` |
| `_recurse(assignment, domains, depth)` | 229 | hàm quay lui đệ quy |

**Cách chọn biến:**

| Phương pháp | Khoá nhỏ nhất được chọn |
|---|---|
| `bt` | biến chưa gán đầu tiên theo thứ tự khai báo |
| `bt_mrv` | (số giá trị hợp lệ, −bậc, thứ tự khai báo); số giá trị hợp lệ đếm bằng `_is_consistent` trên miền hiện tại (C8) |
| `bt_mrv_fc` | (kích thước miền hiện tại, −bậc, thứ tự khai báo); miền đã được forward checking lọc sẵn |

**Quay lui** (`_recurse`, viết lại bằng lời):

```text
calls += 1; nếu quá hạn thì ném _Timeout
nếu mọi biến đã gán: trả về bản chép của phép gán
var = biến được chọn
với mỗi val trong miền hiện tại của var (theo thứ tự):
    nếu không _is_consistent: thử giá trị kế
    gán var = val
    nếu là bt_mrv_fc: lọc miền bằng _forward_check; có miền rỗng thì bỏ gán, thử giá trị kế
                      (không có lời gọi đệ quy nào, nên không tăng calls)
    gọi đệ quy với độ sâu + 1; có lời giải thì trả về ngay
    bỏ gán var
nếu depth > 0: backtracks += 1   (thất bại ở gốc không tính, C7)
trả None
```

**Forward checking** (`_forward_check`):

1. Chép nông dict miền (copy-on-write), đặt miền của var thành `[val]`.
2. Với mỗi biến chưa gán Z nối với var bằng ràng buộc đôi: giữ các w có `fn(val, w)` đúng.
3. Với mỗi ràng buộc toàn cục có var trong scope, với từng biến chưa gán Z trong scope (theo thứ tự khai
   báo): giữ các w có `fn(assignment ∪ {Z: w}, miền đang lọc)` đúng.
4. Miền nào rỗng thì dừng và trả `None`. Danh sách miền cũ không bị sửa, chỉ được thay bằng list mới.

**Độ phức tạp:** trường hợp xấu nhất là hàm mũ theo số biến (n biến, d giá trị mỗi biến: O(dⁿ) nút).
Mỗi nút tốn thêm:
- `bt_mrv`: O(n · d · c) để đếm giá trị hợp lệ, với c là chi phí một lần `_is_consistent`;
- `bt_mrv_fc`: O(d · e) cho mỗi lần lọc, với e là số ràng buộc chạm biến vừa gán.

**Chi tiết dễ bị hỏi:**

- **Vì sao kiểm ràng buộc toàn cục trên phép gán dở dang mà vẫn không bỏ sót lời giải?** Hàm kiểm chỉ
  được trả False khi *không có cách gán tiếp nào* thỏa được nó. Nhánh bị cắt vì thế không chứa lời giải,
  nên bộ giải vẫn đầy đủ. Ở MS08, `BATTERY_OK` đạt điều này nhờ Tính chất 1 (hàm chuyển pin đơn điệu) và
  Tính chất 3 (thay slot chưa biết bằng cận trên lạc quan) của đặc tả §8.6.
- **Vì sao `bt_mrv` không dùng kích thước miền?** Không có forward checking thì miền không bị lọc, nên
  kích thước miền không phản ánh ràng buộc. C8 yêu cầu đếm giá trị thật sự hợp lệ với phép gán hiện tại.
  Test `test_bt_mrv_counts_legal_values_not_raw_domain_size` dựng một ca mà hai cách đếm chọn hai biến
  khác nhau.
- **Phá hoà theo bậc:** khi hai biến cùng số giá trị, biến dính nhiều ràng buộc với biến chưa gán được
  chọn trước, để thất bại sớm. Ví dụ tô màu nước Úc: `bt_mrv` chọn SA (bậc 5) đầu tiên.
- **Vì sao gặp wipe-out trong FC không tăng `calls`?** Lọc rỗng xảy ra trước khi gọi đệ quy, nên không
  có lời gọi con nào. Đây là lý do `bt_mrv_fc` thường có `calls` nhỏ hơn hẳn.
- **Thất bại ở gốc không tính backtrack (C7):** `backtracks` đếm số lần một lời gọi con báo thất bại
  về cho lời gọi cha. Lời gọi gốc không có cha.
- **Hết giờ** được kiểm ở đầu mỗi lời gọi bằng `time.perf_counter() >= deadline`. Dùng `>=` (prompt
  ghi `>`) để `time_limit_s=0` chắc chắn hết giờ ngay lời gọi đầu, kể cả khi hai lần đọc đồng hồ rơi
  vào cùng một tích tắc.
- **Ràng buộc đôi trên chính một biến** (`(x, x, fn)`) được coi là ràng buộc một biến: kiểm
  `fn(val, val)` trong `_is_consistent`. Đây là phần mở rộng nhỏ, pseudocode không nhắc tới.
- Miền đầu vào không bao giờ bị sửa: lúc bắt đầu chép thành list mới, còn FC thay list mới chứ không xoá
  phần tử trong list cũ. Test so sánh cả nội dung lẫn `id` của từng list miền.

### 4.2 `tests/test_csp.py`

| Nhóm | Số test | Kiểm gì |
|---|---|---|
| Số đếm tính tay | 9 | 3 bài × 3 phương pháp, đúng từng `(calls, backtracks)` |
| N-queens n = 1..8 | 8 | 3 phương pháp cùng kết luận; n = 2, 3 vô nghiệm; lời giải hợp lệ |
| Tô màu nước Úc | 1 | 3 màu có nghiệm hợp lệ; 2 màu vô nghiệm |
| Miền rỗng ban đầu | 6 | `infeasible`, `calls = 0`, `backtracks = 0` |
| Hết giờ và vô nghiệm | 4 | pigeonhole n = 5 vô nghiệm; n = 10 với giới hạn 0,01 giây cho `timeout`; giới hạn 0 cho `calls = 1` |
| Không sửa miền đầu vào | 1 | so nội dung và `id` của list |
| Phạm vi ràng buộc toàn cục | 5 | gán biến ngoài scope không gọi hàm kiểm |
| 120 CSP tô màu ngẫu nhiên | 1 | 3 phương pháp cùng kết luận; lời giải hợp lệ |
| Đầu vào sai | 6 | phương pháp lạ (5 tên), cấu trúc CSP sai |
| Bổ sung | 6 | ràng buộc không đối xứng và nhiều ràng buộc cùng cặp; MRV đếm giá trị hợp lệ; phá hoà theo bậc; global check thấy miền đã lọc; tất định; CSP không có biến |

## 5. Luồng dữ liệu và một lần chạy tay

Luồng: bộ dựng CSP (MS03, MS08) → `CSP` → `solve(csp, method, time_limit_s)` → `SolveResult(method,
status, assignment, calls, backtracks, time_ms)` → planner.

**Tam giác tô 2 màu với `bt`.** Biến X, Y, Z; miền [1, 2]; ràng buộc X≠Y, Y≠Z, X≠Z.

| Lời gọi | Độ sâu | Phép gán khi vào | Diễn biến | backtracks sau đó |
|---|---|---|---|---|
| 1 | 0 | {} | chọn X; thử X = 1, gọi tiếp | 0 |
| 2 | 1 | {X: 1} | Y = 1 sai (X≠Y); Y = 2 đúng, gọi tiếp | 0 |
| 3 | 2 | {X: 1, Y: 2} | Z = 1 sai (X≠Z), Z = 2 sai (Y≠Z); hết giá trị | 1 |
| — | 1 | — | lời gọi 2 hết giá trị của Y | 2 |
| 4 | 1 | {X: 2} | Y = 1 đúng, gọi tiếp | 2 |
| 5 | 2 | {X: 2, Y: 1} | Z = 1 sai, Z = 2 sai | 3 |
| — | 1 | — | lời gọi 4: Y = 2 sai; hết giá trị | 4 |
| — | 0 | — | gốc hết giá trị của X: vô nghiệm, không tính backtrack | 4 |

Kết quả `(calls, backtracks)` = (5, 4). `bt_mrv` cho cùng số: mọi biến có 2 giá trị hợp lệ và cùng bậc
nên thứ tự chọn giống `bt`.

**Cùng bài với `bt_mrv_fc`:**

| Lời gọi | Độ sâu | Diễn biến |
|---|---|---|
| 1 | 0 | X = 1: FC lọc Y → [2], Z → [2]; gọi tiếp |
| 2 | 1 | chọn Y; Y = 2: FC lọc Z → [] (wipe-out), không gọi đệ quy; hết giá trị → backtracks = 1 |
| 3 | 1 | (sau khi gốc thử X = 2: Y → [1], Z → [1]) Y = 1: FC lọc Z → []; hết giá trị → backtracks = 2 |

Kết quả (3, 2): mỗi lần wipe-out tiết kiệm một lời gọi đệ quy.

**Tổng ≤ 3 với `bt_mrv_fc`.** Biến a, b, c; miền [3, 2, 1] theo đúng thứ tự này; một ràng buộc toàn cục
trên {a, b, c}: tổng các giá trị đã gán ≤ 3.

| Lời gọi | Độ sâu | Diễn biến |
|---|---|---|
| 1 | 0 | a = 3: FC xét b, không w nào có 3 + w ≤ 3 → wipe-out. a = 2: b → [1], c → [1]; gọi tiếp |
| 2 | 1 | b = 1: FC xét c, 2 + 1 + w > 3 với mọi w → wipe-out; hết giá trị → backtracks = 1 |
| 3 | 1 | (gốc thử a = 1: b → [2, 1], c → [2, 1]) b = 2: c → [] wipe-out; b = 1: c → [1]; gọi tiếp |
| 4 | 2 | c = 1 hợp lệ, không còn biến nào để lọc; gọi tiếp |
| 5 | 3 | đã gán đủ 3 biến: trả lời giải {a: 1, b: 1, c: 1} |

Kết quả (5, 1). Với `bt`, các nhánh sai chỉ bị phát hiện khi đã gán biến tiếp theo, nên cần (8, 4).

## 6. Bằng chứng kiểm thử

**Test tự động:** 47 test của `tests/test_csp.py` đều qua (bảng ở mục 4.2); tổng bộ test 162 test.

**Số liệu tham khảo** (`(calls, backtracks)`, chạy bằng lệnh ở mục 9.1 và 10):

| Bài | `bt` | `bt_mrv` | `bt_mrv_fc` |
|---|---|---|---|
| 4 quân hậu | (9, 4) | (9, 4) | (7, 2) |
| 6 quân hậu | (32, 25) | (28, 21) | (20, 13) |
| 8 quân hậu | (114, 105) | (76, 67) | (53, 44) |
| Nước Úc, 2 màu (vô nghiệm) | (11, 10) | (5, 4) | (3, 2) |
| Pigeonhole 6 bồ câu, 5 chuồng (vô nghiệm) | (326, 325) | (326, 325) | (206, 205) |

Trên pigeonhole, MRV không giảm được `calls`: mọi biến luôn đối xứng như nhau. MRV còn làm chậm hơn,
vì mỗi nút phải đếm giá trị hợp lệ của mọi biến chưa gán. Với 7 bồ câu, trên máy kiến trúc sư `bt_mrv`
mất khoảng 13 ms, còn `bt` khoảng 4 ms.

**Kiểm chứng độc lập của kiến trúc sư:** một bộ giải viết lại theo đúng pseudocode của prompt, kèm duyệt
vét cạn, so với code của dự án trên 3.000 CSP ngẫu nhiên × 3 phương pháp (9.000 lần giải):
- 1–6 biến, miền 0–4 giá trị theo thứ tự ngẫu nhiên;
- ràng buộc đôi ≠, <, ≤, |a − b| ≠ 1, a + b ≠ 4, có cặp bị nhiều ràng buộc;
- 4 loại ràng buộc toàn cục: tổng ≤ k, đôi một khác nhau, tổng = k khi đủ scope, và loại đọc miền hiện
  tại để lấy cận dưới (giống cách `BATTERY_OK` dùng miền).

Kết quả: không lệch lần nào ở `status`, phép gán, `calls`, `backtracks`; không kết luận sai so với duyệt
vét cạn; miền đầu vào không bị sửa lần nào.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| Hết giờ kiểm bằng `>=` thay vì `>` | `time_limit_s=0` phải hết giờ ngay lời gọi đầu tiên | khác pseudocode một ký tự; hand-off đã ghi |
| Ràng buộc toàn cục nhận cả `domains` | ràng buộc pin (MS08) cần miền hiện tại để tính cận lạc quan cho slot chưa biết | hàm kiểm phải coi `domains` là chỉ đọc |
| Lập chỉ mục ràng buộc toàn cục theo từng biến | gán biến ngoài scope không gọi hàm kiểm (tiết kiệm thời gian với `BATTERY_OK`) | có test đếm số lần gọi |
| Bậc đếm theo số ràng buộc, không theo số biến láng giềng | đúng định nghĩa trong prompt | hai ràng buộc trên cùng cặp tính bậc 2 |
| Kiểm tra cấu trúc CSP trước khi giải (`ValueError`) | lỗi dựng CSP ở MS03, MS08 bị báo sớm, rõ ràng | thêm test `test_invalid_csp_structure_raises_value_error` |
| Hỗ trợ ràng buộc trên chính một biến `(x, x, fn)` | tiện cho bộ dựng CSP | không ảnh hưởng số đếm của các bài chuẩn |

## 8. Hạn chế và việc để lại cho sau

- Bộ giải viết theo kiểu đệ quy nên dừng ở khoảng 990 biến (giới hạn đệ quy mặc định 1000 của Python;
  từ 1000 biến trở lên thì ném `RecursionError`). CSP lớn nhất trong dự án chỉ vài chục biến (Exp 2:
  tối đa 12 task).
- `bt_mrv` tốn thời gian cho mỗi nút vì phải đếm giá trị hợp lệ của mọi biến chưa gán. Với ràng buộc
  toàn cục đắt như `BATTERY_OK`, `bt_mrv` có thể chậm hơn `bt` dù ít `calls` hơn. Exp 2+ sẽ đo điều này.
- Ràng buộc toàn cục phải "an toàn" (chỉ trả False khi chắc chắn không thể hoàn tất). Bộ giải không kiểm
  được điều này; nếu một hàm kiểm trả False sai thì bộ giải sẽ báo vô nghiệm sai. Trách nhiệm thuộc về bộ
  dựng CSP (MS08 có bộ duyệt vét cạn độc lập để bắt lỗi kiểu này).
- Test `test_unknown_method_raises_value_error` đang coi `"mac"` là phương pháp không hợp lệ. MS13 thêm
  `mac` thì phải bỏ `"mac"` khỏi danh sách này; prompt MS13 đã ghi rõ.
- `time_ms` gồm cả bước lập chỉ mục ràng buộc trong `solve`, không gồm việc dựng `CSP`.

## 9. Dành cho người phụ trách (TV2)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Đoán `(calls, backtracks)` trước khi chạy, rồi so với bảng đáp án ở cuối mục.

1. Tam giác X, Y, Z với **3** màu: cả 3 phương pháp cho bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.models import CSP; from warehouse.csp import solve, METHODS
   ne = lambda a, b: a != b
   csp = CSP(list('XYZ'), {v: [1, 2, 3] for v in 'XYZ'}, [('X', 'Y', ne), ('Y', 'Z', ne), ('X', 'Z', ne)])
   for m in METHODS:
       r = solve(csp, m, None); print(m, r.status, r.calls, r.backtracks, r.assignment)"
   ```

2. Bài tổng ≤ 3 nhưng miền xếp theo thứ tự **[1, 2, 3]**:

   ```bash
   uv run python -c "
   from warehouse.models import CSP; from warehouse.csp import solve, METHODS
   csp = CSP(list('abc'), {v: [1, 2, 3] for v in 'abc'}, [], [(frozenset('abc'), lambda a, d: sum(a.values()) <= 3)])
   for m in METHODS:
       r = solve(csp, m, None); print(m, r.status, r.calls, r.backtracks)"
   ```

3. Tô màu nước Úc với 2 màu: phương pháp nào chứng minh vô nghiệm nhanh nhất, và biến đầu tiên `bt_mrv`
   chọn là gì?

   ```bash
   uv run python -c "
   from warehouse.models import CSP; from warehouse.csp import solve, METHODS
   vs = ['WA', 'NT', 'Q', 'NSW', 'V', 'SA', 'T']
   E = [('WA','NT'), ('WA','SA'), ('NT','SA'), ('NT','Q'), ('SA','Q'), ('SA','NSW'), ('SA','V'), ('Q','NSW'), ('NSW','V')]
   for k in (3, 2):
       csp = CSP(vs, {v: list('RGB'[:k]) for v in vs}, [(a, b, lambda x, y: x != y) for a, b in E])
       for m in METHODS:
           r = solve(csp, m, None); print(k, m, r.status, r.calls, r.backtracks, list(r.assignment)[:1])"
   ```

4. Một biến có miền rỗng, và giới hạn thời gian bằng 0:

   ```bash
   uv run python -c "
   from warehouse.models import CSP; from warehouse.csp import solve
   print(solve(CSP(['A', 'B'], {'A': [1], 'B': []}), 'bt').calls)
   print(solve(CSP(['A'], {'A': [1]}), 'bt', time_limit_s=0).status)"
   ```

5. Pigeonhole 7 bồ câu, 6 chuồng: so `calls` và thời gian của 3 phương pháp.

   ```bash
   uv run python -c "
   from warehouse.models import CSP; from warehouse.csp import solve, METHODS
   n = 6; V = list(range(n + 1))
   csp = CSP(V, {i: list(range(n)) for i in V}, [(i, j, lambda a, b: a != b) for i in V for j in V if i < j])
   for m in METHODS:
       r = solve(csp, m, None); print(m, r.status, r.calls, r.backtracks, round(r.time_ms, 1), 'ms')"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | cả 3: `solved 4 0 {'X': 1, 'Y': 2, 'Z': 3}` | không giá trị nào phải thử lại; 4 lời gọi = 3 lần gán + 1 lời gọi thấy đã gán đủ |
| 2 | cả 3: `solved 4 0` | giá trị nhỏ được thử trước nên lần đầu đã đúng; thứ tự giá trị quan trọng không kém thứ tự biến |
| 3 | 3 màu: cả 3 phương pháp `solved 8 0`; 2 màu: `bt` (11, 10), `bt_mrv` (5, 4), `bt_mrv_fc` (3, 2); biến đầu của `bt_mrv` là `SA` | SA có bậc 5, cao nhất, nên thắng khi hoà số giá trị hợp lệ |
| 4 | `0` rồi `timeout` | C7: miền rỗng cho `calls = 0`; giới hạn 0 hết giờ ngay lời gọi đầu |
| 5 | `bt` (1957, 1956), `bt_mrv` (1957, 1956) nhưng chậm hơn khoảng 3 lần (thời gian đổi theo máy), `bt_mrv_fc` (1237, 1236) | bài đối xứng nên MRV không chọn được biến nào "khó" hơn, chỉ tốn thêm công đếm |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Ba phương pháp khác nhau ở đâu?
  **Gợi ý:** `bt` chọn biến theo thứ tự khai báo. `bt_mrv` chọn biến còn ít giá trị hợp lệ nhất (thất bại
  sớm). `bt_mrv_fc` thêm bước lọc miền các biến chưa gán ngay sau mỗi phép gán, nên phát hiện ngõ cụt
  trước khi gọi đệ quy.
- **Hỏi:** `calls` và `backtracks` đếm thế nào?
  **Gợi ý:** `calls` cộng 1 mỗi lần vào hàm đệ quy. `backtracks` cộng 1 mỗi lần một lời gọi không phải gốc
  thử hết giá trị mà không thành công. Thất bại ở gốc không tính (C7).
- **Hỏi:** Vì sao FC thường có `calls` nhỏ hơn?
  **Gợi ý:** Khi FC lọc rỗng một miền, giá trị đó bị loại ngay mà không tạo lời gọi đệ quy. Ví dụ tam
  giác 2 màu: 3 lời gọi so với 5.
- **Hỏi:** MRV của `bt_mrv` và của `bt_mrv_fc` khác nhau thế nào?
  **Gợi ý:** `bt_mrv` không có miền đã lọc nên phải đếm số giá trị qua được `_is_consistent` với phép gán
  hiện tại (C8). `bt_mrv_fc` dùng luôn kích thước miền vì FC đã lọc sẵn.
- **Hỏi:** Ràng buộc toàn cục là gì, vì sao cần?
  **Gợi ý:** Hàm xét nhiều biến cùng lúc, như "pin của robot không âm qua mọi slot". Ràng buộc này không
  tách được thành các cặp. Bộ giải gọi nó mỗi khi gán một biến trong scope, trên phép gán dở dang.
- **Hỏi:** Kiểm trên phép gán dở dang có làm mất lời giải không?
  **Gợi ý:** Không, nếu hàm kiểm chỉ trả False khi không có cách gán tiếp nào thỏa được. Với pin, điều
  này dựa trên Tính chất 1 và 3 của §8.6 (dùng cận trên lạc quan cho các slot chưa biết).
- **Hỏi:** Làm sao phân biệt "vô nghiệm" với "hết giờ"?
  **Gợi ý:** Vô nghiệm nghĩa là đã duyệt hết cây mà không có lời giải. Hết giờ thì bộ giải dừng giữa chừng
  bằng một ngoại lệ nội bộ và trả `timeout` với phép gán rỗng, chưa kết luận gì.
- **Hỏi:** Bộ giải có đầy đủ (complete) không?
  **Gợi ý:** Có, khi không hết giờ: mọi nhánh chỉ bị cắt khi chắc chắn không chứa lời giải (ràng buộc
  đôi sai, FC lọc rỗng, hoặc ràng buộc toàn cục an toàn trả False). Test 120 CSP ngẫu nhiên và so sánh
  vét cạn của kiến trúc sư xác nhận điều này.
- **Hỏi:** Vì sao phải phá hoà theo bậc rồi thứ tự khai báo?
  **Gợi ý:** Bậc lớn giúp thất bại sớm. Thứ tự khai báo làm kết quả tất định: chạy lại luôn ra cùng
  `calls`, `backtracks` và cùng lời giải, nên thí nghiệm tái lập được.

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_csp.py
```

In lại bảng đếm tính tay (mục 1):

```bash
uv run python -c "
from warehouse.models import CSP; from warehouse.csp import solve, METHODS
ne = lambda a, b: a != b
tri = CSP(list('XYZ'), {v: [1, 2] for v in 'XYZ'}, [('X', 'Y', ne), ('Y', 'Z', ne), ('X', 'Z', ne)])
def s(k): return CSP(list('abc'), {v: [3, 2, 1] for v in 'abc'}, [], [(frozenset('abc'), lambda a, d: sum(a.values()) <= k)])
for name, csp in (('tam giac', tri), ('tong<=3', s(3)), ('tong<=2', s(2))):
    for m in METHODS:
        r = solve(csp, m, None); print(name, m, r.status, (r.calls, r.backtracks))"
```
