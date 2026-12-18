# Hướng dẫn chạy dự án với Antigravity

Tài liệu này dành cho người điều phối (bạn). Agent không cần đọc file này; luật cho agent nằm ở
[`AGENTS.md`](../../AGENTS.md), thiết kế ở [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md).

## 1. Ai làm gì

| Vai | Làm gì | Ở đâu |
|---|---|---|
| **Antigravity** | Viết code, chạy test, viết hand-off cho từng milestone | Một conversation mới cho mỗi milestone |
| **Claude Code** | Kiến trúc sư: review sau mỗi milestone, soạn prompt sửa lỗi, khi bạn duyệt thì viết mô tả chi tiết milestone, cập nhật prompt sau | Phiên Claude Code mở tại `AI-warehouse` |
| **Bạn** | Chạy prompt, kiểm tra plan của Antigravity, chuyển kết quả qua lại, duyệt, commit | — |

## 2. Chuẩn bị (làm một lần)

1. Mở Antigravity → *Open Folder* → `/home/Chariskq/Projects/AI-warehouse`.
   Phải mở **đúng thư mục này**: nó có repo git riêng. Thư mục home `/home/Chariskq` cũng đang là
   một repo git, nếu mở ở đó agent có thể chạy git trên cả thư mục home.
2. Chọn *Trust* workspace khi được hỏi.
3. Kiểm tra agent đã nạp luật: mở Agent và gửi
   `Summarize the hard rules R1–R13 in AGENTS.md, one line each.`
   Nếu nó không nêu được R1–R13, nghĩa là phiên bản Antigravity của bạn không tự nạp `AGENTS.md`. Các
   prompt đều đã mở đầu bằng yêu cầu đọc `AGENTS.md` nên vẫn chạy được, nhưng hãy báo Claude biết.
4. Cài đặt gợi ý cho Agent:
   - Chế độ **Planning** cho mọi milestone; chọn model mạnh nhất đang có.
   - Lệnh terminal: cho tự chạy `uv …`, `uv run pytest …`, `uv run ruff …`, `uv run python -m experiments…`;
     các lệnh khác phải hỏi bạn trước.
   - **Không bao giờ** cho phép `git commit`, `git push`, `git reset`, `rm -rf`.
5. Không dùng `.agents/workflows`: Antigravity đã bỏ cơ chế này, nên prompt chỉ là file markdown
   thường và gọi bằng `@file`.

## 3. Vòng làm việc của một milestone

```text
 ┌──────────── Antigravity ────────────┐      ┌──────────── Claude Code ────────────┐
 │ 1. Execute @…/prompts/MSxx-….md      │      │                                     │
 │ 2. Lập plan → BẠN kiểm tra danh sách │      │                                     │
 │    file, rồi cho chạy                │      │                                     │
 │ 3. Code + test + DoD                 │      │                                     │
 │ 4. Viết docs/milestones/MSxx-handoff │ ───▶ │ 5. "review MSxx" → PASS hoặc FIX    │
 │    rồi DỪNG                          │      │    (FIX kèm prompt sửa lỗi)         │
 │ 6. (nếu FIX) gửi prompt sửa vào      │ ◀─── │                                     │
 │    CÙNG conversation → quay lại 4    │      │                                     │
 └──────────────────────────────────────┘      │ 7. Bạn duyệt: "duyệt MSxx" → Claude  │
                                               │    viết mô tả chi tiết + cập nhật    │
                                               │    CODEBASE.md + hỏi commit/tag      │
                                               └─────────────────────────────────────┘
```

Câu mẫu:
- Gửi Antigravity (conversation mới): `Execute @docs/antigravity/prompts/MS03-base-scheduling-planner.md`
- Gửi Claude: `review MS03`. Nếu cần sửa, Claude lưu prompt sửa lỗi (theo mẫu
  [`FIX_PROMPT_TEMPLATE.md`](FIX_PROMPT_TEMPLATE.md)) thành `docs/antigravity/fixes/MS03-fix-1.md`.
  Bạn gửi `Execute @docs/antigravity/fixes/MS03-fix-1.md` vào **cùng** conversation đã làm MS03.
- Khi bạn đồng ý: gửi Claude `duyệt MS03`. Claude sẽ viết `docs/milestones/MS03-<slug>.md` (tiếng
  Việt, giải thích từng file và hàm, cách demo, câu hỏi có thể bị hỏi) rồi hỏi có commit không.

Khi kiểm tra plan của Antigravity ở bước 2, hãy xem:
- Plan có liệt kê file nằm ngoài mục §3 của prompt không. Nếu có, yêu cầu giải thích hoặc bỏ.
- Plan có định sửa file của kiến trúc sư (luật R10) không. Nếu có, từ chối.
- Plan có định thêm thư viện mới không. Nếu có, hỏi Claude trước.

## 4. Danh sách milestone

| MS | Prompt | Nội dung | Tiền đề | Kiểm tra nhanh sau khi xong | TV học chính |
|---|---|---|---|---|---|
| 00 | [MS00](prompts/MS00-bootstrap-models-io.md) | Khung dự án, models, đọc/ghi JSON, 4 file dữ liệu | repo trống | `uv run pytest` | TV4 |
| 01 | [MS01](prompts/MS01-grid-search-legs.md) | Lưới, 5 thuật toán, bảng chặng | ms00 | BFS 4 bước/12′, A* 8/8′ | TV1 |
| 02 | [MS02](prompts/MS02-csp-solver.md) | Bộ giải CSP + global checks | ms01 | số calls/backtracks tính tay | TV2 |
| 03 | [MS03](prompts/MS03-base-scheduling-planner.md) | CSP Base, plan_base, 4 bước demo | ms02 | Slot 1 = 15 → vô nghiệm | TV2, TV4 |
| 04 | [MS04](prompts/MS04-ui-tab-base.md) | Streamlit tab 1 | ms03 | `uv run streamlit run app.py` | TV5 |
| 05 | [MS05](prompts/MS05-generator-exp1-exp2.md) | Sinh instance, Exp 1, Exp 2 → **đóng băng Base** | ms04 | quick run 2 lần ra cùng số | TV4, TV1, TV2 |
| 06 | [MS06](prompts/MS06-energy-maps-battery-model.md) | Energy map, mô hình pin F_a | base-freeze | sạc K: 10→8→16→14 | TV1, TV3 |
| 07 | [MS07](prompts/MS07-energy-search.md) | Tìm đường trên (ô, pin) | ms06 | depot, pin 5 → A: 19′, sạc 7 | TV1 |
| 08 | [MS08](prompts/MS08-energy-csp-brute-force.md) | CSP có pin + duyệt vét cạn ≥ 300 instance | ms07 | `uv run pytest -m slow` | TV3, TV2 |
| 09 | [MS09](prompts/MS09-plan-energy-diagnosis.md) | plan_energy, chẩn đoán 5 bước, validator | ms08 | 7 tình huống đúng | TV4, TV3 |
| 10 | [MS10](prompts/MS10-ui-tab-energy.md) | Streamlit tab 2 | ms09 | chạy đủ 6 bước trên UI | TV5 |
| 11 | [MS11](prompts/MS11-energy-experiments.md) | Exp 1+ … 4+ | ms10 | `uv run python -m experiments.run_all --quick` | TV1–TV4 |
| 12 | [MS12](prompts/MS12-packaging-delivery.md) | Docker, README, CHECKLIST, khung báo cáo | ms11 | `docker compose up` | TV5, TV4 |
| 13 | [MS13](prompts/MS13-optional-mac-ac3.md) | (tùy chọn) MAC/AC-3 | ms12 | — | TV2 |
| 14 | [MS14](prompts/MS14-ui-route-panel-editing.md) | Bảng so sánh 5 thuật toán tìm đường (trên kho hiện tại hoặc kho ngẫu nhiên từ bộ sinh Exp 1), sửa task, Kiểm tra lịch, dời trạm | ms12 | seed 100100 cho BFS 5 bước, 44 node | TV1, TV5 |
| 15 | [MS15](prompts/MS15-web-interactive-demo.md) | Trang web HTML/JS chạy chính code Python bằng Pyodide: vẽ kho bằng chuột, animation robot và thuật toán, giải thích, hỏi đáp bảo vệ. **Làm 2 phase** (xem dưới bảng) | ms14 | depot → A: BFS mở 11 ô, A* mở 14 ô | TV5, TV1 |
| 16 | [MS16](prompts/MS16-energy-all-algorithms-web.md) | Base + pin chạy thật cả 5 thuật toán (bỏ tự chuyển A*), cảnh báo chặng không tối ưu, bảng "thuật toán nào dùng được với pin", so sánh 5 thuật toán vẽ trên lưới, test riêng BFS/DFS | ms15 | tab 2 chọn BFS: vô nghiệm, A 24′ so với 16′ tối ưu | TV4, TV5, TV1 |
| 17 | [MS17](prompts/MS17-exp5p-fleet-sizing.md) | Exp 5+: số robot × số trạm × dung lượng pin; 1 trạm cho 2 robot; vị trí trạm; ảnh hưởng thuật toán tìm đường; ý nghĩa thực tiễn | ms16 | quick run 2 lần ra cùng số, 0 timeout | TV4, TV3 |

**Riêng MS15 làm 2 phase trong cùng một conversation Antigravity:**
1. Gửi `Execute @docs/antigravity/prompts/MS15-web-interactive-demo.md`. Antigravity làm Phase 1 rồi dừng.
2. Gửi Claude "review MS15" (Phase 1).
3. Khi Claude PASS, gửi Antigravity `Continue with Phase 2 of @docs/antigravity/prompts/MS15-web-interactive-demo.md`.
4. Gửi Claude "review MS15" lần nữa, rồi duyệt như thường.

Lịch gợi ý (đặc tả §17):
- Tuần 1: MS00–MS05 và đóng băng Base.
- Tuần 2: MS06–MS10.
- Tuần 3: MS11–MS12, sau đó báo cáo, slide, video; MS14 (giao diện) rồi MS13 nếu còn thời gian.
- Tuần 4: MS16 rồi MS17 (mỗi milestone một conversation mới, review như thường).

## 5. Khi Antigravity hỏi lại hoặc bị kẹt

- Chép nguyên câu hỏi sang Claude. Claude trả lời và, nếu cần, sửa `ARCHITECTURE.md` hoặc prompt,
  rồi bạn dán câu trả lời lại cho Antigravity.
- Nếu Antigravity muốn đổi hợp đồng §14 hoặc đổi tên hàm: chỉ đổi khi Claude đồng ý. Sau đó báo nhóm
  theo quy tắc §14 của đặc tả.
- Nếu test chậm hoặc thí nghiệm chạy quá lâu: Claude quyết định giảm kích thước, theo thứ tự cắt ở mục 7.

## 6. Commit và tag sau khi duyệt

Nên để Claude làm, hoặc tự chạy:

```bash
git status
```

```bash
git add -A && git commit -m "MS03: Base scheduling CSP, plan_base, demo steps"
```

```bash
git tag ms03
```

Sau MS05 thêm tag `base-freeze`. Chưa có remote; khi muốn đưa lên GitHub, hãy báo Claude để thêm
remote.

## 7. Thứ tự cắt bớt khi trễ (đặc tả §17)

Cắt theo thứ tự sau, cắt mục trên trước:
1. MS13 (MAC/AC-3).
2. Phần F của MS15 (xem thí nghiệm trên web), rồi phần E (giải thích, hỏi đáp), rồi phần D (animation).
3. Exp 1+ chỉ giữ UCS và A*.
4. Exp 4+ chỉ giữ 2 cặp bật/tắt (refill, kiểm tra trên phép gán dở dang).
5. Lớp energy map trên bản đồ tab 2.

**Không cắt:** toàn bộ Base, M5, demo 6 bước, Exp 2+, Exp 3+.
