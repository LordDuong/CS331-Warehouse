# MS04 — Giao diện Streamlit, tab 1 "Base — đề bài": mô tả chi tiết

> Kiến trúc sư (Claude) viết sau khi milestone được duyệt, dựa trên code thật (không chép lại prompt).
> Đối tượng đọc: TV5 học sâu phần này; cả nhóm đọc để biết cách demo tab 1.
> Commit: tag `ms04` · Prompt: [`MS04-ui-tab-base.md`](../antigravity/prompts/MS04-ui-tab-base.md) ·
> Hand-off: [`MS04-handoff.md`](MS04-handoff.md)

## 1. Tóm tắt

- `app.py` mở một trang Streamlit gồm thanh bên dùng chung và hai tab. Thanh bên có ba lựa chọn:
  thuật toán tìm đường, phương pháp CSP, giới hạn thời gian.
- `ui/tab_base.py` là tab 1. Tab có:
  - 5 nút cho kịch bản demo của đề và nút khôi phục mặc định;
  - khung chỉnh dữ liệu (độ dài slot, slot sẵn sàng của robot, đổi kệ, tải JSON xuống và lên);
  - kết quả có nhãn trạng thái, câu chẩn đoán và số liệu;
  - bản đồ lộ trình, bảng đi-về, thời gian biểu robot × slot và biểu đồ Gantt.
- `ui/draw.py` vẽ bản đồ và Gantt bằng matplotlib thuần, không dính tới Streamlit, nên test được
  mà không cần trình duyệt.
- Tab 2 tạm là một dòng thông báo; MS10 sẽ làm.
- 9 test mới, tổng cộng 213 test. Kiến trúc sư còn chạy app thật trong trình duyệt, bấm qua mọi bước
  demo và chụp màn hình (mục 5).

Trạng thái Definition of Done:

| Lệnh | Kết quả |
|---|---|
| `uv run ruff format --check .` | 30 files already formatted |
| `uv run ruff check .` | All checks passed! |
| `uv run pytest` | 213 passed (khoảng 7,6 giây; 4 test giao diện chiếm phần lớn) |
| `uv run streamlit run app.py` | chạy được; đủ 4 bước demo (mục 5, 6) |

## 2. Ánh xạ tới đề bài và đặc tả

| Yêu cầu (đề bài / đặc tả §, checklist §21) | Hiện thực ở đâu (file:hàm) | Bằng chứng |
|---|---|---|
| §15: một trang, `streamlit run app.py`, thanh bên chung (thuật toán, phương pháp CSP, giới hạn thời gian) | `app.py:main`, `ui/state.py:sidebar` | `test_app_loads_with_demo_solved_tables_and_tab2_placeholder` |
| §15 tab 1: instance demo tự nạp; bản đồ có đường đi từng task; bảng round trip (đi, về, tổng, slot khả thi); Gantt; trạng thái | `ui/tab_base.py:render` | test giao diện + ảnh chụp mục 5 |
| Đề "Live demonstration sequence" và §15: kịch bản 4 bước | các nút `base_step_*` dùng `warehouse.demo.BASE_STEPS` | `test_demo_steps_1_through_3_and_reset`, `test_demo_steps_4a_and_4b_behave_as_expected` |
| Đề bước 3: Slot 1 = 15 phút phải báo vô nghiệm | nút `base_step_base-3` | ảnh `MS04-step3-result.jpg` |
| Đề bước 4: sửa vật cản hoặc lịch sẵn sàng của robot rồi tính lại | khung "Chỉnh dữ liệu", nút 4a và 4b | `test_sidebar_warnings_and_manual_edits_preserve_validity` |
| Đề "Worked demonstration": thời gian biểu dạng bảng robot × slot | `_build_timetable_df` | ảnh `MS04-default.jpg` |
| Đề Figure 2: ô cấm màu xám, ô chậm màu hổ phách | `ui/draw.py:draw_map` | `test_draw_map_demo_solved_and_renders_png` |
| C12: cảnh báo khi chọn thuật toán không tối ưu thời gian | `sidebar` | ảnh `MS04-bfs-warning.jpg` |
| ARCHITECTURE §9: `Context`; instance lưu trong `st.session_state`; cache theo `instance_io.dumps`; `draw.py` thuần matplotlib; sửa qua `with_*`; `InstanceError` hiện bằng `st.error` | `ui/state.py`, `ui/tab_base.py`, `ui/draw.py` | `test_ui_draw_does_not_import_streamlit` |
| Checklist §21: tab 1 chạy đủ 4 bước, kể cả Slot 1 = 15 báo vô nghiệm | tab 1 | test giao diện + mục 6 |

## 3. Cây thư mục thay đổi

```text
+ app.py                      điểm vào Streamlit
+ ui/__init__.py
+ ui/state.py                 thanh bên, Context, trạng thái phiên, cache
+ ui/draw.py                  vẽ bản đồ và Gantt (matplotlib thuần)
+ ui/tab_base.py              tab 1 "Base — đề bài"
+ ui/tab_energy.py            tab 2 tạm (MS10 làm tiếp)
+ .streamlit/config.toml      giao diện sáng, tắt thu thập số liệu sử dụng
+ tests/test_draw.py          5 test
+ tests/test_ui_smoke.py      4 test (AppTest)
~ README.md                   mục "Chạy giao diện"
+ docs/milestones/MS04-handoff.md
```

Kiến trúc sư thêm:
- `.claude/launch.json`: cấu hình để chạy app trong trình duyệt tích hợp khi review;
- ảnh chụp màn hình trong `docs/milestones/img/`;
- file này; và sửa `docs/CODEBASE.md` cùng prompt MS10.

## 4. Giải thích từng file

### 4.1 Cách Streamlit chạy (đọc trước khi đọc code)

- Mỗi lần người dùng bấm nút hay đổi một ô nhập, Streamlit **chạy lại toàn bộ `app.py` từ đầu tới
  cuối**. Không có vòng lặp sự kiện như ứng dụng desktop.
- Dữ liệu cần giữ qua các lần chạy lại thì cất trong `st.session_state` (một dict theo phiên trình
  duyệt). Instance hiện tại của tab 1 nằm ở khoá `"base_instance"`.
- Widget có `key` thì giá trị của nó cũng nằm trong `st.session_state[key]`.
- Hàm `on_click` của nút (callback) chạy **trước** lần chạy lại. Code đổi instance đặt ở callback, nên
  lần chạy lại nhìn thấy ngay instance mới.
- `@st.cache_data` ghi nhớ kết quả của một hàm theo giá trị các tham số. Bấm lại cùng một bước demo
  thì không phải giải lại.

### 4.2 `app.py` và `ui/state.py`

- `app.py` (26 dòng): `st.set_page_config(page_title="Smart Warehouse", layout="wide")`, tiêu đề, gọi
  `sidebar()` lấy `Context`, rồi tạo hai tab "Base — đề bài" và "Base + pin".
- `ui/state.py`:

| Tên | Dòng | Làm gì |
|---|---|---|
| `ALGO_LABELS`, `METHOD_LABELS` | 14, 22 | mã nội bộ → nhãn hiển thị (`"astar"` → "A*", `"bt_mrv_fc"` → "Backtracking + MRV + FC") |
| `NON_OPTIMAL_ALGOS` | 28 | `{"bfs", "dfs", "greedy"}`: chọn những thuật toán này thì hiện cảnh báo |
| `Context` | 32 | dataclass frozen `(algo, method, time_limit_s)` truyền xuống các tab |
| `sidebar()` | 40 | ba widget với key `sidebar_algo` (mặc định A*), `sidebar_method` (mặc định MRV + FC), `sidebar_time_limit` (1–60 giây, mặc định 10) |
| `get_instance`, `set_instance`, `reset_instance` | 82, 90, 95 | đọc, ghi, khôi phục instance trong `st.session_state` |
| `cached_plan_base(instance_json, algo, method, time_limit_s)` | 102 | `@st.cache_data`; dựng lại instance từ chuỗi JSON rồi gọi `plan_base` |

**Vì sao cache theo chuỗi JSON?** `Instance` chứa dict (`terrain`, `cost`) nên Streamlit khó băm nó
ổn định. `instance_io.dumps` (MS00) cho một chuỗi chuẩn: hai instance bằng nhau luôn cho cùng chuỗi.
Dùng chuỗi làm khoá cache thì cùng dữ liệu cho cùng kết quả mà không phải giải lại.

### 4.3 `ui/draw.py`

Hai hàm công khai, cả hai trả về `matplotlib.figure.Figure` và không gọi `plt.show()`. File không
import streamlit (test kiểm bằng AST). Hình được tạo bằng `Figure(...)` và `FigureCanvasAgg`, không qua
`pyplot`, nên không dính trạng thái toàn cục của pyplot khi nhiều phiên Streamlit chạy song song.

**`draw_map(instance, routes=None, *, highlight=(), title=None)`** (dòng 40):

| Lớp vẽ | Cách vẽ |
|---|---|
| Nền ô | kệ xám đá (`#475569`); ô chậm vàng hổ phách (`#F6C873`) có số phút (5); ô thường trắng; ô depot xanh nhạt; ô lấy hàng xanh lá nhạt; trạm tím (đang bật) hoặc xám (tắt) |
| Lộ trình | `routes` là dict `{nhãn: dãy ô}`; mỗi lộ trình một đường gấp khúc qua tâm ô, lệch nhẹ để các đường không chồng khít lên nhau; màu theo thứ tự trong dict |
| Ô nhấn mạnh | `highlight`: viền đỏ nét đứt (ô vừa bị sửa) |
| Nhãn | "0 / Depot", id task ở ô lấy hàng, id trạm (thêm "(tắt)" nếu trạm tắt) |
| Trục | hàng 0 ở trên cùng; số hàng và số cột trên trục; chú thích lộ trình đặt dưới hình |

**`draw_gantt(instance, plan)`** (dòng 287):
- trục ngang là phút, từ 0 tới tổng độ dài các slot; vạch đứt ở ranh giới slot, nhãn "Slot j (L phút)";
- mỗi robot một làn; mỗi dòng làm task là một thanh từ `start` tới `end` với nhãn "A (16′)";
- dòng nghỉ không vẽ;
- kế hoạch vô nghiệm hoặc hết giờ thì hiện một hộp thông báo giữa hình.

**`task_color_map(instance)`** (dòng 33) gán mỗi task một màu cố định cho Gantt. Bản đồ tô màu theo thứ
tự lộ trình. Tab 1 dựng lộ trình đúng theo thứ tự task, nên một task có cùng màu trên bản đồ và Gantt:
A xanh dương, B cam, C xanh lá, D tím.

### 4.4 `ui/tab_base.py`

**Bố cục từ trên xuống** (`render(ctx)`, dòng 378):

1. Tiêu đề và hai câu giới thiệu.
2. **Kịch bản demo:** 5 nút cho `BASE_STEPS` và nút "Khôi phục mặc định", xếp 2 hàng × 3 cột. Nút
   đang chạy được tô đỏ. Bên dưới là khung "Đang chạy: …", ghi chú của bước và dòng
   "Kỳ vọng: … • Thực tế: … ✓/✗". Khung màu xanh nếu khớp kỳ vọng, màu vàng nếu không khớp.
3. **Chỉnh dữ liệu** (khung thu gọn được; tự mở khi có lỗi).
4. **Kết quả:** nhãn trạng thái, câu chẩn đoán, và 4 số liệu (lời gọi CSP, số backtrack, thời gian
   giải CSP, thời gian dựng bảng chặng).
5. Hai cột:
   - bên trái là bản đồ lộ trình kèm chú giải màu;
   - bên phải là bảng đi-về, thời gian biểu robot × slot và biểu đồ Gantt.

**Các hàm:**

| Hàm | Dòng | Làm gì |
|---|---|---|
| `_on_select_demo_step(step)` | 113 | callback của nút demo: áp bước lên instance **mặc định**, lưu vào phiên, ghi các ô bị đổi để nhấn mạnh trên bản đồ, cập nhật các ô nhập trong khung chỉnh |
| `_on_reset_demo()` | 124 | callback của nút khôi phục |
| `_on_toggle_cell()` | 133 | đổi kệ ↔ ô thường tại (hàng, cột) qua `with_cell`; lỗi thì lưu thông báo, giữ instance cũ |
| `_format_step_comparison(step, plan)` | 157 | dựng dòng "Kỳ vọng … Thực tế …"; khớp khi đúng trạng thái, mã chẩn đoán và danh sách task |
| `_build_map_routes(instance, plan)` | 177 | khả thi thì vẽ lộ trình đi-về của từng task, nhãn "Task A (R1, Slot 1)"; không khả thi thì vẽ chiều đi, nhãn "Task A (chiều đi: 8′)" |
| `_build_round_trip_df`, `_build_timetable_df` | 202, 224 | bảng pandas: Task, Đi, Về, Đi-về, Slot khả thi; và robot × slot với "Idle" cho ô nghỉ |
| `_render_editor(instance)` | 242 | khung chỉnh dữ liệu |
| `_ensure_editor_state`, `_sync_editor_state` | 89, 72 | đặt giá trị cho các ô nhập theo instance hiện tại |

**Khung "Chỉnh dữ liệu":**
- **Độ dài slot:** ô số cho từng slot, tối thiểu 1. Đổi là áp ngay bằng `with_slot_length` rồi chạy
  lại trang.
- **Slot sẵn sàng của từng robot:** chọn nhiều slot, áp bằng `with_robot_availability`.
- **Đổi vật cản:** nhập hàng và cột rồi bấm "Đổi kệ ↔ ô thường" (`with_cell`). Dòng chú thích bên dưới
  cho biết loại ô đang chọn.
- **Tải xuống / tải lên JSON:** tải xuống là `to_dict` thụt lề. Tải lên dùng `instance_io.loads`; mỗi
  tệp có một chữ ký (tên, kích thước, SHA-256), nên cùng một tệp không bị nạp lại ở mỗi lần chạy lại
  trang.
- **Lỗi:** mọi `InstanceError` hiện bằng `st.error`, còn instance cũ được giữ nguyên. Đặt kệ lên depot
  sẽ thấy thông báo "Ô depot tại (3, 4) thuộc loại 'shelf', bắt buộc phải là ô thường ('normal')."

**Vì sao cần `_sync_editor_state`?** Ô nhập có `key` thì Streamlit giữ giá trị riêng của nó trong
`st.session_state`. Khi bấm nút demo (ví dụ Slot 1 thành 15), giá trị trong ô nhập phải được cập nhật
theo instance mới. Việc này chỉ được làm trước khi widget được vẽ, nên code đặt nó trong callback (chạy
trước lần chạy lại) và đầu `_render_editor`.

**Kết quả:** khả thi dùng `st.success`; vô nghiệm dùng `st.error`, kèm câu chẩn đoán đúng nguyên văn từ
planner (dạng Markdown nên các dòng `- Task …` thành danh sách); hết giờ dùng `st.warning`.

### 4.5 Các file còn lại

- `ui/tab_energy.py`: `st.info("Tab Base + pin sẽ có ở milestone MS10.")`.
- `.streamlit/config.toml`: giao diện sáng, `runOnSave = false`, tắt thu thập số liệu sử dụng.
- `README.md`: mục "Chạy giao diện" hướng dẫn `uv run streamlit run app.py` và giới thiệu thanh bên.
- `tests/test_draw.py` (5 test, backend `Agg`):
  - AST kiểm `ui/draw.py` không import streamlit;
  - bản đồ của kế hoạch khả thi vẽ ra được và lưu được PNG;
  - bản đồ vẽ được cả khi vô nghiệm và khi có trạm;
  - Gantt chỉ vẽ thanh cho dòng làm task;
  - Gantt không lỗi khi vô nghiệm hoặc hết giờ.
- `tests/test_ui_smoke.py` (4 test, `streamlit.testing.v1.AppTest` chạy app không cần trình duyệt):
  - nạp app, có bảng và có thông báo tab 2;
  - bước 1–3 và nút khôi phục (bước 3 phải có "Vô nghiệm", "- Task A:", "- Task D:");
  - bước 4a và 4b;
  - cảnh báo ở thanh bên và sửa dữ liệu (hợp lệ và không hợp lệ).

## 5. Luồng dữ liệu và một lần chạy tay

```text
thanh bên → Context(algo, method, time_limit_s)
nút / khung chỉnh → callback → with_* (MS03) → st.session_state["base_instance"]
→ chạy lại trang → instance_io.dumps → cached_plan_base → plan_base (MS03) → Plan
→ nhãn trạng thái, câu chẩn đoán, số liệu → draw_map, bảng, draw_gantt
```

**Bấm "Đổi Slot 1 từ 16 xuống 15 phút":**

1. Callback `_on_select_demo_step` gọi `with_slot_length(base_default(), 1, 15)`, lưu instance mới và id
   bước `base-3`, và đặt ô nhập "Slot 1" thành 15.
2. Trang chạy lại. Chuỗi `dumps` mới chưa có trong cache, nên `plan_base` chạy: A và D hết giá trị,
   kết quả vô nghiệm với `calls = 0`.
3. Khung bước hiện "Kỳ vọng: Vô nghiệm (task A, D) • Thực tế: Vô nghiệm (task A, D) ✓".
4. Khung đỏ "Vô nghiệm (đã chứng minh)" hiện câu chẩn đoán thành danh sách hai dòng.
5. Bản đồ vẽ chiều đi của 4 task. Bảng đi-về hiện "—" ở cột slot khả thi của A, B, D. Gantt báo
   "Không có lịch khả thi (vô nghiệm)".

Ảnh chụp lúc kiến trúc sư review, cửa sổ 1440 × 900:

| Màn hình | Ảnh |
|---|---|
| Mặc định: bản đồ lộ trình, bảng đi-về, thời gian biểu, Gantt | ![Mặc định](img/MS04-default.jpg) |
| Bước 3: khung đối chiếu kỳ vọng và thực tế | ![Bước 3](img/MS04-step3-banner.jpg) |
| Bước 3: câu chẩn đoán dạng danh sách, số liệu bằng 0 | ![Bước 3 kết quả](img/MS04-step3-result.jpg) |
| Bước 4a: B dời sang Slot 3 của R1 | ![Bước 4a](img/MS04-step4a-timetable.jpg) |
| Chọn BFS: cảnh báo ở thanh bên, A và D đi-về 24 phút | ![BFS](img/MS04-bfs-warning.jpg) |
| Đặt kệ lên depot: báo lỗi, giữ instance cũ | ![Lỗi chỉnh](img/MS04-editor-error.jpg) |

## 6. Bằng chứng kiểm thử

| Test | Kiểm tra điều gì | Kết quả |
|---|---|---|
| `tests/test_draw.py` (5) | xem mục 4.5 | qua |
| `test_app_loads_with_demo_solved_tables_and_tab2_placeholder` | app nạp được, "Khả thi", có bảng, tab 2 có thông báo | qua |
| `test_demo_steps_1_through_3_and_reset` | bước 1, 2 khả thi; bước 3 vô nghiệm với danh sách A, D; khôi phục về khả thi | qua |
| `test_demo_steps_4a_and_4b_behave_as_expected` | bước 4a khả thi; bước 4b vô nghiệm chỉ vì A | qua |
| `test_sidebar_warnings_and_manual_edits_preserve_validity` | cảnh báo BFS, DFS, Greedy; sửa hợp lệ áp được; sửa sai báo lỗi và giữ instance | qua |

**Kiến trúc sư bấm thử trên app thật** (trình duyệt tích hợp, cửa sổ 1440 × 900):

| Thao tác | Thấy gì | Đúng kỳ vọng |
|---|---|---|
| Mở app | "Khả thi", 5 lời gọi, 0 backtrack; bảng 16/12/8/16 với slot khả thi 1 / 2, 3 / 1, 2, 3 / 1; lịch R1: A, B, nghỉ; R2: D, C, nghỉ | ✓ |
| Bước 3 | dòng đối chiếu ✓; danh sách A, D; 0 lời gọi; bản đồ chiều đi; Gantt báo không có lịch | ✓ |
| Bước 4a | khả thi; B ở Slot 3 của R1, Slot 2 của R1 "Idle" | ✓ |
| Bước 4b | vô nghiệm chỉ vì A (đi-về 20 phút); ô (6, 6) viền đỏ | ✓ |
| Khôi phục mặc định | "Khả thi" | ✓ |
| Chọn BFS | cảnh báo ở thanh bên; vô nghiệm vì A, D 24 phút; bảng D: đi 16, về 8 | ✓ |
| Đặt kệ lên depot (3, 4) | báo lỗi trong khung chỉnh, kết quả vẫn "Khả thi" | ✓ |
| Giảm Slot 1 bằng nút "−" | chuyển ngay sang "Vô nghiệm (đã chứng minh)" | ✓ |
| Log server, console trình duyệt | không có lỗi | ✓ |

## 7. Quyết định thiết kế và sai khác so với đặc tả

| Quyết định | Lý do | Ảnh hưởng |
|---|---|---|
| Vẽ bằng `Figure` + `FigureCanvasAgg`, không dùng `pyplot` | tránh trạng thái toàn cục khi nhiều phiên chạy cùng lúc; test được không cần màn hình | `ui/draw.py` không phụ thuộc Streamlit |
| Cache kết quả theo chuỗi `dumps` của instance | instance chứa dict, khó băm; chuỗi chuẩn cho khoá ổn định | bấm lại một bước không phải giải lại |
| Mỗi bước demo áp lên instance **mặc định**, không cộng dồn | đúng kịch bản của đề (bước 4 "khôi phục Slot 1" rồi mới sửa) | bấm theo thứ tự nào cũng ra cùng kết quả |
| Sửa dữ liệu áp ngay, không có nút "Áp dụng" | demo nhanh, thấy kết quả tức thì | mỗi lần đổi một ô nhập là giải lại |
| Không khả thi thì bản đồ vẽ chiều đi | vẫn thấy được đường tới từng task để giải thích vì sao quá dài | chú thích ghi số phút chiều đi |
| Nhấn mạnh ô vừa sửa bằng viền đỏ | người xem thấy ngay chỗ thay đổi (ví dụ kệ (6, 6)) | — |
| Dòng "Kỳ vọng … Thực tế … ✓/✗" | khi demo trực tiếp, người chấm thấy ngay kết quả có đúng kịch bản | dùng các trường `expect_*` của `DemoStep` |

Không có sai khác nào so với prompt.

## 8. Hạn chế và việc để lại cho sau

- Khi A không còn slot nào (bước 3, 4b), cột "Slot khả thi" của B hiện "—": B phải làm sau A, và cách
  lan truyền của `feasible_slots` (MS03, ARCHITECTURE §5.6) làm B rỗng theo. Đúng thiết kế, nhưng nên
  chuẩn bị câu giải thích khi demo.
- Ở cửa sổ hẹp (khoảng 800 px), nhãn các nút demo bị cắt bớt chữ. Khi demo nên mở trình duyệt toàn
  màn hình.
- Nút đổi vật cản chỉ đổi kệ ↔ ô thường. Muốn thêm ô chậm, thêm task hay robot thì sửa tệp JSON rồi
  tải lên.
- Với nhiều task, các lộ trình trên bản đồ có thể chồng lên nhau dù đã lệch nhẹ.
- Bản đồ tô màu theo thứ tự lộ trình, còn Gantt tô màu theo thứ tự task. Hai thứ tự này trùng nhau
  trong tab 1; MS10 phải giữ đúng như vậy (đã ghi vào prompt MS10).
- Chạy `AppTest` từ dòng lệnh in thêm cảnh báo "missing ScriptRunContext"; có thể bỏ qua.
- Mặc định Streamlit mở cổng trên mọi địa chỉ mạng của máy (log có "Network URL"). Demo trong mạng LAN
  thì ổn; muốn chỉ mở trên máy mình thì thêm `--server.address localhost`.

## 9. Dành cho người phụ trách (TV5)

### 9.1 Tự thử: đổi tham số, đoán trước, chạy kiểm

Làm trên giao diện, đoán trước kết quả, rồi chạy lệnh bên dưới (cùng phép tính mà UI dùng) để đối chiếu
với bảng đáp án.

1. Chọn **DFS** ở thanh bên. Trạng thái là gì, task nào bị báo?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base
   p = plan_base(base_default(), algo='dfs'); print(p.status, p.diagnosis.tasks)"
   ```

2. Chọn **Greedy**, rồi **UCS**:

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base
   for a in ('greedy', 'ucs'):
       p = plan_base(base_default(), algo=a); print(a, p.status, p.diagnosis.tasks if p.diagnosis else '')"
   ```

3. Chọn phương pháp **Backtracking**: ô "Lời gọi CSP" và "Số backtrack" hiện bao nhiêu?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base
   p = plan_base(base_default(), method='bt'); print(p.stats['calls'], p.stats['backtracks'])"
   ```

4. Trong khung chỉnh, đặt **Slot 2 = 16 phút**. Lịch thay đổi thế nào?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_slot_length
   p = plan_base(with_slot_length(base_default(), 2, 16))
   print(p.status, [(r.slot, r.robot, r.task_id) for r in p.timetable if r.task_id])"
   ```

5. Bỏ chọn **Slot 1** ở cả R1 và R2. Câu chẩn đoán nói gì?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_robot_availability
   i = with_robot_availability(with_robot_availability(base_default(), 'R1', [2, 3]), 'R2', [2, 3])
   print(plan_base(i).diagnosis.message)"
   ```

6. Đổi ô (6, 6) thành kệ, rồi đổi lại. Kết quả sau hai lần bấm?

   ```bash
   uv run python -c "
   from warehouse.demo import base_default; from warehouse.planner import plan_base, with_cell
   i = with_cell(base_default(), (6, 6), '#'); print(plan_base(i).status, plan_base(with_cell(i, (6, 6), '.')).status)"
   ```

7. Chạy app không cần trình duyệt bằng `AppTest`, bấm bước 4b và in câu báo lỗi:

   ```bash
   uv run python -c "
   from streamlit.testing.v1 import AppTest
   at = AppTest.from_file('app.py', default_timeout=60).run()
   at.button(key='base_step_base-4b').click().run()
   print([e.value for e in at.error])"
   ```

Đáp án:

| # | Kết quả | Vì sao |
|---|---|---|
| 1 | `infeasible ('A', 'B', 'C', 'D')` | DFS cho đường rất dài (đi-về A 24, B 36, C 28, D 36 phút), task nào cũng quá mọi slot |
| 2 | greedy `infeasible ('A', 'D')`; ucs `solved` | Greedy đi thẳng qua ô chậm như BFS (A, D 24 phút); UCS tối ưu như A* |
| 3 | `6 1` | `bt` gán theo thứ tự khai báo nên phải quay lui một lần (xem bản mô tả MS03, mục 5) |
| 4 | khả thi; Slot 1: R1 làm A, R2 làm C; Slot 2: R1 làm D; Slot 3: R1 làm B | Slot 2 đủ 16 phút nên D không còn bắt buộc ở Slot 1 |
| 5 | hai dòng lý do khác nhau: A "không có robot đủ điều kiện nào sẵn sàng trong cửa sổ [1, 1]"; D "cần 16 phút đi-về, dài hơn mọi slot dùng được … Slot 2 (12 phút)" | chẩn đoán nêu lý do riêng của từng task |
| 6 | `infeasible solved` | đổi kệ hai lần đưa bản đồ về như cũ |
| 7 | một chuỗi bắt đầu bằng `**Vô nghiệm (đã chứng minh)**` và dòng `- Task A: cần 20 phút đi-về …` | `AppTest` thấy đúng nội dung `st.error` mà người dùng thấy (dòng cảnh báo "missing ScriptRunContext" có thể bỏ qua) |

### 9.2 Câu có thể bị hỏi và gợi ý trả lời

- **Hỏi:** Streamlit cập nhật màn hình thế nào khi bấm nút?
  **Gợi ý:** Mỗi tương tác làm cả script chạy lại từ đầu. Dữ liệu cần giữ nằm trong `st.session_state`;
  callback `on_click` chạy trước lần chạy lại, nên thay đổi instance có hiệu lực ngay.
- **Hỏi:** Vì sao bấm lại một bước demo thì kết quả hiện ngay?
  **Gợi ý:** `cached_plan_base` được cache theo chuỗi JSON chuẩn của instance cùng thuật toán, phương
  pháp và giới hạn thời gian. Cùng dữ liệu thì Streamlit trả lại kết quả cũ.
- **Hỏi:** Vì sao `draw.py` không được import streamlit?
  **Gợi ý:** Để tách phần vẽ khỏi phần giao diện: hàm vẽ nhận dữ liệu, trả `Figure`, test được không cần
  chạy app. Test kiến trúc kiểm điều này bằng AST.
- **Hỏi:** UI có tự tính thời gian đi-về hay xếp lịch không?
  **Gợi ý:** Không. UI chỉ gọi `plan_base` và `round_trip_table` của `warehouse/`; mọi con số đến từ
  thuật toán. UI chỉ hiển thị.
- **Hỏi:** Sửa dữ liệu sai thì sao?
  **Gợi ý:** Mọi sửa đổi đi qua các hàm `with_*`; chúng kiểm lại bằng loader. Sai thì `InstanceError`
  hiện bằng `st.error` và instance cũ được giữ.
- **Hỏi:** Vì sao chọn BFS thì có cảnh báo và demo thành vô nghiệm?
  **Gợi ý:** BFS, DFS, Greedy không tối ưu thời gian trên lưới có ô chậm, nên chuyến đi-về có thể dài
  hơn. Với BFS, A và D đi-về 24 phút, quá mọi slot (C12).
- **Hỏi:** "Kỳ vọng … Thực tế …" lấy từ đâu?
  **Gợi ý:** Từ các trường `expect_status`, `expect_code`, `expect_tasks` của `DemoStep` (MS03). Kết quả
  thực tế là `Plan` vừa giải; khớp cả ba thì hiện ✓.
- **Hỏi:** Làm sao test giao diện mà không mở trình duyệt?
  **Gợi ý:** `streamlit.testing.v1.AppTest` chạy `app.py` trong tiến trình Python, cho phép bấm nút theo
  `key` và đọc nội dung các phần tử (`at.success`, `at.error`…).

## 10. Cách chạy lại và demo

```bash
uv run streamlit run app.py
```

Mở `http://localhost:8501` (nên để trình duyệt toàn màn hình). Kịch bản demo trực tiếp:

1. **Nạp kho mẫu, tính đường cho mọi task:** chỉ bảng đi-về (16/12/8/16 phút) và bản đồ lộ trình.
2. **Xếp lịch khả thi, vẽ từng chuyến trong slot:** chỉ thời gian biểu robot × slot và Gantt.
3. **Đổi Slot 1 từ 16 xuống 15 phút:** báo vô nghiệm; đọc danh sách lý do (A, D) và chỉ dòng
   "Kỳ vọng … ✓".
4. **Khôi phục Slot 1; R1 nghỉ Slot 2:** vẫn khả thi, B dời sang Slot 3.
5. **Khôi phục Slot 1; đặt kệ tại (6, 6):** chuyến của A thành 20 phút, vô nghiệm chỉ vì A; chỉ ô viền
   đỏ trên bản đồ.
6. **Khôi phục mặc định**, rồi (nếu còn thời gian) chọn BFS ở thanh bên để cho thấy cảnh báo.

Chạy test giao diện:

```bash
uv run pytest tests/test_draw.py tests/test_ui_smoke.py
```
