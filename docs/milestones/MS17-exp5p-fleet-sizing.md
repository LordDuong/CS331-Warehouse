# MS17 — Exp 5+: quy mô đội robot, dùng chung trạm, vị trí trạm, thuật toán tìm chặng: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc:
> - TV4 học toàn bộ Exp 5+ ([`experiments/exp5p_fleet.py`](../../experiments/exp5p_fleet.py)), cột BFS
>   của Phần D và câu hỏi `ms17-q1`–`q3`;
> - TV5 học cột DFS của Phần D;
> - TV3 học Phần B (dùng chung trạm) và câu hỏi `ms17-q4`.
>
> Cả nhóm đọc mục 1, mục 5 và mục "Ý nghĩa thực tiễn của phần pin" trong [`README.md`](../../README.md).
> Commit: tag `ms17` · Prompt: [`MS17-exp5p-fleet-sizing.md`](../antigravity/prompts/MS17-exp5p-fleet-sizing.md) ·
> Hand-off: [`MS17-handoff.md`](MS17-handoff.md) · Vòng sửa: 1 ([`MS17-fix-1.md`](../antigravity/fixes/MS17-fix-1.md):
> ghi cận trên, bỏ số viết cứng)

## 1. Tóm tắt

- **Thí nghiệm mới Exp 5+** trả lời 4 câu hỏi đầu tư của chủ kho, mỗi câu là một phần:
  - **A — quy mô đội:** cần bao nhiêu robot `k`, bao nhiêu trạm `s` và pin tối thiểu bao nhiêu
    (`α` = `B_max` / chuyến đi-về trung bình)?
  - **B — dùng chung trạm:** 1 trạm có đủ cho 2 robot khi số task `N` tăng không? Thêm trạm thứ 2 hay
    sạc nhanh gấp đôi (`ρ = 2`) thì tốt hơn?
  - **C — vị trí trạm:** đặt 1 trạm ở ô nào thì lịch khả thi nhiều nhất?
  - **D — thuật toán tìm chặng:** chặng không tối ưu (BFS, DFS, Greedy) làm mất bao nhiêu khả thi?
- **Bản đầy đủ** chạy 757,85 s và ghi 3.003 dòng: A 1.144, B 800, C 659, D 400. Không bỏ lượt rút nào.
- **`run_all`** chạy 7 thí nghiệm. Có thêm hai cờ:
  - `--only NAME[,…]`: chỉ chạy lại một số thí nghiệm;
  - `--readme-only`: chỉ viết lại `results/README.md` từ các CSV có sẵn.

  Câu tóm tắt Exp 5+ đọc số từ CSV và đánh dấu cận trên bằng `≤`.
- **Giao diện:**
  - Streamlit (tab 2) và trang web đều có thẻ Exp 5+ (bảng tổng hợp, 4 hình).
  - `make_report_tables` thêm bảng Phần A.
  - README có mục mới "Ý nghĩa thực tiễn của phần pin" (Exp 3+, 4+, 5+).
  - Có 4 câu hỏi đáp mới, nâng tổng số lên 126.

Trạng thái Definition of Done (kiến trúc sư chạy lại sau vòng sửa 1):

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | sạch |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 517 passed (MS16 là 513) |
| `uv run python -m experiments.exp5p_fleet --quick` hai lần | 145 dòng, khoảng 2,4 s mỗi lần, mọi cột trừ thời gian trùng nhau, 0 timeout |
| Trang web, màn Thí nghiệm | thẻ Exp 5+ hiện đủ bảng và 4 hình, console không lỗi |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu | Hiện thực ở đâu | Bằng chứng |
|---|---|---|
| Đề: thí nghiệm có thể tái lập, so sánh có số liệu | [`run`](../../experiments/exp5p_fleet.py#L703), seed `base_seed·10⁶ + offset + idx` ([`_part_seed`](../../experiments/exp5p_fleet.py#L137)) | `test_exp5p_quick_schema_determinism_invariants_and_plots` (chạy 2 lần, so khớp) |
| Prompt §4.2: Phần A, quét α tăng dần, dừng ở lần giải được đầu tiên | [`_run_part_a`](../../experiments/exp5p_fleet.py#L264) | cùng test: α tăng dần, dừng ngay ở dòng `solved` đầu tiên, dòng `base_infeasible` không có α, α tối thiểu với 1 trạm ≤ với 0 trạm (bản nhanh không có timeout) |
| Prompt §4.3: Phần B, `B_max` cố định theo 6 task | [`_run_part_b`](../../experiments/exp5p_fleet.py#L395) | cùng test: `B_max` không đổi theo N trong cùng (kho, α); N = 2 có đủ 4 cấu hình trạm |
| Prompt §4.4: Phần C, thử mọi ô thường | [`_run_part_c`](../../experiments/exp5p_fleet.py#L480) | cùng test: không ô trạm nào là depot, pickup hay ô khác `.`; mỗi kho có đúng 1 dòng cơ sở không trạm |
| Prompt §4.5: Phần D, 5 thuật toán, `leg_quality` | [`_run_part_d`](../../experiments/exp5p_fleet.py#L620) | cùng test: UCS và A\* cùng `status`, `extra_minutes = 0`; BFS/DFS/Greedy `extra_minutes ≥ 0` |
| Prompt §4.7: câu tóm tắt không viết cứng số | [`_extract_highlights`](../../experiments/run_all.py#L106) | `test_exp5p_extract_highlights_upper_bound_and_dynamic_params` |
| R7: `experiments/` chỉ dùng `warehouse` và module `ui` thuần | import `ui.leg_quality` | `tests/test_architecture.py` |
| R9: pin luôn ≥ μ, tối đa 1 robot mỗi trạm mỗi slot | mọi lịch đi qua `plan_energy` / `build_energy_csp` (không có code pin riêng trong thí nghiệm) | bộ test của `warehouse` (validator độc lập, MS08–MS09) |

## 3. Cây thư mục thay đổi

```text
+ experiments/exp5p_fleet.py            (mới, khoảng 1.420 dòng)
~ experiments/run_all.py                (7 thí nghiệm, --only, --readme-only, câu tóm tắt Exp 5+)
~ experiments/make_report_tables.py     (format_exp5p_table)
~ ui/experiments_view.py                (Exp 5+ ở tab 2)
~ web/js/experiments_view.js            (thẻ Exp 5+)
~ web/content/qa.json                   (ms17-q1 … q4)
~ README.md                             (mục "Ý nghĩa thực tiễn của phần pin")
+ results/exp5p_fleet_{raw,summary}.csv
+ results/exp5p_fleet_{fleet,sharing,placement,algorithms}.png
~ results/README.md
~ tests/test_experiments.py, tests/test_web_static.py, tests/test_web_bundle.py
~ docs/antigravity/prompts/MS17-exp5p-fleet-sizing.md   (kiến trúc sư: bảng §4.6, bản nhanh)
```

Không có file nào trong `warehouse/` bị sửa. Base-freeze (R11) vẫn giữ nguyên.

## 4. Giải thích từng file

### 4.1 `experiments/exp5p_fleet.py`

**Vai trò.** Đây là một thí nghiệm cùng khuôn với Exp 1–4+:
- giao diện `NAME`, `run`, `summarize`, `plot`, `main`;
- ghi file qua `experiments.common`.

Nó gọi `warehouse` (generator, `build_leg_table`, `build_base_csp`, `build_energy_csp`, `solve`,
`plan_energy`, `with_battery`) và `ui.leg_quality`. Không module nào gọi ngược lại nó, ngoài `run_all` và
giao diện thí nghiệm.

**Hằng số** (đầu file, không có số nào nằm trong thân hàm):

| Phần | Bản đầy đủ | Bản nhanh |
|---|---|---|
| A | 20 kho; 6 task, 4 slot; `k ∈ {1,2,3,4}`, `s ∈ {0,1,2}`; α = 1,0; 1,25; …; 4,0 (13 mức) | 2 kho; `k ∈ {2,3}`, `s ∈ {0,1}`; α ∈ {1,0; 1,25; 3,0; 4,0} |
| B | 20 kho; 2 robot, 3 slot; N = 2…6; 4 cấu hình (trạm, ρ) = (0,1), (1,1), (2,1), (1,2); α ∈ {1,5; 2,5} | 2 kho; N ∈ {2, 4} |
| C | 10 kho; 4 task, 3 slot, 2 robot, 1 trạm; α = 1,5 | 1 kho |
| D | 20 kho; 5 thuật toán; α ∈ {1,5; 2,0; 2,5; 3,0} | 2 kho; α ∈ {1,5; 3,0} |
| Giới hạn thời gian | 3 s mỗi lần giải | 1 s |

Phương pháp CSP luôn là `bt_mrv_fc`.

**Các hàm phụ dễ bị hỏi:**

- **[`_draw_base_feasible`](../../experiments/exp5p_fleet.py#L219).** Rút kho theo seed và chỉ giữ kho
  khả thi ở bản Base. Rút quá `100 × số kho cần` lần mà vẫn thiếu thì báo `RuntimeError`, không lặp mãi.
  Số lượt bỏ đi suy ra được từ khoảng trống giữa các seed (`_infer_skipped_draws`). Ở bản đầy đủ con số
  này là 0.
- **[`_mean_round_trip`](../../experiments/exp5p_fleet.py#L158).** Năng lượng trung bình của chuyến
  depot → pickup → depot, lấy từ bảng chặng A\*. Từ đó `B_max = max(1, round(α × chuyến TB))`
  ([`_b_max_from_alpha`](../../experiments/exp5p_fleet.py#L170)). Vì thế α là đơn vị tương đối, so sánh
  được giữa các kho khác nhau.
- **[`_make_variant`](../../experiments/exp5p_fleet.py#L175).** Tạo biến thể của kho gốc: giữ `k` robot
  đầu, `s` trạm đầu, `N` task đầu; đổi `ρ`; dời trạm đầu tiên. Hàm đi qua `to_dict` → sửa → `from_dict`
  nên kho gốc không bị đổi. Danh sách `eligible` và `after` được lọc bỏ robot và task đã bị cắt. Nhờ vậy
  mọi cấu hình của cùng một kho giống hệt nhau, chỉ khác đúng biến đang xét.

**Phần A ([`_run_part_a`](../../experiments/exp5p_fleet.py#L264)), quét α:**

1. Rút kho 6 task với 4 robot và 2 trạm. Bảng chặng A\* được dựng một lần cho mỗi `s`, vì bảng chặng không
   phụ thuộc `k` hay `B_max`.
2. Với mỗi `(k, s)`, giải bản Base trước. Vô nghiệm thì ghi một dòng `base_infeasible`, không quét α:
   thiếu robot thì có pin vô hạn cũng không cứu được.
3. Quét α tăng dần và dừng ở mức đầu tiên giải được.
   - Một mức bị **timeout** thì ghi lại rồi quét tiếp.
   - Nếu sau đó giải được, dòng đó có `scan_upper_bound = True`: mức đã timeout có thể khả thi, nên α ghi
     được chỉ là **cận trên** của α tối thiểu thật.
4. Không mức nào giải được thì gọi `plan_energy` một lần ở mức cuối để lấy mã chẩn đoán (timeout thì ghi
   `inconclusive`).

Vì sao quét tăng dần lại đúng: thêm pin không bao giờ làm mất một lịch đã khả thi. Mọi ràng buộc pin
đều có dạng "pin còn ≥ μ", và mức pin ban đầu cao hơn chỉ đẩy mọi giá trị lên. Vậy lần giải được đầu
tiên chính là mức tối thiểu trên lưới α, khi không có timeout chen giữa.

**Phần B ([`_run_part_b`](../../experiments/exp5p_fleet.py#L395)).**
- Kho rút có 6 task, 2 robot, 3 slot.
- **`B_max` tính một lần từ chuyến TB của cả 6 task** rồi giữ cố định khi đổi `N`. Nếu tính lại theo
  từng `N`, pin sẽ thay đổi cùng khối lượng việc và kết quả không còn so sánh được.
- Mức sử dụng slot là `utilisation = N / (2 × 3)`.
- Mỗi tổ hợp gọi `plan_energy` một lần. Cột `cost` lưu tổng số phút sạc khi lịch giải được.

**Phần C ([`_run_part_c`](../../experiments/exp5p_fleet.py#L480)).**
- Trước tiên là một dòng cơ sở không có trạm.
- Sau đó thử đặt trạm ở **mọi ô `.`** không phải depot hay pickup. Với mỗi ô, hàm ghi:
  - `t_depot_station`;
  - `mean_t_station_pickup`;
  - `mean_detour` = trung bình qua các task của `t(depot→trạm) + t(trạm→pickup) − t(depot→pickup)`,
    tức số phút phải đi vòng để ghé trạm.
- `summarize` chia các ô theo tứ phân vị của độ vòng và của khoảng cách tới depot.

**Phần D ([`_run_part_d`](../../experiments/exp5p_fleet.py#L620)).**
- `leg_quality` (MS16, C17) được tính **một lần cho mỗi (kho, thuật toán)**, vì nó không phụ thuộc `B_max`.
  Kết quả cho số phút dư so với A\* và số vi phạm bất đẳng thức tam giác.
- Sau đó gọi `plan_energy(algo=…)` với từng α.
- Hàng kết quả dùng chung `plan_summary_row` với trang web, nên số liệu khớp giữa hai nơi.

**`summarize` và `plot`.**
- `summarize` gộp tóm tắt của 4 phần vào một CSV có cột `part`.
- Phần A có `median_min_alpha`, `p90_min_alpha`, `median_min_B_max` và **`n_upper_bound`**: số kho có α
  tối thiểu là cận trên.
- `plot` trả về 4 hình:
  - `fleet`: điểm rỗng và nhãn "≤x (n)" khi có cận trên, kèm chú thích dưới hình (vòng sửa 1);
  - `sharing`;
  - `placement`: bản đồ nhiệt của kho đầu tiên có ô giải được, ở bản đầy đủ là seed 520001;
  - `algorithms`.

### 4.2 `experiments/run_all.py`

- Exp 5+ được thêm vào nhóm thí nghiệm pin, nên `run_all` chạy 7 thí nghiệm.
- **`--only exp5p_fleet`** chỉ chạy lại thí nghiệm đó. Các CSV khác không bị ghi lại; có test kiểm tra.
- **`--readme-only`** (thêm ở vòng sửa 1) chỉ viết lại `results/README.md` từ CSV có sẵn. Cờ này cho phép
  sửa câu tóm tắt mà không phải chạy lại 12,6 phút.
- `_extract_highlights` viết 4 câu cho Exp 5+.
  - `_fmt_min_alpha` thêm `≤` khi `n_upper_bound > 0`.
  - `n_tasks`, `n_slots` (Phần A) và α (Phần C) được đọc từ CSV thô, không viết cứng.

### 4.3 Giao diện, nội dung, báo cáo

- **[`ui/experiments_view.py`](../../ui/experiments_view.py).** Exp 5+ có trong nút "Chạy bản nhanh"
  (ghi vào `results/quick/`), trong hàm kiểm tra `_exp5p_check_summary` và trong khung xem hình.
- **[`web/js/experiments_view.js`](../../web/js/experiments_view.js).** Thẻ `exp5p_fleet` hiện bảng tổng
  hợp và 4 hình kèm chú thích. Tiêu đề màn hình đổi thành "Exp 1, 2, 1+, 2+, 3+, 4+, 5+".
- **[`web/content/qa.json`](../../web/content/qa.json):**
  - `ms17-q1` (TV4): đọc bảng Phần A, có ghi cận trên `≤`;
  - `ms17-q2` (TV4): vì sao quét α tăng dần;
  - `ms17-q3` (TV4): vì sao timeout biến kết quả thành cận trên;
  - `ms17-q4` (TV3): 1 trạm cho 2 robot.
- **[`make_report_tables.py`](../../experiments/make_report_tables.py).** Thêm `format_exp5p_table`: bảng
  α tối thiểu theo `(k, s)` cho báo cáo.

## 5. Luồng dữ liệu và số liệu bản đầy đủ

**Phần A**: trung vị α tối thiểu, 20 kho mỗi ô. "≤" nghĩa là có kho mà α ghi được chỉ là cận trên;
số trong ngoặc là số kho như thế.

| k \ s | 0 trạm | 1 trạm | 2 trạm |
|---|---|---|---|
| 1 | Base vô nghiệm 20/20 | Base vô nghiệm 20/20 | Base vô nghiệm 20/20 |
| 2 | 3,25 (`B_max` 55) | ≤ 2,75 (11) | ≤ 2,75 (18) |
| 3 | 2,25 (39) | ≤ 2,125 (11) | ≤ 2,00 (15) |
| 4 | ≤ 1,75 (12) | ≤ 1,75 (8) | ≤ 1,625 (5) |

Cách đọc bảng:
- Một robot không làm kịp 6 task trong 4 slot, có pin bao nhiêu cũng vậy.
- Từ 2 robot trở lên, mọi kho đều giải được trước α = 4,0.
- Thêm robot giảm pin cần thiết nhiều hơn thêm trạm.
- Ô có trạm thường có cận trên, nên lợi ích thật của trạm chỉ có thể *lớn hơn* bảng.
- Trong cả Phần A có 80 lần quét là cận trên. Kiến trúc sư kiểm tra lại: không có trường hợp nào cấu
  hình nhiều robot hoặc nhiều trạm hơn *bị chứng minh* vô nghiệm ở một α mà cấu hình ít hơn giải được.
  Đủ 12 ca trông như "2 trạm cần pin cao hơn" đều là dòng cận trên (hand-off, Known issues).

**Phần B**, α = 1,5, 1 trạm, ρ = 1: khả thi 85% / 50% / 25% / 5% / 0% khi N = 2 / 3 / 4 / 5 / 6.
- Trung bình qua 5 mức N:
  - 0 trạm: 23%;
  - 1 trạm: 33%;
  - 1 trạm sạc nhanh ρ = 2: 36%;
  - 2 trạm: 43%.
- Ở α = 2,5, 1 trạm đủ tới N = 4 (90%).
- Ở N = 6, 2 trạm đạt 45%, còn ρ = 2 đạt 40%. Khi đó nghẽn chủ yếu ở `chain_battery`: không còn đủ thời
  gian sạc trong slot.

**Phần C**: không có trạm thì 10/10 kho vô nghiệm. Khả thi theo nhóm ô:

| Nhóm ô | Khả thi |
|---|---|
| Độ vòng thuộc tứ phân vị thấp nhất (0–4,5 phút) | 31,1% |
| Độ vòng 5–8,5 phút | 0,6% |
| Độ vòng lớn hơn | 0% |
| Cách depot ≤ 5 phút | 25,6% |

Kết luận: đặt trạm sát hành lang depot–pickup.

**Phần D**, khả thi ở α = 1,5 / 2,0 / 2,5 / 3,0:

| Thuật toán | Khả thi | Phút dư TB | Kho vi phạm tam giác |
|---|---|---|---|
| UCS = A\* | 20 / 65 / 100 / 100% (TB 71,2%) | 0 | 0% |
| BFS | 0 / 15 / 45 / 50% (TB 27,5%) | 14,6 | 30% |
| Greedy | 0 / 10 / 25 / 30% (TB 16,2%) | 19,1 | 35% |
| DFS | 0% ở mọi α | 237,6 | 15% |

Mã chẩn đoán của DFS là `task_time_or_base`: chặng DFS dài tới mức nhiều task không vừa slot ngay cả
khi chưa tính pin.

**Thời gian chạy bản đầy đủ:** A 700,5 s, B 38,8 s, C 13,8 s, D 3,3 s. Phần A chiếm 92%, vì quét đến
13 mức α với giới hạn 3 s quanh vùng khó α ≈ 1,75–2,0.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `test_exp5p_quick_schema_determinism_invariants_and_plots` | đủ cột; 4 phần; 0 timeout; chạy 2 lần trùng nhau; bất biến từng phần như mục 2; `summarize` có cả 4 phần; `plot` trả 4 hình | xanh, 145 dòng |
| `test_run_all_only_exp5p_quick_does_not_rewrite_other_csvs` | `--only` không ghi lại CSV của thí nghiệm khác | xanh |
| `test_exp5p_extract_highlights_upper_bound_and_dynamic_params` (vòng sửa 1) | có `≤` khi `n_upper_bound > 0`; `n_tasks = 5` thì câu ghi "5 task"; α Phần C = 2,0 hiện đúng | xanh |
| `test_ms17_q1_marks_part_a_upper_bounds` (vòng sửa 1) | câu trả lời `ms17-q1` chứa `≤` | xanh |
| `test_web_static` / `test_web_bundle` | thẻ web chỉ tới file có thật (28 file kết quả); bundle có 7 CSV và 21 PNG | xanh |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| Bản nhanh của Phần A bỏ vùng α 1,5–2,75 và chỉ chạy N ∈ {2, 4} ở Phần B (kiến trúc sư sửa prompt §4.6 trong lúc làm) | Với giới hạn 1 s, α = 2,0 và N = 6 bị timeout ở vùng khó, làm test bản nhanh không tất định | Bản đầy đủ giữ nguyên và vẫn quét vùng đó; các kho rút ra giống nhau ở cả hai bản |
| Timeout không dừng quét α; dòng giải được sau đó ghi `scan_upper_bound` | Dừng ở timeout thì mất số liệu; coi timeout là vô nghiệm thì sai | Kết quả là cận trên, được ghi rõ trong README, hình, câu tóm tắt và hỏi đáp |
| `B_max` của Phần B cố định theo 6 task | Để chỉ khối lượng việc thay đổi, không phải pin | Ghi trong prompt §4.3 |
| Thêm cờ `--readme-only` (vòng sửa 1) | Sửa câu tóm tắt không cần chạy lại 12,6 phút | Chỉ `README.md` và `exp5p_fleet_fleet.png` được tạo lại; CSV giữ nguyên |
| `test_web_bundle` đếm 7 CSV / 21 PNG | Bundle mang theo `results/` | Sai khác có ghi trong hand-off |

## 8. Hạn chế và việc để lại cho sau

- Phần A có 80 lần quét là cận trên. Muốn có số chính xác phải tăng giới hạn thời gian (ví dụ 30 s), và
  Phần A khi đó sẽ chạy hàng giờ. Kết luận định tính không đổi: cận trên chỉ làm lợi ích của trạm nhỏ đi.
- Hình `fleet` có vài nhãn đè lên điểm (ví dụ "≤2.75 (18)" bị che một phần). Đây là lỗi thẩm mỹ, không
  làm sai số liệu.
- Mọi kết luận chỉ đúng trên lưới 10×10, tối đa 6 task, tiêu hao `e = τ`, `ρ` cố định. α là đơn vị tương
  đối, không phải kWh.
- Cây thư mục trong `README.md` vẫn ghi "6 script Exp 1..4+". Nên sửa thành 7 trong lần chỉnh README sau.

## 9. Dành cho người phụ trách (TV4, TV5, TV3)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

| Thử | Dự đoán | Lệnh kiểm tra |
|---|---|---|
| Chạy bản nhanh với seed khác | Số liệu khác nhưng bất biến giữ nguyên; 1 robot vẫn Base vô nghiệm | `uv run python -m experiments.exp5p_fleet --quick --seed 1` |
| Đọc một kho có cận trên trong CSV thô | Có dòng `timeout` ở α nhỏ hơn rồi mới đến dòng `solved` với `scan_upper_bound = True` | lọc `part == "A"` và `scan_upper_bound == True` trong `results/exp5p_fleet_raw.csv` |
| Phần D: so cột BFS (TV4) với DFS (TV5) | BFS dư ít hơn DFS khoảng 16 lần, nên còn khả thi ở pin rộng | xem `part == "D"` trong `results/exp5p_fleet_summary.csv` |
| Viết lại README kết quả mà không chạy lại | Chỉ `results/README.md` thay đổi | `uv run python -m experiments.run_all --readme-only` rồi `git status results/` |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Vì sao trong bảng Phần A có số mang dấu "≤"?
  **Gợi ý:** Có kho mà một mức α nhỏ hơn bị timeout 3 s, chưa biết khả thi hay không. Mức giải được sau
  đó nên chỉ là cận trên của mức tối thiểu thật. Các ô có trạm hay gặp chuyện này, nên lợi ích của trạm
  được báo *thấp hơn* thực tế, không cao hơn.
- **Hỏi:** Vì sao quét α tăng dần và dừng ở lần giải được đầu tiên?
  **Gợi ý:** Khả thi đơn điệu theo `B_max`: mọi ràng buộc pin là "pin ≥ μ", nên pin ban đầu lớn hơn
  không làm hỏng lịch nào. Lần giải được đầu tiên vì vậy là mức nhỏ nhất trên lưới α.
- **Hỏi:** Vì sao 1 robot luôn vô nghiệm, kể cả có nhiều trạm?
  **Gợi ý:** 6 task trong 4 slot: một robot làm tối đa 1 task mỗi slot, tức 4 task. Đây là giới hạn của
  bản Base, pin không liên quan. Vì vậy thí nghiệm ghi `base_infeasible` và không quét α.
- **Hỏi (TV3):** 1 trạm có đủ cho 2 robot không?
  **Gợi ý:** Đủ khi tải nhẹ: mức sử dụng slot ≤ 50–67% ở α = 2,5, hoặc N = 2 ở α = 1,5. Gần đầy tải
  thì trạm thứ 2 (43% TB) tốt hơn sạc nhanh gấp đôi (36%), vì hai robot không phải chờ nhau ở trạm
  (ràng buộc tối đa 1 robot mỗi trạm mỗi slot).
- **Hỏi (TV4/TV5):** Thuật toán tìm đường ảnh hưởng gì khi đã có CSP lo lịch?
  **Gợi ý:** CSP chỉ đọc bảng chặng. Chặng dài hơn thì tốn pin và thời gian hơn, nên lịch khả thi biến
  mất. BFS dư TB 14,6 phút và còn 27,5% khả thi; DFS dư 237,6 phút và còn 0%. UCS và A\* trùng nhau
  hoàn toàn vì cả hai tối ưu chi phí.
- **Hỏi:** Vì sao Phần C đo "độ vòng" chứ không chỉ khoảng cách tới depot?
  **Gợi ý:** Robot ghé trạm giữa chuyến đi. Cái tốn là quãng đường thêm so với đi thẳng tới pickup.
  Theo độ vòng, khả thi tụt từ 31,1% xuống 0,6% rồi 0%, rõ hơn nhiều so với theo khoảng cách tới depot.

## 10. Cách chạy lại và demo

```bash
uv run python -m experiments.exp5p_fleet --quick                  # khoảng 2,4 s, ghi vào results/quick/
uv run python -m experiments.run_all --only exp5p_fleet           # bản đầy đủ Exp 5+, khoảng 12,6 phút
uv run python -m experiments.run_all --readme-only                # chỉ viết lại results/README.md
uv run pytest tests/test_experiments.py -k exp5p
```

Khi demo, mở trang web, vào màn Thí nghiệm, chọn thẻ Exp 5+ và đọc lần lượt 4 hình. Phần giải thích
lấy từ mục "Ý nghĩa thực tiễn của phần pin" trong README.
