# Kết quả thí nghiệm — Smart Warehouse Robot Simulator (Base + pin)

- **Chế độ:** bản đầy đủ (`full`)
- **Seed gốc:** `0`
- **Tổng thời gian chạy:** `0.65 s`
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

## Exp 2+ — Xếp lịch CSP Base + pin

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`1080` dòng).
- **Tệp sinh ra:** `exp2p_energy_csp_raw.csv`, `exp2p_energy_csp_summary.csv`, `exp2p_energy_csp_calls.png`, `exp2p_energy_csp_time.png`, `exp2p_energy_csp_status.png`, `exp2p_energy_csp_diagnosis.png`
- Mâu thuẫn kết luận giữa các phương pháp: `0`; tổng lượt timeout: `6`.
- Trung vị lời gọi toàn bộ: `bt` = `27.0`, `bt_mrv_fc` = `14.0` (trung bình: `10223.4` vs `105.7`).
- Phân bố chẩn đoán vô nghiệm (`bt_mrv_fc`): `{'task_time_or_base': 1, 'task_battery': 4, 'base_infeasible': 45, 'chain_battery': 28}`.

## Exp 3+ — Ngưỡng pin, đội robot, trạm sạc và thuật toán chặng

- **Thời gian chạy:** tái sử dụng kết quả hiện có (`4383` dòng).
- **Tệp sinh ra:** `exp3p_battery_raw.csv`, `exp3p_battery_summary.csv`, `exp3p_battery_threshold.png`, `exp3p_battery_hardness.png`, `exp3p_battery_fleet.png`, `exp3p_battery_sharing.png`, `exp3p_battery_placement.png`, `exp3p_battery_algorithms.png`
- Lọc Base-feasible — số lượt bỏ qua theo phần: `A=6, B=0, C=0, D=0, E=0`.
- Phần A — ngưỡng pin trên `30` instance Base-feasible: mâu thuẫn kết luận `0`; vùng khó nhất (`bt_mrv_fc`): `α = 1.75` (theo phương pháp: `{'bt': 1.75, 'bt_mrv': 1.75, 'bt_mrv_fc': 1.75}`).
- Phần A — mốc kiểm chứng demo: `demo-no-station-27`=infeasible, `demo-no-station-28`=solved, `demo-station-x1`=solved, `demo-station-x2`=solved, `demo-station-x3`=infeasible.
- Phần B — với 6 task / 4 slot: 1 robot vô nghiệm Base `100%`; 2 robot cần pin trung vị `3.25×` (0 trạm) và `≤2.75×` (2 trạm); 3 robot cần `2.25×` (0 trạm).
- Phần C — 1 trạm cho 2 robot (`α=1.5`): tỷ lệ khả thi từ `85.0%` (`N=2`) đến `0.0%` (`N=6`); TB qua các mức `N`: 1 trạm `33.0%`, thêm trạm thứ 2 `43.0%`, sạc nhanh `ρ=2` `36.0%`.
- Phần D — đặt trạm (`α=1.5`): các ô có độ vòng TB `≤ 4.50` phút khả thi `31.1%`, nhóm xa nhất khả thi `0.0%`.
- Phần E — thuật toán tìm chặng: DFS làm chặng dài thêm TB `237.6` phút và giảm tỷ lệ khả thi từ `71.2%` (A*) xuống `0.0%`.
