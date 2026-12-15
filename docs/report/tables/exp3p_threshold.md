# Bảng kết quả Exp 3+ — Quét ngưỡng dung lượng pin `B_max`

- **Nguồn dữ liệu:** `results/exp3p_threshold_summary.csv` (lệnh tái lập: `uv run python -m experiments.exp3p_threshold --seed 0`).
- **Biểu đồ kèm theo:** [`exp3p_threshold_feasible.png`](../../../results/exp3p_threshold_feasible.png), [`exp3p_threshold_calls.png`](../../../results/exp3p_threshold_calls.png).
- **Kiểm tra chéo (1,380 lượt giải):** giữ `30` instance Base-feasible (bỏ qua `6` lượt rút Base-infeasible); mâu thuẫn kết luận = `0`; đỉnh khó nhất (`bt_mrv_fc`) tại `α = 1.75`.

## Bảng 3+a — Tỷ lệ khả thi và chi phí giải theo hệ số ngưỡng `α`

| α | B_max TB | Phương pháp | Khả thi | Vô nghiệm | Lời gọi (med / mean / max) | Backtrack (med) | Thời gian trung vị (ms) |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0.50 | 8.53 | Backtracking | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0014 |
| 0.50 | 8.53 | Backtracking + MRV | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0006 |
| 0.50 | 8.53 | Backtracking + MRV + FC | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 0.75 | 12.87 | Backtracking | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0008 |
| 0.75 | 12.87 | Backtracking + MRV | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 0.75 | 12.87 | Backtracking + MRV + FC | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 1.00 | 17.07 | Backtracking | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0008 |
| 1.00 | 17.07 | Backtracking + MRV | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 1.00 | 17.07 | Backtracking + MRV + FC | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 1.25 | 21.37 | Backtracking | 3.3% | 96.7% | 0.0 / 88.9 / 1,294 | 0.0 | 0.0008 |
| 1.25 | 21.37 | Backtracking + MRV | 3.3% | 96.7% | 0.0 / 28.3 / 399 | 0.0 | 0.0006 |
| 1.25 | 21.37 | Backtracking + MRV + FC | 3.3% | 96.7% | 0.0 / 6.6 / 74 | 0.0 | 0.0006 |
| 1.50 | 25.70 | Backtracking | 3.3% | 96.7% | 28.0 / 140.7 / 1,635 | 27.0 | 0.3275 |
| 1.50 | 25.70 | Backtracking + MRV | 3.3% | 96.7% | 19.5 / 69.3 / 567 | 18.5 | 1.5636 |
| 1.50 | 25.70 | Backtracking + MRV + FC | 3.3% | 96.7% | 10.0 / 19.4 / 93 | 7.0 | 0.6345 |
| 1.75 | 30.00 | Backtracking | 26.7% | 73.3% | 106.5 / 196.5 / 1,073 | 100.5 | 1.3173 |
| 1.75 | 30.00 | Backtracking + MRV | 26.7% | 73.3% | 32.0 / 70.6 / 344 | 28.0 | 4.3399 |
| 1.75 | 30.00 | Backtracking + MRV + FC | 26.7% | 73.3% | 13.5 / 25.6 / 110 | 12.5 | 1.5127 |
| 2.00 | 34.23 | Backtracking | 56.7% | 43.3% | 60.0 / 173.1 / 981 | 59.0 | 0.6358 |
| 2.00 | 34.23 | Backtracking + MRV | 56.7% | 43.3% | 28.5 / 58.9 / 322 | 22.5 | 3.3861 |
| 2.00 | 34.23 | Backtracking + MRV + FC | 56.7% | 43.3% | 13.0 / 23.1 / 105 | 3.5 | 1.4873 |
| 2.25 | 38.47 | Backtracking | 93.3% | 6.7% | 16.0 / 74.9 / 820 | 5.0 | 0.1908 |
| 2.25 | 38.47 | Backtracking + MRV | 93.3% | 6.7% | 11.0 / 17.5 / 94 | 0.0 | 2.4617 |
| 2.25 | 38.47 | Backtracking + MRV + FC | 93.3% | 6.7% | 11.0 / 12.2 / 39 | 0.0 | 1.1626 |
| 2.50 | 42.77 | Backtracking | 100.0% | 0.0% | 11.0 / 42.8 / 669 | 0.0 | 0.1051 |
| 2.50 | 42.77 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.3 / 22 | 0.0 | 2.4596 |
| 2.50 | 42.77 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1476 |
| 2.75 | 47.10 | Backtracking | 100.0% | 0.0% | 11.0 / 20.6 / 172 | 0.0 | 0.1038 |
| 2.75 | 47.10 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.3 / 22 | 0.0 | 2.4138 |
| 2.75 | 47.10 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.2143 |
| 3.00 | 51.40 | Backtracking | 100.0% | 0.0% | 11.0 / 14.7 / 87 | 0.0 | 0.0855 |
| 3.00 | 51.40 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.2 / 20 | 0.0 | 2.4428 |
| 3.00 | 51.40 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1513 |
| 3.25 | 55.60 | Backtracking | 100.0% | 0.0% | 11.0 / 14.3 / 87 | 0.0 | 0.0866 |
| 3.25 | 55.60 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.0 / 19 | 0.0 | 2.4351 |
| 3.25 | 55.60 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1774 |
| 3.50 | 59.93 | Backtracking | 100.0% | 0.0% | 11.0 / 12.2 / 23 | 0.0 | 0.0826 |
| 3.50 | 59.93 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.1 / 19 | 0.0 | 2.4226 |
| 3.50 | 59.93 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1458 |
| 3.75 | 64.23 | Backtracking | 100.0% | 0.0% | 11.0 / 12.2 / 23 | 0.0 | 0.0822 |
| 3.75 | 64.23 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.1 / 19 | 0.0 | 2.4686 |
| 3.75 | 64.23 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1745 |
| 4.00 | 68.47 | Backtracking | 100.0% | 0.0% | 11.0 / 12.3 / 23 | 0.0 | 0.0815 |
| 4.00 | 68.47 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.1 / 19 | 0.0 | 2.4296 |
| 4.00 | 68.47 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1799 |

## Bảng 3+b — Các mốc kiểm chứng trên instance demo (đặc tả §12.2)

| Mốc demo | Loại | B_max | Trạng thái | BT (gọi / bt / ms) | BT+MRV (gọi / bt / ms) | BT+MRV+FC (gọi / bt / ms) |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| `demo-no-station-24` | Quét demo | 24 | `infeasible` | 28 / 27 / 0.204 | 13 / 12 / 0.712 | 11 / 10 / 0.405 |
| `demo-no-station-25` | Quét demo | 25 | `infeasible` | 28 / 27 / 0.193 | 13 / 12 / 0.707 | 11 / 10 / 0.415 |
| `demo-no-station-26` | Quét demo | 26 | `infeasible` | 28 / 27 / 0.198 | 13 / 12 / 0.706 | 11 / 10 / 0.519 |
| `demo-no-station-27` | Mốc kiểm chứng | 27 | `infeasible` | 28 / 27 / 0.192 | 13 / 12 / 0.708 | 11 / 10 / 0.394 |
| `demo-no-station-28` | Mốc kiểm chứng | 28 | `solved` | 12 / 1 / 0.060 | 11 / 0 / 0.612 | 11 / 0 / 0.337 |
| `demo-no-station-29` | Quét demo | 29 | `solved` | 12 / 1 / 0.061 | 11 / 0 / 0.607 | 11 / 0 / 0.422 |
| `demo-no-station-30` | Quét demo | 30 | `solved` | 12 / 1 / 0.064 | 11 / 0 / 0.604 | 11 / 0 / 0.335 |
| `demo-station-x1` | Mốc kiểm chứng | 26 | `solved` | 14 / 3 / 0.103 | 22 / 11 / 1.763 | 15 / 4 / 0.913 |
| `demo-station-x2` | Mốc kiểm chứng | 26 | `solved` | 14 / 3 / 0.088 | 20 / 9 / 1.684 | 15 / 4 / 0.694 |
| `demo-station-x3` | Mốc kiểm chứng | 26 | `infeasible` | 50 / 49 / 0.396 | 13 / 12 / 0.971 | 9 / 8 / 0.512 |
