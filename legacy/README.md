# legacy/ — code Base cũ, CHỈ ĐỂ THAM KHẢO

`robot-warehouse-simulator/` là bản chép một phần repo nhóm `maiphuong110/Robot-Warehouse-Simulator`
(commit `4471c87`, 13/12/2026). Đây là phần code mà đặc tả §13 gọi là "Đã có".

**Quy tắc (AGENTS.md R7, R10):** không import, không sửa, không chép nguyên văn. Chỉ đọc để lấy ý
tưởng, rồi viết lại theo hợp đồng mới (đặc tả §14 và `docs/ARCHITECTURE.md`). Thư mục này bị loại khỏi
ruff, pytest và Docker.

Những chỗ code cũ khác hợp đồng mới:

| Code cũ | Hợp đồng mới |
|---|---|
| Toạ độ `(x, y)` = (cột, hàng) | `(row, col)` = (hàng, cột) |
| Ký tự `D`, `C`, `s`, `P` trong lưới | Lưới chỉ có `#`, `.`, `~`; depot, ô lấy hàng và trạm khai báo bằng toạ độ |
| Thứ tự ô kề: phải, xuống, trái, lên | Lên, xuống, trái, phải |
| Ca start = goal xử lý riêng, `expanded = 0` | Kiểm tra đích khi lấy ra khỏi frontier, `expanded = 1` |
| Phương pháp CSP `bt`, `mrv`, `mrv_fc` | `bt`, `bt_mrv`, `bt_mrv_fc` (+ `mac`) |
| CSP chỉ có ràng buộc hai biến | Thêm `global_checks` kiểm tra trên phép gán dở dang |
| Đếm backtrack cả lần thất bại ở gốc | Không đếm lần thất bại của lời gọi gốc |
| `deadline_slot` | `window: [e_t, l_t]` |
| `SearchResult.steps`, `runtime_ms` | `moves`, `time_ms` |

Danh sách file đã chép:
- `warehouse/`: `search.py`, `grid.py`, `csp.py`, `scheduling.py`, `planner.py`, `sim/energy.py`
  (thuật toán energy map dùng lại ở M2).
- `experiments/`: `common.py`, `exp1_search.py`, `exp2_csp.py`.
- `tests/`: `test_search.py`, `test_csp_planner.py`.
- `base_app.py`.
- `data/base_instance.json` (đã chuyển sang format mới thành `data/legacy_10x10.json` ở MS00).
