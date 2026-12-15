# MS11 — Thí nghiệm Exp 1+, 2+, 3+, 4+: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code và kết quả thật (không chép lại
> prompt).
> Đối tượng đọc: cả nhóm (TV1 Exp 1+, TV2 Exp 2+, TV3 Exp 3+ và 4+, TV4 bộ sinh và `run_all`). Đây là
> nguồn số liệu chính cho phần "Kết quả" của báo cáo.
> Commit: tag `ms11` · Prompt:
> [`MS11-energy-experiments.md`](../antigravity/prompts/MS11-energy-experiments.md) ·
> Hand-off: [`MS11-handoff.md`](MS11-handoff.md) · Vòng sửa:
> [`MS11-fix-1.md`](../antigravity/fixes/MS11-fix-1.md)

## 1. Tóm tắt

- `warehouse/generator.py` thêm hai bộ sinh:
  - `energy_search_case` cho Exp 1+;
  - `energy_instance` cho Exp 2+, 3+, 4+. Phần Base của nó trùng hệt `base_instance`, và có thêm trạm
    sạc cùng dung lượng pin.
- Bốn module thí nghiệm theo đúng khuôn của Exp 1/Exp 2 (MS05), và `experiments/run_all.py` chạy cả 6
  thí nghiệm rồi viết `results/README.md`.
- Tab 2 có mục "Thí nghiệm (Exp 1+ … 4+)". Việc đọc CSV và ảnh được cache, nên bộ test nhanh giảm từ 59
  xuống 52 giây.
- Không cắt mục nào, kể cả lưới 50 × 50 của Exp 1+ và cả 3 phương pháp ở Exp 4+. Bản chạy đầy đủ mất
  khoảng 6,6 phút.
- **Một vòng sửa**, do lỗi thiết kế thí nghiệm của kiến trúc sư:
  - Exp 4+ với `b_max_factor = 1.0` không bao giờ thiếu pin, nên không đo được tác dụng của refill và
    C4;
  - Exp 3+ lẫn các instance vô nghiệm ngay từ phần Base.

  Sau khi sửa, hai thí nghiệm này chỉ dùng instance mà **Base giải được** (gọi tắt là Base-khả thi), và
  Exp 4+ dùng hệ số 0,7 (mục 7).

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 57 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 414 passed, 3 deselected (khoảng 52 giây) |
| `uv run pytest -m slow` | 3 passed |
| `uv run python -m experiments.run_all --quick` | 6 thí nghiệm, khoảng 3,4 giây; chạy hai lần cho cùng số (trừ cột thời gian) |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đặc tả §) | Hiện thực ở đâu | Bằng chứng |
|---|---|---|
| §16.2 Exp 1+: tìm đường trên (ô, pin), cắt tỉa | `experiments/exp1p_energy_search.py` | `test_exp1p_quick_schema_determinism_ucs_astar_and_plots`; 21.600 lượt chạy, UCS = A* |
| §16.2 Exp 2+: so 3 phương pháp CSP có pin | `experiments/exp2p_energy_csp.py` | `test_exp2p_quick_schema_determinism_agreement_and_diagnosis`; 1.080 lượt giải, 0 mâu thuẫn |
| §16.2, §12.2 Exp 3+: ngưỡng pin, mốc demo | `experiments/exp3p_threshold.py` | `test_exp3p_quick_schema_determinism_and_demo_checkpoints` |
| §16.2 Exp 4+: bật tắt ràng buộc | `experiments/exp4p_ablation.py` | `test_exp4p_quick_toggle_monotonicity_and_hardest_constraint_attrs` |
| §14.4: CSV đúng cột, tái lập được | `experiments.common`, các module | các test "determinism" |
| §15: mục thí nghiệm của tab 2 | `ui/experiments_view.render_energy_experiments` | `test_tab2_experiments_quick_button_smoke` |
| ARCHITECTURE §5.8: bộ sinh có pin | `energy_search_case`, `energy_instance` | 4 test mới trong `test_generator.py` |
| ARCHITECTURE §8: thí nghiệm về pin chỉ dùng instance Base-khả thi | Exp 3+, Exp 4+ | `test_exp3p_and_exp4p_quick_instances_are_base_feasible_and_track_skipped` |

## 3. Cây thư mục thay đổi

```text
~ warehouse/generator.py              + energy_search_case, energy_instance
+ experiments/exp1p_energy_search.py  Exp 1+
+ experiments/exp2p_energy_csp.py     Exp 2+
+ experiments/exp3p_threshold.py      Exp 3+
+ experiments/exp4p_ablation.py       Exp 4+
+ experiments/run_all.py              chạy cả 6 thí nghiệm, viết results/README.md
~ ui/experiments_view.py              cache CSV/ảnh; render_energy_experiments
~ ui/tab_energy.py                    mục "Thí nghiệm (Exp 1+ … 4+)"
~ tests/test_generator.py, tests/test_experiments.py, tests/test_ui_smoke.py
+ results/exp1p_* … exp4p_*, results/README.md     bản chạy đầy đủ
~ README.md                           mục thí nghiệm
+ docs/milestones/MS11-handoff.md
```

Kiến trúc sư sửa `docs/ARCHITECTURE.md` §8 và prompt MS11 §4.4–§4.5 trước vòng sửa, rồi thêm file này,
cập nhật `docs/CODEBASE.md` và prompt MS13.

## 4. Giải thích từng file

### 4.1 Bộ sinh (`warehouse/generator.py`)

- **`energy_search_case(seed, size, n_stations)`** trả `(instance, start, goal)`:
  - lưới và cặp điểm lấy từ `search_case` của MS05 (mật độ kệ 0,2, có ô chậm); `start` làm depot;
  - `n_stations` trạm trên các ô thường khác nhau. Danh sách ô trống được xáo bằng một bộ sinh riêng
    (seed `seed × 1.000.003 + 17.389`) rồi lấy `n_stations` ô đầu. Vì vậy với cùng seed, tập 1 trạm nằm
    trong tập 2 trạm, và tập 2 trạm nằm trong tập 4 trạm: so sánh theo số trạm là so cùng bản đồ.
- **`energy_instance(seed, *, size=10, n_tasks=4, n_robots=2, n_slots=3, n_stations=1, b_max_factor=1.0, …)`**:
  - phần Base gọi thẳng `base_instance(seed, …)`, nên trùng hệt (test kiểm). Slot dài bằng chuyến đi-về
    dài nhất cộng 0..4 phút, như MS05;
  - trạm được rút bằng bộ sinh riêng (seed `seed × 1.000.003 + 97.531`), nên không làm lệch phần Base;
  - pin: `B_max = b0 = max(1, round(b_max_factor × đi-về trung bình × ⌈n_tasks / n_robots⌉))`. Hệ số 1,0
    tức là "đủ pin cho phần task của mỗi robot mà không cần sạc".

### 4.2 Exp 1+ — tìm đường trên (ô, pin) (`exp1p_energy_search.py`)

- Lưới 10, 20, 50; 1, 2, 4 trạm; 30 seed mỗi cấu hình.
- 4 mức pin `B_max = b_start = {0,5; 0,75; 1,0; 1,5} × E*`. `E*` là năng lượng của đường UCS thường từ
  start tới goal.
- 4 kiểu cắt tỉa (không, energy map, trội, cả hai) × 5 thuật toán: tổng 21.600 lượt chạy.
- Tìm đường thường (MS01) chạy một lần mỗi bản đồ, ngoài phần đo giờ, để có `E*` và `expanded_plain`.
- `state_ratio = expanded / expanded_plain`: không gian (ô, pin) lớn hơn không gian ô bao nhiêu lần.
- Seed: `seed_gốc × 1.000.000 + size × 10.000 + idx`.

### 4.3 Exp 2+ — CSP có pin (`exp2p_energy_csp.py`)

Bốn họ, 30 instance mỗi giá trị, hệ số pin 1,0, 3 phương pháp, giới hạn 10 giây:

| Họ | Giá trị | Tham số khác |
|---|---|---|
| tasks | 3, 4, 5, 6, 8 | 2 robot, 1 trạm, `n_slots = ⌈n_tasks / 2⌉ + 1` |
| robots | 2, 3 | 5 task, `n_slots = ⌈5 / n_robots⌉ + 1` |
| slots | 3, 4, 5 | 5 task, 2 robot |
| stations | 1, 2 | 5 task, 2 robot, 4 slot (cùng seed nên so cùng instance) |

- Bảng chặng tính một lần mỗi instance, ngoài phần đo giờ.
- Mỗi dòng ghi `empty_domains` (số biến rỗng miền trước khi tìm) và `diagnosis`. Mã chẩn đoán tính bằng
  `diagnose_detail` với `bt_mrv_fc`, một lần mỗi instance vô nghiệm.
- Exp 2+ **giữ** cả instance vô nghiệm do Base: thí nghiệm này so công sức của các phương pháp trên mọi
  loại bài.

### 4.4 Exp 3+ — ngưỡng pin (`exp3p_threshold.py`)

- 30 instance **Base-khả thi** (4 task, 2 robot, 3 slot, 1 trạm). Cách chọn:
  - rút `idx = 0, 1, 2, …` với seed `seed_gốc × 1.000.000 + 300.000 + idx`;
  - bỏ qua lượt nào mà CSP Base vô nghiệm, cho tới khi đủ 30.

  Bản đầy đủ rút 36 lượt, bỏ 6.
- Với α = 0,5; 0,75; …; 4,0, đặt `B_max = b0 = round(α × đi-về trung bình)` rồi giải bằng 3 phương pháp.
- Thêm các dòng của mốc demo: không trạm với B = 24…30, và trạm cách depot 1, 2, 3 phút.

### 4.5 Exp 4+ — bật tắt ràng buộc (`exp4p_ablation.py`)

- 30 instance Base-khả thi: 5 task, 2 robot, 3 slot, **hệ số pin 0,7**. Số trạm luân phiên 1 và 2 theo
  lượt rút. Bản đầy đủ rút 40 lượt, bỏ 10.
- Mỗi instance chạy 5 biến thể × 3 phương pháp:
  - mặc định;
  - bật refill (bỏ ràng buộc pin mang qua slot);
  - tắt C4 (bỏ độc quyền trạm);
  - chỉ `direct` (không sạc trên đường đi);
  - tắt kiểm tra trên phép gán dở dang.
- Tóm tắt ghi hai loại kết luận:
  - `hardest_constraint`: trong các **ràng buộc bỏ được** (refill, C4), cái nào khi bỏ đi làm tăng
    % khả thi nhiều nhất;
  - `effort_toggles`: hai biến thể còn lại, vì chúng đổi mô hình hoặc cách giải chứ không bỏ ràng buộc.

### 4.6 `experiments/run_all.py`

- `uv run python -m experiments.run_all [--quick] [--seed 0]` chạy lần lượt Exp 1, 2, 1+, 2+, 3+, 4+.
- Viết `results/README.md` (hoặc `results/quick/README.md`): file sinh ra, thời gian chạy, số chính của
  từng thí nghiệm.
- Cờ thêm `--reuse-base` không chạy lại Exp 1, Exp 2 mà đọc kết quả có sẵn của MS05. Dùng khi chỉ muốn
  cập nhật các thí nghiệm có pin.

### 4.7 Giao diện

`ui/experiments_view.py`:
- đọc CSV, tính dòng kiểm tra, và đọc ảnh PNG qua `st.cache_data`. Khoá cache gồm đường dẫn, thời điểm
  sửa và kích thước file, nên chạy lại thí nghiệm thì cache tự làm mới;
- `render_energy_experiments()` hiện bảng tổng hợp và biểu đồ của 4 thí nghiệm. Nút "Chạy bản nhanh"
  (`exp_energy_quick`) ghi vào `results/quick/`.

Ảnh PNG được cache dưới dạng chuỗi `data:image/png;base64,…`. Nếu không, Streamlit giải mã lại 17 ảnh mỗi
lần chạy lại app (khoảng 0,65 giây).

## 5. Kết quả chính (bản chạy đầy đủ, seed 0)

Mọi con số dưới đây tính từ `results/*_raw.csv`.

### 5.1 Exp 1+ — cắt tỉa trên không gian (ô, pin)

Số node mở rộng trung bình:

| Lưới | Thuật toán | Không cắt | Energy map | Trội | Cả hai | Giảm |
|---:|---|---:|---:|---:|---:|---:|
| 10 | A* | 92,1 | 51,8 | 47,2 | 30,1 | 3,1× |
| 20 | A* | 413,9 | 187,2 | 210,1 | 116,0 | 3,6× |
| 50 | A* | 5.106,8 | 1.731,0 | 2.289,5 | 1.077,3 | 4,7× |
| 50 | UCS | 17.396,4 | 9.067,2 | 5.043,1 | 3.113,9 | 5,6× |
| 50 | BFS | 23.748,2 | 11.003,5 | 7.119,5 | 3.992,8 | 5,9× |
| 50 | DFS | 16.099,4 | 4.636,8 | 12.687,0 | 3.928,0 | 4,1× |
| 50 | Greedy | 5.569,6 | 1.209,9 | 3.893,1 | 1.061,4 | 5,2× |

- UCS và A* không lệch lần nào (cùng kết luận, cùng chi phí).
- Dùng cả hai kiểu cắt tỉa, A* mở rộng nhiều hơn tìm đường thường 1,08 lần ở lưới 10, 1,49 lần ở lưới 20
  và 2,75 lần ở lưới 50 (`state_ratio`).
- Hai kiểu cắt tỉa bổ sung cho nhau. Energy map mạnh khi thiếu pin (bỏ sớm trạng thái không thể tới
  trạm). Trội mạnh với UCS, BFS (bỏ trạng thái "cùng ô, ít pin hơn, đến muộn hơn").

Tỷ lệ kết luận (A*, cả hai cắt tỉa):

| Mức pin | 1 trạm | 2 trạm | 4 trạm |
|---|---|---|---|
| 0,5 × E* | 100% thiếu pin | 4,4% nhờ sạc | 17,8% nhờ sạc |
| 0,75 × E* | 17,8% nhờ sạc | 36,7% nhờ sạc | 62,2% nhờ sạc |
| 1,0 và 1,5 × E* | 100% tới được, không cần sạc | như bên trái | như bên trái |

Càng nhiều trạm, robot càng có nhiều cơ hội "cứu" một chuyến thiếu pin.

### 5.2 Exp 2+ — các phương pháp CSP trên bài có pin

Họ tasks, số lời gọi (trung vị / trung bình):

| Số task | Số slot | `bt` | `bt_mrv` | `bt_mrv_fc` |
|---:|---:|---:|---:|---:|
| 3 | 3 | 10 / 24,8 | 10 / 14,1 | 10 / 11,3 |
| 4 | 3 | 39,5 / 105,9 | 15 / 28,9 | 11 / 15,9 |
| 5 | 4 | 43,5 / 586,1 | 17,5 / 108,9 | 14 / 23,1 |
| 6 | 4 | 491,5 / 5.227,3 | 46 / 285,4 | 18,5 / 85,2 |
| 8 | 5 | 5.885 / khoảng 107.000 | 288,5 / khoảng 3.150 | 117 / khoảng 955 |

- 3 phương pháp không mâu thuẫn kết luận lần nào. 6 lượt hết giờ, đều ở 8 task (`bt` 4, `bt_mrv` 1,
  `bt_mrv_fc` 1). Số lời gọi của lượt hết giờ phụ thuộc tốc độ máy, nên trung bình ở dòng 8 task xê dịch
  nhẹ giữa các lần chạy.
- MRV + FC lớn chậm nhất theo số task: ở 8 task, trung bình ít hơn `bt` khoảng 110 lần.
- Họ stations: thêm trạm thứ 2 làm mỗi biến task có 5 chế độ thay vì 3. Số lời gọi trung bình của `bt`
  tăng từ 536,8 lên 7.090,3, còn của `bt_mrv_fc` chỉ từ 17,8 lên 29,9.
- Nguyên nhân vô nghiệm (`bt_mrv_fc`, 78 instance): `base_infeasible` 45, `chain_battery` 28,
  `task_battery` 4, `task_time_or_base` 1. Không có `station_shortage`.

### 5.3 Exp 3+ — ngưỡng pin

| α | 0,5–1,0 | 1,25 | 1,5 | 1,75 | 2,0 | 2,25 | ≥ 2,5 |
|---|---|---|---|---|---|---|---|
| % khả thi | 0 | 3,3 | 3,3 | 26,7 | 56,7 | 93,3 | 100 |

- Chuyển pha ở α ≈ 1,75–2,25. Với 4 task, 2 robot, mỗi robot cần khoảng 2 chuyến, tức gần 2 lần chuyến
  đi-về trung bình. Đúng chỗ đó tỷ lệ khả thi tăng vọt.
- Vùng khó nhất (trung vị thời gian lớn nhất) ở α = 1,75 với cả 3 phương pháp. Đây là hiện tượng
  "dễ – khó – dễ": quá ít pin thì lọc miền đã vô nghiệm ngay; quá nhiều pin thì nghiệm có ở khắp nơi.
- Mốc demo đúng như ARCHITECTURE §11: không trạm thì 24–27 vô nghiệm, 28–30 khả thi; trạm cách 1 và
  2 phút khả thi, cách 3 phút vô nghiệm.

### 5.4 Exp 4+ — bật tắt ràng buộc

| Biến thể | Khả thi | Δ so với mặc định | Backtrack trung vị (`bt_mrv_fc`) | Thời gian trung vị |
|---|---:|---:|---:|---:|
| mặc định | 33,3% | — | 31,5 | 4,32 ms |
| bật refill | 100% | +66,7 điểm % | 0 | 1,79 ms |
| tắt C4 | 40,0% | +6,7 điểm % | 24,5 | 3,41 ms |
| chỉ `direct` | 3,3% | −30,0 điểm % | 20 | 1,36 ms |
| tắt kiểm tra dở dang | 33,3% | 0 | 99,5 | 7,30 ms |

- **Ràng buộc làm bài khó nhất là pin mang qua slot (C5).** Bỏ nó (refill) thì mọi instance khả thi.
  Độc quyền trạm (C4) chỉ làm mất 2/30 instance.
- **Sạc trên đường (`pre`/`post`) rất quan trọng.** Không có nó, 9 trong 10 instance khả thi trở thành
  vô nghiệm.
- **Kiểm tra pin trên phép gán dở dang không đổi kết luận, nhưng tiết kiệm công sức.** Tắt nó thì
  backtrack trung bình tăng thêm khoảng 640 và chậm gấp 1,7 lần (với `bt`: 924,6 → 19.844,4).

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_energy_search_case_determinism_stations_and_validation` | cùng seed cùng kết quả; trạm trên ô thường, khác nhau | qua |
| `test_energy_instance_determinism_base_part_stations_and_battery_formula` | phần Base trùng `base_instance`; công thức pin đúng | qua |
| `test_energy_instance_every_task_round_trip_fits_every_slot` | mọi chuyến đi-về vừa mọi slot | qua |
| `test_generator_invalid_inputs_raise_value_error` | tham số sai bị từ chối | qua |
| `test_exp1p_quick_…`, `test_exp2p_quick_…`, `test_exp3p_quick_…`, `test_exp4p_quick_…` | đủ cột, hai lần chạy cho cùng số, 0 lệch UCS/A*, 0 mâu thuẫn, mốc demo đúng, có biểu đồ | qua |
| `test_exp3p_and_exp4p_quick_instances_are_base_feasible_and_track_skipped` | instance của Exp 3+, 4+ đều Base-khả thi; có số lượt bỏ qua | qua |
| `test_exp4p_quick_toggle_monotonicity_and_hardest_constraint_attrs` | từng instance: bỏ ràng buộc không làm mất nghiệm; chỉ `direct` không tạo nghiệm mới; tắt kiểm tra dở dang không đổi kết luận | qua |
| `test_run_all_quick_writes_all_outputs_and_readme`, `test_tab2_experiments_quick_button_smoke` | `run_all` và nút trên tab 2 | qua |

**Kiến trúc sư kiểm thêm:**
- Chạy `run_all --quick` hai lần: 12 file CSV giống hệt nhau trừ các cột thời gian. Exp 1+ và 2+ giống
  hệt cả bản trước vòng sửa.
- Tính lại các số ở mục 5 trực tiếp từ CSV thô.
- Trước vòng sửa, tự đo lại Exp 3+ và Exp 4+ với cách chọn instance mới. Bản chạy đầy đủ sau sửa ra đúng
  từng con số đó.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| Exp 3+, 4+ chỉ dùng instance Base-khả thi (vòng sửa 1, ARCHITECTURE §8) | instance vô nghiệm do Base thì vô nghiệm ở mọi mức pin, làm nhoè tác dụng của pin | Exp 3+ lên đúng 100%; Exp 4+ đo được refill và C4 |
| Exp 4+ dùng hệ số pin 0,7 thay vì 1,0 (vòng sửa 1) | với 5 task, 2 robot, 3 slot, hệ số 1,0 đủ pin cho cả 3 slot, nên pin không bao giờ thiếu | 33,3% khả thi ở mặc định: vùng khó, đủ chỗ để thấy khác biệt |
| Exp 2+ vẫn giữ mọi instance | nó so công sức của các phương pháp, không đo tác dụng của pin | 45/78 ca vô nghiệm do Base |
| Không cắt mục nào | bản đầy đủ chỉ mất khoảng 6,6 phút | có cả lưới 50 × 50 |
| `run_all --reuse-base` | không chạy lại Exp 1, 2 khi chỉ cập nhật phần pin | bản đầy đủ của MS05 giữ nguyên |
| Cache ảnh PNG dạng data URI | tránh giải mã lại 17 ảnh mỗi lần chạy lại app | bộ test nhanh 52 giây |

Lỗi thiết kế ban đầu là của kiến trúc sư: prompt đặt hệ số 1,0 cho Exp 4+ mà chưa đo thử. Antigravity
phát hiện và hỏi lại trong hand-off.

## 8. Hạn chế và việc để lại cho sau

- `station_shortage` không xuất hiện trong Exp 2+. Ở Exp 4+ (hệ số 0,7), C4 chỉ làm mất 2/30 instance.
  Tranh trạm là hiện tượng hiếm trên instance ngẫu nhiên; demo 6a là ví dụ chính để trình bày.
- Ở Exp 2+, 8 task có lượt hết giờ, nên trung bình số lời gọi phụ thuộc tốc độ máy. Báo cáo nên dùng trung
  vị.
- Exp 1+ ở mức 1,0 và 1,5 × E* luôn tới được mà không cần sạc: hai mức này chỉ đo chi phí của không gian
  (ô, pin) khi pin dư.
- Nếu MS13 thêm `mac`, Exp 2+, 3+, 4+ tự lấy danh sách phương pháp từ `csp.METHODS`, nên phải chạy lại cả
  ba. Prompt MS13 đã ghi việc này.

## 9. Dành cho người phụ trách

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

1. Instance đầu tiên của Exp 4+ có chuyến đi-về 8, 20, 18, 26, 6. Đoán `B_max` với hệ số 1,0 và 0,7.

   ```bash
   uv run python -c "
   from warehouse.generator import energy_instance
   from warehouse.search import build_leg_table
   for f in (1.0, 0.7):
       i = energy_instance(400000, n_tasks=5, n_robots=2, n_slots=3, b_max_factor=f)
       legs = build_leg_table(i, 'ucs')
       rts = [legs['depot', t.id].energy + legs[t.id, 'depot'].energy for t in i.tasks]
       print(f, 'round trips', rts, 'slots', i.slots, 'B_max', i.robots[0].B_max)"
   ```

2. Một bản đồ 20 × 20, 2 trạm. Ở mức pin 0,5; 0,75; 1,0 × E*, kiểu cắt tỉa nào bớt node nhất?

   ```bash
   uv run python -c "
   from warehouse.generator import energy_search_case
   from warehouse.grid import Grid
   from warehouse.search import search
   from warehouse.search_energy import energy_search
   inst, s, g = energy_search_case(20000, 20, 2)
   e_star = search(Grid.from_instance(inst), s, g, 'ucs').cost
   for lvl in (0.5, 0.75, 1.0):
       B = round(lvl * e_star)
       for pm, pdm in ((False, False), (True, False), (False, True), (True, True)):
           r = energy_search(inst, s, B, g, 'astar', prune_energy_map=pm, prune_dominance=pdm, b_max=B)
           print(lvl, B, 'energy_map', pm, 'dominance', pdm, r.outcome, 'expanded', r.expanded)"
   ```

3. Một instance của Exp 3+: tăng B từ 10 tới 40. Ngưỡng khả thi ở đâu, và số lời gọi lớn nhất ở đâu?

   ```bash
   uv run python -c "
   from warehouse.csp import solve
   from warehouse.generator import energy_instance
   from warehouse.planner import with_battery
   from warehouse.scheduling_energy import build_energy_csp
   from warehouse.search import build_leg_table
   base = energy_instance(300000, n_tasks=4, n_robots=2, n_slots=3)
   legs = build_leg_table(base, 'astar')
   for B in range(10, 41, 2):
       r = solve(build_energy_csp(with_battery(base, B_max=B), legs), 'bt_mrv_fc')
       print(B, r.status, r.calls)"
   ```

4. Chạy Exp 4+ bản nhanh (4 instance). Biến thể nào khả thi nhiều nhất, ít nhất?

   ```bash
   uv run python -c "
   from experiments import exp4p_ablation as e
   s = e.summarize(e.run(quick=True))
   print(s[['algo_or_method', 'toggle', 'toggle_value', 'pct_solved', 'median_backtracks']].to_string(index=False))
   print(s.attrs['skipped_base_infeasible'], s.attrs['hardest_constraint']['toggle'])"
   ```

5. Đọc kết quả Exp 1+ ở mức 0,75 × E*: tỷ lệ "tới được nhờ sạc" thay đổi thế nào theo số trạm?

   ```bash
   uv run python -c "
   import pandas as pd
   d = pd.read_csv('results/exp1p_energy_search_raw.csv')
   a = d[(d.algo_or_method == 'astar') & (d.pruning == 'both') & (d.level == 0.75)]
   print(a.groupby('stations').outcome.value_counts(normalize=True).round(3))"
   ```

6. Chạy mọi thí nghiệm bản nhanh, rồi mở `results/quick/README.md`.

   ```bash
   uv run python -m experiments.run_all --quick
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | 1,0 → 47; 0,7 → 33 | trung bình đi-về `78 / 5 = 15,6`; mỗi robot `⌈5/2⌉ = 3` chuyến; `15,6 × 3 = 46,8 ≈ 47`, `× 0,7 = 32,8 ≈ 33`. Ba slot dài 28–30 phút, nên với 47 pin, robot đi gần như hết 3 slot mà không thiếu pin. Đó là lý do hệ số 1,0 không đo được gì |
| 2 | `E* = 22`. 0,5 (B = 11): thiếu pin; không cắt mở 241 node, có energy map chỉ mở **1**. 0,75 (B = 16): thiếu pin; 2.260 → 691 (energy map) → 1.656 (trội) → 656 (cả hai). 1,0 (B = 22): tới được không sạc; 103 → 93 → 65 → 63 | energy map biết ngay từ đầu rằng 11 pin không đủ tới đích hay tới trạm nào. Khi pin dư, energy map gần như không cắt được gì, còn trội thì có |
| 3 | 10–22 vô nghiệm, từ 24 khả thi; nhiều lời gọi nhất (14) ở B = 20–22, ngay dưới ngưỡng | gần ngưỡng, bộ giải phải thử nhiều cách gần đúng mới kết luận được; xa ngưỡng thì lọc miền hoặc nghiệm đầu tiên đã quyết định |
| 4 | refill 100%; mặc định, tắt C4, tắt kiểm tra dở dang 75%; chỉ `direct` 25%; bỏ 1 lượt rút; `hardest_constraint = refill` | giống bản đầy đủ: bỏ pin mang qua slot giúp nhiều nhất; cấm sạc trên đường hại nhiều nhất. Tắt kiểm tra dở dang: backtrack trung vị 3,5 → 74,5 |
| 5 | 1 trạm 17,8%, 2 trạm 36,7%, 4 trạm 62,2% nhờ sạc; còn lại thiếu pin | tập trạm lồng nhau (mục 4.1), nên thêm trạm chỉ có thể giúp |
| 6 | 6 dòng "Xong sau …", tổng khoảng 3–4 giây | — |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Vì sao Exp 3+, 4+ bỏ các instance mà Base vô nghiệm?
  **Gợi ý:** Instance như vậy vô nghiệm ở mọi mức pin và với mọi phép bật tắt. Giữ lại thì đường cong
  ngưỡng không lên tới 100%, và tác dụng của refill hay C4 bị pha loãng. Exp 2+ thì giữ, vì nó so công sức
  giải chứ không đo tác dụng của pin.
- **Hỏi:** "Dễ – khó – dễ" ở Exp 3+ là gì?
  **Gợi ý:** Ít pin thì lọc miền đã thấy vô nghiệm (0 lời gọi). Nhiều pin thì nghiệm có khắp nơi. Ở giữa,
  quanh α = 1,75, bộ giải phải tìm lâu nhất.
- **Hỏi:** Ràng buộc nào làm bài có pin khó nhất?
  **Gợi ý:** Pin mang qua slot. Bỏ nó (refill), 30/30 instance khả thi, so với 10/30 khi giữ. Tranh trạm
  chỉ ảnh hưởng 2/30.
- **Hỏi:** Vì sao cần cả energy map lẫn cắt tỉa trội?
  **Gợi ý:** Mỗi cái cắt một loại trạng thái. Energy map cắt trạng thái chắc chắn không tới được đích hay
  trạm với số pin còn lại. Trội cắt trạng thái tệ hơn một trạng thái đã thấy (cùng ô, ít pin hơn). Dùng
  cả hai, A* ở lưới 50 × 50 mở rộng ít hơn 4,7 lần.
- **Hỏi:** Làm sao chắc kết quả thí nghiệm đúng?
  **Gợi ý:** Mỗi thí nghiệm có kiểm tra chéo: UCS = A* (Exp 1+); 3 phương pháp cùng kết luận (Exp 2+,
  3+); mốc demo khớp số đã kiểm tay (Exp 3+); và trên từng instance, bỏ ràng buộc không làm mất nghiệm
  (Exp 4+). Chạy lại cùng seed cho cùng số.
- **Hỏi:** Chạy lại thí nghiệm thế nào?
  **Gợi ý:** `uv run python -m experiments.run_all` cho bản đầy đủ (khoảng 7,5 phút: 6,6 phút cho phần pin, gần 1 phút cho Exp 1, Exp 2), thêm `--quick` cho
  bản nhanh. Seed của từng instance ghi trong cột `seed`, công thức ở đầu mỗi module.

## 10. Cách chạy lại và demo

```bash
uv run python -m experiments.run_all --quick
```

```bash
uv run pytest tests/test_experiments.py tests/test_generator.py
```

Bản đầy đủ (ghi đè `results/`): `uv run python -m experiments.run_all`. Trong app, mở tab "Base + pin",
kéo xuống mục "Thí nghiệm (Exp 1+ … 4+)" để xem bảng và biểu đồ, hoặc bấm "Chạy bản nhanh".
