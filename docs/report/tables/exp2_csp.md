# Bảng kết quả Exp 2 — Xếp lịch CSP Standard (3 phương pháp)

- **Nguồn dữ liệu:** `results/exp2_csp_summary.csv` (lệnh tái lập: `uv run python -m experiments.exp2_csp --seed 0`).
- **Biểu đồ kèm theo:** [`exp2_csp_calls.png`](../../../results/exp2_csp_calls.png), [`exp2_csp_time.png`](../../../results/exp2_csp_time.png), [`exp2_csp_status.png`](../../../results/exp2_csp_status.png).
- **Kiểm tra chéo (1,440 lượt giải trên 480 instance):** mâu thuẫn kết luận = `0`; tổng lượt timeout = `2`; tỷ lệ khả thi nhỏ nhất = `23.3%`.

## Bảng 2a — Họ `tasks` (tăng số task, 2 robot, `n_slots = ceil(T/2) + 1`)

| Cấu hình (T / R / S) | Mức ràng buộc | Phương pháp | Khả thi | Vô nghiệm | Timeout | Trivial | Lời gọi (med / mean / max) | Backtrack (med) | Thời gian trung vị (ms) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4T / 2R / 3S | Thấp (`low`) | Backtracking | 96.7% | 3.3% | 0.0% | 3.3% | 5.0 / 5.4 / 15 | 0.0 | 0.0098 |
| 4T / 2R / 3S | Thấp (`low`) | Backtracking + MRV | 96.7% | 3.3% | 0.0% | 3.3% | 5.0 / 5.0 / 7 | 0.0 | 0.0275 |
| 4T / 2R / 3S | Thấp (`low`) | Backtracking + MRV + FC | 96.7% | 3.3% | 0.0% | 3.3% | 5.0 / 4.8 / 5 | 0.0 | 0.0157 |
| 4T / 2R / 3S | Cao (`high`) | Backtracking | 70.0% | 30.0% | 0.0% | 3.3% | 5.0 / 8.0 / 31 | 0.0 | 0.0100 |
| 4T / 2R / 3S | Cao (`high`) | Backtracking + MRV | 70.0% | 30.0% | 0.0% | 3.3% | 5.0 / 4.7 / 8 | 0.0 | 0.0265 |
| 4T / 2R / 3S | Cao (`high`) | Backtracking + MRV + FC | 70.0% | 30.0% | 0.0% | 3.3% | 5.0 / 4.0 / 6 | 0.0 | 0.0158 |
| 6T / 2R / 4S | Thấp (`low`) | Backtracking | 90.0% | 10.0% | 0.0% | 0.0% | 7.5 / 16.3 / 134 | 0.5 | 0.0179 |
| 6T / 2R / 4S | Thấp (`low`) | Backtracking + MRV | 90.0% | 10.0% | 0.0% | 0.0% | 7.0 / 14.0 / 131 | 0.0 | 0.0709 |
| 6T / 2R / 4S | Thấp (`low`) | Backtracking + MRV + FC | 90.0% | 10.0% | 0.0% | 0.0% | 7.0 / 11.1 / 83 | 0.0 | 0.0326 |
| 6T / 2R / 4S | Cao (`high`) | Backtracking | 50.0% | 50.0% | 0.0% | 0.0% | 15.0 / 65.1 / 1,053 | 14.0 | 0.0287 |
| 6T / 2R / 4S | Cao (`high`) | Backtracking + MRV | 50.0% | 50.0% | 0.0% | 0.0% | 7.0 / 8.2 / 47 | 1.0 | 0.0637 |
| 6T / 2R / 4S | Cao (`high`) | Backtracking + MRV + FC | 50.0% | 50.0% | 0.0% | 0.0% | 7.0 / 5.8 / 25 | 0.0 | 0.0308 |
| 8T / 2R / 5S | Thấp (`low`) | Backtracking | 83.3% | 16.7% | 0.0% | 3.3% | 13.5 / 1230.5 / 32,901 | 4.5 | 0.0456 |
| 8T / 2R / 5S | Thấp (`low`) | Backtracking + MRV | 83.3% | 16.7% | 0.0% | 3.3% | 9.0 / 12.9 / 109 | 0.5 | 0.1626 |
| 8T / 2R / 5S | Thấp (`low`) | Backtracking + MRV + FC | 83.3% | 16.7% | 0.0% | 3.3% | 9.0 / 9.6 / 40 | 0.0 | 0.0571 |
| 8T / 2R / 5S | Cao (`high`) | Backtracking | 46.7% | 53.3% | 0.0% | 6.7% | 80.0 / 1127.5 / 13,323 | 71.0 | 0.2004 |
| 8T / 2R / 5S | Cao (`high`) | Backtracking + MRV | 46.7% | 53.3% | 0.0% | 6.7% | 9.0 / 9.5 / 38 | 2.0 | 0.1451 |
| 8T / 2R / 5S | Cao (`high`) | Backtracking + MRV + FC | 46.7% | 53.3% | 0.0% | 6.7% | 9.0 / 6.6 / 25 | 0.0 | 0.0587 |
| 10T / 2R / 6S | Thấp (`low`) | Backtracking | 80.0% | 20.0% | 0.0% | 0.0% | 24.5 / 12265.6 / 318,727 | 13.5 | 0.0866 |
| 10T / 2R / 6S | Thấp (`low`) | Backtracking + MRV | 80.0% | 20.0% | 0.0% | 0.0% | 12.0 / 1858.8 / 45,008 | 1.0 | 0.3225 |
| 10T / 2R / 6S | Thấp (`low`) | Backtracking + MRV + FC | 80.0% | 20.0% | 0.0% | 0.0% | 11.0 / 1178.6 / 28,476 | 0.0 | 0.0903 |
| 10T / 2R / 6S | Cao (`high`) | Backtracking | 26.7% | 73.3% | 0.0% | 6.7% | 198.5 / 3995.9 / 46,805 | 187.5 | 0.5925 |
| 10T / 2R / 6S | Cao (`high`) | Backtracking + MRV | 26.7% | 73.3% | 0.0% | 6.7% | 5.5 / 29.7 / 235 | 3.0 | 0.2586 |
| 10T / 2R / 6S | Cao (`high`) | Backtracking + MRV + FC | 26.7% | 73.3% | 0.0% | 6.7% | 3.0 / 17.9 / 156 | 1.0 | 0.0628 |
| 12T / 2R / 7S | Thấp (`low`) | Backtracking | 73.3% | 23.3% | 3.3% | 3.3% | 106.0 / 114007.6 / 1,719,325 | 93.0 | 0.5612 |
| 12T / 2R / 7S | Thấp (`low`) | Backtracking + MRV | 73.3% | 23.3% | 3.3% | 3.3% | 14.0 / 22613.6 / 523,679 | 2.0 | 0.5519 |
| 12T / 2R / 7S | Thấp (`low`) | Backtracking + MRV + FC | 73.3% | 26.7% | 0.0% | 3.3% | 13.0 / 36324.0 / 991,564 | 0.0 | 0.1512 |
| 12T / 2R / 7S | Cao (`high`) | Backtracking | 30.0% | 70.0% | 0.0% | 0.0% | 1671.5 / 38262.4 / 453,078 | 1670.5 | 4.0831 |
| 12T / 2R / 7S | Cao (`high`) | Backtracking + MRV | 30.0% | 70.0% | 0.0% | 0.0% | 8.5 / 47.9 / 539 | 5.0 | 0.4254 |
| 12T / 2R / 7S | Cao (`high`) | Backtracking + MRV + FC | 30.0% | 70.0% | 0.0% | 0.0% | 4.5 / 27.4 / 349 | 1.5 | 0.1200 |

## Bảng 2b — Họ `robots` (tăng số robot, 8 task, `n_slots = ceil(8/R) + 1`)

| Cấu hình (T / R / S) | Mức ràng buộc | Phương pháp | Khả thi | Vô nghiệm | Timeout | Trivial | Lời gọi (med / mean / max) | Backtrack (med) | Thời gian trung vị (ms) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8T / 2R / 5S | Thấp (`low`) | Backtracking | 86.7% | 13.3% | 0.0% | 0.0% | 10.0 / 500.0 / 7,205 | 1.0 | 0.0300 |
| 8T / 2R / 5S | Thấp (`low`) | Backtracking + MRV | 86.7% | 13.3% | 0.0% | 0.0% | 9.0 / 69.4 / 1,804 | 0.0 | 0.1449 |
| 8T / 2R / 5S | Thấp (`low`) | Backtracking + MRV + FC | 86.7% | 13.3% | 0.0% | 0.0% | 9.0 / 46.6 / 1,142 | 0.0 | 0.0545 |
| 8T / 2R / 5S | Cao (`high`) | Backtracking | 56.7% | 43.3% | 0.0% | 0.0% | 28.0 / 79.9 / 383 | 20.5 | 0.0711 |
| 8T / 2R / 5S | Cao (`high`) | Backtracking + MRV | 56.7% | 43.3% | 0.0% | 0.0% | 9.0 / 8.8 / 33 | 2.0 | 0.1388 |
| 8T / 2R / 5S | Cao (`high`) | Backtracking + MRV + FC | 56.7% | 43.3% | 0.0% | 0.0% | 9.0 / 6.6 / 16 | 0.0 | 0.0573 |
| 8T / 3R / 4S | Thấp (`low`) | Backtracking | 83.3% | 16.7% | 0.0% | 0.0% | 9.0 / 9761.0 / 148,537 | 0.0 | 0.0284 |
| 8T / 3R / 4S | Thấp (`low`) | Backtracking + MRV | 83.3% | 16.7% | 0.0% | 0.0% | 9.0 / 10.5 / 61 | 0.5 | 0.1824 |
| 8T / 3R / 4S | Thấp (`low`) | Backtracking + MRV + FC | 83.3% | 16.7% | 0.0% | 0.0% | 9.0 / 8.2 / 16 | 0.0 | 0.0602 |
| 8T / 3R / 4S | Cao (`high`) | Backtracking | 40.0% | 60.0% | 0.0% | 0.0% | 485.5 / 1849.1 / 14,185 | 480.5 | 1.2878 |
| 8T / 3R / 4S | Cao (`high`) | Backtracking + MRV | 40.0% | 60.0% | 0.0% | 0.0% | 9.5 / 58.7 / 1,122 | 3.0 | 0.1907 |
| 8T / 3R / 4S | Cao (`high`) | Backtracking + MRV + FC | 40.0% | 60.0% | 0.0% | 0.0% | 9.0 / 24.8 / 453 | 0.0 | 0.0620 |
| 8T / 4R / 3S | Thấp (`low`) | Backtracking | 80.0% | 20.0% | 0.0% | 0.0% | 16.5 / 8990.3 / 120,985 | 7.5 | 0.0604 |
| 8T / 4R / 3S | Thấp (`low`) | Backtracking + MRV | 80.0% | 20.0% | 0.0% | 0.0% | 9.5 / 10.1 / 21 | 1.0 | 0.1821 |
| 8T / 4R / 3S | Thấp (`low`) | Backtracking + MRV + FC | 80.0% | 20.0% | 0.0% | 0.0% | 9.0 / 7.8 / 10 | 0.0 | 0.0589 |
| 8T / 4R / 3S | Cao (`high`) | Backtracking | 23.3% | 76.7% | 0.0% | 3.3% | 380.5 / 2861.8 / 32,216 | 375.5 | 0.9278 |
| 8T / 4R / 3S | Cao (`high`) | Backtracking + MRV | 23.3% | 76.7% | 0.0% | 3.3% | 9.0 / 82.2 / 1,901 | 5.5 | 0.2148 |
| 8T / 4R / 3S | Cao (`high`) | Backtracking + MRV + FC | 23.3% | 76.7% | 0.0% | 3.3% | 3.5 / 40.9 / 989 | 1.0 | 0.0662 |
