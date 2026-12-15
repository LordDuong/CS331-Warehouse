# MS05 — Bộ sinh instance, Experiment 1, Experiment 2: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV4 học sâu bộ sinh và khung thí nghiệm, TV1 học Exp 1, TV2 học Exp 2; cả nhóm đọc
> để biết cách chạy lại và đọc kết quả thí nghiệm.
> Commit: tag `ms05` và `base-freeze` · Prompt:
> [`MS05-generator-exp1-exp2.md`](../antigravity/prompts/MS05-generator-exp1-exp2.md) · Vòng sửa:
> [`MS05-fix-1.md`](../antigravity/fixes/MS05-fix-1.md) · Hand-off: [`MS05-handoff.md`](MS05-handoff.md)

## 1. Tóm tắt

- `warehouse/generator.py` sinh lưới, ca tìm đường và instance Base từ một seed. Cùng seed luôn cho
  cùng chuỗi JSON (`instance_io.dumps`).
- `experiments/` có khung thí nghiệm chung và hai thí nghiệm của Base. Kết quả (CSV và PNG) nằm trong
  `results/`.
  - **Exp 1** so 5 thuật toán tìm đường trên 630 bản đồ: 3.150 lượt chạy, khoảng 3 giây.
  - **Exp 2** so 3 phương pháp CSP trên 480 instance: 1.440 lượt giải, khoảng 50 giây.
- Tab 1 có thêm mục "Thí nghiệm (Exp 1, Exp 2)": bảng tổng hợp, biểu đồ và nút chạy bản nhanh.
- Có 1 vòng sửa. Lỗi nằm ở thiết kế thí nghiệm của kiến trúc sư: cách đặt độ dài slot làm 58,5%
  instance của Exp 2 vô nghiệm ngay trước khi tìm kiếm (mục 7).
- 16 test mới, tổng cộng 229 test.
- Sau milestone này phần Base đóng băng (tag `base-freeze`), chỉ còn được sửa lỗi. Phần đóng băng gồm
  `grid.py`, `search.py`, `csp.py`, `scheduling.py`, phần Base của `planner.py` và `demo.py`, Exp 1 và
  Exp 2.

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 38 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 229 passed (khoảng 23 giây) |
| `uv run python -m experiments.exp1_search` | 3.150 lượt chạy, khoảng 3 giây; UCS và A* lệch 0 lần |
| `uv run python -m experiments.exp2_csp` | 1.440 lượt giải, khoảng 50 giây; 0 mâu thuẫn kết luận |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đề bài / đặc tả §, checklist §21) | Hiện thực ở đâu (file:hàm) | Bằng chứng |
|---|---|---|
| Đề Exp 1: 5 thuật toán trên cùng bản đồ, cùng điểm đầu và đích, cùng chi phí | `exp1_search.run`: mỗi bản đồ chạy đủ 5 thuật toán | `test_exp1_quick_schema_determinism_optimality_and_plots` |
| Đề Exp 1: ít nhất 3 kích thước, chi phí đều và không đều, nhiều mật độ vật cản | lưới 10, 20, 50; có và không có ô chậm; mật độ kệ 0,1 / 0,2 / 0,3; 30 seed mỗi điểm | `results/exp1_search_raw.csv` (540 bản đồ ngẫu nhiên) |
| Đề Exp 1: có ca không tới được | `generator.walled_case`, 30 bản đồ mỗi kích thước | `test_walled_case_unreachable_and_start_unchanged`; nhận ra 450/450 lượt |
| Đề Exp 1: quy ước đếm node và đo thời gian thống nhất, không tính thời gian vẽ | `time_ms` lấy từ `search` (MS01, đo quanh thuật toán) | ARCHITECTURE §8 |
| Đề Exp 2: 3 phương pháp trên cùng instance; có ca khả thi và vô nghiệm; tăng dần số task, robot, ràng buộc | `exp2_csp.run`: họ `tasks` (4–12 task), họ `robots` (2–4 robot), mức `low` và `high` | `results/exp2_csp_raw.csv` |
| Đề Exp 2: đủ slot để có instance khả thi | `n_slots = ceil(n_tasks / n_robots) + 1`; slot dài bằng chuyến đi-về dài nhất cộng 0–4 phút | mọi điểm dữ liệu có 23–97% instance khả thi |
| Đề Exp 2: báo lời gọi đệ quy, backtrack, thời gian; không mặc định heuristic luôn nhanh hơn | cột `calls`, `backtracks`, `time_ms`; bảng tổng hợp có trung vị, trung bình, lớn nhất | mục 5.4 |
| §14.4: các cột CSV chung | `common.COMMON_COLUMNS`, `common.ordered` | `test_common_ordered_places_common_columns_first_and_fills_missing` |
| §16.2: seed cố định, 30 instance mỗi điểm, không tính thời gian vẽ | `--seed` (mặc định 0); seed từng instance tính theo công thức (mục 4.3, 4.4) | test chạy bản nhanh 2 lần ra cùng số |
| §15: tab 1 có kết quả thí nghiệm | `ui/experiments_view.py:render_base_experiments` | `test_tab1_experiments_quick_button_smoke` |
| Checklist §21: "UCS và A* cùng chi phí trên mọi bản đồ test" | `exp1_search.ucs_astar_mismatches` | 0 trên 540 bản đồ |
| Checklist §21: "3 phương pháp CSP ra cùng kết luận; phân biệt được timeout" | `exp2_csp.status_disagreements` | 0 trên 480 instance; 2 lượt hết giờ được tách riêng |
| Checklist §21: "Exp 1 và Exp 2 đầy đủ, chạy lại bằng seed ra đúng số" | `results/` và 2 lệnh chạy | kiến trúc sư chạy lại cả hai bản đầy đủ (mục 6) |

## 3. Cây thư mục thay đổi

```text
+ warehouse/generator.py          sinh lưới, ca tìm đường, instance Base theo seed
+ experiments/__init__.py
+ experiments/common.py           cột chung, thư mục kết quả, ghi CSV/PNG, đối số dòng lệnh, kiểu vẽ
+ experiments/exp1_search.py      Experiment 1
+ experiments/exp2_csp.py         Experiment 2
+ ui/experiments_view.py          mục thí nghiệm trong tab 1
~ ui/tab_base.py                  thêm khung "Thí nghiệm (Exp 1, Exp 2)" ở cuối tab
+ tests/test_generator.py         11 test
+ tests/test_experiments.py       5 test
~ tests/test_ui_smoke.py          đếm thêm bảng của mục thí nghiệm (mục 7)
+ results/exp1_search_{raw,summary}.csv, exp1_search_{expanded,cost_ratio,time}.png
+ results/exp2_csp_{raw,summary}.csv, exp2_csp_{calls,time,status}.png
~ README.md                       mục "Thí nghiệm"
+ docs/milestones/MS05-handoff.md
```

`results/quick/` (kết quả bản nhanh) không đưa vào git.

Kiến trúc sư sửa:
- `docs/ARCHITECTURE.md` §5.8 (quy tắc độ dài slot) và prompt MS05;
- prompt sửa lỗi `MS05-fix-1.md`;
- prompt MS10 và MS11 (mục 8);
- `docs/CODEBASE.md` và file này.

## 4. Giải thích từng file

### 4.1 `warehouse/generator.py`

- **Vai trò:** thuộc lớp lõi nên chỉ dùng thư viện chuẩn. `experiments/` và các test gọi nó. Nó gọi:
  - `instance_io` để kiểm tra instance;
  - `grid.NEIGHBOR_ORDER`;
  - `search.build_leg_table` để đo chuyến đi-về rồi đặt độ dài slot.
- **Tất định (R5):**
  - Mọi hàm nhận `seed` (rồi tự tạo `random.Random(seed)`) hoặc nhận sẵn một `rng`.
  - Không dùng `random` toàn cục, không lấy seed theo giờ.
  - Thứ tự các lần rút số ngẫu nhiên cố định, nên cùng seed cho cùng kết quả.

| Hàm | Dòng | Làm gì |
|---|---|---|
| `random_grid(rng, rows, cols, density, slow_ratio)` | 33 | mỗi ô rút 1 số `u` trong `[0, 1)`: `u < density` thì là kệ `#`; nếu không, với xác suất `slow_ratio` là ô chậm `~`; còn lại là ô thường `.` |
| `largest_component(grid_rows)` | 68 | loang BFS theo 4 hướng trên ô `.` và `~`; trả về thành phần lớn nhất, sắp tăng theo (hàng, cột); hai thành phần bằng nhau thì lấy thành phần gặp trước |
| `search_case(seed, size, density, weighted)` | 147 | ca cho Exp 1: lưới `size × size` (15% ô chậm nếu `weighted`); điểm đầu và đích là 2 ô thường khác nhau trong thành phần lớn nhất, cách nhau Manhattan ≥ `size // 2` |
| `walled_case(seed, size)` | 162 | ca không tới được: lấy một ca có ô chậm (mật độ kệ 0,2, điểm đầu cách đích Manhattan ≥ `max(2, size // 2)`) rồi biến 4 ô kề đích thành kệ |
| `base_instance(seed, *, size=10, n_tasks=6, n_robots=2, n_slots=3, …)` | 189 | instance Base hoàn chỉnh, đã qua kiểm tra của loader, tên `base-s{seed}` |

**`search_case` thử lại thế nào?**
- Sinh tối đa 500 lưới.
- Với mỗi lưới, rút tối đa `min(200, 2 × số ô thường)` cặp ô; gặp cặp đủ xa thì trả về.
- Hết lượt thử thì báo `ValueError`.

Điểm đầu và đích luôn cùng một thành phần liên thông, nên ca ngẫu nhiên của Exp 1 luôn có đường đi.

**`base_instance` làm từng bước:**

1. Sinh lưới (mật độ kệ 0,2, ô chậm 0,1) cho tới khi thành phần lớn nhất có đủ `1 + n_tasks` ô thường.
2. Rút ngẫu nhiên `1 + n_tasks` ô thường khác nhau. Ô đầu là depot, các ô sau là điểm lấy hàng của
   `T1…Tn`. Robot tên `R1…Rk`.
3. Dựng một instance tạm (mọi slot dài 1 phút, chưa có ràng buộc), chỉ để tính bảng chặng bằng UCS.
   Từ bảng chặng lấy chuyến đi-về của từng task.
4. **Độ dài slot** (dòng 276–278): `L_j = max_rt + randint(0, 4)`, với `max_rt` là chuyến đi-về dài
   nhất. Vì vậy task nào cũng vừa mọi slot về độ dài.
5. Với từng task `Tk` theo thứ tự:
   - **cửa sổ:** với xác suất `window_p`, rút `a, b` trong `1..m` rồi lấy đoạn `[min(a, b), max(a, b)]`;
     nếu không thì `[1, m]`;
   - **thứ tự:** với mỗi task `Ti` đứng trước (`i < k`), với xác suất `precedence_p` thêm `Ti` vào
     `after` của `Tk`. Thứ tự chỉ trỏ về task đứng trước nên không bao giờ có chu trình;
   - **robot được phép:** nếu có từ 2 robot trở lên thì với xác suất `eligibility_p`, tập robot được
     phép là một tập con thật sự (1 tới `k − 1` robot), sắp theo thứ tự robot.
6. Mỗi cặp (robot, slot) nghỉ với xác suất `unavailable_p` (mặc định 0,1). Robot nghỉ hết mọi slot thì
   được giữ lại một slot ngẫu nhiên.
7. Trả về `instance_io.from_dict(...)`, tức instance đã qua đủ các luật kiểm tra của MS00.

**Chi tiết dễ bị hỏi:**
- **Vì sao độ dài slot theo chuyến dài nhất?**
  - Đề bài yêu cầu "đủ slot để có một số instance khả thi".
  - Quy tắc đầu tiên lấy chuyến đi-về của một task ngẫu nhiên. Khi đó task có chuyến dài thường không
    vừa slot nào, nên phần lớn instance vô nghiệm ngay lúc lọc miền.
  - Quy tắc mới để việc khả thi hay không do cửa sổ, robot được phép, lịch nghỉ, thứ tự và sức chứa
    quyết định. Sức chứa: mỗi cặp (robot, slot) chỉ nhận 1 task.
  - Hệ quả: Exp 2 không kiểm ràng buộc độ dài slot (U1). Ràng buộc này đã được kiểm ở bước 3 và 4b của
    demo và trong test MS03.
- **Đổi tham số nào thì instance còn giữ nguyên?**
  - Đổi `precedence_p` thì số lần rút số không đổi, vì mỗi cặp `i < k` luôn rút đúng 1 số. Instance chỉ
    thêm hoặc bớt cạnh thứ tự, phần còn lại giữ nguyên (thử ở mục 9.1, bài 5).
  - Đổi `window_p` hay `eligibility_p` thì khác: nhánh "có" rút thêm số, nên các task sau sẽ khác.
- **Instance mặc định:** 6 task, 2 robot, 3 slot, tức sức chứa đúng 6 cặp (robot, slot) cho 6 task.
  Chỉ cần một cặp nghỉ là vô nghiệm, nên 30 seed mặc định có cả ca khả thi lẫn ca vô nghiệm (test bắt
  buộc).

### 4.2 `experiments/common.py`

| Tên | Dòng | Làm gì |
|---|---|---|
| `REPO_ROOT` | 19 | thư mục gốc dự án; chạy từ thư mục nào cũng ghi đúng chỗ |
| `COMMON_COLUMNS` | 22 | 12 cột chung của §14.4: `exp, instance_id, seed, size, algo_or_method, status, moves, cost, expanded, calls, backtracks, time_ms` |
| `PALETTE`, `STATUS_COLORS` | 37, 47 | màu các đường (theo thứ tự thuật toán hoặc phương pháp) và màu trạng thái: khả thi xanh lá, vô nghiệm đỏ, hết giờ hổ phách |
| `results_dir(quick)` | 54 | `results/` hoặc `results/quick/`, tạo nếu chưa có |
| `ordered(df, extra_columns)` | 61 | đưa 12 cột chung lên đầu, cột riêng theo sau; cột không áp dụng điền chuỗi rỗng; không sửa DataFrame gốc |
| `write_csv(df, name, quick)`, `save_fig(fig, name, quick)` | 79, 87 | ghi `<name>.csv` (ô trống là chuỗi rỗng) và `<name>.png` (150 dpi) vào thư mục kết quả |
| `parse_args(argv, description=…)` | 95 | đối số dòng lệnh `--quick` và `--seed` (mặc định 0) |
| `new_figure(...)`, `style_axes(ax)` | 116, 131 | tạo hình bằng `Figure` + `FigureCanvasAgg` (không qua `pyplot`) và kiểu trục thống nhất |

File đặt `matplotlib.use("Agg")` ngay khi import, nên chạy thí nghiệm không cần màn hình.

### 4.3 `experiments/exp1_search.py`

Mọi module thí nghiệm theo cùng một khuôn (ARCHITECTURE §8). Mỗi module có các hằng `NAME`,
`EXTRA_COLUMNS`, `CHART_NAMES` và các hàm `run(quick, seed)`, `summarize(df)`, `plot(df)`, `main(argv)`.

**Lưới thí nghiệm** (`run`, dòng 82):

| | Bản đầy đủ | Bản nhanh |
|---|---|---|
| Kích thước | 10, 20, 50 | 10, 20 |
| Chi phí | đều (không có ô chậm) và không đều (15% ô chậm, 5 phút mỗi ô) | như bản đầy đủ |
| Mật độ kệ | 0,1 / 0,2 / 0,3 | 0,2 |
| Seed mỗi điểm | 30 | 3 |
| Ca không tới được | 30 mỗi kích thước | 2 mỗi kích thước |
| Tổng | 630 bản đồ × 5 thuật toán = 3.150 dòng | 16 bản đồ × 5 = 80 dòng |

- **Seed của từng bản đồ** (`_random_seed`, dòng 66):
  `seed_gốc × 1.000.000 + size × 10.000 + weighted × 1.000 + (mật_độ × 10) × 100 + idx`.
  - Ca không tới được dùng `seed_gốc × 1.000.000 + size × 10.000 + 5.000 + idx` (`_walled_seed`,
    dòng 77).
  - Hai công thức không bao giờ trùng nhau.
  - `instance_id` ghi lại seed, ví dụ `exp1-rand-n10-w1-d2-s101200`.
- **Bản đồ:** dựng thẳng thành `Grid` với địa hình và chi phí mặc định của loader (ô thường 1 phút,
  ô chậm 5 phút), không qua `Instance`.
- **Mỗi dòng CSV:**
  - `status` là `found` hoặc `no_path`;
  - `moves`, `cost`, `expanded`, `time_ms` lấy từ `SearchResult` (MS01);
  - cột riêng `density`, `weighted`, `case` (`random` hoặc `unreachable`);
  - `calls`, `backtracks` để trống.

**Tổng hợp** (`summarize`, dòng 180), theo (kích thước, có ô chậm hay không, thuật toán):
- `found_rate` tính trên mọi bản đồ ngẫu nhiên.
- Các số trung bình (`mean_moves`, `mean_cost`, `mean_cost_ratio_vs_ucs`, `mean_expanded`,
  `mean_time_ms`) chỉ tính trên bản đồ mà cả 5 thuật toán đều tìm thấy đường. Bản đồ ngẫu nhiên luôn có
  đường, nên thực tế là mọi bản đồ ngẫu nhiên.
- Hai số vô hướng gắn vào `summary.attrs`:
  - `ucs_astar_mismatches`: số bản đồ mà UCS và A* khác kết luận hoặc khác chi phí; phải bằng 0;
  - `unreachable_detection_rate`: tỷ lệ báo `no_path` trên ca không tới được.

**Biểu đồ** (`plot`, dòng 264):
- số node mở rộng trung bình theo kích thước (thang log, chi phí đều và không đều);
- tỷ số chi phí so với UCS trên bản đồ có ô chậm (biểu đồ cột, có ghi số);
- thời gian trung bình (thang log).

### 4.4 `experiments/exp2_csp.py`

**Lưới thí nghiệm** (`_configs`, dòng 115; `run`, dòng 127):

| Họ | Thay đổi | Cố định | Số slot |
|---|---|---|---|
| `tasks` | 4, 6, 8, 10, 12 task | 2 robot | `ceil(n_tasks / 2) + 1`: 3, 4, 5, 6, 7 |
| `robots` | 2, 3, 4 robot | 8 task | `ceil(8 / n_robots) + 1`: 5, 4, 3 |

- **Mức ràng buộc** (`LEVEL_PARAMS`, dòng 64). Mỗi mức là bộ ba (xác suất thứ tự, xác suất cửa sổ,
  xác suất giới hạn robot):
  - `low` = (0,1; 0,2; 0,1);
  - `high` = (0,25; 0,4; 0,3).

  Lịch nghỉ giữ mặc định 0,1. Lưới 10 × 10.
- **Quy mô:** 30 seed mỗi điểm, tức 8 cấu hình × 2 mức × 30 = 480 instance. Mỗi instance giải bằng 3
  phương pháp, giới hạn 10 giây. Bản nhanh: 4 và 6 task, 3 seed, 2 giây, tổng 36 lượt.
- **Seed của instance** (`_instance_seed`, dòng 85):
  `seed_gốc × 1.000.000 + họ × 100.000 + n_tasks × 1.000 + n_robots × 100 + mức × 50 + idx`.
  Họ `tasks` = 1, họ `robots` = 2; mức `low` = 0, mức `high` = 1.
- **Phần làm ngoài phép đo thời gian**, mỗi instance một lần:
  - dựng bảng chặng bằng A* (cùng chi phí với UCS);
  - dựng CSP bằng `build_base_csp`;
  - đếm `n_constraints` và `empty_domains`.

  Sau đó gọi `csp.solve` cho từng phương pháp. `time_ms` là thời gian do `solve` đo.

**Cột riêng:** `family`, `n_tasks`, `n_robots`, `n_slots`, `level`, cùng hai cột:
- `n_constraints` (`_count_constraints`, dòng 106): tổng số cạnh thứ tự, số task có cửa sổ hẹp hơn
  `[1, m]`, số task bị giới hạn robot, và số cặp (robot, slot) nghỉ;
- `empty_domains`: số task có miền rỗng ngay sau khi lọc ràng buộc đơn. Lớn hơn 0 thì bộ giải trả vô
  nghiệm với `calls = 0` (C7).

**Tổng hợp** (`summarize`, dòng 195), theo (họ, giá trị của họ, mức, phương pháp):
- `n_instances`, `share_solved`, `share_infeasible`, `share_timeout`;
- `share_trivial`: tỷ lệ instance có `empty_domains > 0`, tức bị quyết định trước khi tìm kiếm;
- `median_calls`, `mean_calls`, `max_calls`, `median_backtracks`, `median_time_ms`.

Trung vị cho biết instance "thường gặp". Trung bình và giá trị lớn nhất cho thấy phần đuôi nặng: vài
instance làm Backtracking tốn hàng trăm nghìn lời gọi.

Số vô hướng `status_disagreements` (dòng 185) đếm số instance có hai phương pháp kết luận trái nhau,
không tính lượt hết giờ. Số này phải bằng 0. `main` in thêm tỷ lệ khả thi nhỏ nhất qua mọi điểm.

**Biểu đồ** (`plot`, dòng 256):
- trung vị lời gọi theo số task (thang log), họ `tasks`;
- trung vị thời gian theo số task (thang log), họ `tasks`;
- cột chồng tỷ lệ trạng thái cho cả hai họ.

### 4.5 `ui/experiments_view.py` và `ui/tab_base.py`

- `render_base_experiments()` (dòng 114) đọc `results/<NAME>_summary.csv`, `<NAME>_raw.csv` và các PNG.
  Với mỗi thí nghiệm nó hiện:
  - một dòng kiểm tra: Exp 1 có số lần UCS lệch A* và tỷ lệ nhận ra ca không tới được; Exp 2 có số
    mâu thuẫn và số lượt hết giờ;
  - bảng tổng hợp;
  - các biểu đồ, xếp 2 cột.

  Chưa có file thì hiện hộp thông báo kèm lệnh cần chạy.
- Nút "Chạy bản nhanh" (`key="exp_base_quick"`) chạy cả hai thí nghiệm ở bản nhanh (khoảng 1–2 giây)
  và ghi vào `results/quick/`. Kết quả bản nhanh hiện phía trên kết quả bản đầy đủ.
- `ui/tab_base.py` chỉ thêm khung thu gọn "Thí nghiệm (Exp 1, Exp 2)" ở cuối tab.

## 5. Luồng dữ liệu và một lần chạy tay

```text
seed → generator (search_case / walled_case / base_instance)
     → Exp 1: Grid → search × 5 thuật toán → 1 dòng CSV mỗi lượt
     → Exp 2: build_leg_table (A*) → build_base_csp → csp.solve × 3 phương pháp → 1 dòng CSV mỗi lượt
     → summarize → *_summary.csv;  plot → *.png;  giao diện đọc lại các file này
```

### 5.1 Một instance của Exp 2: `exp2-tasks-t4-r2-low-s104200`

Lệnh dựng instance:
`base_instance(104200, n_tasks=4, n_robots=2, n_slots=3, precedence_p=0.1, window_p=0.2, eligibility_p=0.1)`.
Depot ở (7, 3).

| Task | Ô lấy hàng | Đi / về (phút) | Đi-về | Cửa sổ | Làm sau |
|---|---|---|---|---|---|
| T1 | (8, 4) | 2 / 2 | 4 | [2, 2] | — |
| T2 | (8, 2) | 2 / 2 | 4 | [1, 3] | — |
| T3 | (0, 5) | 11 / 11 | 22 | [2, 3] | — |
| T4 | (6, 9) | 7 / 7 | 14 | [1, 3] | T3 |

1. Chuyến dài nhất là 22 phút (T3), nên ba slot dài 22 + {0, 1, 2} = **22, 23, 24** phút. Cả hai robot
   sẵn sàng mọi slot; task nào cũng giao được cho cả hai robot.
2. `n_constraints = 3`: 1 cạnh thứ tự (T4 sau T3) và 2 cửa sổ hẹp (T1, T3).
3. Miền sau khi lọc ràng buộc đơn:
   - T1 chỉ còn Slot 2: `(R1, 2)`, `(R2, 2)`;
   - T3 còn Slot 2 và 3 (4 giá trị);
   - T2 và T4 còn đủ 6 giá trị.

   Không miền nào rỗng (`empty_domains = 0`). Ràng buộc thứ tự không được lọc vào miền, nên T4 vẫn còn
   Slot 1.
4. **Backtracking** (6 lời gọi, 1 backtrack), gán theo thứ tự T1, T2, T3, T4:
   - T1 = (R1, 2); T2 = (R1, 1);
   - T3: (R1, 2) trùng T1 nên bỏ qua, chọn (R1, 3);
   - T4 phải ở slot sau Slot 3, không còn giá trị nào. Lời gọi này thất bại, tính là 1 backtrack;
   - quay lại chọn T3 = (R2, 2); T4 = (R1, 3); xong.
5. **MRV** (6 lời gọi, 1 backtrack): chọn T1 trước (ít giá trị nhất), rồi T3, rồi T4. T4 không còn giá
   trị hợp lệ nên phải quay lui, giống Backtracking.
6. **MRV + FC** (5 lời gọi, 0 backtrack): khi thử T3 = (R1, 3), bước kiểm tra tiến làm miền của T4 rỗng
   ngay. Bộ giải bỏ giá trị đó mà không cần gọi đệ quy.
7. Cả ba ra cùng một lịch:
   - Slot 1: R1 làm T2;
   - Slot 2: R1 làm T1, R2 làm T3;
   - Slot 3: R1 làm T4.

   Khớp dòng tương ứng trong `results/exp2_csp_raw.csv`.

Bỏ cạnh "T4 sau T3" (`precedence_p=0.0`, phần còn lại không đổi) thì cả ba phương pháp cùng 5 lời gọi,
0 backtrack (mục 9.1, bài 5).

### 5.2 Một bản đồ của Exp 1: `exp1-rand-n10-w1-d2-s101200`

Lưới 10 × 10 có ô chậm, đi từ (8, 9) tới (6, 3):

| Thuật toán | Số bước | Chi phí (phút) | Node mở rộng |
|---|---|---|---|
| BFS | 8 | 8 | 38 |
| DFS | 28 | 32 | 31 |
| UCS | 8 | 8 | 37 |
| Greedy | 8 | 8 | 18 |
| A* | 8 | 8 | 15 |

- Trên bản đồ này, đường ngắn nhất không phải đi qua ô chậm, nên BFS và Greedy cũng ra chi phí tối ưu.
- A* mở rộng ít hơn UCS khoảng 2,5 lần.
- DFS vẫn tìm được đường nhưng tốn gấp 4 lần.

### 5.3 Kết quả Exp 1

![Exp 1 — số node mở rộng](../../results/exp1_search_expanded.png)

![Exp 1 — tỷ số chi phí so với UCS](../../results/exp1_search_cost_ratio.png)

![Exp 1 — thời gian chạy](../../results/exp1_search_time.png)

Số liệu chính ở lưới 50 × 50 (`results/exp1_search_summary.csv`, 90 bản đồ mỗi ô):

| Lưới 50 × 50 | BFS | DFS | UCS | Greedy | A* |
|---|---|---|---|---|---|
| Chi phí đều: node mở rộng | 1.240 | 1.180 | 1.240 | 66 | 285 |
| Chi phí đều: chi phí so với UCS | 1,00 | 13,45 | 1,00 | 1,11 | 1,00 |
| Có ô chậm: node mở rộng | 1.253 | 949 | 1.235 | 69 | 334 |
| Có ô chậm: chi phí so với UCS | 1,38 | 17,27 | 1,00 | 1,52 | 1,00 |
| Có ô chậm: thời gian (ms) | 1,18 | 1,17 | 1,84 | 0,11 | 0,58 |

Nhận xét:
- **UCS và A\*:**
  - luôn cùng chi phí tối ưu: 0 lệch trên 540 bản đồ;
  - A* mở rộng ít hơn hoặc bằng UCS trên từng bản đồ: trung bình ít hơn khoảng 2–2,5 lần ở 10 × 10 và
    3,7–4,4 lần ở 50 × 50.
- **BFS:**
  - trên bản đồ chi phí đều, UCS mở rộng **đúng bằng** BFS trên từng bản đồ. Mọi bước đều tốn 1 phút,
    và hàng đợi ưu tiên phá hòa theo thứ tự chèn, nên lấy node ra đúng theo thứ tự của BFS;
  - trên bản đồ có ô chậm, BFS đi ít bước nhất (45,4 bước ở 50 × 50, UCS 48,4) nhưng tốn thời gian đi
    nhiều hơn 38%. BFS đắt hơn UCS trên 198/270 bản đồ.
- **Greedy và DFS:**
  - Greedy mở rộng ít nhất nhưng không tối ưu: đắt hơn UCS trên 217/270 bản đồ có ô chậm;
  - DFS cho đường đắt gấp 13–17 lần ở 50 × 50.
- **Ca không tới được:**
  - cả 5 thuật toán đều báo `no_path` (450/450 lượt);
  - cả 5 mở rộng **cùng số node**, bằng số ô của vùng chứa điểm đầu: trung bình 72, 310 và 1.990 node
    ở 10, 20 và 50. Phải duyệt hết vùng mới kết luận được.
- **Thời gian:**
  - các con số đều dưới 2 ms nên nhiễu; chỉ dùng để so tương đối;
  - BFS nhanh hơn UCS dù mở rộng ngang nhau, vì không phải duy trì heap.

### 5.4 Kết quả Exp 2

![Exp 2 — trung vị lời gọi](../../results/exp2_csp_calls.png)

![Exp 2 — trung vị thời gian](../../results/exp2_csp_time.png)

![Exp 2 — tỷ lệ trạng thái](../../results/exp2_csp_status.png)

Bảng theo điểm, 30 instance mỗi điểm. Cột "Trước TK" là số instance bị quyết định trước khi tìm kiếm.
Ba cột cuối ghi số lời gọi dạng trung vị / trung bình / lớn nhất; "TO" là số lượt hết giờ.

| Điểm | Mức | Khả thi | Trước TK | Backtracking | BT + MRV | BT + MRV + FC |
|---|---|---|---|---|---|---|
| 4 task, 3 slot | `low` | 29/30 | 1 | 5 / 5,4 / 15 | 5 / 5,0 / 7 | 5 / 4,8 / 5 |
| 4 task, 3 slot | `high` | 21/30 | 1 | 5 / 8,0 / 31 | 5 / 4,7 / 8 | 5 / 4,0 / 6 |
| 6 task, 4 slot | `low` | 27/30 | 0 | 7,5 / 16,3 / 134 | 7 / 14,0 / 131 | 7 / 11,1 / 83 |
| 6 task, 4 slot | `high` | 15/30 | 0 | 15 / 65,1 / 1.053 | 7 / 8,2 / 47 | 7 / 5,8 / 25 |
| 8 task, 5 slot | `low` | 25/30 | 1 | 13,5 / 1.230,5 / 32.901 | 9 / 12,9 / 109 | 9 / 9,6 / 40 |
| 8 task, 5 slot | `high` | 14/30 | 2 | 80 / 1.127,5 / 13.323 | 9 / 9,5 / 38 | 9 / 6,6 / 25 |
| 10 task, 6 slot | `low` | 24/30 | 0 | 24,5 / 12.265,6 / 318.727 | 12 / 1.858,8 / 45.008 | 11 / 1.178,6 / 28.476 |
| 10 task, 6 slot | `high` | 8/30 | 2 | 198,5 / 3.995,9 / 46.805 | 5,5 / 29,7 / 235 | 3 / 17,9 / 156 |
| 12 task, 7 slot | `low` | 22/30 | 1 | 106 / 113.259,3 / 1.696.875 (1 TO) | 14 / 22.435,2 / 518.328 (1 TO) | 13 / 36.324,0 / 991.564 |
| 12 task, 7 slot | `high` | 9/30 | 0 | 1.671,5 / 38.262,4 / 453.078 | 8,5 / 47,9 / 539 | 4,5 / 27,4 / 349 |
| 2 robot, 5 slot | `low` | 26/30 | 0 | 10 / 500,0 / 7.205 | 9 / 69,4 / 1.804 | 9 / 46,6 / 1.142 |
| 2 robot, 5 slot | `high` | 17/30 | 0 | 28 / 79,9 / 383 | 9 / 8,8 / 33 | 9 / 6,6 / 16 |
| 3 robot, 4 slot | `low` | 25/30 | 0 | 9 / 9.761,0 / 148.537 | 9 / 10,5 / 61 | 9 / 8,2 / 16 |
| 3 robot, 4 slot | `high` | 12/30 | 0 | 485,5 / 1.849,1 / 14.185 | 9,5 / 58,7 / 1.122 | 9 / 24,8 / 453 |
| 4 robot, 3 slot | `low` | 24/30 | 0 | 16,5 / 8.990,3 / 120.985 | 9,5 / 10,1 / 21 | 9 / 7,8 / 10 |
| 4 robot, 3 slot | `high` | 7/30 | 1 | 380,5 / 2.861,8 / 32.216 | 9 / 82,2 / 1.901 | 3,5 / 40,9 / 989 |

Trung vị số lời gọi tách theo kết luận (họ `tasks`; lệnh tính lại ở mục 10):

| Task | Mức | Backtracking: khả thi / vô nghiệm | BT + MRV: khả thi / vô nghiệm | BT + MRV + FC: khả thi / vô nghiệm |
|---|---|---|---|---|
| 6 | `low` | 7 / 65 | 7 / 65 | 7 / 41 |
| 6 | `high` | 7 / 37 | 7 / 5 | 7 / 3 |
| 8 | `low` | 11 / 839 | 9 / 7 | 9 / 3 |
| 8 | `high` | 22 / 346,5 | 9,5 / 3,5 | 9 / 1 |
| 10 | `low` | 16 / 10.675 | 12 / 463 | 11 / 291 |
| 10 | `high` | 111,5 / 515,5 | 16 / 4 | 12,5 / 1,5 |
| 12 | `low` | 24 / 301.987,5 | 14 / 9.152 | 13 / 5.807 |
| 12 | `high` | 90 / 5.987 | 28 / 4 | 20 / 1 |

Nhận xét:
- **Tổng quan:**
  - 480 instance: 305 khả thi, 175 vô nghiệm;
  - chỉ 9 instance (1,9%) bị quyết định ngay lúc lọc miền. Ví dụ `s104213`: T3 có cửa sổ [2, 2] nhưng
    cả hai robot nghỉ Slot 2;
  - không có mâu thuẫn kết luận nào; 2 lượt hết giờ rơi vào cùng một instance (12 task, `low`).
- **Lời gọi:**
  - trung vị của Backtracking tăng theo cấp số nhân khi tăng số task: mức `low` từ 5 lên 106, mức
    `high` từ 5 lên 1.672;
  - MRV và MRV + FC giữ ở 3–14.
- **Instance vô nghiệm là nơi các phương pháp khác nhau.**
  - Instance khả thi rẻ với cả ba phương pháp: trung vị không quá 112 lời gọi.
  - Ở mức `high`, từ 8 task trở lên có 53–73% instance vô nghiệm. Nhiều ràng buộc làm mâu thuẫn lộ ra
    sớm: MRV và FC chứng minh vô nghiệm sau vài lời gọi, còn Backtracking cần từ vài chục tới vài nghìn.
  - Ở mức `low`, instance vô nghiệm hiếm nhưng rất khó: mâu thuẫn nằm sâu, phải duyệt gần hết không
    gian. Với 12 task, ngay cả FC cũng cần trung vị 5.807 lời gọi, Backtracking khoảng 300.000.
  - Đây là hiện tượng quen thuộc của CSP: ít ràng buộc thì phần lớn khả thi nhưng ca vô nghiệm khó nhất;
    nhiều ràng buộc thì phần lớn vô nghiệm nhưng dễ bác bỏ.
- **Heuristic không phải lúc nào cũng nhanh hơn** (biểu đồ thời gian):
  - ở bài nhỏ, Backtracking có trung vị thời gian thấp nhất;
  - MRV phải đếm số giá trị hợp lệ của mọi biến chưa gán ở mỗi lời gọi, nên MRV (không FC) chậm nhất ở
    mức `low` cho tới 10 task;
  - Backtracking chỉ bị vượt từ khoảng 10–12 task ở mức `low` và 6–8 task ở mức `high`.
- **Phần đuôi nặng:** trung bình lớn hơn trung vị hàng trăm lần. Ví dụ 12 task, mức `low`: Backtracking
  có trung vị 106 nhưng trung bình 113.259. Chỉ nhìn trung vị sẽ bỏ sót các instance khó.
- **Instance khó nhất** là `exp2-tasks-t12-r2-low-s112228`, một instance vô nghiệm:
  - Backtracking và BT + MRV hết 10 giây;
  - MRV + FC chứng minh vô nghiệm sau khoảng 4,4 giây với 991.564 lời gọi;
  - vì vậy cột `max_calls` của MRV + FC (991.564) lớn hơn của MRV (518.328, dừng lúc hết giờ).
- **Họ `robots`** (8 task): thêm robot thì số slot giảm (5, 4, 3). Ở mức `high`, tỷ lệ khả thi giảm từ
  57% xuống 40% rồi 23%. Lý do: một chuỗi thứ tự dài hơn số slot là vô nghiệm, và cửa sổ trên ít slot
  dễ đụng lịch nghỉ hơn.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_random_grid_determinism_and_terrain_chars` | cùng seed cùng lưới; chỉ có `#`, `.`, `~`; không có ô chậm khi `slow_ratio = 0` | qua |
| `test_largest_component_connectivity_and_determinism` | gom cả ô thường và ô chậm; hai thành phần bằng nhau thì lấy thành phần gặp trước; lưới toàn kệ trả `[]` | qua |
| `test_search_case_properties_and_determinism` | 2 ô thường khác nhau, cùng thành phần, đủ xa; BFS tìm thấy đường | qua |
| `test_walled_case_unreachable_and_start_unchanged` | 4 ô kề đích là kệ; cả 5 thuật toán báo không có đường (`path = ()`, `moves` và `cost` là `None`) | qua |
| `test_base_instance_determinism_validation_and_reachability` | cùng seed cùng `dumps`; qua loader; đọc lại JSON ra đúng instance; các ô phân biệt, là ô thường, cùng thành phần; mọi task đi-về được | qua |
| `test_base_instance_every_task_round_trip_fits_every_slot` (4 cấu hình × 4 seed) | quy tắc slot mới: mọi chuyến đi-về ≤ mọi slot | qua; chạy với generator cũ thì 16/16 trường hợp hỏng |
| `test_base_instance_30_seeds_yield_solved_and_infeasible` | 30 seed mặc định có cả ca khả thi lẫn vô nghiệm | qua |
| `test_generator_invalid_inputs_raise_value_error` | tham số sai báo `ValueError` | qua |
| `test_common_ordered_places_common_columns_first_and_fills_missing` | thứ tự cột, ô trống, không sửa đầu vào | qua |
| `test_exp1_quick_schema_determinism_optimality_and_plots` | cột chuẩn; 2 lần chạy giống nhau (trừ `time_ms`); UCS = A*; nhận ra 100% ca không tới được; đủ 3 hình | qua |
| `test_exp2_quick_schema_determinism_agreement_and_plots` | cột chuẩn và cột riêng (có `empty_domains`); mức `high` đúng; 2 lần chạy giống nhau; 0 mâu thuẫn; bảng tổng hợp có cột mới; đủ 3 hình | qua |
| `test_cli_quick_writes_csv_and_png_into_results_quick` | `main(["--quick"])` ghi đủ 10 file vào `results/quick/` | qua |
| `test_tab1_experiments_quick_button_smoke` | bấm "Chạy bản nhanh" trong app không lỗi | qua |

**Kiến trúc sư kiểm độc lập:**

| Việc | Kết quả |
|---|---|
| Viết bộ giải tham chiếu riêng (Dijkstra tự viết, quy hoạch động theo slot trên tập task đã đặt), tự đối chiếu bằng vét cạn trên 120 instance nhỏ, rồi chạy trên cả 480 instance của Exp 2 | kết luận đúng ở cả 1.438 lượt không hết giờ; `empty_domains`, `n_constraints` và độ dư slot (0–4 phút) đúng trên cả 480 instance |
| Chạy lại Exp 2 bản đầy đủ (49,5 giây) | khớp `results/` ở mọi cột trừ thời gian; chỉ khác số lời gọi của 2 lượt hết giờ, vốn phụ thuộc tốc độ máy |
| Chạy lại Exp 1 bản đầy đủ (2,5 giây) | khớp 100% (3.150 dòng) |
| Chạy Exp 2 bản nhanh bằng dòng lệnh hai lần | giống hệt, trừ cột thời gian |
| Tính lại bảng tổng hợp Exp 2 từ dữ liệu thô | khớp với `results/exp2_csp_summary.csv` và bảng trong hand-off |
| Mở app trong trình duyệt tích hợp, mở mục thí nghiệm | hiện đúng dữ liệu mới (0 mâu thuẫn, 2 lượt hết giờ, 1.440 lượt giải); log server không lỗi |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| **Vòng sửa 1:** độ dài slot `max_rt + randint(0, 4)` thay cho "chuyến đi-về của một task ngẫu nhiên + `randint(0, 4)`" | quy tắc cũ làm 58,5% instance vô nghiệm trước khi tìm kiếm; ở mức `high` từ 8 task trở lên không có instance khả thi nào, trong khi đề yêu cầu phải có | còn 9/480 instance quyết định trước tìm kiếm; mọi điểm có 23–97% khả thi; Exp 2 không còn kiểm U1 |
| **Vòng sửa 1:** mức `high` đổi từ (0,4; 0,5; 0,4) thành (0,25; 0,4; 0,3) | kiến trúc sư mô phỏng trước: với mức cũ, ở 10–12 task gần như không còn instance khả thi | `high` khả thi 23–70% |
| **Vòng sửa 1:** thêm `empty_domains`, `share_trivial`, `mean_calls`, `max_calls` | trung vị che mất phần đuôi nặng và các instance quyết định trước tìm kiếm | bảng tổng hợp đọc được cả phần đuôi |
| Exp 2 dựng bảng chặng bằng A*, còn generator đo bằng UCS | A* cùng chi phí với UCS (MS01) | không đổi kết quả |
| Seed từng bản đồ và instance tính theo công thức của cấu hình | tái lập được từng instance riêng lẻ; không trùng seed giữa các điểm | chạy lại một instance chỉ cần seed trong CSV |
| `n_constraints` đếm các ràng buộc "đang bật" của instance | để thấy bằng số rằng mức `high` có nhiều ràng buộc hơn `low` | chỉ là cột thông tin, không dùng khi tổng hợp |
| Cột không áp dụng để chuỗi rỗng | §14.4 | Exp 1 để trống `calls`, `backtracks`; Exp 2 để trống `moves`, `cost`, `expanded` |
| `tests/test_ui_smoke.py` nằm ngoài danh sách file được phép: số bảng kỳ vọng thành 2 + số bảng tổng hợp có trong `results/` | mục thí nghiệm thêm bảng vào tab 1; mọi kiểm tra khác của MS04 giữ nguyên | kiến trúc sư chấp nhận; MS10 phải sửa tiếp test này (mục 8) |
| Biểu đồ lời gọi chuyển sang thang symlog khi có trung vị bằng 0 | lúc còn quy tắc slot cũ, nhiều điểm có trung vị 0 | với dữ liệu hiện tại không xảy ra; vẫn là thang log |
| `found_rate` tính trên mọi bản đồ ngẫu nhiên; số trung bình chỉ tính trên bản đồ cả 5 thuật toán tìm thấy | để các thuật toán được so trên cùng một tập bản đồ | bản đồ ngẫu nhiên luôn có đường, nên hai tập trùng nhau |

## 8. Hạn chế và việc để lại cho sau

- **Kết quả phụ thuộc tốc độ máy:**
  - Giới hạn 10 giây làm lượt hết giờ phụ thuộc máy. Trên máy chậm hơn khoảng 2,3 lần, instance
    `s112228` có thể hết giờ cả với MRV + FC.
  - Kết luận của các lượt không hết giờ không đổi giữa các máy. Số lời gọi của lượt hết giờ thì luôn
    khác nhau.
- **Thời gian nhiễu:** ở bài nhỏ (Exp 1 và Exp 2) thời gian đo dưới 1 ms, chạy lại sẽ khác một chút.
  Chỉ dùng để so tương đối.
- **Exp 2 không kiểm U1:** slot luôn đủ dài nên ràng buộc độ dài slot không bao giờ chặn. U1 được kiểm
  ở bước 3 và 4b của demo và trong test MS03.
- **Ca không tới được của Exp 1 chỉ có một kiểu:** đích bị bọc kín bằng kệ. Kiểu "điểm đầu và đích ở hai
  vùng khác nhau" chưa có, nhưng về thuật toán thì như nhau: đều phải duyệt hết vùng chứa điểm đầu.
- **Hand-off còn số cũ:** các mục §4–§9 của hand-off còn tả Exp 2 theo thiết kế cũ (9,72 giây, trung vị
  bằng 0). Mục "Fix round 1" mới là số đúng; bản mô tả này dùng số mới.
- **Lặt vặt:**
  - Chạy `uv run pytest` ghi đè `results/quick/` (test dòng lệnh và test nút bấm). Thư mục này không
    đưa vào git nên không ảnh hưởng gì.
  - `test_exp1_quick_schema_determinism_optimality_and_plots` có một dòng `assert` lặp lại (vô hại).
  - Trong biểu đồ thời gian Exp 2, điểm Backtracking ở 12 task (mức `low`) chạm mép trên khung hình.
- **Đã ghi vào prompt các milestone sau:**
  - **MS10:** test đếm bảng `test_app_loads_with_demo_solved_tables_and_tab2_placeholder` đếm bảng của
    cả hai tab và kiểm câu báo tạm của tab 2. Khi làm tab 2 thật phải sửa test này: kiểm bảng của tab 1
    theo cột, không theo tổng số bảng.
  - **MS11:** `energy_instance` dùng cùng quy tắc slot. Exp 2+ chọn số slot theo
    `ceil(n_tasks / n_robots) + 1` như Exp 2: nếu giữ 3 slot cố định thì 8 task với 2 robot luôn vô
    nghiệm vì thiếu chỗ. Bảng tổng hợp có thêm các cột như Exp 2.

## 9. Dành cho người phụ trách (TV4, TV1, TV2)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Đoán kết quả trước, rồi chạy lệnh và đối chiếu với bảng đáp án.

1. Sinh `base_instance(7)` hai lần và `base_instance(8)` một lần. Hai chuỗi JSON đầu có giống nhau
   không? Chuỗi thứ ba thì sao?

   ```bash
   uv run python -c "
   from warehouse.generator import base_instance; from warehouse.instance_io import dumps
   print(dumps(base_instance(7)) == dumps(base_instance(7)), dumps(base_instance(7)) == dumps(base_instance(8)))"
   ```

2. Biết các chuyến đi-về của `base_instance(0)`, mỗi slot dài trong khoảng nào?

   ```bash
   uv run python -c "
   from warehouse.generator import base_instance; from warehouse.search import build_leg_table
   from warehouse.scheduling import round_trip
   i = base_instance(0); legs = build_leg_table(i, 'ucs')
   rts = [round_trip(legs, t.id) for t in i.tasks]; print(rts, max(rts), i.slots)"
   ```

3. Trên bản đồ chi phí đều `search_case(100200, 10, 0.2, False)`, BFS và UCS mở rộng bao nhiêu node?
   A* thì sao?

   ```bash
   uv run python -c "
   from warehouse.generator import search_case; from warehouse.grid import Grid
   from warehouse.instance_io import DEFAULT_TERRAIN, DEFAULT_COST; from warehouse.search import search
   rows, s, g = search_case(100200, 10, 0.2, False); grid = Grid(rows, DEFAULT_TERRAIN, DEFAULT_COST)
   for a in ('bfs', 'ucs', 'astar'):
       r = search(grid, s, g, a); print(a, r.cost, r.expanded)"
   ```

4. Trên ca không tới được `walled_case(105000, 10)`, thuật toán nào mở rộng ít node nhất?

   ```bash
   uv run python -c "
   from warehouse.generator import walled_case; from warehouse.grid import Grid
   from warehouse.instance_io import DEFAULT_TERRAIN, DEFAULT_COST; from warehouse.search import search, ALGORITHMS
   rows, s, g = walled_case(105000, 10); grid = Grid(rows, DEFAULT_TERRAIN, DEFAULT_COST)
   for a in ALGORITHMS:
       r = search(grid, s, g, a); print(a, r.found, r.expanded)"
   ```

5. Lấy instance ở mục 5.1 và bỏ ràng buộc thứ tự (`precedence_p=0.0`). Số lời gọi và backtrack của 3
   phương pháp thay đổi thế nào?

   ```bash
   uv run python -c "
   from warehouse.generator import base_instance; from warehouse.search import build_leg_table
   from warehouse.scheduling import build_base_csp; from warehouse.csp import solve
   for p in (0.1, 0.0):
       i = base_instance(104200, n_tasks=4, n_robots=2, n_slots=3, precedence_p=p, window_p=0.2, eligibility_p=0.1)
       csp = build_base_csp(i, build_leg_table(i, 'astar'))
       for m in ('bt', 'bt_mrv', 'bt_mrv_fc'):
           r = solve(csp, m); print(p, m, r.status, r.calls, r.backtracks)"
   ```

6. Instance `s104213` (4 task, mức `low`) vô nghiệm với `calls = 0`. Vì sao?

   ```bash
   uv run python -c "
   from warehouse.generator import base_instance; from warehouse.search import build_leg_table
   from warehouse.scheduling import build_base_csp; from warehouse.csp import solve
   i = base_instance(104213, n_tasks=4, n_robots=2, n_slots=3, precedence_p=0.1, window_p=0.2, eligibility_p=0.1)
   csp = build_base_csp(i, build_leg_table(i, 'astar'))
   print([t for t, d in csp.domains.items() if not d], i.task('T3').window, [sorted(r.available) for r in i.robots])
   r = solve(csp, 'bt'); print(r.status, r.calls)"
   ```

7. Với instance khó nhất `s112228`, Backtracking được 2 giây và MRV + FC được 10 giây. Mỗi bên cho kết
   quả gì? (Lệnh chạy khoảng 6 giây.)

   ```bash
   uv run python -c "
   from warehouse.generator import base_instance; from warehouse.search import build_leg_table
   from warehouse.scheduling import build_base_csp; from warehouse.csp import solve
   i = base_instance(112228, n_tasks=12, n_robots=2, n_slots=7, precedence_p=0.1, window_p=0.2, eligibility_p=0.1)
   csp = build_base_csp(i, build_leg_table(i, 'astar'))
   for m, lim in (('bt', 2), ('bt_mrv_fc', 10)):
       r = solve(csp, m, time_limit_s=lim); print(m, r.status, r.calls, round(r.time_ms))"
   ```

8. Chạy Exp 2 bản nhanh hai lần trong cùng một tiến trình. Bỏ cột thời gian thì hai bảng có giống nhau
   không?

   ```bash
   uv run python -c "
   from experiments import exp2_csp
   a = exp2_csp.run(quick=True).drop(columns='time_ms'); b = exp2_csp.run(quick=True).drop(columns='time_ms')
   print(a.equals(b), len(a), exp2_csp.status_disagreements(a))"
   ```

9. Đọc bảng tổng hợp Exp 1. Ở lưới 50 × 50 có ô chậm, A* mở rộng ít hơn UCS bao nhiêu lần? Greedy đắt
   hơn UCS bao nhiêu?

   ```bash
   uv run python -c "
   import pandas as pd
   s = pd.read_csv('results/exp1_search_summary.csv'); s = s[(s['size'] == 50) & s.weighted]
   print(s.set_index('algo_or_method')[['mean_cost_ratio_vs_ucs', 'mean_expanded']])"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | `True False` | mọi lần rút số đi từ `random.Random(seed)`; seed khác thì dãy số khác |
| 2 | đi-về `[16, 18, 18, 24, 20, 22]`, `max_rt = 24`, slot `(25, 26, 25)` | mỗi slot bằng 24 cộng một số từ 0 tới 4 |
| 3 | BFS và UCS: chi phí 7, mở rộng 23; A*: chi phí 7, mở rộng 11 | chi phí đều thì UCS lấy node ra đúng thứ tự của BFS; A* nhờ heuristic bỏ qua các node đi xa khỏi đích |
| 4 | cả 5 đều `False 68` | phải duyệt hết 68 ô của vùng chứa điểm đầu mới kết luận được; thứ tự duyệt khác nhau nhưng số node như nhau |
| 5 | có thứ tự: `bt` 6 lời gọi / 1 backtrack, `bt_mrv` 6 / 1, `bt_mrv_fc` 5 / 0; bỏ thứ tự: cả ba 5 / 0 | không còn "T4 sau T3" thì không có ngõ cụt; 5 lời gọi = 4 lần gán + 1 lời gọi khi đã gán đủ |
| 6 | miền rỗng `['T3']`, cửa sổ `(2, 2)`, robot sẵn sàng `[[1, 3], [1, 3]]`; `infeasible 0` | T3 chỉ được làm ở Slot 2 nhưng cả hai robot nghỉ Slot 2. Có miền rỗng sau lọc đơn thì trả vô nghiệm, không gọi đệ quy (C7) |
| 7 | `bt timeout` (khoảng 200–300 nghìn lời gọi, tùy máy); `bt_mrv_fc infeasible 991564` sau khoảng 4 giây | chứng minh vô nghiệm phải duyệt hết không gian; FC cắt nhánh sớm nên xong trong giới hạn |
| 8 | `True 36 0` | tất định theo seed; 3 phương pháp không mâu thuẫn |
| 9 | UCS 1.234,74 / A* 333,64 ≈ 3,7 lần; Greedy đắt hơn 52% (tỷ số 1,5169) | A* có heuristic chấp nhận được nên vẫn tối ưu mà mở rộng ít hơn; Greedy chỉ nhìn heuristic nên đi thẳng qua ô chậm |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Vì sao chạy lại thí nghiệm ra đúng số cũ?
  **Gợi ý:**
  - Mọi số ngẫu nhiên đi từ `random.Random(seed)`. Seed của từng bản đồ hay instance tính theo công
    thức của cấu hình và được ghi trong CSV.
  - Thứ tự duyệt cố định: ô kề theo lên, xuống, trái, phải; phá hòa theo thứ tự chèn.
  - Chỉ cột thời gian thay đổi giữa các lần chạy.
- **Hỏi:** `time_ms` gồm những gì?
  **Gợi ý:** Chỉ thời gian của thuật toán, đo bằng `time.perf_counter()` bên trong `search` và `solve`.
  Không tính sinh bản đồ, dựng bảng chặng, dựng CSP hay vẽ hình (§14.4, ARCHITECTURE §8).
- **Hỏi:** Vì sao A* luôn cùng chi phí với UCS mà mở rộng ít hơn?
  **Gợi ý:**
  - Heuristic là khoảng cách Manhattan nhân τ nhỏ nhất. Nó không bao giờ vượt chi phí thật và nhất
    quán, nên A* vẫn tối ưu.
  - A* ưu tiên node gần đích, bỏ qua những vùng mà UCS phải loang ra theo mọi hướng.
  - Exp 1: 0 lệch trên 540 bản đồ; ở 50 × 50, A* mở rộng ít hơn 3,7–4,4 lần.
- **Hỏi:** Trên bản đồ có ô chậm, vì sao BFS đi ít bước hơn UCS mà lại tốn thời gian hơn?
  **Gợi ý:** BFS tối thiểu số bước, không quan tâm mỗi bước tốn bao lâu, nên có thể đi qua ô chậm (5
  phút). UCS chấp nhận đi vòng thêm vài bước để tránh ô chậm. Ở 50 × 50: BFS đi 45,4 bước nhưng tốn hơn
  UCS 38%.
- **Hỏi:** Vì sao ở ca không tới được, cả 5 thuật toán mở rộng cùng số node?
  **Gợi ý:** Muốn kết luận không có đường thì phải duyệt hết vùng đi được chứa điểm đầu. Heuristic chỉ
  đổi thứ tự duyệt, không bớt được node nào.
- **Hỏi:** Exp 2 đặt độ dài slot thế nào, và vì sao?
  **Gợi ý:**
  - `L_j` = chuyến đi-về dài nhất cộng 0–4 phút, để task nào cũng vừa mọi slot.
  - Khả thi hay không khi đó do cửa sổ, robot được phép, lịch nghỉ, thứ tự và sức chứa quyết định.
  - Cách cũ (theo một task ngẫu nhiên) làm 58,5% instance vô nghiệm trước khi tìm kiếm, nên ba phương
    pháp không có gì để so.
- **Hỏi:** MRV có luôn nhanh hơn không?
  **Gợi ý:**
  - Không. Ở bài nhỏ, Backtracking có trung vị thời gian thấp nhất, vì MRV phải đếm giá trị hợp lệ của
    mọi biến chưa gán ở mỗi lời gọi.
  - MRV có lợi khi bài đủ lớn hoặc nhiều ràng buộc.
  - Đúng ý đề nhắc: "do not assume that a heuristic always improves runtime".
- **Hỏi:** Vì sao báo cả trung vị, trung bình và giá trị lớn nhất?
  **Gợi ý:**
  - Số lời gọi có phân bố đuôi rất nặng. Ví dụ 12 task, mức `low`: Backtracking có trung vị 106,
    trung bình 113.259 và lớn nhất trên 1,6 triệu.
  - Trung vị mô tả instance thường gặp; trung bình và giá trị lớn nhất cho thấy rủi ro.
- **Hỏi:** Instance nào khó nhất, và vì sao?
  **Gợi ý:**
  - Các instance vô nghiệm ở mức ràng buộc thấp.
  - Ít ràng buộc thì mâu thuẫn nằm sâu, phải duyệt gần hết không gian mới thấy. Nhiều ràng buộc thì
    mâu thuẫn lộ ra sớm.
  - Ví dụ `s112228` (12 task) làm Backtracking và MRV hết 10 giây; FC cần gần 1 triệu lời gọi.
- **Hỏi:** `status_disagreements` kiểm tra gì? Vì sao bỏ qua lượt hết giờ?
  **Gợi ý:**
  - Đó là số instance có hai phương pháp kết luận trái nhau: một bên khả thi, một bên vô nghiệm.
  - Hết giờ nghĩa là chưa kết luận, nên không mâu thuẫn với kết luận nào.
  - Phải bằng 0, vì ba phương pháp giải cùng một CSP, chỉ khác thứ tự duyệt.
- **Hỏi:** `empty_domains` và `share_trivial` là gì?
  **Gợi ý:**
  - `empty_domains` là số task không còn cặp (robot, slot) nào sau khi lọc ràng buộc đơn. Lớn hơn 0 thì
    vô nghiệm ngay, `calls = 0` (C7).
  - `share_trivial` là tỷ lệ instance như vậy ở mỗi điểm. Sau vòng sửa chỉ còn 9/480.
- **Hỏi:** Vì sao thêm robot (8 task) lại làm instance khó khả thi hơn ở mức `high`?
  **Gợi ý:**
  - Số slot giảm theo công thức `ceil(8 / n_robots) + 1`: 5, 4, 3.
  - Một chuỗi "làm sau" dài hơn số slot là vô nghiệm, vì mỗi bước trong chuỗi phải sang slot sau.
  - Cửa sổ trên ít slot cũng dễ đụng lịch nghỉ hơn.
- **Hỏi:** Vì sao Exp 2 dùng lưới cố định 10 × 10?
  **Gợi ý:**
  - Bản đồ chỉ ảnh hưởng tới độ dài chuyến đi-về, mà với quy tắc slot mới thì độ dài chuyến không quyết
    định khả thi.
  - Độ khó của Exp 2 nằm ở số task, số robot và ràng buộc, nên giữ lưới cố định để so cho công bằng.

## 10. Cách chạy lại và demo

Chạy test của milestone:

```bash
uv run pytest tests/test_generator.py tests/test_experiments.py
```

Chạy bản nhanh (ghi vào `results/quick/`, khoảng 1–2 giây):

```bash
uv run python -m experiments.exp1_search --quick
uv run python -m experiments.exp2_csp --quick
```

Chạy bản đầy đủ (ghi đè `results/`; Exp 1 khoảng 3 giây, Exp 2 khoảng 50 giây):

```bash
uv run python -m experiments.exp1_search
uv run python -m experiments.exp2_csp
```

Tính lại bảng "trung vị số lời gọi tách theo kết luận" ở mục 5.4:

```bash
uv run python -c "
import pandas as pd
d = pd.read_csv('results/exp2_csp_raw.csv'); d = d[d.family == 'tasks']
truth = d[d.algo_or_method == 'bt_mrv_fc'].set_index('instance_id').status.rename('truth')
d = d.join(truth, on='instance_id')
t = d.groupby(['n_tasks', 'level', 'algo_or_method', 'truth']).calls.median().unstack(['algo_or_method', 'truth'])
print(t.reindex(columns=['solved', 'infeasible'], level='truth'))"
```

Demo trên giao diện (`uv run streamlit run app.py`):

1. Ở tab 1, kéo xuống cuối và mở khung "Thí nghiệm (Exp 1, Exp 2)".
2. Chỉ dòng kiểm tra của Exp 1 ("0 sai lệch", "100.0%") và của Exp 2 ("0" mâu thuẫn, "2" lượt hết giờ).
3. Chỉ biểu đồ node mở rộng của Exp 1: A* nằm dưới UCS, Greedy thấp nhất.
4. Chỉ biểu đồ lời gọi của Exp 2: đường Backtracking dốc lên, MRV và FC gần như nằm ngang.
5. Chỉ biểu đồ thời gian của Exp 2: ở bài nhỏ Backtracking lại nhanh nhất.
6. Bấm "Chạy bản nhanh" để cho thấy thí nghiệm chạy lại được ngay, kết quả hiện phía trên.
