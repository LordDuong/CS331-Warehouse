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

Thanh bên dùng chung cho phép chọn thuật toán tìm đường (`BFS`, `DFS`, `UCS`, `Greedy`, `A*`), phương pháp giải CSP (`Backtracking`, `Backtracking + MRV`, `Backtracking + MRV + FC`) và giới hạn thời gian CSP (1–60 giây). Tab **Base — đề bài** hỗ trợ chạy kịch bản demo 4 bước của đề bài, chỉnh sửa độ dài slot, lịch sẵn sàng của robot, vật cản trên bản đồ và nhập/xuất file instance JSON; Tab **Base + pin** sẽ được bổ sung ở milestone MS10.

## Thí nghiệm

*(Sẽ bổ sung ở cột mốc thí nghiệm.)*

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
