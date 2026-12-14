# MSxx — <tên milestone>: mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: <TVx> học sâu phần này; cả nhóm đọc để hiểu luồng.
> Commit: `<hash>` · Tag: `msxx` · Prompt: `docs/antigravity/prompts/MSxx-….md` · Hand-off: `MSxx-handoff.md`

## 1. Tóm tắt

- Milestone này làm được gì (3–5 gạch đầu dòng, mỗi gạch 1 câu).
- Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff check .` | |
| `uv run pytest` | |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đề bài / đặc tả §, checklist §21) | Hiện thực ở đâu (file:hàm) | Bằng chứng (test) |
|---|---|---|
| | | |

## 3. Cây thư mục thay đổi

```text
+ warehouse/…        (mới)
~ tests/conftest.py  (sửa)
```

## 4. Giải thích từng file

### 4.1 `warehouse/<file>.py`

- **Vai trò** trong kiến trúc (lớp nào, ai gọi, gọi ai).
- **Kiểu và hàm public**: chữ ký, input/output, ý tưởng thuật toán, độ phức tạp, liên hệ với
  formulation (trích §).
- **Chi tiết dễ bị hỏi**: quy ước đếm, phá hòa, edge case, vì sao chọn cách này.

## 5. Luồng dữ liệu và một lần chạy tay

Lần theo instance demo từ input tới output, có số liệu cụ thể ở từng bước.

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả / số liệu |
|---|---|---|
| | | |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định / sai khác | Lý do | Ảnh hưởng |
|---|---|---|
| | | |

## 8. Hạn chế và việc để lại cho sau

## 9. Dành cho người phụ trách (<TVx>)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

| Thử | Dự đoán | Lệnh kiểm tra |
|---|---|---|
| | | |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** …
  **Gợi ý:** …

## 10. Cách chạy lại và demo

```bash
uv run pytest tests/test_….py
```
