# Smart Warehouse Robot Simulator (Base + pin)

Bộ mô phỏng lập kế hoạch cho đội robot lấy hàng trong kho thông minh (môn Nhập môn Trí tuệ Nhân tạo, Chương 3). Hệ thống gồm hai bài toán lõi tự cài đặt từ đầu — tìm đường trên lưới có trọng số (BFS, DFS, UCS, Greedy Best-First, A*) và xếp lịch CSP (Backtracking, +MRV, +MRV+FC) — cùng phần mở rộng **Base + pin** (pin hữu hạn mang qua slot, trạm sạc tách khỏi depot, chẩn đoán vô nghiệm 5 bước), giao diện Streamlit 2 tab và bộ thí nghiệm tái lập theo seed.

## Cài đặt

Yêu cầu Python 3.12+.

### Cách khuyến nghị (dùng `uv`)

```bash
uv sync
```

### Cách thay thế (không dùng `uv`)

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
# .venv\Scripts\Activate.ps1

pip install streamlit pandas matplotlib pytest ruff
```

## Lệnh thường dùng

```bash
uv run pytest              # chạy bộ test nhanh
uv run pytest -m slow      # chạy bộ test nặng (duyệt vét cạn, quét tham số)
uv run ruff check .        # kiểm tra lint
uv run ruff format .       # định dạng mã nguồn
```

## Chạy giao diện

Khởi chạy ứng dụng Streamlit hai tab bằng lệnh:

```bash
uv run streamlit run app.py
```

(Hoặc `streamlit run app.py` nếu đã kích hoạt môi trường ảo `.venv`.)

Thanh bên dùng chung cho phép chọn thuật toán tìm đường (`BFS`, `DFS`, `UCS`, `Greedy`, `A*`), phương pháp giải CSP (`Backtracking`, `Backtracking + MRV`, `Backtracking + MRV + FC`) và giới hạn thời gian CSP (1–60 giây).

- **Tab 1 — Base — đề bài**: chạy kịch bản demo 4 bước của đề bài, chỉnh sửa độ dài slot, lịch sẵn sàng của robot, vật cản trên bản đồ, nhập/xuất file instance JSON, xem bản đồ lộ trình, bảng chặng đi-về, thời gian biểu Robot × Slot, biểu đồ Gantt và kết quả thí nghiệm Exp 1, Exp 2.
- **Tab 2 — Base + pin**: chạy kịch bản demo 6 bước (7 tình huống), chỉnh thông số pin (`B_max`, `b0` từng robot, tốc độ sạc `ρ`, dự trữ `μ`, bật/tắt từng trạm sạc và cờ `refill`), xem chẩn đoán vô nghiệm 5 bước, bản đồ kèm trạm sạc và lớp **energy map**, ma trận chặng & bảng chế độ hoạt động (`mode_table`), biểu đồ Gantt có đoạn sạc, biểu đồ pin theo từng robot và ô truy vấn độc lập **Tìm đường có pin** (bài toán con 1b, module M2). (Mục thí nghiệm Exp 1+ … 4+ sẽ được bổ sung ở milestone MS11.)

## Thí nghiệm

Bộ thí nghiệm Base gồm **Exp 1** (so sánh 5 thuật toán tìm đường trên lưới 10×10, 20×20, 50×50 với chi phí đều/không đều, mật độ vật cản 0.1/0.2/0.3 và ca không tới được) và **Exp 2** (so sánh 3 phương pháp CSP `bt`, `bt_mrv`, `bt_mrv_fc` theo số task, số robot và mức ràng buộc `low`/`high`). Mọi thí nghiệm đều tái lập theo `--seed` (mặc định `0`):

```bash
# Chạy đầy đủ (30 seed mỗi điểm dữ liệu) -> lưu CSV và PNG vào results/
uv run python -m experiments.exp1_search
uv run python -m experiments.exp2_csp

# Chạy bản nhanh (cấu hình gọn) -> lưu vào results/quick/ (đã git-ignore)
uv run python -m experiments.exp1_search --quick
uv run python -m experiments.exp2_csp --quick
```

Kết quả đầy đủ gồm `results/exp1_search_raw.csv`, `results/exp1_search_summary.csv`, `results/exp1_search_{expanded,cost_ratio,time}.png` và `results/exp2_csp_raw.csv`, `results/exp2_csp_summary.csv`, `results/exp2_csp_{calls,time,status}.png`, có thể xem trực tiếp hoặc chạy lại bản nhanh trong mục **Thí nghiệm (Exp 1, Exp 2)** ở Tab 1 của giao diện Streamlit. Các thí nghiệm **Base + pin** (Exp 1+ đến Exp 4+) sẽ được bổ sung ở milestone MS11.

## Cấu trúc thư mục

```text
warehouse/      Lõi thuật toán và mô hình bài toán (chỉ dùng thư viện chuẩn Python)
data/           Các file instance JSON chuẩn (demo Base, Base + pin, Figure 2, bản đồ 10x10)
tests/          Bộ kiểm thử pytest (bao gồm kiểm tra kiến trúc và oracle độc lập)
results/        Kết quả CSV và biểu đồ PNG của thí nghiệm
docs/           Đặc tả, kiến trúc, hướng dẫn cột mốc và báo cáo
legacy/         Mã nguồn cũ chỉ dùng để đối chiếu (không import)
```

## Tài liệu tham khảo

- Đặc tả nhóm & đề bài: [`docs/spec/`](docs/spec/)
- Tài liệu kiến trúc: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- Quy trình chạy theo cột mốc: [`docs/antigravity/README.md`](docs/antigravity/README.md)
