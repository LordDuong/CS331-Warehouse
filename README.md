# Smart Warehouse Robot Simulator (Base + pin)

Bộ mô phỏng lập kế hoạch cho đội robot lấy hàng trong kho thông minh (môn *Nhập môn Trí tuệ Nhân tạo*, Chương 3).

- **Base (bắt buộc theo đề bài):** tự cài đặt 5 thuật toán tìm đường trên lưới 2D có trọng số (`BFS`, `DFS`, `UCS`, `Greedy Best-First`, `A*`) và bộ giải bài toán thỏa mãn ràng buộc CSP (`Backtracking`, `Backtracking + MRV`, `Backtracking + MRV + Forward Checking`) để phân công từng task lấy hàng vào cặp `(robot, slot)`, chứng minh vô nghiệm và phân biệt rạch ròi với hết thời gian (`timeout`).
- **Base + pin (phần mở rộng):** bổ sung dung lượng pin hữu hạn `B_max` và pin đầu `b0` mang qua các slot, trạm sạc đặt tách khỏi depot (tối đa 1 robot/trạm/slot, thời gian sạc tính trực tiếp vào slot), tìm đường độc lập trên trạng thái `(ô, pin)` có 2 quy tắc cắt tỉa, ràng buộc chuỗi `BATTERY_OK` có kiểm tra trên phép gán dở dang, và chẩn đoán vô nghiệm 5 bước.
- **Giao diện & thí nghiệm:** trang web tương tác `web/` (giao diện demo chính khi bảo vệ, xem mục [Trang web tương tác](#trang-web-tương-tác)), ứng dụng Streamlit 2 tab (`Base — đề bài` và `Base + pin`, dùng dự phòng và để chạy lại thí nghiệm nhanh), cùng 7 bộ thí nghiệm tái lập hoàn toàn theo `--seed`. Hai giao diện gọi chung một code Python nên số liệu luôn trùng nhau.

---

## Yêu cầu hệ thống

- **Python `3.12+`** (đã cố định dòng `3.12` tại [`.python-version`](.python-version)).
- **`uv`** (khuyến nghị) hoặc `pip` + `venv`.
- **Docker** và **Docker Compose** (tùy chọn, nếu chạy trong container).

---

## Cài đặt

### Cách khuyến nghị (dùng `uv`)

```bash
uv sync
```

### Cách thay thế (dùng `venv` + `pip`)

```bash
python3.12 -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
# .venv\Scripts\Activate.ps1

pip install streamlit pandas matplotlib pytest ruff
```

---

## Chạy giao diện Streamlit

Khởi chạy ứng dụng hai tab:

```bash
uv run streamlit run app.py
```

(Hoặc `streamlit run app.py` nếu đã kích hoạt môi trường ảo `.venv`.) Mặc định ứng dụng mở tại `http://localhost:8501`.

**Thanh bên dùng chung (Sidebar):**
- **Thuật toán tìm đường:** `BFS`, `DFS`, `UCS`, `Greedy Best-First`, `A*` (mặc định `A*`). Cả Tab 1 lẫn Tab 2 đều chạy trực tiếp đúng thuật toán người dùng chọn (quy ước C12 sửa đổi); khi chọn thuật toán không tối ưu (`BFS`, `DFS`, `Greedy`), giao diện hiện cảnh báo chất lượng bảng chặng (`leg_quality`, C17) liệt kê các task dài hơn tối ưu và số vi phạm bất đẳng thức tam giác.
- **Phương pháp CSP:** `Backtracking`, `Backtracking + MRV`, `Backtracking + MRV + FC` (mặc định `Backtracking + MRV + FC`).
- **Giới hạn thời gian CSP:** thanh trượt `1–60` giây (mặc định `10` giây).

---

## Trang web tương tác

Đây là **giao diện demo chính khi bảo vệ** (đặc tả §1, §15, cập nhật sau MS15–MS16); ứng dụng Streamlit ở trên là giao diện dự phòng. Thư mục `web/` cung cấp một trang web tĩnh HTML/JS chạy **chính mã Python của dự án** (`warehouse/`, `ui/validation.py`, `ui/timeline.py`, `ui/leg_quality.py`) trực tiếp trên trình duyệt nhờ **Pyodide 314.0.8** (CPython 3.14 biên dịch sang WebAssembly) bên trong một Web Worker. JavaScript chỉ dựng giao diện, vẽ SVG và gọi cầu nối JSON `web/bridge.py`, tuyệt đối không cài đặt lại thuật toán tìm đường, CSP, pin hay chẩn đoán.

### Đóng gói và chạy cục bộ

```bash
# 1. Đóng gói mã Python và dữ liệu JSON thành web/bundle/py.zip (tất định)
uv run python web/build.py

# 2. Khởi chạy máy chủ HTTP tĩnh cho thư mục web/
uv run python -m http.server 8600 --directory web
```

Sau đó mở trình duyệt tại **`http://localhost:8600`**.

> **Lưu ý:** Không mở trực tiếp `web/index.html` bằng giao thức `file://`, vì chính sách bảo mật của trình duyệt chặn nạp Web Worker và `fetch("bundle/py.zip")` trên `file://`. Trang web dùng **module Web Worker** (`{ type: "module" }`), cần trình duyệt hiện đại có hỗ trợ module worker (Chrome, Edge hoặc Firefox phiên bản hiện hành).

### Tính năng (đầy đủ 5 tab)

- **Tab 1 — `Kho & lịch Base`** và **Tab 2 — `Base + pin`**:
  - Vẽ địa hình trực tiếp bằng chuột (kéo thả kệ `#`, ô thường `.`, ô chậm `~`), đặt/chọn Depot, Task, Trạm sạc (Tab 2) và Xoá điểm; đổi kích thước lưới `2–30`, tạo kho mới trống, sinh kho ngẫu nhiên theo seed (`8–20`), hoàn tác/làm lại (`Ctrl+Z` / `Ctrl+Y`), xuất/nhập tệp JSON chuẩn `data/*.json`.
  - Kiểm tra hợp lệ trực tiếp qua `instance_io` sau mỗi chỉnh sửa (hiển thị thông báo lỗi tiếng Việt dưới lưới và khoá nút **Lập lịch** khi chưa hợp lệ).
  - Đầy đủ 5 bước demo Base và 7 bước demo Base + pin kèm thanh đối chiếu `Kỳ vọng … • Thực tế … ✓/✗`, tô nhấn ô `(6, 6)` ở bước 4b, chế độ **🎙 Thuyết minh** hướng dẫn từng bước (`Tiếp` / `Lùi`), và nút **Dừng** để ngắt phép tính dài mà vẫn giữ nguyên kho đang sửa.
  - **Hoạt hình robot theo thời gian:** chạy/tạm dừng, bước `±1′`, tốc độ `×0.5–×8`, thanh kéo `0…horizon`; robot di chuyển mượt kèm nhãn task, thanh pin (đổi màu vàng khi sạc, đỏ khi `≤ μ + 2` ở Tab 2), dấu `✓` trên task đã lấy, thanh playhead đồng bộ trên biểu đồ Gantt/pin và tô sáng slot hiện tại trên thời gian biểu.
  - Bản đồ SVG phủ lộ trình đồng bộ màu `ROUTE_COLORS`, lớp nhiệt `energy map` (Tab 2), biểu đồ Gantt SVG có đoạn sạc gạch chéo, biểu đồ pin SVG (Tab 2), bảng kiểm tra 6 tiêu chí độc lập (Tab 1), hộp **Vì sao?** kèm liên kết từ điển thuật ngữ (rê chuột xem tóm tắt, bấm mở ngăn kéo chi tiết), hộp cảnh báo chất lượng bảng chặng (`leg_quality`), bảng đối chiếu **"Thuật toán nào dùng được với pin?"** (Tab 2), khung **So sánh 5 thuật toán trên kho này** (bấm từng dòng để xem lộ trình ngay trên lưới), bảng chặng / bảng chế độ hoạt động và truy vấn độc lập **Tìm đường có pin (M2)** (có nút **Chạy cả 5**).
- **Tab 3 — `Tìm đường từng bước`:** phát lại từng bước quá trình mở rộng của 1 hoặc 2 thuật toán song song (mặc định `BFS` vs `A*`) trên kho hiện tại của Tab 1 hoặc kho ngẫu nhiên Exp 1 (`10×10 / 20×20 / 50×50`, ví dụ seed `100100`, `105000`), hiển thị frontier / closed / ô vừa mở / đường đi cuối, bộ đếm trực tiếp và bảng so sánh đủ 5 thuật toán.
- **Tab 4 — `Thí nghiệm`:** xem 7 bảng tổng hợp CSV có sắp xếp cột và 21 biểu đồ PNG phóng to của `Exp 1, 2, 1+, 2+, 3+, 4+, 5+` được đóng gói từ `results/` vào `web/bundle/results/` (không chạy lại thí nghiệm trong trình duyệt).
- **Tab 5 — `Hỏi đáp bảo vệ`:** ngân hàng câu hỏi trích từ mục §9.2 của toàn bộ nhật ký cột mốc (`MS00`–`MS14`), hỗ trợ tìm kiếm nhanh, lọc theo thành viên `TV1–TV5`, mở/thu gọn tất cả và nút **Xem trên trang** để chuyển thẳng sang minh họa tương ứng.

### Dùng hoàn toàn offline (tùy chọn, thao tác thủ công)

Mặc định module Web Worker sẽ tự tìm bản Pyodide cục bộ tại `web/vendor/pyodide/pyodide.mjs`; nếu không có, trang tự động tải từ CDN cố định `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs`. Để trình chiếu không cần mạng Internet:

1. Tải thủ công tệp `pyodide-core-314.0.8.tar.bz2` (~6.8 MB) từ trang phát hành Pyodide `314.0.8` trên GitHub (`https://github.com/pyodide/pyodide/releases/tag/314.0.8`).
2. Giải nén vào `web/vendor/pyodide/` sao cho tồn tại tệp `web/vendor/pyodide/pyodide.mjs` (gói `core` đã đủ, không cần cài thêm gói Python nào khác).
3. Thư mục `web/bundle/` và `web/vendor/` đều đã nằm trong `.gitignore`.

---

## Hướng dẫn chạy kịch bản demo

Mỗi tab tự nạp sẵn instance demo chuẩn và có sẵn các nút kịch bản kèm thanh đối chiếu **`Kỳ vọng: … • Thực tế: … ✓/✗`**. Để theo dõi đúng các con số chuẩn dưới đây, giữ thanh bên ở mặc định **`A*`** và **`Backtracking + MRV + FC`**.

### Tab 1 — `Base — đề bài` (kịch bản 4 bước của đề)

Mặc định nạp [`data/assignment_instance.json`](data/assignment_instance.json) (2 robot `R1`, `R2`; 3 slot `16 / 12 / 16` phút; 4 task `A, B, C, D`).

| Bước | Nút cần bấm trên giao diện | Kết quả kỳ vọng |
|---|---|---|
| 1 | **`Nạp kho mẫu, tính đường cho mọi task`** | **Khả thi**. Bảng chặng đi-về cho đúng `A = 16′` (`8+8`), `B = 12′` (`6+6`), `C = 8′` (`4+4`), `D = 16′` (`8+8`); slot khả thi lần lượt `A: [1]`, `B: [2, 3]`, `C: [1, 2, 3]`, `D: [1]`. |
| 2 | **`Xếp lịch khả thi, vẽ từng chuyến trong slot`** | **Khả thi**. Bảng thời gian biểu và biểu đồ Gantt hiện lịch hợp lệ (ví dụ `R1`: `A` ở Slot 1 `0–16′`, `B` ở Slot 2 `16–28′`; `R2`: `D` ở Slot 1 `0–16′`, `C` ở Slot 2 `16–24′`; Slot 3 `Idle`); bản đồ vẽ lộ trình đi-về từng task. |
| 3 | **`Đổi Slot 1 từ 16 xuống 15 phút`** | **Vô nghiệm (đã chứng minh)**. Chẩn đoán liệt kê cả **`Task A`** (cửa sổ `[1, 1]`, cần 16′ > 15′) và **`Task D`** (cửa sổ `[1, 2]`, Slot 1 = 15′, Slot 2 = 12′ < 16′). |
| 4a | **`Khôi phục Slot 1; R1 nghỉ Slot 2`** | **Khả thi**. Slot 1 trở lại 16′, `R1` bỏ trống Slot 2 (`Idle`), bộ giải tự sắp xếp lại lịch (chuyển `B` sang Slot 3 hoặc phân công hợp lệ khác). |
| 4b | **`Khôi phục Slot 1; đặt kệ tại (6, 6)`** | **Vô nghiệm (đã chứng minh)**. Ô `(6, 6)` được tô nhấn trên bản đồ; chuyến đi-về của `A` tăng từ `16′` lên `20′` (> 16′ của Slot 1) trong khi `D` vẫn `16′`, nên chỉ **`Task A`** rỗng miền. |
| Khôi phục | **`Khôi phục mặc định`** | Đưa Tab 1 về lại instance gốc (trạng thái **Khả thi**). |

> **Tính năng tương tác bổ sung ở Tab 1:**
> - **Kiểm tra lịch (`ui/validation.py`):** ngay dưới bảng thời gian biểu, hệ thống chạy 6 kiểm tra độc lập (không gọi CSP/planner) tương ứng Figure 1 của đề bài và đánh dấu `✅` / `❌` kèm chi tiết vi phạm nếu có.
> - **Vị trí robot theo thời gian (`ui/timeline.py`):** mở mục **`Vị trí robot theo thời gian`** ngay trên bản đồ khi lịch khả thi để kéo thanh trượt phút `t ∈ [0, Σ L_j]` và xem vị trí từng robot cập nhật trực tiếp trên bản đồ.
> - **Tìm đường — so sánh 5 thuật toán (Module 1):** nằm ngay dưới phần bản đồ/Gantt, chạy đồng thời cả 5 thuật toán (`BFS`, `DFS`, `UCS`, `Greedy`, `A*`) độc lập với thanh bên trên **Kho hiện tại (tab 1)** (chọn Depot, từng Task hoặc ô tuỳ chọn) hoặc **Kho ngẫu nhiên (bộ sinh Exp 1)** (`10×10 / 20×20 / 50×50`, mật độ `0.1 / 0.2 / 0.3`, chi phí đều/không đều, chế độ *đích bị vây kín*, nhập lại đúng `seed` từ `results/exp1_search_raw.csv`, ví dụ `100100` hoặc `105000`, hoặc bấm **`Seed kế tiếp`**).
> - **Chỉnh dữ liệu:** ngoài độ dài slot, lịch sẵn sàng của robot, bật/tắt kệ hàng (`# ↔ .`) và nhập/xuất JSON, Tab 1 bổ sung **trình sửa danh sách task** (thêm/sửa/xóa task trực tiếp rồi bấm **`Áp dụng thay đổi task`**) và nút **`Đổi ô thường ↔ ô chậm`** (`~ ↔ .`, ví dụ đặt `(7, 6)` thành ô chậm sẽ làm chuyến đi-về của `A` tăng lên `24′` và lịch thành **Vô nghiệm**).
> - **Mẹo kiểm chứng BFS vs A*:** đổi thuật toán ở thanh bên sang **`BFS`** trên kho mặc định — BFS đi xuyên hai ô chậm (`~`) nên `A` và `D` tốn `24′` đi-về (`12 + 12`), lịch lập tức thành **Vô nghiệm**.

### Tab 2 — `Base + pin` (kịch bản 6 bước / 7 tình huống)

Mặc định nạp [`data/assignment_energy.json`](data/assignment_energy.json) (`B_max = b0 = 26`, `ρ = 1`, `μ = 0`, `refill = False`, trạm `K` bật, trạm `L` tắt).

| Bước | Nút cần bấm trên giao diện | Kết quả kỳ vọng |
|---|---|---|
| 1 | **`Bước 1: B_max = 30 (lịch Base vẫn đúng)`** | **Khả thi**. Robot làm `A + B` hết `28` pin, robot kia làm `D + C` hết `24` pin (`≤ 30`); không cần sạc — chứng minh Base là trường hợp riêng. |
| 2 | **`Bước 2: B_max = 26 (sạc giữa lịch, dời B)`** | **Khả thi (đổi lịch)**. Sau Slot 1 cả hai robot còn `10` pin nên `B` (`12` pin, `12′ = L_2`) không thể ở Slot 2; robot làm `B` phải **Chỉ sạc** tại trạm `K` ở Slot 2 (`10 → 8 → 16 → 14`, sạc `8′`) rồi làm `B` ở Slot 3 (`14 → 2`). Biểu đồ Gantt hiện đoạn sạc gạch chéo và biểu đồ pin giải thích trực quan. |
| 3 | **`Bước 3: B_max = 15 (A, D vượt khả năng pin)`** | **Vô nghiệm — Chẩn đoán Bước 2/5 (`task_battery`)**: `Task A` và `Task D` cần `16` pin > `15`, ghé trạm dài `20′ > 16′` nên rỗng miền sau lọc pin `U3`. |
| 4 | **`Bước 4: B_max = 26, tắt trạm K`** | **Vô nghiệm — Chẩn đoán Bước 5/5 (`chain_battery`, không có trạm sạc)**: mỗi chuyến đơn lẻ `≤ 16 ≤ 26`, nhưng chuỗi slot cho `A + B` cần `28 > 26` khi `K = ∅`. |
| 5 | **`Bước 5: Tắt trạm K + bật refill`** | **Khả thi** ngay không cần sạc vì pin được đặt lại `26` đầu mỗi slot, cho thấy độ khó đến từ ràng buộc pin mang qua slot. |
| 6a | **`Bước 6a: b0(R2) = 22, chỉ trạm K`** | **Vô nghiệm — Chẩn đoán Bước 4/5 (`station_shortage`)**: sau Slot 1, `R1` còn `10` pin (cần sạc cho `B`) và `R2` còn `6` pin (cần sạc cho `C`), cả hai cùng tranh trạm `K` ở Slot 2. |
| 6b | **`Bước 6b: b0(R2) = 22, bật thêm trạm L`** | **Khả thi**. Ở Slot 2, một robot sạc tại `K` và robot kia sạc tại `L` (cùng giải tỏa tranh trạm), rồi hoàn thành `B` và `C` ở Slot 3 (còn `2` pin). |
| Khôi phục | **`Khôi phục mặc định`** | Trả Tab 2 về tình huống mặc định (`B_max = 26`, chỉ trạm `K` bật). |

> **Các tính năng tương tác bổ sung ở Tab 2:**
> - **Chỉnh trạm và dữ liệu:** cho phép **dời vị trí từng trạm sạc** trên lưới (`with_station_cell`, tự động từ chối nếu trùng depot hoặc kệ hàng) và **nhập / xuất instance JSON** (từ chối tệp không bật khối `energy` và giữ nguyên instance cũ).
> - Tích **`Lớp energy map`** ngay trên bản đồ để hiện nhiệt đồ năng lượng tối thiểu từ từng ô tới trạm sạc đang bật gần nhất (Dijkstra ngược).
> - Kéo xuống mục **`Tìm đường có pin (truy vấn độc lập M2)`** và bấm **`Tìm đường có pin`** với giá trị mặc định (`depot`, `b_start = 5` → `A`, `A*`): khi `K` bật sẽ trả về **`Tới được nhờ sạc`** (`19` phút, `7` phút sạc); khi tắt `K` (ví dụ sau khi bấm Bước 4) sẽ trả về **`Có đường nhưng không đủ pin`**. Trên trang web, bấm **`Chạy cả 5`** (ví dụ với `b_start = 12`) để so sánh trực tiếp cả 5 thuật toán và bấm từng dòng để vẽ đường đi tương ứng.
> - **Mẹo kiểm chứng 5 thuật toán ở Tab 2 (trang web):** chọn **`BFS`** ở thanh đỉnh khi đang ở Tab 2 → xem nhãn `không tối ưu thời gian` và hộp cảnh báo liệt kê `A` (`24′` vs `16′`), `D` (`24′` vs `16′`) → bấm **`Chạy cả 5 thuật toán`** → bấm dòng **`DFS`** để xem lộ trình vòng dài của DFS ngay trên lưới (sau đó bấm **`Quay về kế hoạch hiện tại`**).

---

## Chạy thí nghiệm và xuất bảng báo cáo

Hệ thống gồm **7 thí nghiệm tái lập theo `--seed`** (mặc định `0`), chia làm 2 nhóm:

- **Base:**
  - **Exp 1 (`exp1_search`):** so sánh 5 thuật toán tìm đường trên lưới `10×10`, `20×20`, `50×50`, chi phí đều/không đều, mật độ vật cản `0.1 / 0.2 / 0.3` và các ca bị chặn kín (`walled_case`).
  - **Exp 2 (`exp2_csp`):** so sánh 3 phương pháp CSP (`bt`, `bt_mrv`, `bt_mrv_fc`) theo họ `tasks` (`4..12`) và `robots` (`2..4`) ở mức ràng buộc `low` / `high`.
- **Base + pin:**
  - **Exp 1+ (`exp1p_energy_search`):** 5 thuật toán trên trạng thái `(ô, pin)`, lưới `10×10 / 20×20 / 50×50`, `1 / 2 / 4` trạm, mức pin `{0.5, 0.75, 1.0, 1.5} × E*` và 4 chế độ cắt tỉa (`none`, `energy_map`, `dominance`, `both`).
  - **Exp 2+ (`exp2p_energy_csp`):** 3 phương pháp CSP có pin theo 4 họ (`tasks`, `robots`, `slots`, `stations`) kèm phân bố chẩn đoán 5 bước.
  - **Exp 3+ (`exp3p_threshold`):** quét ngưỡng `B_max` theo `α ∈ [0.5, 4.0]` (lọc Base-feasible) kèm toàn bộ mốc demo (`no-station-24..30`, `station-x1..x3`).
  - **Exp 4+ (`exp4p_ablation`):** so sánh cấu hình mặc định với 4 biến thể (`refill=on`, `c4_station=off`, `modes=charge_only`, `partial_check=off`) trên cả 3 phương pháp CSP (`b_max_factor = 0.7`, lọc Base-feasible).
  - **Exp 5+ (`exp5p_fleet`):** trả lời 4 câu hỏi thực tiễn của chủ kho: (A) quy mô đội robot × số trạm × dung lượng pin tối thiểu (`min α`); (B) dùng chung 1 trạm cho 2 robot khi tải `N` tăng so với thêm trạm thứ 2 hoặc sạc nhanh `ρ = 2`; (C) quét vị trí đặt 1 trạm trên mọi ô thường khả dụng; (D) chi phí pin và khả thi của 5 thuật toán tìm chặng.

### Lệnh chạy thí nghiệm

```bash
# Chạy toàn bộ 7 thí nghiệm bản đầy đủ -> ghi CSV, PNG và results/README.md vào results/
uv run python -m experiments.run_all

# Chỉ chạy một (hoặc vài) module và tái sử dụng CSV hiện có của các module còn lại cho README:
uv run python -m experiments.run_all --only exp5p_fleet

# Chạy toàn bộ bản nhanh (~5–6 giây) -> ghi vào results/quick/ (đã git-ignore)
uv run python -m experiments.run_all --quick

# Chạy riêng từng module (thêm --quick cho bản nhanh, --seed <n> để đổi seed):
uv run python -m experiments.exp1_search
uv run python -m experiments.exp2_csp
uv run python -m experiments.exp1p_energy_search
uv run python -m experiments.exp2p_energy_csp
uv run python -m experiments.exp3p_threshold
uv run python -m experiments.exp4p_ablation
uv run python -m experiments.exp5p_fleet

# Chuyển 7 file results/exp*_summary.csv thành 7 bảng Markdown trong docs/report/tables/
uv run python -m experiments.make_report_tables
```

**Nơi lưu kết quả:**
- Bản đầy đủ: [`results/`](results/) gồm `exp*_raw.csv`, `exp*_summary.csv`, 21 biểu đồ `exp*_*.png` và tóm tắt [`results/README.md`](results/README.md).
- Bản nhanh (`--quick` hoặc nút **`Chạy bản nhanh`** ngay trong Tab 1 / Tab 2 của Streamlit): `results/quick/` (không commit vào Git).
- Bảng Markdown cho báo cáo: [`docs/report/tables/`](docs/report/tables/) (`exp1_search.md` … `exp5p_fleet.md`).

### Ý nghĩa thực tiễn của phần pin

- **Exp 3+ (ngưỡng dung lượng pin `B_max`):** trên 30 kho 10×10 khả thi ở bản Base (4 task, 2 robot, 3 slot, 1 trạm), lịch **không bao giờ khả thi** khi `α ≤ 1,0` (`0%` ở `B_max ≤ 17` phút), chuyển pha mạnh trong vùng `α ∈ [1,25; 2,25]` (`3,3% → 26,7% → 56,7% → 93,3%`) và đạt **`100%` khả thi từ `α ≥ 2,5`** (`B_max ≥ 43` phút). Đúng quanh ngưỡng chuyển pha (`α = 1,75`), bài toán giải khó nhất (trung vị thời gian `bt_mrv_fc` đạt đỉnh `1,51 ms`, `bt` tới `106,5` lời gọi), cho thấy hệ thống vận hành thực tế cần đặt giới hạn thời gian và phương án dự phòng khi pin sát ngưỡng.
- **Exp 4+ (bật/tắt từng ràng buộc — ablation):** trên 30 kho Base-feasible ở mức pin chặt (`b_max_factor = 0,7`), ràng buộc pin mang qua slot quyết định mạnh nhất đến khả thi: bật `refill = on` (đổi pin hoặc sạc đầy giữa ca) nâng tỷ lệ khả thi từ **`33,3%` lên `100,0%` (+66,7 điểm %)** và đưa trung vị quay lui về `0`. Ngược lại, bỏ chế độ ghé trạm giữa chuyến (`modes = charge_only`, chỉ cho sạc riêng slot) làm mất ngay **30,0 điểm %** (tụt xuống `3,3%`). Ràng buộc dùng chung trạm C4 chỉ tác động nhẹ ở cỡ kho này (`c4_station = off` tăng từ `33,3%` lên `40,0%`, +6,7 điểm %), còn tắt kiểm tra chuỗi pin trên phép gán dở dang (`partial_check = off`) giữ nguyên `33,3%` khả thi nhưng khiến số lần quay lui trung vị của `bt_mrv_fc` vọt từ **`31,5` lên `99,5`** (trung bình tăng `+639,1` quay lui, chậm hơn `1,65×`).
- **Exp 5+ (quyết định đầu tư của chủ kho):**
  - *Quy mô đội robot & pin (Phần A, 6 task / 4 slot):* 1 robot luôn vô nghiệm Base (`100%`). Với 2 robot không trạm cần pin trung vị **`3,25×`** chuyến đi-về TB (`55` phút); thêm 1 trạm giảm yêu cầu pin xuống **`≤ 2,75×`** (`≤ 47,5` phút; `11/20` lần quét là cận trên do timeout 3 s) và thêm 2 trạm xuống **`≤ 2,75×`** (`≤ 46` phút; `18/20` lần quét là cận trên do timeout 3 s); tăng lên 3 robot giảm tiếp xuống **`2,25×`** (0 trạm, `39` phút), **`≤ 2,125×`** (1 trạm, `≤ 36` phút; `11/20` lần quét là cận trên do timeout 3 s) và **`≤ 2,00×`** (2 trạm, `≤ 37` phút; `15/20` lần quét là cận trên do timeout 3 s); còn 4 robot chỉ cần **`≤ 1,75×`** (0 trạm: `12/20` cận trên; 1 trạm: `8/20` cận trên, `≤ 31` phút) và **`≤ 1,625×`** (2 trạm, `≤ 29` phút; `5/20` lần quét là cận trên do timeout 3 s). Với các cấu hình có trạm, mức pin tối thiểu thực sự chỉ có thể thấp hơn cận trên này, nên lợi ích tiết kiệm pin của trạm sạc thực tế chỉ có thể lớn hơn chứ không nhỏ hơn con số báo cáo. *Khuyến nghị:* nếu ngân sách pin hạn chế, thêm robot thứ 3 hoặc bổ sung ít nhất 1 trạm sạc giúp giảm mạnh dung lượng pin cần mua trên mỗi robot.
  - *Dùng chung 1 trạm cho 2 robot (Phần B, 3 slot):* ở pin chặt `α = 1,5`, 1 trạm chỉ giữ được khả thi cao khi tải nhẹ (`85%` ở `N = 2`, mức sử dụng `33%`), rồi giảm xuống `50%` (`N = 3`), `25%` (`N = 4`), `5%` (`N = 5`) và `0%` (`N = 6`); trung bình qua 5 mức tải, **thêm trạm thứ 2 (`43,0%`) hiệu quả hơn tăng tốc sạc `ρ = 2` (`36,0%`)** (so với 1 trạm `33,0%` và 0 trạm `23,0%`). Ở pin rộng hơn `α = 2,5`, 1 trạm đủ tới `N = 4` (`90%`), còn ở tải đầy `N = 6` cả 2 trạm (`45%`) lẫn sạc nhanh `ρ = 2` (`40%`) đều chỉ cải thiện vừa phải vì điểm nghẽn chuyển sang thiếu quỹ thời gian sạc trong slot (`chain_battery` chiếm `30–60%`). *Khuyến nghị:* 1 trạm đủ cho 2 robot khi mức sử dụng slot ≤ 50–67%; khi gần đầy tải và pin chặt nên ưu tiên trạm thứ 2 thay vì chỉ nâng công suất bộ sạc đơn.
  - *Vị trí đặt 1 trạm sạc (Phần C, 10 kho, `α = 1,5`):* không có trạm thì cả `10/10` kho đều vô nghiệm; khi thử mọi ô thường khả dụng, nhóm ô nằm gần hành lang depot–pickup (tứ phân vị độ vòng TB `≤ 4,50` phút) đạt **`31,1%` khả thi** (và nhóm cách depot `≤ 5` phút đạt `25,6%`), trong khi nhóm `5,0–8,5` phút tụt xuống `0,6%` và mọi ô có độ vòng `≥ 9,0` phút khả thi **`0,0%`**. *Khuyến nghị:* luôn đặt trạm sát depot hoặc dọc hành lang chính nối depot tới cụm pickup, tránh đặt ở góc xa.
  - *Thuật toán tìm chặng (Phần D, `α ∈ {1,5..3,0}`):* UCS và A* trùng khớp tuyệt đối (`0` phút dư, `0%` vi phạm bất đẳng thức tam giác, đạt `20% / 65% / 100% / 100%`, trung bình **`71,2%`**). Ngược lại, **BFS** dư TB `14,6` phút (`30%` kho vi phạm tam giác, khả thi tụt còn `27,5%` TB, tối đa `50%` ở `α = 3,0`), **Greedy** dư TB `19,1` phút (`35%` vi phạm, khả thi `16,2%` TB), và **DFS** dư TB **`237,6` phút** khiến khả thi rơi về **`0,0%`** ở mọi mức pin. *Khuyến nghị:* hệ thống lập lịch có pin bắt buộc dùng thuật toán tối ưu chi phí (`A*` hoặc `UCS`) để dựng bảng chặng.
- **Giới hạn diễn giải:** mọi thí nghiệm trên chạy trên lưới `10×10`, tối đa `6` task, mô hình tiêu hao `e = τ`, tốc độ sạc `ρ` cố định trong mỗi lượt chạy, và chưa mô phỏng hàng đợi chi tiết ngoài ràng buộc tối đa 1 robot/trạm/slot. Mọi con số dung lượng pin đều mang ý nghĩa **tương đối (`×` chuyến đi-về trung bình)** để so sánh thiết kế, không phải đơn vị thực tế (kWh hay mét).

---

## Chạy kiểm thử và kiểm tra mã nguồn

```bash
uv run pytest                  # bộ kiểm thử nhanh (< 60 giây; gồm kiểm tra kiến trúc AST, UI AppTest, validator độc lập)
uv run pytest -m slow          # bộ kiểm thử nặng (đối chiếu 320 instance ngẫu nhiên với duyệt vét cạn độc lập)
uv run ruff check .            # kiểm tra lint
uv run ruff format --check .   # kiểm tra định dạng mã nguồn
```

---

## Chạy bằng Docker

Dự án cung cấp sẵn [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) và [`.dockerignore`](.dockerignore) đóng gói một service `app` chạy Streamlit trên cổng `8501` (sử dụng `python:3.12-slim` và `uv`).

```bash
# Dựng image và chạy container ở chế độ nền
docker compose build
docker compose up -d

# Kiểm tra trạng thái sống của Streamlit (kỳ vọng trả về: ok)
curl -fsS http://localhost:8501/_stcore/health

# Mở trình duyệt tại http://localhost:8501
# Dừng và gỡ container sau khi dùng xong
docker compose down
```

---

## Cấu trúc thư mục

```text
.
├── app.py                          Điểm vào Streamlit (sidebar dùng chung + 2 tab)
├── Dockerfile                      Image Python 3.12 + uv chạy giao diện Streamlit
├── docker-compose.yml              Cấu hình 1 service `app` mở cổng 8501:8501
├── .dockerignore                   Loại trừ .git, .venv, cache, docs, legacy, results/quick
├── .python-version                 Cố định dòng Python 3.12
├── pyproject.toml / uv.lock        Khai báo thư viện, cấu hình pytest và ruff
├── .github/workflows/ci.yml        CI tự động (ruff format, ruff check, pytest)
├── warehouse/                      Lõi thuật toán & mô hình (chỉ dùng thư viện chuẩn Python)
│   ├── models.py                   M0: các dataclass dùng chung (đặc tả §14.2)
│   ├── instance_io.py              M0: đọc/ghi/kiểm hợp lệ JSON (đặc tả §14.1)
│   ├── grid.py                     M1: lưới địa hình, τ(c), e(c), thứ tự ô kề
│   ├── search.py                   M1: BFS, DFS, UCS, Greedy, A*, build_leg_table
│   ├── energy.py                   M2: Dijkstra ngược tạo energy map (e_g, e_K)
│   ├── search_energy.py            M2: tìm đường trên trạng thái (ô, pin) có cắt tỉa
│   ├── csp.py                      M3: bộ giải CSP tổng quát (bt, bt_mrv, bt_mrv_fc + global checks)
│   ├── scheduling.py               M4: mô hình CSP Base
│   ├── battery.py                  M5 helper: 5 hoạt động, hàm chuyển F_a, cận trên pin
│   ├── scheduling_energy.py        M5: mô hình CSP Base + pin, BATTERY_OK / ACTIVITY
│   ├── planner.py                  M6: plan_base, plan_energy, chẩn đoán 5 bước, hàm sửa thuần
│   ├── demo.py                     M6/M8: kịch bản demo Base (4 bước) & Base + pin (6 bước)
│   └── generator.py                M7: bộ sinh lưới và instance tất định theo seed
├── ui/                             M8: giao diện Streamlit (state, draw thuần matplotlib, 2 tab, route panel, task editor, validation, timeline, thí nghiệm)
├── experiments/                    M7: 6 script Exp 1..4+, run_all.py, make_report_tables.py
├── data/                           4 file instance JSON chuẩn (assignment, energy, figure2, legacy)
├── results/                        CSV, 17 biểu đồ PNG bản đầy đủ và results/README.md
├── tests/                          24 bộ kiểm thử pytest (gồm brute_force.py, schedule_validator.py, route_panel, ui_helpers)
├── docs/                           Đặc tả, kiến trúc, kiểm kê tiêu chí, khung báo cáo và nhật ký cột mốc
└── legacy/                         Mã nguồn cũ chỉ để đối chiếu (không import)
```

---

## Tài liệu tham khảo

- Đặc tả nhóm & đề bài gốc: [`docs/spec/`](docs/spec/) ([`SPEC-base-pin.md`](docs/spec/SPEC-base-pin.md), [`ASSIGNMENT.md`](docs/spec/ASSIGNMENT.md))
- Tài liệu kiến trúc & hợp đồng: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- Bản đồ mã nguồn (dành cho nhóm ôn tập): [`docs/CODEBASE.md`](docs/CODEBASE.md)
- Bảng đối chiếu tiêu chí hoàn thành & bằng chứng: [`docs/CHECKLIST.md`](docs/CHECKLIST.md)
- Khung báo cáo, mã giả & bảng số liệu: [`docs/report/`](docs/report/) ([`README.md`](docs/report/README.md), [`pseudocode.md`](docs/report/pseudocode.md), [`tables/`](docs/report/tables/))
- Tổng hợp kết quả thí nghiệm: [`results/README.md`](results/README.md)
