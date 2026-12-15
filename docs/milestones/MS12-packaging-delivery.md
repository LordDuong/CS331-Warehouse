# MS12 — Đóng gói, kết quả cuối, checklist, khung báo cáo: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên các file thật (không chép lại prompt).
> Đối tượng đọc: TV5 (đóng gói, video, ghép báo cáo), TV4 (bảng số liệu); cả nhóm đọc trước khi nộp bài.
> Commit: tag `ms12` · Prompt:
> [`MS12-packaging-delivery.md`](../antigravity/prompts/MS12-packaging-delivery.md) ·
> Hand-off: [`MS12-handoff.md`](MS12-handoff.md)

## 1. Tóm tắt

- Đóng gói container: `Dockerfile`, `docker-compose.yml`, `.dockerignore`. Máy không có Docker, nên kiến
  trúc sư build và chạy image bằng podman: chạy được (mục 6).
- `README.md` viết lại đầy đủ bằng tiếng Việt: cài đặt, chạy app, hướng dẫn từng nút của hai kịch bản
  demo, thí nghiệm, test, Docker, cây thư mục.
- Chạy lại cả 6 thí nghiệm bản đầy đủ (7,6 phút). Kết quả trùng bản MS11 trừ cột thời gian.
- `experiments/make_report_tables.py` biến 6 file tóm tắt CSV thành 6 bảng Markdown trong
  `docs/report/tables/`.
- `docs/CHECKLIST.md` đối chiếu 27 yêu cầu với bằng chứng: 22 ✅, 5 ⚠️, 0 ❌. Mọi ⚠️ là việc của nhóm.
- `docs/report/`: khung báo cáo theo §16.3 (có người phụ trách, nguồn, bảng, hình) và mã giả khớp code.
- CI dùng phiên bản mới nhất của `actions/checkout` (`v7`) và `setup-uv` (`v10.4.2`).
- Không sửa code trong `warehouse/`, `ui/`, `app.py`, `tests/`. Không có vòng sửa.

Trạng thái kiểm tra bắt buộc:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 58 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 414 passed, 3 deselected (khoảng 52 giây) |
| `uv run pytest -m slow` | 3 passed |
| `uv run streamlit run app.py --server.headless true` | `/_stcore/health` trả `ok` |
| build và chạy container (podman) | build được, health `ok`, app chạy đủ 2 tab |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu | Hiện thực ở đâu | Bằng chứng |
|---|---|---|
| Đề: nộp mã nguồn, dữ liệu tái lập được, báo cáo, demo | toàn repo; `docs/report/`; `README.md` | `docs/CHECKLIST.md` mục 3 |
| §16.3: dàn ý báo cáo | `docs/report/README.md` | 7 mục, mỗi mục có người phụ trách (§19), nội dung cần viết, bảng và hình |
| §16.3: mã giả | `docs/report/pseudocode.md` | kiến trúc sư so với code (mục 6) |
| §16.2: bảng kết quả theo khuôn của đề | `experiments/make_report_tables.py` → `docs/report/tables/` | 6 bảng, sinh lại ra giống hệt |
| §21: README, Docker | `README.md`, `Dockerfile`, `docker-compose.yml` | container chạy được (mục 6) |
| §21: hai checklist | `docs/CHECKLIST.md` | 27 dòng, mỗi dòng có bằng chứng |

## 3. Cây thư mục thay đổi

```text
+ Dockerfile, docker-compose.yml, .dockerignore
~ .github/workflows/ci.yml          checkout@v7, setup-uv@v10.4.2
~ README.md                          viết lại đầy đủ
+ experiments/make_report_tables.py
~ results/*                          chạy lại bản đầy đủ
+ docs/CHECKLIST.md
+ docs/report/README.md, docs/report/pseudocode.md, docs/report/tables/*.md (6 bảng)
+ docs/milestones/MS12-handoff.md
```

Kiến trúc sư thêm file này, ghi kết quả build container vào `docs/CHECKLIST.md` và cập nhật
`docs/CODEBASE.md`.

## 4. Giải thích từng file

### 4.1 Container

```text
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /uvx /bin/
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev        ← cài thư viện trước, để lớp này được cache
COPY . .                              ← sửa code chỉ build lại từ đây
EXPOSE 8501
CMD uv run --no-dev streamlit run app.py --server.address=0.0.0.0 --server.port=8501 --server.headless=true
```

- **Copy file thư viện trước, code sau:** sửa code thì không phải cài lại thư viện.
- **`--frozen`:** cài đúng phiên bản ghi trong `uv.lock`, giống máy phát triển.
- **`--no-dev`:** bỏ pytest, ruff khỏi image.
- **`.dockerignore`** loại `.git`, `.venv`, các thư mục cache, `results/quick`, `legacy`, `docs`,
  `.claude`, `.github`. `data/` và `results/` vẫn được copy, nên mục thí nghiệm trong app có số.
- **`docker-compose.yml`:** một service `app`, mở cổng `8501:8501`.

### 4.2 `README.md`

Các mục: giới thiệu Base và Base + pin; yêu cầu; cài bằng `uv` hoặc `pip`; chạy app và giải thích thanh
bên; hai bảng "bấm nút nào, thấy gì" cho tab 1 (4 bước) và tab 2 (7 tình huống); thí nghiệm (từng module,
`run_all`, bản nhanh và bản đầy đủ, kết quả nằm đâu); test; Docker; cây thư mục; link tài liệu.

### 4.3 `experiments/make_report_tables.py`

- `uv run python -m experiments.make_report_tables` đọc `results/exp*_summary.csv`, kèm file thô nếu có
  (để lấy số kiểm tra chéo và mốc demo).
- Ghi 6 file vào `docs/report/tables/`. Mỗi file có: nguồn dữ liệu, lệnh tái lập, link biểu đồ, dòng kiểm
  tra chéo, và bảng theo khuôn của đề.
- Mỗi thí nghiệm có một hàm `format_exp…_table(summary_df, raw_df)`; `build_all_tables` gọi cả 6.
- Chạy lại cho ra file giống hệt (không ghi thời điểm chạy vào file).

### 4.4 `docs/CHECKLIST.md`

| Nhóm | Số mục | ✅ | ⚠️ |
|---|---:|---:|---:|
| Checklist Base (§21) | 6 | 5 | 1 (B6: viết phần phân tích của báo cáo) |
| Checklist Base + pin (§21) | 11 | 9 | 2 (P10: video demo 2 phút; P11: mỗi người giảng lại module của mình) |
| Kiểm thử nghiệm thu và sản phẩm nộp (đề) | 10 | 8 | 2 (D3: báo cáo hoàn chỉnh; D4: demo và thuyết trình) |

Mỗi dòng ghi tên test cụ thể (`tests/…::test_…`), lệnh, hoặc file kết quả. Mục 4 của CHECKLIST là nhật
ký các lệnh đã chạy để điền cột trạng thái.

### 4.5 `docs/report/`

- `README.md`: dàn ý 7 mục của §16.3 (Giới thiệu, Mô hình hoá, Phương pháp, Thiết kế thí nghiệm, Kết quả,
  Thảo luận, Kết luận). Mỗi mục ghi người phụ trách theo §19, các ý cần viết kèm số mục đặc tả, bảng và
  hình nên đưa vào. **Không có văn xuôi phân tích**: phần đó nhóm phải tự viết.
- `pseudocode.md`: mã giả cho 5 thuật toán tìm đường, BT / MRV / FC, Dijkstra ngược và tìm đường trên
  (ô, pin), hàm chuyển pin, `ACTIVITY`, `BATTERY_OK`, và chẩn đoán 5 bước. Mỗi khối ghi file nguồn và mục
  đặc tả tương ứng.
- `tables/`: 6 bảng của mục 4.3.

## 5. Luồng tạo sản phẩm nộp

```text
uv run python -m experiments.run_all           → results/*.csv, *.png, results/README.md
uv run python -m experiments.make_report_tables → docs/report/tables/*.md
docs/report/README.md (dàn ý) + pseudocode.md + tables/ + results/*.png → nhóm viết báo cáo
docker compose up / uv run streamlit run app.py → demo
docs/CHECKLIST.md → đối chiếu lần cuối trước khi nộp
```

## 6. Bằng chứng kiểm thử

**Kiến trúc sư kiểm:**

| Việc | Kết quả |
|---|---|
| So `results/` mới với bản commit ở MS11 | 12 file CSV trùng mọi cột trừ thời gian; chỉ 8 lượt hết giờ có số lời gọi khác (phụ thuộc tốc độ máy) |
| Tra phiên bản Action trên GitHub | `actions/checkout@v7` là bản mới nhất. `setup-uv` không còn nhãn chung `v10` (chỉ có tới `v7`), nên ghim `v10.4.2` là đúng |
| Kiểm mọi tên test dẫn trong `CHECKLIST.md`, `README.md`, `docs/report/` | tất cả có thật |
| Đối chiếu CHECKLIST với §21 và đề | phủ đủ 6 + 11 mục §21 cùng các mục nghiệm thu và sản phẩm nộp |
| So README với app | tên nút, lịch mẫu bước 2 và 4a, chẩn đoán từng bước đúng (một chi tiết nhỏ ở mục 8) |
| So mã giả với code | BFS (đánh dấu khi đẩy vào hàng đợi), `ACTIVITY` (quy tắc sửa lỗi v1), `BATTERY_OK`, chẩn đoán (bỏ bước 4 khi không có trạm) đều khớp |
| `make_report_tables` chạy lại | 6 file giống hệt |
| **Build container bằng podman 6.2.1** | build thành công sau 31 giây, image 1,19 GB |
| Chạy container, cổng máy 8502 → 8501 | health `ok` qua `127.0.0.1` và địa chỉ LAN; bên trong container cũng `ok` |
| Mở app trong container bằng trình duyệt | đủ 2 tab, mục thí nghiệm có số; bấm bước 6a ra "Vô nghiệm, bước 4, thiếu trạm sạc ✓" |

**Podman và `localhost`:** gọi `localhost` qua IPv6 (`::1`) bị ngắt kết nối. Streamlit chỉ nghe IPv4
(`0.0.0.0`), còn podman chạy không cần root chuyển cả kết nối IPv6 vào container. Docker không gặp chuyện
này. Chạy bằng podman thì mở `http://127.0.0.1:8501`.

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| `setup-uv@v10.4.2` thay vì `@v10` | từ v8, `setup-uv` không còn nhãn chung theo số phiên bản chính | phải tự nâng phiên bản sau này |
| `.python-version` không đổi | đã có `3.12` từ MS00 | — |
| `.dockerignore` loại `docs/` | app không cần tài liệu khi chạy | image nhỏ hơn; xem báo cáo thì đọc trong repo |
| Không viết văn xuôi báo cáo | prompt cấm: phần phân tích là việc của nhóm | `docs/report/README.md` chỉ là dàn ý |

Không có sai khác nào với prompt.

## 8. Hạn chế và việc nhóm còn phải làm

**Việc của nhóm trước khi nộp** (5 dấu ⚠️ trong CHECKLIST):
1. Viết phần phân tích và hoàn chỉnh báo cáo (B6, D3). Số liệu chính có sẵn trong bản mô tả MS05 và
   MS11, mục "Kết quả".
2. Quay video demo 2 phút (P10, TV5). Có thể theo kịch bản ở mục 10.
3. Mỗi thành viên ôn module của mình (P11). Mục 9 của mỗi bản mô tả milestone có bài tập và câu hỏi.
4. Demo và thuyết trình trực tiếp (D4).

**Chi tiết nhỏ trong README:**
- Mẹo BFS ở tab 1 ghi chuyến đi-về của A và D là "24′ (12 + 12)". Thực ra D là 16 + 8; tổng 24 vẫn đúng.
- Phần Docker chưa có lưu ý cho người dùng Windows (cài Docker Desktop, bật WSL 2) và cho người dùng
  podman (dùng `127.0.0.1`).

Nhóm có thể sửa hai điểm này trực tiếp trong README.

**Kích thước:** image khoảng 1,2 GB, phần lớn là pandas, matplotlib và streamlit.

## 9. Dành cho người phụ trách (TV5, TV4)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

1. Chạy lại bảng báo cáo. Đoán trước: `git status` có báo thay đổi trong `docs/report/tables/` không?

   ```bash
   uv run python -m experiments.make_report_tables
   ```

   ```bash
   git status --short docs/report/tables
   ```

2. Chạy một bằng chứng trong CHECKLIST, ví dụ mục P7 (7 tình huống demo × 3 phương pháp, cùng 5 mốc).

   ```bash
   uv run pytest tests/test_demo_energy.py -q
   ```

3. Kiểm app sống (mở một terminal khác chạy `uv run streamlit run app.py` trước):

   ```text
   curl -fsS http://127.0.0.1:8501/_stcore/health
   ```

4. Chạy bằng container. Docker:

   ```text
   docker compose build
   docker compose up -d
   curl -fsS http://localhost:8501/_stcore/health
   docker compose down
   ```

   Podman (Fedora, không cài Docker):

   ```text
   podman build -t ai-warehouse .
   podman run -d --name ai-warehouse -p 8501:8501 ai-warehouse
   curl -fsS http://127.0.0.1:8501/_stcore/health
   podman stop ai-warehouse && podman rm ai-warehouse
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | Trước khi commit MS12: thư mục hiện là "chưa theo dõi" (`??`). Sau khi commit: không có thay đổi nào | bảng chỉ phụ thuộc file CSV; không ghi thời điểm chạy |
| 2 | 28 dấu chấm, tức 28 test qua (cấu hình của repo đã bật `-q`, nên thêm `-q` thì pytest không in dòng tổng kết) | 21 ca (7 bước × 3 phương pháp) + 5 mốc + 2 test khác |
| 3 | `ok` | endpoint kiểm sống của Streamlit |
| 4 | build lần đầu mất khoảng 30 giây trên mạng tốt (tải image Python và thư viện), health `ok` | lần sau nhanh hơn nhờ cache lớp thư viện (mục 4.1) |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Làm sao chạy lại đúng kết quả trong báo cáo?
  **Gợi ý:** `uv run python -m experiments.run_all` với seed mặc định 0, khoảng 7,6 phút. Mỗi dòng CSV có
  cột `seed`; công thức seed ghi ở đầu mỗi module. Chạy lại ra cùng số, trừ cột thời gian và vài lượt hết
  giờ.
- **Hỏi:** Docker để làm gì?
  **Gợi ý:** Người khác chạy app chỉ với một lệnh, không cần cài Python hay thư viện; môi trường giống hệt
  máy nhóm vì cài đúng phiên bản trong `uv.lock`.
- **Hỏi:** Làm sao biết đã đủ yêu cầu của đề?
  **Gợi ý:** `docs/CHECKLIST.md`: mỗi yêu cầu của §21 và của đề có một dòng, kèm tên test hoặc lệnh chứng
  minh. Mọi test chạy được bằng `uv run pytest`.
- **Hỏi:** Mã giả trong báo cáo có khớp code không?
  **Gợi ý:** Có. Mỗi khối ghi file nguồn tương ứng, và kiến trúc sư đã so các phần dễ sai nhất (quy tắc
  `ACTIVITY` sửa lỗi v1, chẩn đoán 5 bước).

## 10. Cách chạy lại và demo

```bash
uv run streamlit run app.py
```

Kịch bản video 2 phút gợi ý (TV5):
1. (20 giây) Tab 1, bấm bước 1–2: bản đồ, bảng đi-về 16/12/8/16, lịch khả thi.
2. (20 giây) Bước 3 (Slot 1 = 15): vô nghiệm, chẩn đoán nêu A và D.
3. (40 giây) Tab 2, bấm bước 2: Gantt có đoạn sạc, biểu đồ pin 10 → 16 → 14. Bước 4 (tắt K): chẩn đoán
   bước 5. Bước 6a rồi 6b: thiếu trạm, bật L thì khả thi.
4. (20 giây) Form "Tìm đường có pin" với pin 5: tới được nhờ sạc 7 phút.
5. (20 giây) Mục thí nghiệm: biểu đồ Exp 3+ (ngưỡng pin) và Exp 4+ (refill nâng 33,3% lên 100%).
