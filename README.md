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

Hệ thống gồm **6 thí nghiệm tái lập theo `--seed`** (mặc định `0`), chia làm 2 nhóm:

- **Base:** **Exp 1** (so sánh 5 thuật toán tìm đường trên lưới 10×10, 20×20, 50×50 với chi phí đều/không đều, mật độ vật cản 0.1/0.2/0.3 và ca không tới được) và **Exp 2** (so sánh 3 phương pháp CSP `bt`, `bt_mrv`, `bt_mrv_fc` theo số task, số robot và mức ràng buộc `low`/`high`).
- **Base + pin:** **Exp 1+** (5 thuật toán trên trạng thái `(ô, pin)`, lưới 10×10/20×20/50×50, 1/2/4 trạm, mức pin `{0.5, 0.75, 1.0, 1.5} × E*` và 4 chế độ cắt tỉa), **Exp 2+** (3 phương pháp CSP có pin theo 4 họ `tasks`, `robots`, `slots`, `stations` kèm chẩn đoán 5 bước), **Exp 3+** (quét ngưỡng pin `α ∈ [0.5, 4.0]` kèm toàn bộ mốc demo `no-station-24..30` và `station-x1..x3`), và **Exp 4+** (bật/tắt 4 ràng buộc/cơ chế `refill`, `c4_station`, `modes`, `partial_check` trên cả 3 phương pháp CSP).

```bash
# Chạy toàn bộ 6 thí nghiệm đầy đủ (30 seed mỗi điểm) -> lưu CSV, PNG và results/README.md
uv run python -m experiments.run_all

# Chạy toàn bộ bản nhanh -> lưu vào results/quick/ (đã git-ignore) và results/quick/README.md
uv run python -m experiments.run_all --quick

# Chạy riêng từng module (thêm --quick cho bản nhanh, --seed <n> để đổi seed)
uv run python -m experiments.exp1_search
uv run python -m experiments.exp2_csp
uv run python -m experiments.exp1p_energy_search
uv run python -m experiments.exp2p_energy_csp
uv run python -m experiments.exp3p_threshold
uv run python -m experiments.exp4p_ablation
```

Toàn bộ kết quả đầy đủ (`results/exp*_raw.csv`, `results/exp*_summary.csv`, các biểu đồ PNG và tóm tắt tại `results/README.md`) có thể xem trực tiếp hoặc chạy lại bản nhanh ngay trong giao diện Streamlit ở mục **Thí nghiệm (Exp 1, Exp 2)** (Tab 1) và **Thí nghiệm (Exp 1+ … 4+)** (Tab 2).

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
