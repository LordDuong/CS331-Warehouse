# Bảng kết quả Exp 4+ — Bật/tắt ràng buộc (ablation)

- **Nguồn dữ liệu:** `results/exp4p_ablation_summary.csv` (lệnh tái lập: `uv run python -m experiments.exp4p_ablation --seed 0`).
- **Biểu đồ kèm theo:** [`exp4p_ablation_solved.png`](../../../results/exp4p_ablation_solved.png), [`exp4p_ablation_cost.png`](../../../results/exp4p_ablation_cost.png).
- **Kiểm tra chéo (450 lượt giải):** `b_max_factor = 0.7`, giữ `30` instance Base-feasible (bỏ qua `10` lượt rút Base-infeasible); ràng buộc làm tăng khả thi lớn nhất khi nới lỏng (`bt_mrv_fc`): `refill=on` (`+66.7` điểm %, tỷ số thời gian `0.408×`).

## Bảng 4+ — Ảnh hưởng của từng ràng buộc và cơ chế giải trên 3 phương pháp CSP

| Phương pháp | Biến thể | Khả thi | Δ Khả thi (điểm %) | Lời gọi (med / mean / max) | Backtrack (med / mean / Δ TB) | Thời gian trung vị (ms) | Tỷ số thời gian / default |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Backtracking | Mặc định (`default`) | 33.3% | +0.0 | 207.5 / 929.3 / 6,376 | 206.5 / 924.60 / +0.00 | 3.1351 | 1.000× |
| Backtracking | Pin đầy lại mỗi slot (`refill=on`) | 100.0% | +66.7 | 12.0 / 24.8 / 143 | 0.0 / 12.77 / -911.83 | 0.1347 | 0.043× |
| Backtracking | Bỏ ràng buộc trạm (`c4_station=off`) | 40.0% | +6.7 | 204.0 / 1111.8 / 6,616 | 197.5 / 1106.37 / +181.77 | 3.2121 | 1.025× |
| Backtracking | Chỉ sạc riêng slot (`modes=charge_only`) | 3.3% | -30.0 | 49.0 / 69.2 / 234 | 48.0 / 67.87 / -856.73 | 0.5585 | 0.178× |
| Backtracking | Tắt kiểm tra dở dang (`partial_check=off`) | 33.3% | +0.0 | 1871.5 / 19849.0 / 348,026 | 1865.0 / 19844.37 / +18919.77 | 8.1346 | 2.595× |
| Backtracking + MRV | Mặc định (`default`) | 33.3% | +0.0 | 92.5 / 239.7 / 1,066 | 86.0 / 235.03 / +0.00 | 12.7009 | 1.000× |
| Backtracking + MRV | Pin đầy lại mỗi slot (`refill=on`) | 100.0% | +66.7 | 12.0 / 12.8 / 20 | 0.0 / 0.80 / -234.23 | 3.9464 | 0.311× |
| Backtracking + MRV | Bỏ ràng buộc trạm (`c4_station=off`) | 40.0% | +6.7 | 101.0 / 294.2 / 2,352 | 94.5 / 288.77 / +53.73 | 12.5724 | 0.990× |
| Backtracking + MRV | Chỉ sạc riêng slot (`modes=charge_only`) | 3.3% | -30.0 | 41.0 / 104.5 / 583 | 40.0 / 103.17 / -131.87 | 2.9683 | 0.234× |
| Backtracking + MRV | Tắt kiểm tra dở dang (`partial_check=off`) | 33.3% | +0.0 | 443.0 / 3219.0 / 44,985 | 436.5 / 3214.30 / +2979.27 | 21.3977 | 1.685× |
| Backtracking + MRV + FC | Mặc định (`default`) | 33.3% | +0.0 | 32.5 / 60.2 / 261 | 31.5 / 55.53 / +0.00 | 4.4108 | 1.000× |
| Backtracking + MRV + FC | Pin đầy lại mỗi slot (`refill=on`) | 100.0% | +66.7 | 12.0 / 12.0 / 13 | 0.0 / 0.03 / -55.50 | 1.7978 | 0.408× |
| Backtracking + MRV + FC | Bỏ ràng buộc trạm (`c4_station=off`) | 40.0% | +6.7 | 36.0 / 62.5 / 375 | 24.5 / 57.13 / +1.60 | 3.3571 | 0.761× |
| Backtracking + MRV + FC | Chỉ sạc riêng slot (`modes=charge_only`) | 3.3% | -30.0 | 21.0 / 48.6 / 301 | 20.0 / 47.23 / -8.30 | 1.3247 | 0.300× |
| Backtracking + MRV + FC | Tắt kiểm tra dở dang (`partial_check=off`) | 33.3% | +0.0 | 106.0 / 699.3 / 7,737 | 99.5 / 694.63 / +639.10 | 7.2941 | 1.654× |
