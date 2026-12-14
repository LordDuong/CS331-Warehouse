"""M2 – Bộ giải CSP tổng quát. Tự cài, không dùng thư viện CSP.

Ba phương pháp:
    "bt"      Backtracking thuần (thứ tự biến cố định, không suy diễn)
    "mrv"     Backtracking + MRV (chọn biến còn ít giá trị nhất)
    "mrv_fc"  Backtracking + MRV + Forward Checking

Kết quả phân biệt rõ 3 trạng thái:
    "solved"      có lời giải
    "infeasible"  đã duyệt hết → CHỨNG MINH vô nghiệm
    "timeout"     hết giới hạn thời gian → CHƯA kết luận
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Hashable

Var = Hashable
Value = Any
Check = Callable[[Value, Value], bool]

METHODS = ("bt", "mrv", "mrv_fc")


@dataclass
class Constraint:
    """Ràng buộc đôi giữa x và y: check(giá_trị_x, giá_trị_y) phải đúng."""
    x: Var
    y: Var
    check: Check
    name: str = ""


@dataclass
class CSP:
    variables: list[Var]
    domains: dict[Var, list[Value]]
    constraints: list[Constraint] = field(default_factory=list)

    def __post_init__(self):
        self.arcs: dict[Var, list[tuple[Var, Check]]] = {v: [] for v in self.variables}
        for c in self.constraints:
            self.arcs[c.x].append((c.y, c.check))
            self.arcs[c.y].append((c.x, lambda b, a, f=c.check: f(a, b)))

    def consistent(self, var: Var, val: Value, assignment: dict) -> bool:
        for other, check in self.arcs[var]:
            if other in assignment and not check(val, assignment[other]):
                return False
        return True


@dataclass
class CSPResult:
    method: str
    status: str
    assignment: dict = field(default_factory=dict)
    recursive_calls: int = 0
    backtracks: int = 0
    runtime_ms: float = 0.0

    @property
    def solved(self) -> bool:
        return self.status == "solved"

    def as_row(self) -> dict:
        return {"method": self.method, "status": self.status, "recursive_calls": self.recursive_calls,
                "backtracks": self.backtracks, "runtime_ms": round(self.runtime_ms, 3)}


class _Timeout(Exception):
    pass


def solve(csp: CSP, method: str = "mrv_fc", time_limit: float | None = None,
          value_order: Callable[[Var, list[Value]], list[Value]] | None = None) -> CSPResult:
    """Giải CSP. time_limit tính bằng giây (None = không giới hạn)."""
    if method not in METHODS:
        raise ValueError(f"Phương pháp không hỗ trợ: {method}. Chọn trong {METHODS}")
    use_mrv = method in ("mrv", "mrv_fc")
    use_fc = method == "mrv_fc"
    stats = {"calls": 0, "backtracks": 0}
    t0 = time.perf_counter()
    deadline = None if time_limit is None else t0 + time_limit
    order_index = {v: i for i, v in enumerate(csp.variables)}

    def select(assignment: dict, domains: dict) -> Var:
        unassigned = [v for v in csp.variables if v not in assignment]
        if not use_mrv:
            return unassigned[0]
        # MRV, hoà thì degree (nhiều ràng buộc với biến chưa gán hơn), rồi theo thứ tự khai báo
        def key(v):
            degree = sum(1 for o, _ in csp.arcs[v] if o not in assignment)
            return (len(domains[v]), -degree, order_index[v])
        return min(unassigned, key=key)

    def values(var: Var, domains: dict) -> list:
        vals = list(domains[var])
        return value_order(var, vals) if value_order else vals

    def recurse(assignment: dict, domains: dict) -> dict | None:
        stats["calls"] += 1
        if deadline is not None and time.perf_counter() > deadline:
            raise _Timeout
        if len(assignment) == len(csp.variables):
            return dict(assignment)
        var = select(assignment, domains)
        for val in values(var, domains):
            if not csp.consistent(var, val, assignment):
                continue
            assignment[var] = val
            new_domains = domains
            ok = True
            if use_fc:
                new_domains = dict(domains)
                new_domains[var] = [val]
                for other, check in csp.arcs[var]:
                    if other in assignment:
                        continue
                    pruned = [w for w in new_domains[other] if check(val, w)]
                    if not pruned:
                        ok = False
                        break
                    new_domains[other] = pruned
            if ok:
                result = recurse(assignment, new_domains)
                if result is not None:
                    return result
            del assignment[var]
        stats["backtracks"] += 1
        return None

    init_domains = {v: list(csp.domains[v]) for v in csp.variables}
    try:
        if any(len(d) == 0 for d in init_domains.values()):
            status, sol = "infeasible", None
        else:
            sol = recurse({}, init_domains)
            status = "solved" if sol is not None else "infeasible"
    except _Timeout:
        status, sol = "timeout", None
    return CSPResult(method, status, sol or {}, stats["calls"], stats["backtracks"],
                     (time.perf_counter() - t0) * 1000)
