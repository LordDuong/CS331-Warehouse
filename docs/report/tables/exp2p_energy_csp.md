# Bảng kết quả Exp 3 — Xếp lịch CSP Extended (3 phương pháp)

- **Nguồn dữ liệu:** `results/exp2p_energy_csp_summary.csv` (lệnh tái lập: `uv run python -m experiments.exp2p_energy_csp --seed 0`).
- **Biểu đồ kèm theo:** [`exp2p_energy_csp_calls.png`](../../../results/exp2p_energy_csp_calls.png), [`exp2p_energy_csp_time.png`](../../../results/exp2p_energy_csp_time.png), [`exp2p_energy_csp_status.png`](../../../results/exp2p_energy_csp_status.png), [`exp2p_energy_csp_diagnosis.png`](../../../results/exp2p_energy_csp_diagnosis.png).
- **Kiểm tra chéo (1,080 lượt giải trên 360 instance):** mâu thuẫn kết luận = `0`; tổng lượt timeout = `6`.

## Bảng 3a — Hiệu năng giải CSP Extended theo 4 họ cấu hình

| Họ | Cấu hình (T / R / S / K) | Phương pháp | Khả thi | Vô nghiệm | Timeout | Trivial | Lời gọi (med / mean / max) | Backtrack (med) | Thời gian trung vị (ms) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Số task | 3T / 2R / 3S / 1K | Backtracking | 93.3% | 6.7% | 0.0% | 0.0% | 10.0 / 24.8 / 441 | 0.0 | 0.0711 |
| Số task | 3T / 2R / 3S / 1K | Backtracking + MRV | 93.3% | 6.7% | 0.0% | 0.0% | 10.0 / 14.1 / 101 | 0.0 | 1.3650 |
| Số task | 3T / 2R / 3S / 1K | Backtracking + MRV + FC | 93.3% | 6.7% | 0.0% | 0.0% | 10.0 / 11.3 / 47 | 0.0 | 0.6753 |
| Số task | 4T / 2R / 3S / 1K | Backtracking | 60.0% | 40.0% | 0.0% | 6.7% | 39.5 / 105.9 / 600 | 28.5 | 0.3478 |
| Số task | 4T / 2R / 3S / 1K | Backtracking + MRV | 60.0% | 40.0% | 0.0% | 6.7% | 15.0 / 28.9 / 116 | 6.0 | 2.8442 |
| Số task | 4T / 2R / 3S / 1K | Backtracking + MRV + FC | 60.0% | 40.0% | 0.0% | 6.7% | 11.0 / 15.9 / 52 | 0.0 | 1.3058 |
| Số task | 5T / 2R / 4S / 1K | Backtracking | 90.0% | 10.0% | 0.0% | 0.0% | 43.5 / 586.1 / 7,224 | 29.5 | 0.6217 |
| Số task | 5T / 2R / 4S / 1K | Backtracking + MRV | 90.0% | 10.0% | 0.0% | 0.0% | 17.5 / 108.9 / 1,106 | 3.5 | 8.3549 |
| Số task | 5T / 2R / 4S / 1K | Backtracking + MRV + FC | 90.0% | 10.0% | 0.0% | 0.0% | 14.0 / 23.1 / 98 | 0.0 | 3.6968 |
| Số task | 6T / 2R / 4S / 1K | Backtracking | 56.7% | 43.3% | 0.0% | 0.0% | 491.5 / 5227.3 / 71,774 | 476.5 | 6.6892 |
| Số task | 6T / 2R / 4S / 1K | Backtracking + MRV | 56.7% | 43.3% | 0.0% | 0.0% | 46.0 / 285.4 / 2,275 | 31.0 | 16.0575 |
| Số task | 6T / 2R / 4S / 1K | Backtracking + MRV + FC | 56.7% | 43.3% | 0.0% | 0.0% | 18.5 / 85.2 / 673 | 9.0 | 6.6745 |
| Số task | 8T / 2R / 5S / 1K | Backtracking | 40.0% | 46.7% | 13.3% | 0.0% | 5885.0 / 108424.0 / 671,597 | 5866.0 | 81.9161 |
| Số task | 8T / 2R / 5S / 1K | Backtracking + MRV | 43.3% | 53.3% | 3.3% | 0.0% | 288.5 / 3137.7 / 42,128 | 287.5 | 121.4508 |
| Số task | 8T / 2R / 5S / 1K | Backtracking + MRV + FC | 43.3% | 53.3% | 3.3% | 0.0% | 117.0 / 949.2 / 18,119 | 116.0 | 33.8243 |
| Số robot | 5T / 2R / 4S / 1K | Backtracking | 83.3% | 16.7% | 0.0% | 0.0% | 18.5 / 84.4 / 685 | 6.0 | 0.2724 |
| Số robot | 5T / 2R / 4S / 1K | Backtracking + MRV | 83.3% | 16.7% | 0.0% | 0.0% | 17.5 / 67.2 / 581 | 4.0 | 7.0647 |
| Số robot | 5T / 2R / 4S / 1K | Backtracking + MRV + FC | 83.3% | 16.7% | 0.0% | 0.0% | 14.0 / 32.7 / 245 | 0.0 | 3.1333 |
| Số robot | 5T / 3R / 3S / 1K | Backtracking | 80.0% | 20.0% | 0.0% | 6.7% | 29.0 / 146.9 / 1,056 | 14.0 | 0.3631 |
| Số robot | 5T / 3R / 3S / 1K | Backtracking + MRV | 80.0% | 20.0% | 0.0% | 6.7% | 17.0 / 33.5 / 152 | 2.0 | 9.5988 |
| Số robot | 5T / 3R / 3S / 1K | Backtracking + MRV + FC | 80.0% | 20.0% | 0.0% | 6.7% | 15.0 / 16.5 / 39 | 0.0 | 3.6179 |
| Số slot | 5T / 2R / 3S / 1K | Backtracking | 63.3% | 36.7% | 0.0% | 0.0% | 13.5 / 77.8 / 985 | 3.0 | 0.1358 |
| Số slot | 5T / 2R / 3S / 1K | Backtracking + MRV | 63.3% | 36.7% | 0.0% | 0.0% | 13.0 / 39.9 / 419 | 1.0 | 3.2769 |
| Số slot | 5T / 2R / 3S / 1K | Backtracking + MRV + FC | 63.3% | 36.7% | 0.0% | 0.0% | 12.0 / 19.5 / 121 | 0.0 | 1.5921 |
| Số slot | 5T / 2R / 4S / 1K | Backtracking | 96.7% | 3.3% | 0.0% | 3.3% | 14.0 / 57.5 / 919 | 0.0 | 0.1603 |
| Số slot | 5T / 2R / 4S / 1K | Backtracking + MRV | 96.7% | 3.3% | 0.0% | 3.3% | 15.0 / 33.1 / 256 | 1.0 | 7.2416 |
| Số slot | 5T / 2R / 4S / 1K | Backtracking + MRV + FC | 96.7% | 3.3% | 0.0% | 3.3% | 14.0 / 15.7 / 42 | 0.0 | 3.3327 |
| Số slot | 5T / 2R / 5S / 1K | Backtracking | 90.0% | 10.0% | 0.0% | 0.0% | 97.0 / 318.9 / 2,323 | 81.0 | 1.2387 |
| Số slot | 5T / 2R / 5S / 1K | Backtracking + MRV | 90.0% | 10.0% | 0.0% | 0.0% | 22.0 / 149.0 / 2,151 | 6.0 | 16.5167 |
| Số slot | 5T / 2R / 5S / 1K | Backtracking + MRV + FC | 90.0% | 10.0% | 0.0% | 0.0% | 16.0 / 51.6 / 696 | 0.0 | 7.3470 |
| Số trạm | 5T / 2R / 4S / 1K | Backtracking | 90.0% | 10.0% | 0.0% | 0.0% | 28.5 / 536.8 / 10,876 | 14.5 | 0.5199 |
| Số trạm | 5T / 2R / 4S / 1K | Backtracking + MRV | 90.0% | 10.0% | 0.0% | 0.0% | 16.0 / 27.2 / 131 | 2.0 | 6.6219 |
| Số trạm | 5T / 2R / 4S / 1K | Backtracking + MRV + FC | 90.0% | 10.0% | 0.0% | 0.0% | 14.0 / 17.8 / 74 | 0.0 | 3.3919 |
| Số trạm | 5T / 2R / 4S / 2K | Backtracking | 90.0% | 10.0% | 0.0% | 0.0% | 24.0 / 7090.3 / 191,834 | 10.0 | 0.3966 |
| Số trạm | 5T / 2R / 4S / 2K | Backtracking + MRV | 90.0% | 10.0% | 0.0% | 0.0% | 19.0 / 76.5 / 811 | 5.0 | 13.3751 |
| Số trạm | 5T / 2R / 4S / 2K | Backtracking + MRV + FC | 90.0% | 10.0% | 0.0% | 0.0% | 14.0 / 29.9 / 214 | 0.0 | 5.6956 |

## Bảng 3b — Phân bố chẩn đoán vô nghiệm 5 bước (tham chiếu `bt_mrv_fc`)

| Họ | Cấu hình (T / R / S / K) | Tổng vô nghiệm | B1: Thời gian/Standard | B2: Pin task | B3: Standard | B4: Thiếu trạm | B5: Chuỗi pin | Chưa kết luận |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Số task | 3T / 2R / 3S / 1K | 2 | 0 | 0 | 1 | 0 | 1 | 0 |
| Số task | 4T / 2R / 3S / 1K | 12 | 0 | 2 | 1 | 0 | 9 | 0 |
| Số task | 5T / 2R / 4S / 1K | 3 | 0 | 0 | 2 | 0 | 1 | 0 |
| Số task | 6T / 2R / 4S / 1K | 13 | 0 | 0 | 9 | 0 | 4 | 0 |
| Số task | 8T / 2R / 5S / 1K | 16 | 0 | 0 | 13 | 0 | 3 | 0 |
| Số robot | 5T / 2R / 4S / 1K | 5 | 0 | 0 | 4 | 0 | 1 | 0 |
| Số robot | 5T / 3R / 3S / 1K | 6 | 0 | 2 | 3 | 0 | 1 | 0 |
| Số slot | 5T / 2R / 3S / 1K | 11 | 0 | 0 | 9 | 0 | 2 | 0 |
| Số slot | 5T / 2R / 4S / 1K | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| Số slot | 5T / 2R / 5S / 1K | 3 | 0 | 0 | 1 | 0 | 2 | 0 |
| Số trạm | 5T / 2R / 4S / 1K | 3 | 0 | 0 | 1 | 0 | 2 | 0 |
| Số trạm | 5T / 2R / 4S / 2K | 3 | 0 | 0 | 1 | 0 | 2 | 0 |
| **Tổng cộng** | — | **78** | **1** | **4** | **45** | **0** | **28** | **0** |
