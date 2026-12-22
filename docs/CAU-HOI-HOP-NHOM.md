# Câu hỏi kiểm tra kiến thức nhóm (họp tuần đầu)

> Dành cho chủ trì cuộc họp. Nguồn: [`spec/SPEC-base-pin.md`](spec/SPEC-base-pin.md) và [`ON-TAP-BAO-VE.md`](ON-TAP-BAO-VE.md); số liệu lấy từ hai tài liệu này. Phần "→" sau mỗi câu là ý khóa để chấm. Phần chung khoảng 10–12 phút; mỗi người 5 câu, khoảng 5 phút.
>
> Tài liệu ôn tập chỉ có tab TV1–TV4, nên câu của TV5 soạn từ spec §20 và phần trang web của tài liệu ôn tập.

---

## Phần A. Câu hỏi chung (hỏi cả nhóm, ai trả lời cũng được)

**A1. Dự án làm gì, trong 2 câu?**
→ Simulator Python lập kế hoạch cho đội robot lấy hàng trong kho. Đầu vào là bản đồ lưới, task, robot, slot (thêm pin và trạm sạc ở bản nâng cao). Đầu ra là đường đi và thời gian biểu, hoặc báo vô nghiệm kèm nguyên nhân, hoặc timeout.

**A2. Standard khác Extended chỗ nào? Quan hệ giữa hai bản?**
→ Standard có hai bài toán: tìm đường và xếp lịch CSP. Extended thêm tài nguyên pin, với 3 điều làm khó:
- pin mang qua slot, không đầy lại;
- trạm sạc nằm ngoài depot;
- sạc tốn thời gian trong slot.

Standard là trường hợp riêng: pin vô hạn và không có trạm thì ra đúng kết quả Standard.

**A3. Kể các module và việc của từng module.** Cho cả nhóm 1 phút, rồi hỏi ngẫu nhiên.
→ M0 kiểu dữ liệu/JSON (`models.py`, `instance_io.py`), M1 tìm đường, M2 tìm đường có pin, M3 bộ giải CSP, M4 lịch Standard, M5 lịch có pin, M6 tích hợp và chẩn đoán (`planner.py`), M7 dữ liệu, sinh instance và thí nghiệm, M8 giao diện.

**A4. Mô tả luồng chương trình từ bản đồ tới thời gian biểu.**
→ Bản đồ → bảng chặng (M1) → dựng CSP (M4/M5) → bộ giải (M3) → planner ghép thành thời gian biểu hoặc chẩn đoán (M6) → giao diện.
- M2 là nhánh riêng, planner không gọi nó.
- Câu chốt: CSP không tự tìm đường, nó chỉ đọc bảng chặng.

**A5. Kho demo: đi-về của A, B, C, D là bao nhiêu? Vì sao A và D chỉ vào được Slot 1?**
→ A 16, B 12, C 8, D 16. Slot dài 16/12/16. A có cửa sổ [1,1]. D có cửa sổ [1,2], mà đi-về 16 chỉ vừa Slot 1 (Slot 2 chỉ dài 12). Nên A và D ở Slot 1 và do hai robot khác nhau làm.

**A6. Ba trạng thái kết quả là gì? `infeasible` khác `timeout` thế nào?**
→ `solved`, `infeasible`, `timeout`. `infeasible` là đã xét hết cây tìm kiếm, tức là chứng minh được không có lịch. `timeout` là hết giờ, chưa kết luận gì. Hệ thống không bao giờ gộp hai trạng thái này.

**A7. Đổi Slot 1 từ 16 xuống 15 phút thì ra gì, vì sao?**
→ Vô nghiệm. A cần 16 > 15 và chỉ được ở Slot 1, nên miền của A rỗng ngay sau lọc, không cần gọi bộ giải.

**A8. "Thuật toán tự cài" nghĩa là gì? Kiểm tra bằng cách nào?**
→ Code trong `warehouse/` chỉ import thư viện chuẩn và module của nhóm. Cấm networkx, ortools, python-constraint và các thư viện tương tự. `tests/test_architecture.py` phân tích AST để bắt import sai.

**A9. Có viết cứng đường đi hoặc thời gian không? Lấy ví dụ chứng minh.**
→ Không. Đặt thêm một kệ ở (6,6) thì đường vòng tới A bị chặn, đi-về A tăng từ 16 lên 20 và lịch thành vô nghiệm. Test: `test_durations_come_from_legs_not_hardcoded`.

**A10. Làm sao tin kết quả đúng?**
→ Có 3 bộ kiểm độc lập:
- `tests/brute_force.py`, vét cạn trên instance nhỏ;
- `tests/schedule_validator.py`, đi lại từng ô của lịch;
- `ui/validation.py`, 6 điều kiện của đề.

**A11. Khi bảo vệ demo bằng cái gì? Streamlit để làm gì?**
→ Trang web `web/` (Pyodide) là giao diện chính. Streamlit là dự phòng, và là nơi duy nhất chạy lại được thí nghiệm bản nhanh. Hai giao diện gọi chung một code Python.

*Câu mở rộng nếu còn thời gian:* "Code có AI hỗ trợ, em có tự hiểu không?" Đây là điểm còn mở §22 của đặc tả về quy định dùng AI của môn. Hỏi xem nhóm đã hỏi giảng viên chưa.

---

## Phần B. Câu hỏi riêng (5 câu mỗi người, ~1 phút/câu)

Thứ tự trong mỗi người là dễ → khó. Nếu người đó trả lời đúng ý khóa thì chuyển câu, không cần đủ ý phụ.

### TV1: Đường đi (M1, M2)

1. **Từ depot tới A, BFS và A\* ra kết quả thế nào? Vì sao BFS ít bước hơn mà tốn thời gian hơn?**
   → BFS 4 bước / 12 phút, A\* 8 bước / 8 phút. BFS tối thiểu số bước và coi mọi bước như nhau, nên đi thẳng qua 2 ô chậm (1+5+5+1). A\* xét thời gian nên đi vòng.
2. **A\* khác UCS chỗ nào? Số ô mở rộng ở ví dụ này?**
   → f = g + h, trong đó h là ước lượng còn lại, nên A\* mở ít ô hơn: 14 so với 21 của UCS. Cả hai cùng chi phí tối ưu.
3. **Heuristic của nhóm là gì? Vì sao admissible? Nhân với 5 thay vì min τ thì sao?**
   → h = Manhattan × min τ, không bao giờ ước lượng lố. Nhân 5 thì h(depot) = 20 > 8, ước lượng lố, và A\* có thể mất tính tối ưu.
4. **`expanded` đếm thế nào? Vì sao kiểm tra đích khi pop, không phải khi push?**
   → Đếm mỗi lần pop không bị bỏ qua, tính cả ô đích. Với UCS và A\*, lúc mới thấy đích thì đường chưa chắc rẻ nhất. Nhóm áp dụng cho cả 5 thuật toán để so sánh được.
5. **Tìm đường có pin: trạng thái là gì? Hai cách cắt tỉa là gì và vì sao không mất lời giải? Vì sao planner không gọi M2?**
   → Trạng thái là (ô, pin). Cắt tỉa bằng energy map (Dijkstra ngược) bỏ trạng thái chắc chắn không tới được đích hay trạm. Cắt tỉa trội bỏ trạng thái kém hơn một trạng thái đã có cả về pin lẫn chi phí. M2 không giới hạn theo slot và được ghé nhiều trạm, nên trả lời câu hỏi khác với CSP.

*Hỏi vặn:* "Ghé trạm có bao giờ làm chuyến ngắn hơn không?" → Không, theo bất đẳng thức tam giác. Ví dụ depot → K → A = 12 ≥ 8.

### TV2: Bộ giải CSP (M3, M4)

1. **CSP Standard của kho demo: biến, miền, ràng buộc là gì?**
   → Biến là task. Miền là cặp (robot, slot). Ràng buộc: cửa sổ, robot đủ điều kiện và sẵn sàng, đi-về ≤ slot, mỗi robot 1 task/slot, thứ tự "B sau A". Miền A = {(R1,1), (R2,1)}.
2. **Backtracking, MRV, Forward Checking khác nhau thế nào? Vì sao 3 phương pháp luôn ra cùng kết luận?**
   → MRV chọn biến có ít giá trị nhất. FC xóa giá trị vi phạm khỏi miền các biến chưa gán. Cả ba đều đầy đủ, chỉ khác thứ tự thử và cách cắt nhánh (cắt nhánh chỉ bỏ nhánh chắc chắn sai).
3. **`calls` và `backtracks` đếm thế nào? Vì sao thất bại ở gốc không tính là backtrack?**
   → `calls` là mỗi lần vào hàm đệ quy. `backtracks` là lời gọi không phải gốc trả về thất bại. Gốc không có lời gọi cha để quay về (quy ước C7). Standard demo: 5 calls, 0 backtrack.
4. **Vì sao MRV có lúc chậm hơn backtracking thuần?**
   → Mỗi nút đắt hơn vì phải đếm giá trị hợp lệ của mọi biến chưa gán. Ở bài dễ, `bt` gặp lời giải ngay. Ví dụ tab 2 bước 2: `bt` 14 lời gọi, `bt_mrv` 20.
5. **Với ràng buộc pin nhiều biến, khi chưa gán hết, dựa vào đâu để cắt nhánh mà không bỏ sót lời giải?**
   → Slot chưa biết được giả định sạc kín (cận trên lạc quan): pin cuối ≤ min(B_max, b + ρ·L_j). F_a đơn điệu. Nếu cả giả định lạc quan nhất cũng hỏng chuỗi pin thì mọi cách gán tiếp đều hỏng.

*Câu thưởng (khó):* "Y = 'không sạc' có phải robot nghỉ không?" → Chưa chắc. Slot đó vẫn có thể nhận task chế độ pre/post làm pin cuối cao hơn. Đây là lỗi bản v1 của đặc tả, đã có test hồi quy.

### TV3: Mô hình pin (M5, brute force)

1. **Kể 5 hoạt động. Khi nào dùng sạc trước, khi nào sạc sau?**
   → `direct`, `pre`, `post`, `charge`, `idle`. `pre` dùng khi không đủ pin để đi lấy hàng. `post` dùng khi đủ pin đi lấy hàng và slot còn dư phút để sạc trước khi về.
2. **Tab 2 bước 2, B_max = 26. Vì sao B không làm được ở Slot 2? Lịch cuối cùng thế nào?**
   → Sau Slot 1 robot còn 10 pin. B cần 12 pin. Ghé K thì chuyến dài 16 phút > Slot 2 (12). Lịch: R1 làm A ở Slot 1, chỉ sạc ở K trong Slot 2 (10 → 14), làm B ở Slot 3. R2 làm D rồi C.
3. **Vì sao không cần biến "sạc bao nhiêu phút"?**
   → Tính chất 2: sạc ít hơn mức tối đa chỉ làm pin cuối slot thấp hơn mà không nới ràng buộc nào, vì trạm đã bị giữ cả slot. Nên sạc tối đa luôn tốt nhất.
4. **B_max = 15 có trạm K mà vẫn vô nghiệm, vì sao? Và b0(R2) = 22 vì sao cần thêm trạm L?**
   - A và D cần 16 pin và chỉ vào được Slot 1. Ghé trạm thì chuyến dài ≥ 16 phút = L_1, nên không còn phút nào để sạc.
   - Sau Slot 1, R1 còn 10 và R2 còn 6. Cả hai phải sạc ở Slot 2, mà mỗi trạm chỉ phục vụ 1 robot/slot (C4), nên cần 2 trạm.
5. **Vì sao bật refill thì bài toán dễ? Bộ vét cạn dùng để làm gì và tin nó vì sao?**
   → Refill làm C5 mất tính chuỗi, mỗi slot xét riêng (tab 2 bước 5: khả thi, không cần sạc). Vét cạn là bộ kiểm độc lập viết lại từ đặc tả, có test cấm import code được kiểm. Kết luận khớp 320 seed × 3 phương pháp.

*Tính nhanh nếu còn thời gian:* `post(C, K)` ở Slot 1 với b = 26 cho pin cuối bao nhiêu? → 18 (b₁=16, Δ=4, b₂=20, b′=18), hòa với `direct(C)`.

### TV4: Tích hợp và thí nghiệm (M0, M6, M7)

1. **File instance JSON có những phần nào? Trường `energy` vắng hoặc `enabled: false` thì sao?**
   → Có grid, depot, slots, robots, tasks và `energy`. `energy` chứa rho, mu, refill và danh sách trạm (id, ô, `active`). Vắng hoặc tắt thì chạy Standard, và B_max, b0 bị bỏ qua.
2. **`plan_energy` làm những bước nào? Nó có gọi M2 không?**
   → Lấy bảng chặng từ M1, dựng CSP của M5, giải bằng M3, ghép thời gian biểu. Không gọi M2.
3. **Chẩn đoán vô nghiệm 5 bước: kể thứ tự. Bước 3 và bước 4 phát hiện gì?**
   → Thứ tự: (1) miền rỗng sau lọc thời gian/Standard; (2) miền rỗng sau lọc pin, task cần nhiều pin hơn khả năng; (3) giải Standard không pin mà vẫn vô nghiệm thì nguyên nhân thuộc Standard; (4) bỏ C4 thì khả thi, tức thiếu trạm; (5) còn lại là thiếu pin theo chuỗi slot. Dừng ở bước đầu khớp. Nếu một bước nới lỏng bị timeout thì báo "chưa kết luận".
4. **Thí nghiệm chạy lại có ra đúng số không? Cơ chế nào đảm bảo?**
   → Có. Seed tính từ cấu hình và ghi vào CSV, không dùng `random` toàn cục. Test kiểm tính tất định, và các cột trừ thời gian trùng nhau giữa hai lần chạy.
5. **Kể 4 thí nghiệm. Exp 4 gồm những phần nào?**
   → Exp 1, 2 (Standard), 3, 4 (Extended). Exp 4 có 3 phần: A ngưỡng `B_max` theo α (cùng các mốc demo), B quy mô đội robot × trạm × pin tối thiểu, C 1 trạm cho 2 robot. (Exp 1+ và Exp 4+ đã bỏ ngày 21/12/2026; phần D, E của Exp 4 bỏ ngày 22/12/2026.)

*Hỏi vặn:* "Vì sao Exp 4 chỉ dùng instance Standard giải được?" → Để mọi vô nghiệm đều do pin hoặc trạm, không lẫn lỗi thời gian.

*Phần mới, sau MS16–MS17 (TV4 phụ trách BFS ở cả Standard và Extended, và Exp 4 phần B):*

6. **Chọn BFS ở tab Extended thì chuyện gì xảy ra? Vì sao vô nghiệm?**
   → Từ MS16 trang chạy BFS thật, không còn tự chuyển sang A\*. Chuyến đi-về A và D theo BFS là 24 phút, so với 16 tối ưu. Vì pin tốn đúng bằng số phút (e = τ), chặng dài vừa tốn thời gian vừa tốn pin. Slot 1 dài 16 nên A, D không vừa: vô nghiệm ngay bước 1. Kết luận chỉ đúng với bảng chặng BFS, chưa chứng minh kho vô nghiệm.
7. **Exp 4 phần B–C trả lời câu hỏi gì cho doanh nghiệp? Vì sao quét α từ thấp lên mà không chia đôi?**
   → Cần bao nhiêu robot, bao nhiêu trạm, pin tối thiểu bao nhiêu (× chuyến đi-về TB), và 1 trạm có đủ cho 2 robot không. Khả thi tăng đơn điệu theo B_max khi b0 = B_max, nhưng timeout phá tính đơn điệu khi tìm nhị phân. Quét lên và gặp timeout thì đánh dấu kết quả là cận trên. (Số cụ thể lấy từ `results/README.md`.)

### TV5: Giao diện và đóng gói (M8, Docker, README, video)

1. **Mở trang web demo bằng lệnh gì? Chấm xanh góc phải nghĩa là gì?**
   → `uv run python web/build.py`, rồi `uv run python -m http.server 8600 --directory web`. Chấm xanh "Pyodide 314.0.8" nghĩa là Python đã sẵn sàng trong trình duyệt. Ghi "bản offline" nghĩa là đang dùng Pyodide đã tải sẵn vào `web/vendor/pyodide/`.
2. **Trang web có viết lại thuật toán bằng JavaScript không?**
   → Không. Pyodide chạy chính các file trong `warehouse/`. JavaScript chỉ sửa dữ liệu, gọi `web/bridge.py` (8 hàm, có test kiểm) rồi vẽ và phát lại kết quả Python trả về.
3. **Đổi B_max trên giao diện thì phía sau chạy những gì?**
   → Giao diện sửa instance thành đối tượng mới (dữ liệu không bị sửa tại chỗ), gọi `plan_energy`: bảng chặng → CSP → bộ giải → chẩn đoán nếu vô nghiệm → vẽ lại Gantt, biểu đồ pin, kết quả.
4. **Kết quả thí nghiệm trên trang lấy từ đâu? Vì sao ms trên trang khác bảng thí nghiệm?**
   → Từ `results/*.csv` và PNG đã chạy sẵn. Nút "Chạy bản nhanh" (chỉ có ở Streamlit) ghi vào `results/quick/`. Trên trang Python chạy trong WebAssembly nên chậm hơn và đo chỉ chính xác tới 0,1 ms. Số tốc độ chính thức là của Exp 1, 2; các số bước, phút, `expanded`, `calls` thì trùng tuyệt đối.
5. **Kể thứ tự demo gợi ý, và đường lui nếu trang web không chạy.**
   → TV4 mở trang và tóm tắt luồng → TV1 màn hình 3 (BFS cạnh A\*) → TV2 5 bước Standard → vẽ thêm một kệ để thấy lịch tính lại → TV3 7 bước pin → TV4 chẩn đoán và thí nghiệm → khi bị hỏi thì mở màn hình 5 (Hỏi đáp). Đường lui là `uv run streamlit run app.py`. Nên chuẩn bị Pyodide offline và chạy `uv run pytest` trên máy demo.

*Phần mới, sau MS16 (TV5 phụ trách DFS ở cả Standard và Extended):*

6. **Bảng chặng DFS trên kho demo dài bao nhiêu? Vì sao DFS tệ nhất cho bài toán pin?**
   → Đi-về A, B, C, D = 24 / 36 / 28 / 36 phút, so với tối ưu 16 / 12 / 8 / 16, tức thêm 72 phút. DFS đi sâu theo thứ tự lên, xuống, trái, phải và không xét chi phí, nên đường dài, tốn pin nhất. Cả 7 bước demo pin đều vô nghiệm với DFS.
7. **"Vi phạm bất đẳng thức tam giác" trên trang là gì?**
   → Đi u → trạm k → v nhanh hơn đi thẳng u → v trong bảng chặng. Với UCS/A\* điều này không xảy ra. Với BFS/DFS/Greedy thì có (40 kho ngẫu nhiên: BFS 15, DFS 19, Greedy 20 kho). Lịch vẫn đúng với bảng chặng đó, nhưng cho thấy chặng "đi thẳng" không phải đường nhanh nhất.

---

## Gợi ý điều hành

| Phần | Thời gian | Cách làm |
|---|---|---|
| A1–A11 | 10–12 phút | Hỏi ngẫu nhiên từng người, mỗi người 2–3 câu. A3 và A4 bắt 2 người khác nhau bổ sung cho nhau. |
| TV1–TV5 | 5 phút/người | Hỏi 5 câu theo thứ tự. Người khác không được nhắc, nhưng được bổ sung cuối câu. |
| Chấm nhanh | | Có đúng "ý khóa" (phần sau dấu →) là đạt. Chỉ đọc lại đáp án, không tự nghĩ thêm. |
| Dấu hiệu chưa nắm | | Chỉ đọc lại tài liệu; không giải thích được vì sao; nhầm số liệu kho demo (16/12/8/16, 12 vs 8 phút). |
