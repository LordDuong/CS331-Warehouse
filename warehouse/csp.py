"""Bộ giải bài toán thỏa mãn ràng buộc CSP tổng quát — Module M3 (đặc tả §8.6, §14.3–§14.4).

Hỗ trợ ba phương pháp tìm kiếm tự cài đặt (không dùng thư viện CSP):
- ``"bt"``: Backtracking thuần — chọn biến chưa gán đầu tiên theo thứ tự khai báo.
- ``"bt_mrv"``: Backtracking + MRV (Minimum Remaining Values) — chọn biến có ít giá trị
  hợp lệ nhất so với phép gán hiện tại (ARCHITECTURE C8), phá hòa theo bậc lớn nhất tới
  các biến chưa gán rồi theo thứ tự khai báo.
- ``"bt_mrv_fc"``: Backtracking + MRV + Forward Checking — sau mỗi phép gán, cắt tỉa miền
  của các biến chưa gán liên quan qua cả ràng buộc đôi và ràng buộc toàn cục; phá nhánh
  ngay nếu có miền bị xóa rỗng (wipe-out) mà không gọi đệ quy thêm.

Tính đầy đủ (completeness):
- Khi không vượt quá ``time_limit_s``, bộ giải duyệt đầy đủ cây tìm kiếm (với các cắt tỉa
  an toàn) nên phân biệt rạch ròi giữa ``"solved"`` (tìm thấy lời giải thỏa mọi ràng buộc),
  ``"infeasible"`` (đã chứng minh không tồn tại lời giải) và ``"timeout"`` (hết thời gian,
  chưa kết luận, trả về phép gán rỗng ``{}``).
- Kiểm tra ràng buộc toàn cục trên phép gán dở dang (``global_checks``) và Forward Checking
  trên chúng vẫn giữ nguyên tính đầy đủ nếu mỗi hàm kiểm tra chỉ trả về ``False`` khi mọi
  phép hoàn tất đều chắc chắn vi phạm, và kiểm tra chính xác khi mọi biến trong phạm vi đã
  được gán. Ví dụ với ràng buộc pin ``BATTERY_OK`` (đặc tả §8.6), nhờ Tính chất 1 (đơn điệu
  của hàm chuyển pin) và Tính chất 3 (cận trên pin sau một slot chưa biết), việc thay các
  slot chưa biết bằng cận trên lạc quan không bao giờ loại bỏ một lời giải hợp lệ nào.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from warehouse.models import CSP, SolveResult, Var

METHODS: tuple[str, ...] = ("bt", "bt_mrv", "bt_mrv_fc")

_BinaryFn = Callable[[Any, Any], bool]
_GlobalFn = Callable[[dict[Any, Any], dict[Any, Any]], bool]
_IndexedGlobal = tuple[tuple[Var, ...], _GlobalFn]


class _Timeout(Exception):
    """Ngoại lệ nội bộ dùng để ngắt đệ quy ngay khi vượt giới hạn thời gian."""


def _flip(fn: _BinaryFn) -> _BinaryFn:
    """Đảo thứ tự hai đối số của ràng buộc đôi cho cung ngược (y, x)."""

    def _flipped(val_y: Any, val_x: Any) -> bool:
        return fn(val_x, val_y)

    return _flipped


def _validate_csp(csp: CSP, method: str) -> None:
    """Kiểm tra tính hợp lệ của phương pháp và cấu trúc CSP trước khi giải (ARCHITECTURE §5.4)."""
    if method not in METHODS:
        supported = ", ".join(METHODS)
        raise ValueError(f"Phương pháp giải CSP không hợp lệ: {method!r}. Chỉ hỗ trợ: {supported}.")

    seen: set[Var] = set()
    for var in csp.variables:
        if var in seen:
            raise ValueError(f"Danh sách biến CSP chứa biến trùng lặp: {var!r}.")
        seen.add(var)

    for var in csp.variables:
        if var not in csp.domains:
            raise ValueError(f"Biến CSP {var!r} chưa được khai báo miền giá trị.")

    for var_x, var_y, _fn in csp.binary_constraints:
        if var_x not in seen:
            raise ValueError(f"Ràng buộc đôi tham chiếu biến không tồn tại trong CSP: {var_x!r}.")
        if var_y not in seen:
            raise ValueError(f"Ràng buộc đôi tham chiếu biến không tồn tại trong CSP: {var_y!r}.")

    for scope, _fn in csp.global_checks:
        for var in scope:
            if var not in seen:
                raise ValueError(
                    f"Ràng buộc toàn cục tham chiếu biến không tồn tại trong CSP: {var!r}."
                )


def solve(
    csp: CSP,
    method: str,
    time_limit_s: float | None = 10,
) -> SolveResult:
    """Giải bài toán CSP bằng ``bt``, ``bt_mrv`` hoặc ``bt_mrv_fc`` (đặc tả §8.6, §14.3–§14.4).

    Thực hiện quy ước đo §14.4 và làm rõ hợp đồng C7–C8:
    - Miền rỗng ngay từ đầu trả về ``status="infeasible"`` với ``calls=0``, ``backtracks=0``.
    - ``calls`` tăng thêm 1 mỗi lần bước vào hàm đệ quy.
    - ``backtracks`` tăng thêm 1 mỗi lần một lời gọi đệ quy **khác gốc** (``depth > 0``)
      trả về thất bại cho lời gọi cha; thất bại tại nút gốc không tính là backtrack (C7).
    - ``bt_mrv`` đếm số giá trị hợp lệ theo phép gán hiện tại (gồm cả ``global_checks``, C8);
      ``bt_mrv_fc`` dùng kích thước miền đã được Forward Checking lọc sẵn. Hòa về kích thước
      được phá theo bậc lớn hơn tới các biến chưa gán, rồi theo thứ tự khai báo.
    - Không bao giờ sửa ``csp.domains`` hay các danh sách đầu vào; miền được sao chép theo
      cơ chế copy-on-write ở mỗi nhánh.
    - ``time_limit_s=None`` nghĩa là không giới hạn thời gian; ``time_limit_s=0`` sẽ báo
      ``timeout`` ngay ở lời gọi đệ quy đầu tiên.

    Args:
        csp: Đối tượng ``CSP`` gồm danh sách biến, miền, ràng buộc đôi và ràng buộc toàn cục.
        method: Tên phương pháp trong ``METHODS`` (``"bt"``, ``"bt_mrv"``, ``"bt_mrv_fc"``).
        time_limit_s: Giới hạn thời gian tính bằng giây, hoặc ``None`` nếu không giới hạn.

    Returns:
        ``SolveResult`` chứa trạng thái (``solved`` | ``infeasible`` | ``timeout``), phép gán
        (``{}`` nếu không tìm thấy lời giải), ``calls``, ``backtracks`` và ``time_ms``.

    Raises:
        ValueError: Nếu ``method`` không hợp lệ hoặc cấu trúc ``csp`` thiếu miền / sai biến.
    """
    _validate_csp(csp, method)

    t0 = time.perf_counter()
    variables = list(csp.variables)
    n_vars = len(variables)

    # C7: nếu bất kỳ biến nào có miền rỗng ban đầu thì kết luận vô nghiệm ngay với calls=0.
    if any(len(csp.domains[var]) == 0 for var in variables):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SolveResult(
            method=method,
            status="infeasible",
            assignment={},
            calls=0,
            backtracks=0,
            time_ms=elapsed_ms,
        )

    order_index: dict[Var, int] = {var: idx for idx, var in enumerate(variables)}
    arcs: dict[Var, list[tuple[Var, _BinaryFn]]] = {var: [] for var in variables}
    self_constraints: dict[Var, list[_BinaryFn]] = {var: [] for var in variables}

    for var_x, var_y, fn in csp.binary_constraints:
        if var_x == var_y:
            self_constraints[var_x].append(fn)
        else:
            arcs[var_x].append((var_y, fn))
            arcs[var_y].append((var_x, _flip(fn)))

    # Lập chỉ mục global_checks theo từng biến thuộc scope với thứ tự khai báo cố định
    # để vừa không gọi ngoài scope, vừa duyệt biến chưa gán trong FC một cách xác định.
    global_checks_by_var: dict[Var, list[_IndexedGlobal]] = {var: [] for var in variables}
    for scope, fn in csp.global_checks:
        scope_set = set(scope)
        ordered_scope = tuple(var for var in variables if var in scope_set)
        indexed: _IndexedGlobal = (ordered_scope, fn)
        for var in ordered_scope:
            global_checks_by_var[var].append(indexed)

    deadline = None if time_limit_s is None else t0 + time_limit_s
    use_fc = method == "bt_mrv_fc"
    calls = 0
    backtracks = 0

    def _is_consistent(
        var: Var,
        val: Any,
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
    ) -> bool:
        for self_fn in self_constraints[var]:
            if not self_fn(val, val):
                return False
        for other, fn in arcs[var]:
            if other in assignment and not fn(val, assignment[other]):
                return False
        checks = global_checks_by_var[var]
        if checks:
            trial = {**assignment, var: val}
            for _scope, fn in checks:
                if not fn(trial, domains):
                    return False
        return True

    def _degree(var: Var, assignment: dict[Var, Any]) -> int:
        return sum(1 for other, _fn in arcs[var] if other not in assignment)

    def _select_variable(
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
    ) -> Var:
        unassigned = [var for var in variables if var not in assignment]
        if method == "bt":
            return unassigned[0]
        if method == "bt_mrv":
            # C8: MRV không kèm FC phải đếm số giá trị hợp lệ thực tế so với phép gán hiện tại.
            def mrv_key(var: Var) -> tuple[int, int, int]:
                legal = sum(1 for w in domains[var] if _is_consistent(var, w, assignment, domains))
                return (legal, -_degree(var, assignment), order_index[var])

            return min(unassigned, key=mrv_key)

        # Với bt_mrv_fc, miền đã được lọc ở các bước trước nên len(domains[var]) là cỡ MRV.
        def fc_key(var: Var) -> tuple[int, int, int]:
            return (len(domains[var]), -_degree(var, assignment), order_index[var])

        return min(unassigned, key=fc_key)

    def _forward_check(
        var: Var,
        val: Any,
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
    ) -> dict[Var, list[Any]] | None:
        # Copy-on-write: chỉ sao chép cạn dict và thay mới danh sách miền của biến bị lọc.
        nd = dict(domains)
        nd[var] = [val]
        for other, fn in arcs[var]:
            if other in assignment:
                continue
            pruned = [w for w in nd[other] if fn(val, w)]
            if not pruned:
                return None
            nd[other] = pruned
        for ordered_scope, fn in global_checks_by_var[var]:
            for other in ordered_scope:
                if other in assignment:
                    continue
                pruned = [w for w in nd[other] if fn({**assignment, other: w}, nd)]
                if not pruned:
                    return None
                nd[other] = pruned
        return nd

    def _recurse(
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
        depth: int,
    ) -> dict[Var, Any] | None:
        nonlocal calls, backtracks
        calls += 1
        # Dùng >= để time_limit_s=0 luôn timeout chắc chắn ngay lời gọi đầu tiên.
        if deadline is not None and time.perf_counter() >= deadline:
            raise _Timeout
        if len(assignment) == n_vars:
            return dict(assignment)

        var = _select_variable(assignment, domains)
        for val in domains[var]:
            if not _is_consistent(var, val, assignment, domains):
                continue
            assignment[var] = val
            next_domains = domains
            if use_fc:
                pruned_domains = _forward_check(var, val, assignment, domains)
                if pruned_domains is None:
                    # Miền bị xóa rỗng: quay lui tại chỗ, không tạo lời gọi đệ quy con.
                    del assignment[var]
                    continue
                next_domains = pruned_domains
            result = _recurse(assignment, next_domains, depth + 1)
            if result is not None:
                return result
            del assignment[var]

        # C7: thất bại tại nút gốc (depth == 0) không được tính là một lần backtrack.
        if depth > 0:
            backtracks += 1
        return None

    init_domains: dict[Var, list[Any]] = {var: list(csp.domains[var]) for var in variables}
    try:
        solution = _recurse({}, init_domains, 0)
    except _Timeout:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SolveResult(
            method=method,
            status="timeout",
            assignment={},
            calls=calls,
            backtracks=backtracks,
            time_ms=elapsed_ms,
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if solution is not None:
        return SolveResult(
            method=method,
            status="solved",
            assignment=solution,
            calls=calls,
            backtracks=backtracks,
            time_ms=elapsed_ms,
        )
    return SolveResult(
        method=method,
        status="infeasible",
        assignment={},
        calls=calls,
        backtracks=backtracks,
        time_ms=elapsed_ms,
    )
