# Bảng kết quả Exp 3+ — Ngưỡng pin, đội robot, trạm sạc và thuật toán chặng

- **Nguồn dữ liệu:** `results/exp3p_battery_summary.csv` (lệnh tái lập: `uv run python -m experiments.exp3p_battery --seed 0`).
- **Biểu đồ kèm theo:** [`exp3p_battery_threshold.png`](../../../results/exp3p_battery_threshold.png), [`exp3p_battery_hardness.png`](../../../results/exp3p_battery_hardness.png), [`exp3p_battery_fleet.png`](../../../results/exp3p_battery_fleet.png), [`exp3p_battery_sharing.png`](../../../results/exp3p_battery_sharing.png), [`exp3p_battery_placement.png`](../../../results/exp3p_battery_placement.png), [`exp3p_battery_algorithms.png`](../../../results/exp3p_battery_algorithms.png).
- **Kiểm tra chéo (4,383 dòng thô):** Phần A giữ `30` instance Base-feasible; số lượt rút Base-infeasible bị bỏ qua theo phần = `{'A': 6, 'B': 0, 'C': 0, 'D': 0, 'E': 0}`; mâu thuẫn kết luận (Phần A) = `0`; đỉnh khó nhất (`bt_mrv_fc`) tại `α = 1.75`.

## Bảng 3+a — Tỷ lệ khả thi và chi phí giải theo hệ số ngưỡng `α`

| α | B_max TB | Phương pháp | Khả thi | Vô nghiệm | Lời gọi (med / mean / max) | Backtrack (med) | Thời gian trung vị (ms) |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0.50 | 8.53 | Backtracking | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0012 |
| 0.50 | 8.53 | Backtracking + MRV | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0007 |
| 0.50 | 8.53 | Backtracking + MRV + FC | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 0.75 | 12.87 | Backtracking | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0008 |
| 0.75 | 12.87 | Backtracking + MRV | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 0.75 | 12.87 | Backtracking + MRV + FC | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 1.00 | 17.07 | Backtracking | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0008 |
| 1.00 | 17.07 | Backtracking + MRV | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0006 |
| 1.00 | 17.07 | Backtracking + MRV + FC | 0.0% | 100.0% | 0.0 / 0.0 / 0 | 0.0 | 0.0005 |
| 1.25 | 21.37 | Backtracking | 3.3% | 96.7% | 0.0 / 88.9 / 1,294 | 0.0 | 0.0008 |
| 1.25 | 21.37 | Backtracking + MRV | 3.3% | 96.7% | 0.0 / 28.3 / 399 | 0.0 | 0.0006 |
| 1.25 | 21.37 | Backtracking + MRV + FC | 3.3% | 96.7% | 0.0 / 6.6 / 74 | 0.0 | 0.0006 |
| 1.50 | 25.70 | Backtracking | 3.3% | 96.7% | 28.0 / 140.7 / 1,635 | 27.0 | 0.3176 |
| 1.50 | 25.70 | Backtracking + MRV | 3.3% | 96.7% | 19.5 / 69.3 / 567 | 18.5 | 1.5499 |
| 1.50 | 25.70 | Backtracking + MRV + FC | 3.3% | 96.7% | 10.0 / 19.4 / 93 | 7.0 | 0.7572 |
| 1.75 | 30.00 | Backtracking | 26.7% | 73.3% | 106.5 / 196.5 / 1,073 | 100.5 | 1.3297 |
| 1.75 | 30.00 | Backtracking + MRV | 26.7% | 73.3% | 32.0 / 70.6 / 344 | 28.0 | 4.4043 |
| 1.75 | 30.00 | Backtracking + MRV + FC | 26.7% | 73.3% | 13.5 / 25.6 / 110 | 12.5 | 1.5422 |
| 2.00 | 34.23 | Backtracking | 56.7% | 43.3% | 60.0 / 173.1 / 981 | 59.0 | 0.6189 |
| 2.00 | 34.23 | Backtracking + MRV | 56.7% | 43.3% | 28.5 / 58.9 / 322 | 22.5 | 3.2975 |
| 2.00 | 34.23 | Backtracking + MRV + FC | 56.7% | 43.3% | 13.0 / 23.1 / 105 | 3.5 | 1.4586 |
| 2.25 | 38.47 | Backtracking | 93.3% | 6.7% | 16.0 / 74.9 / 820 | 5.0 | 0.1678 |
| 2.25 | 38.47 | Backtracking + MRV | 93.3% | 6.7% | 11.0 / 17.5 / 94 | 0.0 | 2.4907 |
| 2.25 | 38.47 | Backtracking + MRV + FC | 93.3% | 6.7% | 11.0 / 12.2 / 39 | 0.0 | 1.1822 |
| 2.50 | 42.77 | Backtracking | 100.0% | 0.0% | 11.0 / 42.8 / 669 | 0.0 | 0.1059 |
| 2.50 | 42.77 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.3 / 22 | 0.0 | 2.4366 |
| 2.50 | 42.77 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1584 |
| 2.75 | 47.10 | Backtracking | 100.0% | 0.0% | 11.0 / 20.6 / 172 | 0.0 | 0.0960 |
| 2.75 | 47.10 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.3 / 22 | 0.0 | 2.4894 |
| 2.75 | 47.10 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.2127 |
| 3.00 | 51.40 | Backtracking | 100.0% | 0.0% | 11.0 / 14.7 / 87 | 0.0 | 0.0826 |
| 3.00 | 51.40 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.2 / 20 | 0.0 | 2.4465 |
| 3.00 | 51.40 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1703 |
| 3.25 | 55.60 | Backtracking | 100.0% | 0.0% | 11.0 / 14.3 / 87 | 0.0 | 0.0883 |
| 3.25 | 55.60 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.0 / 19 | 0.0 | 2.4249 |
| 3.25 | 55.60 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1404 |
| 3.50 | 59.93 | Backtracking | 100.0% | 0.0% | 11.0 / 12.2 / 23 | 0.0 | 0.0822 |
| 3.50 | 59.93 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.1 / 19 | 0.0 | 2.4164 |
| 3.50 | 59.93 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1698 |
| 3.75 | 64.23 | Backtracking | 100.0% | 0.0% | 11.0 / 12.2 / 23 | 0.0 | 0.0798 |
| 3.75 | 64.23 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.1 / 19 | 0.0 | 2.4490 |
| 3.75 | 64.23 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1563 |
| 4.00 | 68.47 | Backtracking | 100.0% | 0.0% | 11.0 / 12.3 / 23 | 0.0 | 0.0786 |
| 4.00 | 68.47 | Backtracking + MRV | 100.0% | 0.0% | 11.0 / 12.1 / 19 | 0.0 | 2.4120 |
| 4.00 | 68.47 | Backtracking + MRV + FC | 100.0% | 0.0% | 11.0 / 11.1 / 12 | 0.0 | 1.1948 |

## Bảng 3+b — Các mốc kiểm chứng trên instance demo (đặc tả §12.2)

| Mốc demo | Loại | B_max | Trạng thái | BT (gọi / bt / ms) | BT+MRV (gọi / bt / ms) | BT+MRV+FC (gọi / bt / ms) |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| `demo-no-station-24` | Quét demo | 24 | `infeasible` | 28 / 27 / 0.211 | 13 / 12 / 0.718 | 11 / 10 / 0.404 |
| `demo-no-station-25` | Quét demo | 25 | `infeasible` | 28 / 27 / 0.195 | 13 / 12 / 0.709 | 11 / 10 / 0.406 |
| `demo-no-station-26` | Quét demo | 26 | `infeasible` | 28 / 27 / 0.194 | 13 / 12 / 0.711 | 11 / 10 / 0.503 |
| `demo-no-station-27` | Mốc kiểm chứng | 27 | `infeasible` | 28 / 27 / 0.195 | 13 / 12 / 0.707 | 11 / 10 / 0.407 |
| `demo-no-station-28` | Mốc kiểm chứng | 28 | `solved` | 12 / 1 / 0.060 | 11 / 0 / 0.620 | 11 / 0 / 0.349 |
| `demo-no-station-29` | Quét demo | 29 | `solved` | 12 / 1 / 0.064 | 11 / 0 / 0.603 | 11 / 0 / 0.422 |
| `demo-no-station-30` | Quét demo | 30 | `solved` | 12 / 1 / 0.061 | 11 / 0 / 0.607 | 11 / 0 / 0.353 |
| `demo-station-x1` | Mốc kiểm chứng | 26 | `solved` | 14 / 3 / 0.094 | 22 / 11 / 1.744 | 15 / 4 / 0.878 |
| `demo-station-x2` | Mốc kiểm chứng | 26 | `solved` | 14 / 3 / 0.093 | 20 / 9 / 1.658 | 15 / 4 / 0.697 |
| `demo-station-x3` | Mốc kiểm chứng | 26 | `infeasible` | 50 / 49 / 0.394 | 13 / 12 / 0.986 | 9 / 8 / 0.534 |

## Bảng 3+c — Phần B: dung lượng pin tối thiểu (min α) theo số robot và số trạm

| Số robot (k) | Số trạm (s) | Số kho | Vô nghiệm Base | Khả thi (α ≤ 4.0) | Trung vị min α | P90 min α | Trung vị min B_max | Số cận trên | Chẩn đoán chính |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 0 | 20 | 100.0% | 0.0% | — | — | — | 0 | — |
| 1 | 1 | 20 | 100.0% | 0.0% | — | — | — | 0 | — |
| 1 | 2 | 20 | 100.0% | 0.0% | — | — | — | 0 | — |
| 2 | 0 | 20 | 0.0% | 100.0% | 3.25 | 3.25 | 55.0 | 0 | — |
| 2 | 1 | 20 | 0.0% | 100.0% | 2.75 | 3.25 | 47.5 | 11 | — |
| 2 | 2 | 20 | 0.0% | 100.0% | 2.75 | 3.00 | 46.0 | 18 | — |
| 3 | 0 | 20 | 0.0% | 100.0% | 2.25 | 2.50 | 39.0 | 0 | — |
| 3 | 1 | 20 | 0.0% | 100.0% | 2.12 | 2.25 | 36.0 | 11 | — |
| 3 | 2 | 20 | 0.0% | 100.0% | 2.00 | 2.52 | 37.0 | 15 | — |
| 4 | 0 | 20 | 0.0% | 100.0% | 1.75 | 2.00 | 31.0 | 12 | — |
| 4 | 1 | 20 | 0.0% | 100.0% | 1.75 | 2.00 | 31.0 | 8 | — |
| 4 | 2 | 20 | 0.0% | 100.0% | 1.62 | 2.02 | 29.0 | 5 | — |
