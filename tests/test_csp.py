"""Kiểm thử đơn vị cho bộ giải CSP tổng quát warehouse/csp.py (MS02, đặc tả §8.6, §14.3–§14.4)."""

from __future__ import annotations

import copy
import random
from collections.abc import Callable
from typing import Any

import pytest

from warehouse.csp import METHODS, solve
from warehouse.models import CSP, BinaryConstraint, GlobalCheck, Var


def _neq(a: Any, b: Any) -> bool:
    return bool(a != b)


def _triangle_2_coloring() -> CSP:
    """Đồ thị tam giác X-Y-Z tô 2 màu — vô nghiệm, dùng kiểm tra số đếm tính tay."""
    return CSP(
        variables=["X", "Y", "Z"],
        domains={"X": [1, 2], "Y": [1, 2], "Z": [1, 2]},
        binary_constraints=[("X", "Y", _neq), ("Y", "Z", _neq), ("X", "Z", _neq)],
    )


def _global_sum_csp(limit: int) -> CSP:
    """Ba biến a, b, c miền [3, 2, 1] với ràng buộc toàn cục tổng ≤ limit."""
    scope = frozenset({"a", "b", "c"})

    def check_sum(asgn: dict[Any, Any], _domains: dict[Any, Any]) -> bool:
        return sum(asgn.values()) <= limit

    return CSP(
        variables=["a", "b", "c"],
        domains={"a": [3, 2, 1], "b": [3, 2, 1], "c": [3, 2, 1]},
        global_checks=[(scope, check_sum)],
    )


def _queens_non_attacking(row_diff: int) -> Callable[[int, int], bool]:
    def _ok(col_i: int, col_j: int) -> bool:
        return col_i != col_j and abs(col_i - col_j) != row_diff

    return _ok


def _n_queens_csp(n: int) -> CSP:
    variables: list[Var] = list(range(n))
    domains: dict[Var, list[Any]] = {r: list(range(n)) for r in range(n)}
    constraints: list[BinaryConstraint] = []
    for i in range(n):
        for j in range(i + 1, n):
            constraints.append((i, j, _queens_non_attacking(j - i)))
    return CSP(variables=variables, domains=domains, binary_constraints=constraints)


def _australia_csp(colors: list[str]) -> CSP:
    variables: list[Var] = ["WA", "NT", "Q", "NSW", "V", "SA", "T"]
    domains: dict[Var, list[Any]] = {v: list(colors) for v in variables}
    edges = [
        ("WA", "NT"),
        ("WA", "SA"),
        ("NT", "SA"),
        ("NT", "Q"),
        ("SA", "Q"),
        ("SA", "NSW"),
        ("SA", "V"),
        ("Q", "NSW"),
        ("NSW", "V"),
    ]
    constraints: list[BinaryConstraint] = [(u, v, _neq) for u, v in edges]
    return CSP(variables=variables, domains=domains, binary_constraints=constraints)


def _pigeonhole_csp(n: int) -> CSP:
    """Bài toán ngăn kéo Dirichlet: n + 1 biến khác nhau từng đôi một trên n giá trị."""
    variables: list[Var] = list(range(n + 1))
    domains: dict[Var, list[Any]] = {v: list(range(n)) for v in variables}
    constraints: list[BinaryConstraint] = [
        (i, j, _neq) for i in range(n + 1) for j in range(i + 1, n + 1)
    ]
    return CSP(variables=variables, domains=domains, binary_constraints=constraints)


def _random_graph_coloring_csp(seed: int) -> CSP:
    rng = random.Random(seed)
    n_nodes = rng.randint(5, 8)
    n_colors = rng.randint(2, 4)
    edge_p = rng.choice((0.35, 0.5, 0.65))
    variables: list[Var] = [f"V{i}" for i in range(n_nodes)]
    domains: dict[Var, list[Any]] = {v: list(range(n_colors)) for v in variables}
    constraints: list[BinaryConstraint] = []
    for i in range(n_nodes):
        for j in range(i + 1, n_nodes):
            if rng.random() < edge_p:
                constraints.append((variables[i], variables[j], _neq))
    return CSP(variables=variables, domains=domains, binary_constraints=constraints)


def _assert_valid_solution(csp: CSP, assignment: dict[Any, Any]) -> None:
    assert set(assignment.keys()) == set(csp.variables)
    for var in csp.variables:
        assert assignment[var] in csp.domains[var]
    for var_x, var_y, fn in csp.binary_constraints:
        assert fn(assignment[var_x], assignment[var_y])
    singleton_domains = {var: [assignment[var]] for var in csp.variables}
    for _scope, fn in csp.global_checks:
        assert fn(assignment, singleton_domains)


# ---------------------------------------------------------------------------
# 1. Số đếm tính tay chính xác (MS02 §5.1)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "expected_calls", "expected_backtracks"),
    [
        ("bt", 5, 4),
        ("bt_mrv", 5, 4),
        ("bt_mrv_fc", 3, 2),
    ],
)
def test_hand_traced_triangle_2_coloring(
    method: str, expected_calls: int, expected_backtracks: int
) -> None:
    res = solve(_triangle_2_coloring(), method, time_limit_s=None)
    assert res.method == method
    assert res.status == "infeasible"
    assert res.assignment == {}
    assert res.calls == expected_calls
    assert res.backtracks == expected_backtracks
    assert res.time_ms >= 0.0


@pytest.mark.parametrize(
    ("method", "expected_calls", "expected_backtracks"),
    [
        ("bt", 8, 4),
        ("bt_mrv", 8, 4),
        ("bt_mrv_fc", 5, 1),
    ],
)
def test_hand_traced_global_sum_le_3(
    method: str, expected_calls: int, expected_backtracks: int
) -> None:
    res = solve(_global_sum_csp(3), method, time_limit_s=None)
    assert res.method == method
    assert res.status == "solved"
    assert res.assignment == {"a": 1, "b": 1, "c": 1}
    assert res.calls == expected_calls
    assert res.backtracks == expected_backtracks
    assert res.time_ms >= 0.0


@pytest.mark.parametrize(
    ("method", "expected_calls", "expected_backtracks"),
    [
        ("bt", 4, 3),
        ("bt_mrv", 4, 3),
        ("bt_mrv_fc", 2, 1),
    ],
)
def test_hand_traced_global_sum_le_2(
    method: str, expected_calls: int, expected_backtracks: int
) -> None:
    res = solve(_global_sum_csp(2), method, time_limit_s=None)
    assert res.method == method
    assert res.status == "infeasible"
    assert res.assignment == {}
    assert res.calls == expected_calls
    assert res.backtracks == expected_backtracks
    assert res.time_ms >= 0.0


# ---------------------------------------------------------------------------
# 2. N-queens n = 1..8 (MS02 §5.2)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("n", range(1, 9))
def test_n_queens_1_to_8_all_methods_agree(n: int) -> None:
    csp = _n_queens_csp(n)
    expected_status = "infeasible" if n in (2, 3) else "solved"
    for method in METHODS:
        res = solve(csp, method, time_limit_s=None)
        assert res.status == expected_status
        if expected_status == "solved":
            _assert_valid_solution(csp, res.assignment)
            cols = [res.assignment[r] for r in range(n)]
            assert len(set(cols)) == n
        else:
            assert res.assignment == {}


# ---------------------------------------------------------------------------
# 3. Australia map colouring (AIMA) (MS02 §5.3)
# ---------------------------------------------------------------------------


def test_australia_map_coloring_3_and_2_colors() -> None:
    csp_3 = _australia_csp(["R", "G", "B"])
    csp_2 = _australia_csp(["R", "G"])
    for method in METHODS:
        res_3 = solve(csp_3, method, time_limit_s=None)
        assert res_3.status == "solved"
        _assert_valid_solution(csp_3, res_3.assignment)

        res_2 = solve(csp_2, method, time_limit_s=None)
        assert res_2.status == "infeasible"
        assert res_2.assignment == {}


# ---------------------------------------------------------------------------
# 4. Miền rỗng ban đầu (MS02 §5.4, C7)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("empty_var", ["A", "C"])
def test_empty_initial_domain_returns_zero_calls_and_backtracks(
    method: str, empty_var: str
) -> None:
    domains: dict[Var, list[Any]] = {"A": [1, 2], "B": [1, 2], "C": [1, 2]}
    domains[empty_var] = []
    csp = CSP(
        variables=["A", "B", "C"],
        domains=domains,
        binary_constraints=[("A", "B", _neq)],
    )
    res = solve(csp, method, time_limit_s=None)
    assert res.status == "infeasible"
    assert res.assignment == {}
    assert res.calls == 0
    assert res.backtracks == 0


# ---------------------------------------------------------------------------
# 5. Phân biệt timeout với vô nghiệm (MS02 §5.5)
# ---------------------------------------------------------------------------


def test_pigeonhole_infeasible_vs_timeout() -> None:
    csp_5 = _pigeonhole_csp(5)
    for method in METHODS:
        res_5 = solve(csp_5, method, time_limit_s=None)
        assert res_5.status == "infeasible"
        assert res_5.assignment == {}

    csp_10 = _pigeonhole_csp(10)
    res_10 = solve(csp_10, "bt", time_limit_s=0.01)
    assert res_10.status == "timeout"
    assert res_10.assignment == {}
    assert res_10.calls >= 1


@pytest.mark.parametrize("method", METHODS)
def test_zero_time_limit_times_out_immediately(method: str) -> None:
    trivial = CSP(variables=["X"], domains={"X": [1]})
    for csp in (trivial, _australia_csp(["R", "G", "B"]), _triangle_2_coloring()):
        res = solve(csp, method, time_limit_s=0)
        assert res.status == "timeout"
        assert res.assignment == {}
        assert res.calls == 1
        assert res.backtracks == 0


# ---------------------------------------------------------------------------
# 6. Không sửa đổi miền đầu vào của CSP (MS02 §5.6)
# ---------------------------------------------------------------------------


def test_input_csp_domains_unchanged_after_solving() -> None:
    for limit in (3, 2):
        csp = CSP(
            variables=["a", "b", "c", "d"],
            domains={"a": [3, 2, 1], "b": [3, 2, 1], "c": [3, 2, 1], "d": [1, 2]},
            binary_constraints=[("a", "d", _neq), ("b", "d", _neq)],
            global_checks=[
                (
                    frozenset({"a", "b", "c"}),
                    lambda asgn, _doms, lim=limit: (
                        sum(asgn[k] for k in asgn if k in {"a", "b", "c"}) <= lim
                    ),
                )
            ],
        )
        snapshot = copy.deepcopy(csp.domains)
        list_ids = {var: id(dom) for var, dom in csp.domains.items()}

        for method in METHODS:
            res = solve(csp, method, time_limit_s=None)
            assert csp.domains == snapshot
            assert {var: id(dom) for var, dom in csp.domains.items()} == list_ids
            if res.status == "solved":
                res.assignment["extra"] = 999
                assert csp.domains == snapshot


# ---------------------------------------------------------------------------
# 7. Ràng buộc toàn cục chỉ được gọi khi chạm scope (MS02 §5.7)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("method", METHODS)
def test_global_check_only_called_when_scope_touched(method: str) -> None:
    """Thêm nhiều biến và quay lui ngoài scope không làm tăng số lần gọi global check."""
    scope = frozenset({"A", "B"})

    def run_with_outside_subproblem(
        outside_vars: list[Var],
        outside_domains: dict[Var, list[Any]],
        outside_constraints: list[BinaryConstraint],
    ) -> int:
        invocations = 0

        def wrapped_check(asgn: dict[Any, Any], _doms: dict[Any, Any]) -> bool:
            nonlocal invocations
            invocations += 1
            # Mỗi lần gọi đều phải có ít nhất một biến trong scope thuộc phép gán.
            assert scope & asgn.keys()
            return True

        csp = CSP(
            variables=["A", "B", *outside_vars],
            domains={"A": [1], "B": [1], **outside_domains},
            binary_constraints=outside_constraints,
            global_checks=[(scope, wrapped_check)],
        )
        res = solve(csp, method, time_limit_s=None)
        assert res.status == "infeasible"
        return invocations

    # A, B có miền kích thước 1 (< miền >= 2 của các biến ngoài scope) nên cả 3 phương pháp
    # đều gán A, B trước, sau đó quay lui hoàn toàn trên các biến ngoài scope.
    calls_pair = run_with_outside_subproblem(
        ["C", "D"],
        {"C": [1, 2], "D": [1, 2]},
        [("C", "D", lambda x, y: x < y), ("C", "D", lambda x, y: x > y)],
    )
    calls_triangle = run_with_outside_subproblem(
        ["C", "D", "E"],
        {"C": [1, 2], "D": [1, 2], "E": [1, 2]},
        [("C", "D", _neq), ("D", "E", _neq), ("C", "E", _neq)],
    )
    calls_k4 = run_with_outside_subproblem(
        ["C", "D", "E", "F"],
        {"C": [1, 2, 3], "D": [1, 2, 3], "E": [1, 2, 3], "F": [1, 2, 3]},
        [
            (u, v, _neq)
            for idx, u in enumerate(["C", "D", "E", "F"])
            for v in ["C", "D", "E", "F"][idx + 1 :]
        ],
    )
    assert calls_pair > 0
    assert calls_pair == calls_triangle == calls_k4


@pytest.mark.parametrize("method", ("bt", "bt_mrv_fc"))
def test_global_check_never_called_when_outside_subproblem_fails_first(method: str) -> None:
    """Khi nhánh ngoài scope vô nghiệm trước khi chạm scope, global check bị gọi 0 lần."""
    invocations = 0

    def wrapped_check(_asgn: dict[Any, Any], _doms: dict[Any, Any]) -> bool:
        nonlocal invocations
        invocations += 1
        return True

    # C, D, E có bậc 2 > bậc 0 của A, B và đứng trước theo thứ tự khai báo nên cả bt và
    # bt_mrv_fc đều giải tam giác {C, D, E} trước và chứng minh vô nghiệm không chạm {A, B}.
    csp = CSP(
        variables=["C", "D", "E", "A", "B"],
        domains={"C": [1, 2], "D": [1, 2], "E": [1, 2], "A": [1, 2], "B": [1, 2]},
        binary_constraints=[("C", "D", _neq), ("D", "E", _neq), ("C", "E", _neq)],
        global_checks=[(frozenset({"A", "B"}), wrapped_check)],
    )
    res = solve(csp, method, time_limit_s=None)
    assert res.status == "infeasible"
    assert invocations == 0


# ---------------------------------------------------------------------------
# 8. Đồng thuận trên >= 100 bài toán tô màu đồ thị ngẫu nhiên theo seed (MS02 §5.8)
# ---------------------------------------------------------------------------


def test_random_graph_coloring_agreement_across_methods() -> None:
    solved_count = 0
    infeasible_count = 0

    for seed in range(120):
        csp = _random_graph_coloring_csp(seed)
        results = [solve(csp, method, time_limit_s=None) for method in METHODS]
        statuses = {r.status for r in results}
        assert len(statuses) == 1, f"Seed {seed}: các phương pháp không đồng thuận {statuses}"
        status = results[0].status
        assert status in ("solved", "infeasible")
        if status == "solved":
            solved_count += 1
            for res in results:
                _assert_valid_solution(csp, res.assignment)
        else:
            infeasible_count += 1
            for res in results:
                assert res.assignment == {}

    assert solved_count > 0
    assert infeasible_count > 0


# ---------------------------------------------------------------------------
# 9. Kiểm tra lỗi đầu vào và các trường hợp biên bổ sung (MS02 §5.9)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_method", ["foo", "mac", "mrv", "mrv_fc", ""])
def test_unknown_method_raises_value_error(bad_method: str) -> None:
    csp = CSP(variables=["X"], domains={"X": [1]})
    with pytest.raises(ValueError):
        solve(csp, bad_method)


def test_invalid_csp_structure_raises_value_error() -> None:
    # Thiếu miền cho biến Y
    missing_domain = CSP(variables=["X", "Y"], domains={"X": [1]})
    with pytest.raises(ValueError):
        solve(missing_domain, "bt")

    # Biến trùng lặp
    dup_var = CSP(variables=["X", "X"], domains={"X": [1]})
    with pytest.raises(ValueError):
        solve(dup_var, "bt")

    # Ràng buộc đôi chứa biến ngoài CSP (ở cả vị trí đầu và vị trí thứ hai)
    bad_bin_x = CSP(
        variables=["X"],
        domains={"X": [1]},
        binary_constraints=[("Z", "X", _neq)],
    )
    with pytest.raises(ValueError):
        solve(bad_bin_x, "bt")

    bad_bin_y = CSP(
        variables=["X"],
        domains={"X": [1]},
        binary_constraints=[("X", "Z", _neq)],
    )
    with pytest.raises(ValueError):
        solve(bad_bin_y, "bt")

    # Ràng buộc toàn cục chứa biến ngoài CSP
    bad_global = CSP(
        variables=["X"],
        domains={"X": [1]},
        global_checks=[(frozenset({"X", "Z"}), lambda _a, _d: True)],
    )
    with pytest.raises(ValueError):
        solve(bad_global, "bt")


@pytest.mark.parametrize("var_order", [["X", "Y"], ["Y", "X"]])
def test_asymmetric_and_multiple_binary_constraints_between_same_pair(
    var_order: list[Var],
) -> None:
    """Đảm bảo hướng ràng buộc đôi bất đối xứng và nhiều ràng buộc trên cùng một cặp biến."""
    csp = CSP(
        variables=list(var_order),
        domains={"X": [1, 2, 3, 4], "Y": [1, 2, 3, 4]},
        binary_constraints=[
            ("X", "Y", lambda vx, vy: vx < vy),
            ("X", "Y", lambda vx, vy: vx + vy == 5),
            ("X", "Y", lambda vx, vy: vy - vx == 1),
        ],
    )
    for method in METHODS:
        res = solve(csp, method, time_limit_s=None)
        assert res.status == "solved"
        assert res.assignment == {"X": 2, "Y": 3}


def test_bt_mrv_counts_legal_values_not_raw_domain_size() -> None:
    """C8: bt_mrv phải chọn biến có ít giá trị hợp lệ hơn kể cả khi miền thô lớn hơn."""
    # Sau khi gán A=1 (bắt buộc chọn đầu vì chỉ có 1 giá trị):
    # - C có miền thô [1, 2] và cả 2 giá trị đều hợp lệ (legal=2).
    # - B có miền thô [1, 2, 3] nhưng ràng buộc B > A + 5 loại hết cả 3 (legal=0).
    # bt_mrv phải chọn B ngay ở depth=1 (calls=2, backtracks=1) thay vì thử nhánh C trước.
    csp = CSP(
        variables=["A", "C", "B"],
        domains={"A": [1], "C": [1, 2], "B": [1, 2, 3]},
        binary_constraints=[("A", "B", lambda va, vb: vb > va + 5)],
    )
    res_bt = solve(csp, "bt", time_limit_s=None)
    res_mrv = solve(csp, "bt_mrv", time_limit_s=None)
    res_fc = solve(csp, "bt_mrv_fc", time_limit_s=None)

    assert res_bt.status == res_mrv.status == res_fc.status == "infeasible"
    # bt thử C=1 -> B fail, C=2 -> B fail (4 calls, 3 backtracks).
    assert (res_bt.calls, res_bt.backtracks) == (4, 3)
    # bt_mrv chọn B ngay sau A=1 vì legal(B)=0 < legal(C)=2 (2 calls, 1 backtrack).
    assert (res_mrv.calls, res_mrv.backtracks) == (2, 1)
    # bt_mrv_fc cắt rỗng miền B ngay tại A=1 (1 call, 0 backtracks).
    assert (res_fc.calls, res_fc.backtracks) == (1, 0)


def test_degree_tiebreak_in_mrv_and_fc() -> None:
    """Khi hòa kích thước miền, MRV và FC phải ưu tiên biến có bậc chưa gán lớn hơn."""
    # P không có ràng buộc (bậc 0), còn X, Y, Z lập tam giác 2 màu (bậc 2).
    # P đứng đầu thứ tự khai báo nên bt phải thử cả 2 giá trị của P;
    # bt_mrv và bt_mrv_fc phải ưu tiên X (bậc 2 > bậc 0) và chứng minh vô nghiệm ngay.
    csp = CSP(
        variables=["P", "X", "Y", "Z"],
        domains={"P": [1, 2], "X": [1, 2], "Y": [1, 2], "Z": [1, 2]},
        binary_constraints=[("X", "Y", _neq), ("Y", "Z", _neq), ("X", "Z", _neq)],
    )
    res_bt = solve(csp, "bt", time_limit_s=None)
    res_mrv = solve(csp, "bt_mrv", time_limit_s=None)
    res_fc = solve(csp, "bt_mrv_fc", time_limit_s=None)

    assert res_bt.status == res_mrv.status == res_fc.status == "infeasible"
    assert (res_mrv.calls, res_mrv.backtracks) == (5, 4)
    assert (res_fc.calls, res_fc.backtracks) == (3, 2)
    assert res_bt.calls > res_mrv.calls


def test_global_check_observes_pruned_domains_in_forward_check() -> None:
    """Ràng buộc toàn cục trong FC nhận được miền đã cắt tỉa từ bước trước (giống BATTERY_OK)."""
    # Ràng buộc đôi X != Y khiến sau khi gán X=1, miền Y còn [2].
    # Ràng buộc toàn cục trên {X, Y, Z}: nếu Y chưa gán và 1 không còn trong domains["Y"],
    # thì tổng bắt buộc của các biến đã gán cộng 2 (giá trị duy nhất còn của Y) <= 4.
    scope = frozenset({"X", "Y", "Z"})

    def domain_aware_check(asgn: dict[Any, Any], doms: dict[Any, Any]) -> bool:
        total = sum(asgn.values())
        if "Y" not in asgn and 1 not in doms["Y"]:
            total += min(doms["Y"])
        return total <= 4

    global_check: GlobalCheck = (scope, domain_aware_check)
    csp = CSP(
        variables=["X", "Y", "Z"],
        domains={"X": [1], "Y": [1, 2], "Z": [2, 1]},
        binary_constraints=[("X", "Y", _neq)],
        global_checks=[global_check],
    )
    for method in METHODS:
        res = solve(csp, method, time_limit_s=None)
        assert res.status == "solved"
        assert res.assignment == {"X": 1, "Y": 2, "Z": 1}

    # Với bt_mrv_fc: khi X=1, FC cắt Y -> [2], rồi global check cắt Z=2 ngay (1+2+2=5 > 4)
    # nên không cần quay lui nào.
    res_fc = solve(csp, "bt_mrv_fc", time_limit_s=None)
    assert res_fc.backtracks == 0


def test_determinism_and_zero_variable_csp() -> None:
    csp = _australia_csp(["R", "G", "B"])
    for method in METHODS:
        r1 = solve(csp, method, time_limit_s=None)
        r2 = solve(csp, method, time_limit_s=None)
        assert (r1.status, r1.assignment, r1.calls, r1.backtracks) == (
            r2.status,
            r2.assignment,
            r2.calls,
            r2.backtracks,
        )

    empty_csp = CSP(variables=[], domains={})
    for method in METHODS:
        res = solve(empty_csp, method, time_limit_s=None)
        assert res.status == "solved"
        assert res.assignment == {}
        assert res.calls == 1
        assert res.backtracks == 0
