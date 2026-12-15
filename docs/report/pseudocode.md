# Mã giả các thuật toán cốt lõi — Smart Warehouse Robot Simulator (Base + pin)

> Tài liệu này tổng hợp mã giả chuẩn cho Mục 3 (*Method*) của báo cáo (đặc tả §16.3), được viết
> **nhất quán 100% với mã nguồn thực tế** trong `warehouse/`. Mọi ký hiệu bám sát
> [`SPEC-base-pin.md`](../spec/SPEC-base-pin.md) (§4–§10, §14) và
> [`ARCHITECTURE.md`](../ARCHITECTURE.md) (§3, §5–§6).

---

## 1. Năm thuật toán tìm đường trên lưới (Module M1)

- **Mã nguồn:** `warehouse/grid.py`, `warehouse/search.py`
- **Đặc tả:** §6, §14.4; làm rõ hợp đồng C6, C9 (`ARCHITECTURE.md` §5.2–§5.3).
- **Quy ước chung cho cả 5 thuật toán:**
  - Thứ tự duyệt ô kề cố định `NEIGHBOR_ORDER = [lên (-1,0), xuống (1,0), trái (0,-1), phải (0,1)]`, chỉ lấy ô trong biên và đi được (`passable`).
  - Nếu `start` hoặc `goal` không đi được (kệ hàng hoặc ngoài biên): trả về ngay `found = false, path = (), moves = None, cost = None, expanded = 0`.
  - **Kiểm tra đích khi pop (*late goal test*):** `expanded` tăng 1 mỗi khi lấy một ô hợp lệ (chưa bị bỏ do đã đóng) ra khỏi frontier, kể cả khi ô đó là `goal` (nên `start = goal` cho `expanded = 1, moves = 0, cost = 0`).
  - Heuristic cho Greedy và A*: `h(c) = (|c.row - goal.row| + |c.col - goal.col|) · min_tau`.
  - Phá hòa trong hàng đợi ưu tiên bằng bộ đếm chèn tăng dần `counter` (FIFO).

### 1.1 BFS (Tìm kiếm theo chiều rộng)

```text
function BFS(G, start, goal):
    if not passable(start) or not passable(goal):
        return NotFound(expanded = 0)
    frontier ← hàng đợi FIFO chứa [start]
    parent ← {start: None}                      // đánh dấu đã chạm ngay khi đẩy vào frontier
    expanded ← 0

    while frontier không rỗng:
        cur ← pop_left(frontier)
        expanded ← expanded + 1
        if cur = goal:
            return Found(reconstruct(parent, goal), expanded)
        for nxt ∈ neighbors(G, cur):            // lên, xuống, trái, phải
            if nxt ∉ parent:
                parent[nxt] ← cur
                push_right(frontier, nxt)

    return NotFound(expanded)
```

### 1.2 DFS (Tìm kiếm theo chiều sâu)

```text
function DFS(G, start, goal):
    if not passable(start) or not passable(goal):
        return NotFound(expanded = 0)
    stack ← ngăn xếp LIFO chứa [(start, None)]  // lưu cặp (ô, cha)
    visited ← ∅
    parent ← {}
    expanded ← 0

    while stack không rỗng:
        (cur, par) ← pop(stack)
        if cur ∈ visited:
            continue
        visited ← visited ∪ {cur}
        parent[cur] ← par
        expanded ← expanded + 1
        if cur = goal:
            return Found(reconstruct(parent, goal), expanded)
        for nxt ∈ reverse(neighbors(G, cur)):   // đẩy ngược để hướng đầu tiên (lên) pop trước
            if nxt ∉ visited:
                push(stack, (nxt, cur))

    return NotFound(expanded)
```

### 1.3 UCS (Tìm kiếm chi phí đồng nhất)

```text
function UCS(G, start, goal):
    if not passable(start) or not passable(goal):
        return NotFound(expanded = 0)
    counter ← 0
    best_g ← {start: 0}
    parent ← {start: None}
    heap ← min-heap chứa [(0, counter, start)]  // khóa (g, counter, cell)
    closed ← ∅
    expanded ← 0

    while heap không rỗng:
        (cur_g, _, cur) ← pop_min(heap)
        if cur ∈ closed:
            continue
        closed ← closed ∪ {cur}
        expanded ← expanded + 1
        if cur = goal:
            return Found(reconstruct(parent, goal), expanded)
        for nxt ∈ neighbors(G, cur):
            if nxt ∈ closed:
                continue
            ng ← cur_g + τ(nxt)
            if nxt ∉ best_g or ng < best_g[nxt]:
                best_g[nxt] ← ng
                parent[nxt] ← cur
                counter ← counter + 1
                push(heap, (ng, counter, nxt))

    return NotFound(expanded)
```

### 1.4 Greedy Best-First Search

```text
function GREEDY(G, start, goal):
    if not passable(start) or not passable(goal):
        return NotFound(expanded = 0)
    counter ← 0
    parent ← {start: None}
    heap ← min-heap chứa [(h(start, goal), counter, start)]
    closed ← ∅
    expanded ← 0

    while heap không rỗng:
        (_, _, cur) ← pop_min(heap)
        if cur ∈ closed:
            continue
        closed ← closed ∪ {cur}
        expanded ← expanded + 1
        if cur = goal:
            return Found(reconstruct(parent, goal), expanded)
        for nxt ∈ neighbors(G, cur):
            if nxt ∈ closed or nxt ∈ parent:    // cha cố định ở lần phát hiện đầu tiên
                continue
            parent[nxt] ← cur
            counter ← counter + 1
            push(heap, (h(nxt, goal), counter, nxt))

    return NotFound(expanded)
```

### 1.5 A* Search

```text
function ASTAR(G, start, goal):
    if not passable(start) or not passable(goal):
        return NotFound(expanded = 0)
    counter ← 0
    best_g ← {start: 0}
    parent ← {start: None}
    heap ← min-heap chứa [(h(start, goal), counter, start)]
    closed ← ∅
    expanded ← 0

    while heap không rỗng:
        (_, _, cur) ← pop_min(heap)
        if cur ∈ closed:
            continue
        closed ← closed ∪ {cur}
        expanded ← expanded + 1
        if cur = goal:
            return Found(reconstruct(parent, goal), expanded)
        cur_g ← best_g[cur]
        for nxt ∈ neighbors(G, cur):
            if nxt ∈ closed:
                continue
            ng ← cur_g + τ(nxt)
            if nxt ∉ best_g or ng < best_g[nxt]:
                best_g[nxt] ← ng
                parent[nxt] ← cur
                counter ← counter + 1
                push(heap, (ng + h(nxt, goal), counter, nxt))

    return NotFound(expanded)
```

---

## 2. Bộ giải CSP: Backtracking, +MRV, +MRV+FC (Module M3)

- **Mã nguồn:** `warehouse/csp.py`
- **Đặc tả:** §8.6, §14.3–§14.4; làm rõ hợp đồng C7, C8 (`ARCHITECTURE.md` §5.4).
- **Quy ước đo:**
  - Nếu bất kỳ biến nào có miền rỗng ngay ban đầu: trả về `infeasible` với `calls = 0, backtracks = 0` (C7).
  - `calls` tăng 1 mỗi khi vào hàm `BACKTRACK`.
  - `backtracks` tăng 1 mỗi khi một lời gọi **khác gốc** (`depth > 0`) thất bại và quay lui về lời gọi cha (thất bại tại nút gốc không tính là backtrack — C7).
  - Không bao giờ sửa trực tiếp `csp.domains`; Forward Checking sao chép nông từ điển miền (*copy-on-write*).

```text
function SOLVE_CSP(csp, method, time_limit_s):
    t0 ← now()
    if tồn tại var ∈ csp.variables với |csp.domains[var]| = 0:
        return SolveResult("infeasible", {}, calls = 0, backtracks = 0)

    // Lập chỉ mục ràng buộc đôi hai chiều và ràng buộc toàn cục theo phạm vi
    lập bảng arcs[var], self_constraints[var], global_checks_by_var[var]
    deadline ← None nếu time_limit_s = None, ngược lại t0 + time_limit_s
    calls ← 0; backtracks ← 0
    init_domains ← {var: copy(csp.domains[var]) cho mọi var ∈ csp.variables}

    try:
        sol ← BACKTRACK({}, init_domains, depth = 0)
    catch Timeout:
        return SolveResult("timeout", {}, calls, backtracks)

    if sol ≠ None:
        return SolveResult("solved", sol, calls, backtracks)
    return SolveResult("infeasible", {}, calls, backtracks)
```

```text
function IS_CONSISTENT(var, val, assignment, domains):
    for fn ∈ self_constraints[var]:
        if not fn(val, val): return false
    for (other, fn) ∈ arcs[var]:
        if other ∈ assignment and not fn(val, assignment[other]):
            return false
    if global_checks_by_var[var] không rỗng:
        trial ← assignment ∪ {var: val}
        for (_, fn) ∈ global_checks_by_var[var]:
            if not fn(trial, domains):
                return false
    return true
```

```text
function SELECT_VARIABLE(assignment, domains, method):
    unassigned ← [v ∈ csp.variables | v ∉ assignment]
    if method = "bt":
        return unassigned[0]
    if method = "bt_mrv":
        // C8: đếm số giá trị hợp lệ thực tế theo phép gán hiện tại
        return argmin_{v ∈ unassigned} (
            |{w ∈ domains[v] | IS_CONSISTENT(v, w, assignment, domains)}|,
            -degree_unassigned(v, assignment),
            declaration_index(v)
        )
    // method = "bt_mrv_fc": miền đã được Forward Checking lọc sẵn
    return argmin_{v ∈ unassigned} (
        |domains[v]|,
        -degree_unassigned(v, assignment),
        declaration_index(v)
    )
```

```text
function FORWARD_CHECK(var, val, assignment, domains):
    nd ← shallow_copy(domains)
    nd[var] ← [val]
    // 1. Lọc các biến chưa gán kề qua ràng buộc đôi
    for (other, fn) ∈ arcs[var]:
        if other ∈ assignment: continue
        pruned ← [w ∈ nd[other] | fn(val, w)]
        if pruned rỗng: return FAIL
        nd[other] ← pruned
    // 2. Lọc các biến chưa gán trong phạm vi mỗi ràng buộc toàn cục chứa var
    for (ordered_scope, fn) ∈ global_checks_by_var[var]:
        for other ∈ ordered_scope:
            if other ∈ assignment: continue
            pruned ← [w ∈ nd[other] | fn(assignment ∪ {other: w}, nd)]
            if pruned rỗng: return FAIL
            nd[other] ← pruned
    return nd
```

```text
function BACKTRACK(assignment, domains, depth):
    calls ← calls + 1
    if deadline ≠ None and now() ≥ deadline:
        raise Timeout
    if |assignment| = |csp.variables|:
        return copy(assignment)

    var ← SELECT_VARIABLE(assignment, domains, method)
    for val ∈ domains[var]:
        if not IS_CONSISTENT(var, val, assignment, domains):
            continue
        assignment[var] ← val
        next_domains ← domains
        if method = "bt_mrv_fc":
            next_domains ← FORWARD_CHECK(var, val, assignment, domains)
            if next_domains = FAIL:
                xóa var khỏi assignment
                continue                        // cắt nhánh tại chỗ, không gọi đệ quy con
        res ← BACKTRACK(assignment, next_domains, depth + 1)
        if res ≠ None:
            return res
        xóa var khỏi assignment

    if depth > 0:
        backtracks ← backtracks + 1
    return None
```

---

## 3. Tìm đường trên trạng thái `(ô, pin)` và Energy Map (Module M2)

- **Mã nguồn:** `warehouse/energy.py`, `warehouse/search_energy.py`
- **Đặc tả:** §7, §10, §14.2–§14.4 (`ARCHITECTURE.md` §5.9, §5.11, C1, C5).
- **Vị trí:** truy vấn độc lập cho Tab 2 và Exp 1+; **không** được `planner.py` gọi.

### 3.1 Dijkstra ngược dựng Energy Map (`e_g`, `e_K`)

```text
function REVERSE_DIJKSTRA(G, targets):
    // Mô hình entering-cost: đi từ u sang v tốn e(v), nên khi pop v với khoảng cách d
    // sẽ nới lỏng mọi ô kề đi được u bằng d + e(v).
    dist ← {}; heap ← min-heap rỗng; counter ← 0
    for t ∈ targets:
        if passable(t) and t ∉ dist:
            dist[t] ← 0; counter ← counter + 1
            push(heap, (0, counter, t))

    while heap không rỗng:
        (d, _, v) ← pop_min(heap)
        if d > dist[v]: continue
        step_e ← e(v)
        for u ∈ neighbors(G, v):
            cand ← d + step_e
            if u ∉ dist or cand < dist[u]:
                dist[u] ← cand; counter ← counter + 1
                push(heap, (cand, counter, u))
    return dist
```

### 3.2 Hàm sinh trạng thái kế tiếp

```text
function ENERGY_SUCCESSORS(G, c, b, g, B, ρ, μ, K_active, min_energy):
    // min_energy[x] = min(e_g[x], e_K[x]) nếu bật prune_energy_map, ngược lại None
    succs ← []
    for n ∈ neighbors(G, c):                    // lên, xuống, trái, phải
        b2 ← b − e(n)
        if b2 < μ: continue
        if min_energy ≠ None:
            if n ∉ min_energy or b2 − μ < min_energy[n]:
                continue                        // cắt tỉa energy map (đặc tả §7)
        thêm (n, b2, g + τ(n), action="move") vào succs

    if c ∈ K_active and b < B:
        b2 ← min(B, b + ρ)
        thêm (c, b2, g + 1, action="charge") vào succs
    return succs
```

### 3.3 Tìm đường trên `(ô, pin)` (trình bày cho UCS / A* và quy tắc cho BFS / DFS / Greedy)

```text
function INSERT_PARETO(entries, b, g):
    if tồn tại (b′, g′) ∈ entries với b′ ≥ b và g′ ≤ g:
        return false                            // bị trội
    loại khỏi entries mọi (b′, g′) có b ≥ b′ và g ≤ g′
    thêm (b, g) vào entries
    return true
```

```text
function ENERGY_SEARCH(instance, start, b_start, goal, algo,
                       prune_energy_map, prune_dominance, b_max):
    kiểm tra hợp lệ (algo, μ ≤ b_start ≤ B, ρ ≥ 1, μ ≥ 0)
    t0 ← now()
    if not passable(start) or not passable(goal):
        return EnergySearchResult(found=false, outcome="no_path", expanded=0, states_generated=0)

    K_active ← {s.cell | s ∈ active_stations(instance)}
    if prune_energy_map:
        e_g ← REVERSE_DIJKSTRA(G, [goal])
        e_K ← REVERSE_DIJKSTRA(G, K_active)
        min_energy[c] ← min(e_g[c], e_K[c])     // vắng mặt nếu không tới được cả hai
    else:
        min_energy ← None

    // Lưu mọi nút đã đẩy trong mảng append-only `nodes` theo chỉ số cha để truy ngược an toàn
    nodes ← [Node(cell=start, battery=b_start, g=0, parent=-1, action="start")]
    // Dưới đây minh họa nhánh UCS (use_h=false) và A* (use_h=true):
    heap ← min-heap chứa [(h(start, goal) nếu use_h ngược lại 0, counter=0, idx=0)]
    expanded ← 0
    if prune_dominance:
        pushed_pareto[start] ← [(b_start, 0)]; expanded_at ← {}
    else:
        best_g[(start, b_start)] ← 0; closed_exact ← ∅

    while heap không rỗng:
        (_, _, idx) ← pop_min(heap)
        (c, b, g) ← (nodes[idx].cell, nodes[idx].battery, nodes[idx].g)

        if prune_dominance:
            if not INSERT_PARETO(expanded_at[c], b, g):
                continue
        else:
            if (c, b) ∈ closed_exact: continue
            closed_exact ← closed_exact ∪ {(c, b)}

        expanded ← expanded + 1
        if c = goal:
            elapsed_ms ← (now() − t0) · 1000
            return reconstruct_found(nodes, idx, expanded, elapsed_ms)
            // outcome = "with_charge" nếu có ≥ 1 hành động charge, ngược lại "no_charge"
            // path loại các ô lặp liên tiếp do sạc; states giữ đầy đủ chuỗi (c, b)

        for (nxt, b2, ng, act) ∈ ENERGY_SUCCESSORS(G, c, b, g, B, ρ, μ, K_active, min_energy):
            if prune_dominance:
                if not INSERT_PARETO(pushed_pareto[nxt], b2, ng):
                    continue                    // nút chắc chắn bị trội khi pop
            else:
                if (nxt, b2) ∈ closed_exact or ng ≥ best_g.get((nxt, b2), +∞):
                    continue
                best_g[(nxt, b2)] ← ng
            nxt_idx ← len(nodes)
            thêm Node(nxt, b2, ng, parent=idx, action=act) vào nodes
            prio ← ng + h(nxt, goal) nếu use_h ngược lại ng
            counter ← counter + 1
            push(heap, (prio, counter, nxt_idx))

    elapsed_ms ← (now() − t0) · 1000            // đo thời gian kết thúc trước bước phân loại M1
    if BFS(G, start, goal).found:
        return EnergySearchResult(found=false, outcome="insufficient_battery",
                                  expanded=expanded, states_generated=len(nodes), time_ms=elapsed_ms)
    return EnergySearchResult(found=false, outcome="no_path",
                              expanded=expanded, states_generated=len(nodes), time_ms=elapsed_ms)
```

- **Khác biệt cho 3 thuật toán còn lại trên cùng không gian `(ô, pin)`:**
  - **BFS:** dùng hàng đợi FIFO; cắt tỉa trội chỉ so pin (`b ≤ max_expanded_b[c]` khi pop và `b2 ≤ max_pushed_b[nxt]` khi push); không cắt tỉa trội thì dùng tập `closed_exact` / `pushed_exact`.
  - **DFS:** dùng ngăn xếp LIFO, đẩy ngược `reverse(ENERGY_SUCCESSORS(...))`; cắt tỉa trội bỏ trạng thái khi `b ≤ max_expanded_b[c]` (và bỏ push nếu đã bị `max_expanded_b[nxt]` chặn).
  - **Greedy:** dùng min-heap theo `(h(c, goal), counter, idx)`; cắt tỉa trội theo pin `max_expanded_b` / `max_pushed_b` tương tự BFS.

---

## 4. Hàm chuyển pin `F_a`, `ACTIVITY` và `BATTERY_OK` (Module M5)

- **Mã nguồn:** `warehouse/battery.py`, `warehouse/scheduling_energy.py`
- **Đặc tả:** §8.1–§8.2, §8.6, §10 (`ARCHITECTURE.md` §5.10, §5.12).

### 4.1 Hàm chuyển pin một slot `F_a(b)`

```text
function TRANSITION(a, cost, b, L, B, ρ, μ):
    // cost = (τ_a, E1, E2) lấy từ bảng chặng M1
    if a.kind = "idle":
        return Transition(feasible=true, b_end=b, b_station=None, Δ=0, b_after=None, dur=0)

    if cost.τ > L:
        return Transition(feasible=false, ...)

    if a.kind = "direct":
        b_end ← b − cost.E2
        if b_end < μ:
            return Transition(feasible=false, b_end=b_end, ...)
        return Transition(feasible=true, b_end=b_end, b_station=None, Δ=0, b_after=None, dur=cost.τ)

    // Hoạt động có ghé trạm: pre(t, k), post(t, k), charge(k)
    b1 ← b − cost.E1                            // pin khi tới trạm
    if b1 < μ:
        return Transition(feasible=false, b_station=b1, ...)

    need ← ⌈(B − b1) / ρ⌉ = (B − b1 + ρ − 1) div ρ
    Δ ← min(need, L − cost.τ)                   // sạc tối đa trong thời gian dư (Tính chất 2)
    b2 ← min(B, b1 + ρ · Δ)                     // pin sau khi sạc
    b_end ← b2 − cost.E2                        // pin khi về depot
    if b_end < μ:
        return Transition(feasible=false, b_end=b_end, b_station=b1, Δ=0, b_after=b2, dur=cost.τ)

    return Transition(feasible=true, b_end=b_end, b_station=b1, Δ=Δ, b_after=b2, dur=cost.τ + Δ)
```

### 4.2 Xác định hoạt động đã biết `ACTIVITY` (quy tắc v2 tránh lỗi bản v1)

```text
function ACTIVITY(r, j, robot_x_vars, y_var, assignment, domains):
    // 1. Có biến task X_t đã gán vào đúng (r, j)
    for xv ∈ robot_x_vars:
        if xv ∈ assignment and assignment[xv] = (r, j, a):
            return a

    // 2. Biến sạc Y_(r, j) đã được gán
    if y_var ∈ assignment:
        y_val ← assignment[y_var]
        if y_val ≠ None:
            return Activity(kind="charge", station=y_val)
        // 3. Y_(r, j) = None chỉ là idle khi KHÔNG còn task chưa gán nào có (r, j, ·) trong miền
        for xv ∈ robot_x_vars:
            if xv ∉ assignment:
                for (rx, jx, _) ∈ domains[xv]:
                    if rx = r and jx = j:
                        return UNKNOWN          // không được coi sớm là idle (lỗi v1, đặc tả §8.6)
        return Activity(kind="idle")

    // 4. Mọi trường hợp khác
    return UNKNOWN
```

### 4.3 Ràng buộc pin theo chuỗi `BATTERY_OK` (Global Check C5)

```text
function BATTERY_OK(r, assignment, domains, partial_check):
    if not partial_check and scope(r) ⊄ keys(assignment):
        return true                             // chỉ kiểm tra khi đã gán đủ phạm vi của robot r

    b ← b0(r)
    for j ← 1 to m:
        if refill:
            b ← B_max(r)
        a ← ACTIVITY(r, j, robot_x_vars(r), Y_(r, j), assignment, domains)
        if a = UNKNOWN:
            b ← min(B_max(r), b + ρ · L_j)      // cận trên lạc quan một slot (Tính chất 3)
        else:
            cost ← cost_cache[a]                // nếu không có chặng hợp lệ -> return false
            tr ← TRANSITION(a, cost, b, L_j, B_max(r), ρ, μ)
            if not tr.feasible:
                return false
            b ← tr.b_end
    return true
```

---

## 5. Chẩn đoán vô nghiệm 5 bước (Module M6)

- **Mã nguồn:** `warehouse/planner.py::diagnose_detail`
- **Đặc tả:** §9, §14.3 (`ARCHITECTURE.md` §5.6, C3).
- **Nguyên tắc:** chỉ dùng bảng chặng M1, lọc miền M5 và bộ giải CSP M3; **không** gọi tìm đường có pin M2 (`search_energy`). Dừng ngay ở bước đầu tiên khớp.

```text
function DIAGNOSE_DETAIL(instance, legs, method, time_limit_s):
    // Bước 1: lọc miền đơn U1–U2 (chưa xét pin)
    doms_no_bat ← task_domains(instance, legs, battery_filter = false)
    empty1 ← [t.id cho t ∈ instance.tasks nếu doms_no_bat[t.id] rỗng]
    if empty1 không rỗng:
        return Diagnosis(code="task_time_or_base", step=1, tasks=empty1)

    // Bước 2: lọc thêm U3 (pin khả thi tại cận trên b̄_j(r))
    doms_bat ← task_domains(instance, legs, battery_filter = true)
    empty2 ← [t.id cho t ∈ instance.tasks nếu doms_bat[t.id] rỗng]
    if empty2 không rỗng:
        return Diagnosis(code="task_battery", step=2, tasks=empty2)

    // Bước 3: bỏ toàn bộ ràng buộc pin (giải CSP Base)
    base_res ← SOLVE_CSP(build_base_csp(instance, legs), method, time_limit_s)
    if base_res.status = "timeout":
        return Diagnosis(code="inconclusive", step=None)
    if base_res.status = "infeasible":
        return Diagnosis(code="base_infeasible", step=3)

    // Bước 4: bỏ ràng buộc độc quyền trạm C4 (chỉ chạy khi có ≥ 1 trạm đang bật)
    K_active ← active_stations(instance)
    if K_active không rỗng:
        relaxed_res ← SOLVE_CSP(build_energy_csp(instance, legs, drop_station = true),
                                method, time_limit_s)
        if relaxed_res.status = "timeout":
            return Diagnosis(code="inconclusive", step=None)
        if relaxed_res.status = "solved":
            return Diagnosis(code="station_shortage", step=4)

    // Bước 5: còn lại là thiếu pin theo chuỗi slot
    return Diagnosis(code="chain_battery", step=5, no_stations = (K_active rỗng))
```
