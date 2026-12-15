# MS07 — Tìm đường có pin trên không gian (ô, pin): mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV1 học sâu phần này; cả nhóm đọc để trả lời câu "robot có tới được đích với pin
> hiện có không, và phải ghé trạm nào".
> Commit: tag `ms07` · Prompt: [`MS07-energy-search.md`](../antigravity/prompts/MS07-energy-search.md) ·
> Hand-off: [`MS07-handoff.md`](MS07-handoff.md)

## 1. Tóm tắt

- `warehouse/search_energy.py` có một hàm công khai, `energy_search`. Hàm này giải bài toán con 1b của
  đặc tả §7: tìm đường từ `start` tới `goal` khi robot có pin, được sạc ở các trạm đang bật, và pin
  không bao giờ xuống dưới mức dự trữ μ.
- Trạng thái là cặp (ô, pin). Cả 5 thuật toán của MS01 (BFS, DFS, UCS, Greedy, A*) chạy trên không gian
  này. Có hai cách cắt tỉa bật/tắt được: theo **energy map** (MS06) và theo **trội** (dominance).
- Kết quả cho biết một trong 4 kết luận:
  - `no_charge`: tới được mà không cần sạc;
  - `with_charge`: tới được nhờ sạc;
  - `no_path`: không có đường trên lưới;
  - `insufficient_battery`: có đường nhưng không đủ pin.
- Đây là truy vấn độc lập: dùng cho ô "Tìm đường có pin" ở tab 2 (MS10) và cho Exp 1+ (MS11).
  `planner.py` không gọi nó; test kiến trúc kiểm điều này.
- Không có vòng sửa. 60 test mới, tổng cộng 306 test.

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 44 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 306 passed (khoảng 25 giây) |
| lệnh nghiệm thu của prompt (depot, pin 5 → A, cả 5 thuật toán) | đều ra `with_charge 19 7` |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đặc tả §) | Hiện thực ở đâu | Bằng chứng (test) |
|---|---|---|
| §7: trạng thái (ô, pin); đi sang ô kề nếu pin còn `≥ μ`; sạc 1 phút ở trạm đang bật | `_successors` | `test_demo_b5_to_a_all_five_algorithms` (kiểm từng bước của `states`) |
| §7: 5 thuật toán trên không gian mới | `_run_bfs`, `_run_dfs`, `_run_greedy`, `_run_weighted` | `test_demo_b5_pruning_combinations` |
| §7: cắt tỉa theo energy map và theo trội | `_build_min_energy_map`, `_successors`, các hàm `_run_*` | `test_random_seeded_cases_properties` (4 tổ hợp cho cùng kết luận) |
| §7, §16.1: phân biệt "không có đường" với "có đường nhưng không đủ pin" | `_not_found_result` | `test_demo_b5_no_active_station_insufficient_battery`, `test_demo_goal_walled_in_no_path` |
| §12.2 (ARCHITECTURE §11): demo pin 5 → A là 19 phút, sạc 7; pin 7 là 17 phút, sạc 5; pin 26 là 8 phút | `energy_search` | `test_demo_b5_to_a_ucs_and_astar`, `test_demo_b7_to_a_with_k`, `test_demo_b26_to_a_no_charge` |
| §14.2, C5: `EnergySearchResult` có `path`, `states`, `moves`, `charge_minutes`, `states_generated`, `outcome` | `_reconstruct_found` | các test demo |
| C1: `b_max` mặc định là `B_max` của robot đầu tiên; pin đầu sai thì `ValueError` | `_validate_inputs` | `test_b_max_override_and_inactive_station_ignored`, `test_invalid_inputs_raise_value_error` |
| R7: `planner.py` không import `search_energy` | — | `tests/test_architecture.py` |

## 3. Cây thư mục thay đổi

```text
+ warehouse/search_energy.py      tìm đường trên (ô, pin)
+ tests/test_search_energy.py     60 test (gồm 40 ca ngẫu nhiên × 5 thuật toán × 4 tổ hợp cắt tỉa)
+ docs/milestones/MS07-handoff.md
```

Kiến trúc sư sửa:
- prompt MS07 §5: DFS không bắt buộc giảm `states_generated` khi cắt tỉa (mục 7);
- ARCHITECTURE §5.11: cách đếm `states_generated`;
- prompt MS11: lưu ý cho Exp 1+;
- `docs/CODEBASE.md` và file này.

## 4. Giải thích từng file

### 4.1 Không gian trạng thái

- **Trạng thái:** `(ô, pin)`. Cùng một ô với pin khác nhau là hai trạng thái khác nhau, vì tương lai của
  chúng khác nhau.
- **Hành động** (`_successors`, dòng 107), sinh đúng thứ tự sau:
  1. đi sang từng ô kề theo thứ tự lên, xuống, trái, phải: tốn `τ(n)` phút, pin giảm `e(n)`. Chỉ cho
     phép nếu pin còn `≥ μ`;
  2. nếu đang đứng ở trạm **đang bật** và pin `< B`: sạc 1 phút, pin thành `min(B, b + ρ)`.
- **Chi phí** `g` là tổng số phút: phút đi cộng phút sạc. UCS và A* tối thiểu tổng này.
- **Heuristic** cho Greedy và A*: `manhattan × τ nhỏ nhất`, giống MS01. Nó không bao giờ vượt chi phí
  thật, kể cả khi phải sạc (sạc chỉ làm chuyến dài thêm), nên A* vẫn tối ưu.
- **Kích thước:** nhiều nhất `(số ô) × (B + 1)` trạng thái. Với bản đồ demo (33 ô đi được, B = 26) là
  891 trạng thái, so với 33 khi tìm đường thường. Đây là cái giá của việc theo dõi pin (§7).

### 4.2 Cắt tỉa theo energy map

`_build_min_energy_map` (dòng 87) tính một lần trước khi tìm: `min(e_g(c), e_K(c))` cho mọi ô, dùng
`energy_to_goal` và `energy_to_stations` của MS06.

Khi sinh trạng thái `(n, b₂)`, nếu `b₂ − μ < min(e_g(n), e_K(n))` thì bỏ luôn:
- `b₂ − μ < e_g(n)`: pin không đủ để đi thẳng tới đích;
- `b₂ − μ < e_K(n)`: cũng không đủ để tới trạm nào mà sạc.

Vậy từ trạng thái đó không bao giờ tới được đích. Cắt tỉa này **không làm mất lời giải nào**; nó chỉ
bỏ các nhánh chắc chắn chết.

Ô đích có `e_g = 0` nên không bao giờ bị cắt. Ô trạm có `e_K = 0` nên hành động sạc luôn qua được.

### 4.3 Cắt tỉa theo trội

Hai trạng thái ở cùng một ô, trạng thái có **nhiều pin hơn** (và với UCS/A*, đã tốn **ít phút hơn**)
thì làm được mọi thứ trạng thái kia làm được, với chi phí không lớn hơn. Lý do: pin nhiều hơn chỉ có lợi,
sạc từ mức cao lên `B` cũng không chậm hơn. Vì vậy trạng thái kém hơn có thể bỏ.

| Thuật toán | Bỏ một nút vừa lấy ra khi tại cùng ô đã mở rộng một nút có… |
|---|---|
| UCS, A* | `b′ ≥ b` **và** `g′ ≤ g` (biên Pareto theo pin và chi phí, `_insert_pareto_cost`, dòng 145) |
| BFS, DFS, Greedy | `b′ ≥ b` (chỉ cần nhớ pin lớn nhất đã mở rộng ở mỗi ô) |

Tắt cắt tỉa trội thì chỉ bỏ trạng thái `(ô, pin)` trùng hệt một trạng thái đã mở rộng.

**Lọc thêm lúc đẩy vào hàng đợi:** ngoài việc loại nút lúc lấy ra như prompt yêu cầu, code còn **không
đẩy vào** những nút chắc chắn sẽ bị loại khi lấy ra.
- BFS và Greedy: một nút cùng ô, pin không thấp hơn, đã được đẩy vào trước thì luôn được lấy ra trước.
  BFS là hàng đợi FIFO; Greedy có `h` chỉ phụ thuộc ô và phá hòa theo thứ tự chèn.
- UCS và A*: một nút cùng ô, pin không thấp hơn và `g` không lớn hơn, đã đẩy trước thì luôn được lấy ra
  trước.
- DFS: chỉ bỏ nút đã bị một nút **đã mở rộng** trội, vì ngăn xếp LIFO không bảo đảm thứ tự như trên.

Thứ tự mở rộng vì vậy giữ nguyên; chỉ `states_generated` (số nút đã đẩy vào, tính cả nút đầu) nhỏ hơn.
Kiến trúc sư đã kiểm điều này trên 7.980 lượt (mục 6).

### 4.4 Năm thuật toán

| Hàm | Dòng | Hàng đợi | Tối ưu theo |
|---|---|---|---|
| `_run_bfs` | 155 | FIFO | số hành động (đi + sạc) |
| `_run_dfs` | 218 | LIFO; đẩy ngược để hành động đầu tiên được thử trước | không tối ưu |
| `_run_greedy` | 273 | ưu tiên `h(ô)`, phá hòa FIFO | không tối ưu |
| `_run_weighted` (UCS) | 337 | ưu tiên `g` | tổng phút |
| `_run_weighted` (A*) | 337 | ưu tiên `g + h(ô)` | tổng phút |

Thuật toán nào cũng kiểm đích lúc lấy ra. `expanded` đếm số nút lấy ra mà không bị loại, tính cả nút
đích (R6, C9).

**Danh sách nút:** mỗi nút đẩy vào là `_Node(ô, pin, g, chỉ số cha, hành động)`, lưu trong một danh sách
chỉ thêm vào. Đường đi được dựng lại bằng cách lần theo chỉ số cha. Cách này an toàn khi cắt tỉa trội: nếu
lưu "cha của trạng thái" trong dict, một nút bị loại có thể ghi đè cha của nút khác.

### 4.5 `energy_search` (dòng 491) và kết quả

1. Kiểm tham số:
   - phải có `instance.energy`;
   - `B` lấy từ `b_max`, nếu không truyền thì dùng `B_max` của robot đầu tiên;
   - phải có `μ ≤ b_start ≤ B`.

   Sai thì `ValueError` với thông báo tiếng Việt.
2. Điểm đầu hoặc đích là kệ thì kết luận `no_path` ngay, `expanded = 0`.
3. Chạy thuật toán đã chọn và đo `time_ms` quanh phần này.
4. **Tìm thấy** (`_reconstruct_found`, dòng 413):
   - `states`: toàn bộ chuỗi `(ô, pin)`;
   - `path`: các ô, bỏ phần lặp do đứng sạc;
   - `moves`: số bước đi;
   - `charge_minutes`: số phút sạc;
   - `cost = g` = phút đi + phút sạc;
   - `outcome`: `with_charge` nếu có sạc, không thì `no_charge`.
5. **Không tìm thấy** (`_not_found_result`, dòng 457): chạy BFS thường của MS01 trên lưới, **sau khi đã
   dừng đồng hồ**. Có đường thì kết luận `insufficient_battery`, không thì `no_path`. `path`, `states` để
   rỗng; `moves`, `cost` là `None` (C6).

## 5. Luồng dữ liệu và một lần chạy tay

```text
Instance (lưới, trạm, ρ, μ) + start, b_start, goal, algo
  → energy map (MS06) nếu bật cắt tỉa → tìm kiếm trên (ô, pin) → EnergySearchResult
  → không tìm thấy: BFS thường trên lưới để phân loại no_path / insufficient_battery
```

### 5.1 Demo: depot (3, 4), pin 5 → A (7, 4), K bật

Đường thẳng từ depot tới A tốn 8 phút và 8 pin (đi vòng bên phải, tránh hai ô chậm). Pin 5 không đủ.
A* tìm được đường sau (cột "Pin" là pin sau bước đó):

| Bước | Ô | Pin | Ghi chú |
|---|---|---|---|
| 0 | (3, 4) depot | 5 | bắt đầu |
| 1–2 | (2, 4), (1, 4) = K | 4, 3 | lên trạm K: 2 phút |
| 3–9 | (1, 4) | 4 → 10 | sạc 7 phút |
| 10–19 | (2, 4), (3, 4), (4, 4), (4, 5), (4, 6), (5, 6), (6, 6), (7, 6), (7, 5), (7, 4) = A | 9 → 0 | 10 bước tới A, tới nơi pin còn 0 = μ |

Tổng: 2 + 7 + 10 = **19 phút**, sạc 7, đi 12 bước. A* mở rộng 58 nút và đẩy 70 nút.

**Vì sao sạc đúng 7 phút?** Từ K tới A cần 10 pin (`e_g(K) = 10`), tới K còn 3, nên thiếu đúng 7. Sạc
thêm phút nào cũng làm chuyến dài thêm, nên UCS và A* sạc vừa đủ. Khác với lịch có pin (MS08): ở đó sạc
**tối đa** trong slot, vì thời gian dư trong slot không dùng vào việc gì khác và pin còn mang sang slot
sau (Tính chất 2 của MS06).

**Cắt tỉa energy map tại bước đầu:**
- Từ depot đi xuống (4, 4) còn 4 pin. `e_g(4, 4) = 7` nhưng `e_K(4, 4) = 3 ≤ 4`, nên vẫn còn đường
  tới trạm: giữ.
- Đi tiếp sang (4, 5) còn 3 pin, trong khi `e_g = 6` và `e_K = 4`: cắt (mục 9.1, bài 5).

### 5.2 Số liệu mở rộng theo cách cắt tỉa (cùng ca demo)

Mỗi ô ghi `expanded / states_generated`. `(True, False)` nghĩa là bật energy map, tắt trội.

| Thuật toán | Bật cả hai | Chỉ energy map | Chỉ trội | Tắt cả hai |
|---|---|---|---|---|
| BFS | 102 / 119 | 113 / 130 | 149 / 171 | 179 / 201 |
| DFS | 34 / 38 | 47 / 52 | 59 / 67 | 98 / 107 |
| UCS | 98 / 117 | 109 / 128 | 144 / 168 | 174 / 198 |
| Greedy | 36 / 39 | 47 / 50 | 63 / 74 | 93 / 104 |
| A* | 58 / 70 | 69 / 81 | 81 / 104 | 111 / 134 |

Cả hai cách cắt tỉa đều giúp; bật cả hai giảm khoảng một nửa số nút mở rộng. Mọi tổ hợp đều ra cùng
chi phí 19.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_demo_b5_to_a_ucs_and_astar` | pin 5 → A: `with_charge`, 19 phút, sạc 7, 12 bước | qua |
| `test_demo_b5_to_a_all_five_algorithms`, `test_demo_b5_pruning_combinations` | cả 5 thuật toán, 4 tổ hợp: tìm thấy; hai trạng thái liền nhau là ô kề, hoặc cùng ô trạm với pin `+ρ`; pin `≥ μ`; tính lại chi phí từ `states` khớp | qua |
| `test_demo_b5_no_active_station_insufficient_battery` | tắt K: `insufficient_battery` | qua |
| `test_demo_b26_to_a_no_charge`, `test_demo_b7_to_a_with_k` | pin 26: 8 phút không sạc; pin 7: 17 phút, sạc 5 | qua |
| `test_demo_goal_walled_in_no_path` | đích bị bọc kệ: `no_path` | qua |
| `test_start_equals_goal`, `test_impassable_or_out_of_bounds_endpoints` | điểm đầu = đích: chi phí 0, `expanded = 1`; điểm đầu hay đích là kệ hoặc ngoài lưới: `no_path`, `expanded = 0` | qua |
| `test_b_max_override_and_inactive_station_ignored`, `test_invalid_inputs_raise_value_error` | `b_max` ghi đè; trạm tắt bị bỏ qua; tham số sai báo lỗi | qua |
| `test_determinism_repeated_runs` | chạy lại cho cùng kết quả | qua |
| `test_random_seeded_cases_properties` (40 ca ngẫu nhiên, lưới 8–12, 1–2 trạm) | UCS = A* về kết luận và chi phí; `astar.expanded ≤ ucs.expanded`; 4 tổ hợp cắt tỉa cho cùng chi phí (UCS, A*) và cùng kết luận (cả 5); bật cả hai không sinh nhiều trạng thái hơn tắt cả hai (BFS, UCS, Greedy, A*); BFS không dùng nhiều hành động hơn UCS; `no_path` đúng khi lưới không có đường | qua |

**Kiến trúc sư kiểm độc lập:**

| Việc | Kết quả |
|---|---|
| Viết bản tìm kiếm tham chiếu theo đúng chữ của prompt (chỉ loại nút lúc lấy ra), so trên 400 lưới ngẫu nhiên × 5 thuật toán × 4 tổ hợp = 7.980 lượt | không lệch ở `found`, `expanded`, `cost`, `path`, `states`, `moves`, `charge_minutes`, `outcome`; `states_generated` của code luôn ≤ bản tham chiếu |
| Dijkstra trên (ô, pin) không cắt tỉa | UCS và A* luôn ra chi phí nhỏ nhất ở cả 4 tổ hợp |
| 1.485 lượt không tìm thấy hoặc tìm thấy, so với kiểm tra liên thông tự viết | phân loại `no_path` / `insufficient_battery` không sai lượt nào |
| 200 seed với bộ sinh ca của test | chỉ DFS có ca bật cắt tỉa lại sinh nhiều trạng thái hơn (8/200 ca) |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| Lọc thêm lúc đẩy vào hàng đợi (mục 4.3) | không đẩy nút chắc chắn bị loại | thứ tự mở rộng và kết quả không đổi; `states_generated` nhỏ hơn (ARCHITECTURE §5.11 đã ghi) |
| DFS được miễn yêu cầu "bật cắt tỉa thì sinh ít trạng thái hơn" (prompt đã sửa, người dùng chọn) | cắt tỉa trội đổi đường đi của DFS. Ví dụ seed 15: không cắt tỉa thì DFS đi qua lại (5, 0) ↔ (6, 0), hết pin sớm, quay lui và gặp đích sau 36 nút; có cắt tỉa thì DFS không quay lại (5, 0), đi xa tới trạm sạc rồi mới tới đích, mất 46 nút | các test về kết luận và tính hợp lệ vẫn áp dụng cho DFS; tính tổng trên 40 seed, DFS vẫn giảm 56% (5.380 → 2.370) |
| Danh sách nút với chỉ số cha thay vì dict "cha của trạng thái" | an toàn khi cắt tỉa trội (mục 4.4) | — |
| Phân loại không tìm thấy bằng BFS thường, ngoài phần đo thời gian | prompt §4 | `time_ms` chỉ là thời gian tìm trên (ô, pin) |
| Điểm đầu hoặc đích là kệ: `expanded = 0`, `states_generated = 0` | prompt chỉ quy định `expanded` | chỉ là quy ước hiển thị |

## 8. Hạn chế và việc để lại cho sau

- Số trạng thái tăng theo `B`: tới `(số ô) × (B + 1)`. Với lưới 50 × 50 và `B` lớn, BFS và DFS có thể
  chậm. MS11 nên đo thời gian trước khi chọn kích thước cho Exp 1+.
- `astar.expanded ≤ ucs.expanded` đúng trên mọi ca đã thử. Về lý thuyết, khi cắt tỉa trội và nhiều nút
  hòa nhau về `f`, thứ tự lấy ra của UCS và A* có thể khác nhau một chút (hand-off §7). Exp 1+ nên báo
  con số, không ép bất đẳng thức này trên từng ca.
- DFS không đơn điệu theo cắt tỉa (mục 7). Đã ghi vào prompt MS11 để Exp 1+ không kiểm trên từng ca cho
  DFS.
- Tìm đường có pin không biết gì về slot: không giới hạn thời gian, không có ràng buộc trạm một robot
  mỗi slot. Đó là việc của CSP có pin (MS08).

## 9. Dành cho người phụ trách (TV1)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

1. Với pin đầu 5, 7, 8, 10, 26, đi từ depot tới A mất bao lâu và sạc bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.search_energy import energy_search
   i = load('data/assignment_energy.json'); A = i.task('A').pickup
   for b in (5, 7, 8, 10, 26):
       r = energy_search(i, i.depot, b, A, 'astar'); print(b, r.outcome, r.cost, r.charge_minutes)"
   ```

2. Tắt K và bật L ở (3, 2). Robot pin 5 còn tới được A không, chi phí bao nhiêu?

   ```bash
   uv run python -c "
   from dataclasses import replace
   from warehouse.instance_io import load; from warehouse.search_energy import energy_search
   i = load('data/assignment_energy.json'); A = i.task('A').pickup
   st = tuple(replace(s, active=not s.active) for s in i.energy.stations)
   j = replace(i, energy=replace(i.energy, stations=st))
   print([(s.id, s.active) for s in j.energy.stations])
   r = energy_search(j, i.depot, 5, A, 'astar'); print(r.outcome, r.cost, r.charge_minutes, r.path)"
   ```

3. Tăng tốc độ sạc ρ lên 2 rồi 3. Chi phí và số phút sạc thay đổi thế nào?

   ```bash
   uv run python -c "
   from dataclasses import replace
   from warehouse.instance_io import load; from warehouse.search_energy import energy_search
   i = load('data/assignment_energy.json'); A = i.task('A').pickup
   for rho in (1, 2, 3):
       j = replace(i, energy=replace(i.energy, rho=rho))
       r = energy_search(j, i.depot, 5, A, 'ucs'); print(rho, r.cost, r.charge_minutes, r.states[2:4])"
   ```

4. Số nút mở rộng của BFS, UCS, A* qua 4 tổ hợp cắt tỉa (bật cả hai, chỉ energy map, chỉ trội, tắt cả
   hai)?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.search_energy import energy_search
   i = load('data/assignment_energy.json'); A = i.task('A').pickup
   for a in ('bfs', 'ucs', 'astar'):
       print(a, [energy_search(i, i.depot, 5, A, a, pm, pd).expanded for pm in (True, False) for pd in (True, False)])"
   ```

5. Cắt tỉa energy map giữ hay bỏ các trạng thái: (4, 4) với pin 4, (4, 5) với pin 3, (2, 4) với pin 4?

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.energy import energy_to_goal, energy_to_stations
   from warehouse.grid import Grid
   i = load('data/assignment_energy.json'); g = Grid.from_instance(i)
   eg, ek = energy_to_goal(g, i.task('A').pickup), energy_to_stations(g, [(1, 4)])
   for cell, b in (((4, 4), 4), ((4, 5), 3), ((2, 4), 4)):
       print(cell, b, eg[cell], ek[cell], 'cắt' if b < min(eg[cell], ek[cell]) else 'giữ')"
   ```

6. Ba ca biên: điểm đầu là đích; điểm đầu là kệ (0, 0); pin đầu 30 lớn hơn B = 26.

   ```bash
   uv run python -c "
   from warehouse.instance_io import load; from warehouse.search_energy import energy_search
   i = load('data/assignment_energy.json')
   r = energy_search(i, i.depot, 5, i.depot, 'bfs'); print(r.found, r.cost, r.expanded, r.outcome)
   r = energy_search(i, (0, 0), 5, i.task('A').pickup, 'ucs'); print(r.found, r.outcome, r.expanded)
   try:
       energy_search(i, i.depot, 30, i.task('A').pickup, 'ucs')
   except ValueError as e:
       print('ValueError:', e)"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | 5: `with_charge 19 7`; 7: `with_charge 17 5`; 8, 10, 26: `no_charge 8 0` | đường thẳng cần 8 pin. Thiếu thì lên K (2 pin), sạc đủ để từ K tới A (cần 10) |
| 2 | `with_charge 19 7`, đường đi qua (3, 3), (3, 2) rồi quay lại | L cũng cách depot 2 bước, và từ L tới A cũng cần 10, nên chi phí như với K |
| 3 | ρ = 1: `19 7`; ρ = 2: `16 4`; ρ = 3: `15 3` | thiếu 7 pin: ρ = 2 cần ⌈7/2⌉ = 4 phút, ρ = 3 cần 3 phút. `states[2:4]` cho thấy phút sạc đầu tiên tăng pin thêm ρ |
| 4 | BFS `[102, 113, 149, 179]`, UCS `[98, 109, 144, 174]`, A* `[58, 69, 81, 111]` | mỗi cách cắt tỉa bớt một phần; A* còn được heuristic dẫn hướng |
| 5 | (4, 4) pin 4: giữ; (4, 5) pin 3: cắt; (2, 4) pin 4: giữ | (4, 4) và (2, 4) còn đủ pin tới K (cần 3 và 1); (4, 5) cần ít nhất 4 |
| 6 | `True 0 1 no_charge`; `False no_path 0`; `ValueError: Pin đầu b_start=30 không hợp lệ; …` | quy ước biên của prompt §4 |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Vì sao không tìm đường trên lưới như MS01 rồi kiểm pin sau?
  **Gợi ý:** Đường ngắn nhất có thể không đủ pin, còn đường đủ pin có thể phải vòng qua trạm. Cùng một ô
  với pin khác nhau có tương lai khác nhau, nên pin phải nằm trong trạng thái.
- **Hỏi:** Không gian trạng thái lớn bao nhiêu?
  **Gợi ý:** Nhiều nhất `(số ô) × (B + 1)`. Bản đồ demo: 33 × 27 = 891, so với 33. Vì vậy cần cắt tỉa.
- **Hỏi:** Cắt tỉa energy map có làm mất lời giải không?
  **Gợi ý:** Không. Nó chỉ bỏ trạng thái mà pin không đủ để tới đích **và** không đủ để tới trạm nào. Từ
  đó không có đường nào tới đích, vì pin chỉ tăng được khi đứng ở trạm.
- **Hỏi:** Cắt tỉa trội dựa trên điều gì?
  **Gợi ý:** Cùng ô, nhiều pin hơn và (với UCS/A*) tốn ít phút hơn thì làm được mọi thứ trạng thái kia
  làm được, không tốn hơn. Với BFS, DFS, Greedy, chỉ so pin vì các thuật toán này không tối ưu chi phí.
- **Hỏi:** Vì sao bật cắt tỉa mà DFS có lúc sinh nhiều trạng thái hơn?
  **Gợi ý:** DFS không có thứ tự ưu tiên toàn cục. Bỏ một nhánh làm DFS đi sang nhánh khác, có thể dài
  hơn trước khi gặp đích. Kết luận vẫn đúng, chỉ số nút thay đổi. Tính tổng nhiều ca thì vẫn giảm mạnh.
- **Hỏi:** Vì sao UCS sạc đúng 7 phút, còn lịch có pin (MS08) lại sạc tối đa?
  **Gợi ý:** Tìm đường tối thiểu tổng phút, sạc thêm là tốn thêm phút. Trong lịch, slot dài cố định nên
  thời gian dư không dùng vào việc gì khác, và pin còn mang sang slot sau. Vì vậy sạc tối đa luôn tốt hơn.
- **Hỏi:** `no_path` khác `insufficient_battery` thế nào, xác định ra sao?
  **Gợi ý:** Khi không tìm thấy, chạy BFS thường trên lưới: không có đường là `no_path`; có đường nhưng
  không tới được khi có pin là `insufficient_battery`. Bước này nằm ngoài phần đo thời gian.
- **Hỏi:** Heuristic của A* còn chấp nhận được khi có sạc không?
  **Gợi ý:** Có. `manhattan × τ nhỏ nhất` là cận dưới của thời gian đi; sạc chỉ cộng thêm phút. Vì vậy
  A* luôn cùng chi phí với UCS (kiểm trên 7.980 lượt).

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_search_energy.py
```

Lệnh nghiệm thu của prompt:

```bash
uv run python -c "
from warehouse.instance_io import load
from warehouse.search_energy import energy_search
i = load('data/assignment_energy.json')
for a in ('bfs','dfs','ucs','greedy','astar'):
    r = energy_search(i, i.depot, 5, i.task('A').pickup, a)
    print(a, r.outcome, r.cost, r.charge_minutes, r.expanded, r.states_generated)"
```

Giao diện cho truy vấn này có ở tab 2 (MS10): ô "Tìm đường có pin", mặc định depot → A, pin 5, A*, K bật,
cho ra "Tới được nhờ sạc" và 19 phút.
