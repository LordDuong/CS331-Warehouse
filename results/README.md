# Kết quả thí nghiệm — Smart Warehouse Robot Simulator (Base + pin)

- **Chế độ:** bản đầy đủ (`full`)
- **Seed gốc:** `0`
- **Tổng thời gian chạy:** `2.50 s`
- **Lệnh tái lập:** `uv run python -m experiments.run_all --seed 0`

## Exp 1 — Tìm đường Base (5 thuật toán)

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`3150` dòng).
- **Tệp sinh ra:** `exp1_search_raw.csv`, `exp1_search_summary.csv`, `exp1_search_expanded.png`, `exp1_search_cost_ratio.png`, `exp1_search_time.png`
- Kiểm tra UCS = A*: `0` sai lệch; nhận diện ca không tới được: `100.0%`.
- Lưới có trọng số lớn nhất (50×50): A* mở rộng TB `333.64` so với UCS `1234.74` (giảm `3.70×`).

## Exp 2 — Xếp lịch CSP Base (3 phương pháp)

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`1440` dòng).
- **Tệp sinh ra:** `exp2_csp_raw.csv`, `exp2_csp_summary.csv`, `exp2_csp_calls.png`, `exp2_csp_time.png`, `exp2_csp_status.png`
- Mâu thuẫn kết luận giữa các phương pháp: `0`; số lượt timeout: `2`.
- Tỷ lệ khả thi nhỏ nhất trên mọi điểm dữ liệu: `23.3%`.
- Số lời gọi đệ quy cực đại: `bt` = `1719325` vs `bt_mrv_fc` = `991564`.

## Exp 1+ — Tìm đường trên trạng thái (ô, pin)

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`21600` dòng).
- **Tệp sinh ra:** `exp1p_energy_search_raw.csv`, `exp1p_energy_search_summary.csv`, `exp1p_energy_search_expanded.png`, `exp1p_energy_search_state_ratio.png`, `exp1p_energy_search_outcomes.png`
- Kiểm tra UCS = A* trên `(ô, pin)`: `0` sai lệch.
- A* mở rộng TB: không cắt tỉa `1870.94` → cả hai cắt tỉa `407.79` (giảm `4.59×`; `state_ratio` TB với cả hai cắt tỉa = `1.78×` M1).
- Tỷ lệ kết luận A* theo mức pin: `0.5×E*`: sạc 7.4% / không sạc 0.0% / thiếu pin 92.6%; `0.75×E*`: sạc 38.9% / không sạc 0.0% / thiếu pin 61.1%; `1×E*`: sạc 0.0% / không sạc 100.0% / thiếu pin 0.0%; `1.5×E*`: sạc 0.0% / không sạc 100.0% / thiếu pin 0.0%.

## Exp 2+ — Xếp lịch CSP Base + pin

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`1080` dòng).
- **Tệp sinh ra:** `exp2p_energy_csp_raw.csv`, `exp2p_energy_csp_summary.csv`, `exp2p_energy_csp_calls.png`, `exp2p_energy_csp_time.png`, `exp2p_energy_csp_status.png`, `exp2p_energy_csp_diagnosis.png`
- Mâu thuẫn kết luận giữa các phương pháp: `0`; tổng lượt timeout: `6`.
- Trung vị lời gọi toàn bộ: `bt` = `27.0`, `bt_mrv_fc` = `14.0` (trung bình: `10223.4` vs `105.7`).
- Phân bố chẩn đoán vô nghiệm (`bt_mrv_fc`): `{'task_time_or_base': 1, 'task_battery': 4, 'base_infeasible': 45, 'chain_battery': 28}`.

## Exp 3+ — Ngưỡng dung lượng pin B_max

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`1380` dòng).
- **Tệp sinh ra:** `exp3p_threshold_raw.csv`, `exp3p_threshold_summary.csv`, `exp3p_threshold_feasible.png`, `exp3p_threshold_calls.png`
- Lọc Base-feasible: giữ `30` instance (bỏ qua `6` lượt rút Base-infeasible trong tổng `36` lượt rút).
- Mâu thuẫn kết luận: `0`; vùng khó nhất (`bt_mrv_fc`): `α = 1.75` (theo phương pháp: `{'bt': 1.75, 'bt_mrv': 1.75, 'bt_mrv_fc': 1.75}`).
- Mốc kiểm chứng demo: `demo-no-station-27`=infeasible, `demo-no-station-28`=solved, `demo-station-x1`=solved, `demo-station-x2`=solved, `demo-station-x3`=infeasible.

## Exp 4+ — Bật/tắt ràng buộc (ablation)

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`450` dòng).
- **Tệp sinh ra:** `exp4p_ablation_raw.csv`, `exp4p_ablation_summary.csv`, `exp4p_ablation_solved.png`, `exp4p_ablation_cost.png`
- Lọc Base-feasible (`b_max_factor = 0.7`): giữ `30` instance (bỏ qua `10` lượt rút Base-infeasible trong tổng `40` lượt).
- So sánh các biến thể (`bt_mrv_fc`): `default=default`: solved `33.3%` (+0.0 điểm %), med bt `31.5`, med ms `4.411`; `refill=on`: solved `100.0%` (+66.7 điểm %), med bt `0.0`, med ms `1.798`; `c4_station=off`: solved `40.0%` (+6.7 điểm %), med bt `24.5`, med ms `3.357`; `modes=charge_only`: solved `3.3%` (-30.0 điểm %), med bt `20.0`, med ms `1.325`; `partial_check=off`: solved `33.3%` (+0.0 điểm %), med bt `99.5`, med ms `7.294`.
- Ràng buộc khó nhất (bỏ ràng buộc): `refill=on` (Δ% khả thi `+66.7 điểm %`, Δbacktrack TB `-55.50`, tỷ số thời gian trung vị `0.408×`).
- Biến thể mô hình / bộ giải: `modes=charge_only` (Δ% khả thi `-30.0 điểm %`, Δbacktrack TB `-8.30`, tỷ số thời gian `0.300×`); `partial_check=off` (Δ% khả thi `+0.0 điểm %`, Δbacktrack TB `+639.10`, tỷ số thời gian `1.654×`).

## Exp 5+ — Quy mô đội robot, trạm sạc, dung lượng pin

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`3003` dòng).
- **Tệp sinh ra:** `exp5p_fleet_raw.csv`, `exp5p_fleet_summary.csv`, `exp5p_fleet_fleet.png`, `exp5p_fleet_sharing.png`, `exp5p_fleet_placement.png`, `exp5p_fleet_algorithms.png`
- Lọc Base-feasible — số lượt bỏ qua theo phần: `A=0, B=0, C=0, D=0`.
- Với 6 task / 4 slot: 1 robot vô nghiệm Base `100%`; 2 robot cần pin trung vị `3.25×` (0 trạm) và `≤2.75×` (2 trạm); 3 robot cần `2.25×` (0 trạm).
- 1 trạm cho 2 robot (`α=1.5`): tỷ lệ khả thi từ `85.0%` (`N=2`) đến `0.0%` (`N=6`); TB qua các mức `N`: 1 trạm `33.0%`, thêm trạm thứ 2 `43.0%`, sạc nhanh `ρ=2` `36.0%`.
- Đặt trạm (`α=1.5`): các ô có độ vòng TB `≤ 4.50` phút khả thi `31.1%`, nhóm xa nhất khả thi `0.0%`.
- Thuật toán tìm chặng: DFS làm chặng dài thêm TB `237.6` phút và giảm tỷ lệ khả thi từ `71.2%` (A*) xuống `0.0%`.
