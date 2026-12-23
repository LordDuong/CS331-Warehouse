"""CSP model of the Standard scheduling problem."""

from __future__ import annotations

from typing import Any

from warehouse.models import CSP, BinaryConstraint, Instance, LegTable, Var


def _different_robot_slot(a: tuple[str, int], b: tuple[str, int]) -> bool:
    """Two tasks must not share a robot and a slot."""
    return a != b


def _strictly_earlier_slot(val_u: tuple[str, int], val_t: tuple[str, int]) -> bool:
    """A predecessor must be in an earlier slot."""
    return val_u[1] < val_t[1]


def round_trip(legs: LegTable, task_id: str) -> int | None:
    """Return the round-trip time between the depot and a task."""
    out_leg = legs[("depot", task_id)]
    back_leg = legs[(task_id, "depot")]
    if out_leg.time is None or back_leg.time is None:
        return None
    return out_leg.time + back_leg.time


def build_base_csp(instance: Instance, legs: LegTable) -> CSP:
    """Build the Standard CSP from the leg table."""
    variables: list[Var] = [task.id for task in instance.tasks]
    domains: dict[Var, list[Any]] = {}

    for task in instance.tasks:
        rt = round_trip(legs, task.id)
        if rt is None:
            domains[task.id] = []
            continue

        e_t, l_t = task.window
        dom: list[tuple[str, int]] = []
        for robot in instance.robots:
            if robot.id not in task.eligible:
                continue
            for slot in range(1, instance.m + 1):
                if slot not in robot.available:
                    continue
                if not (e_t <= slot <= l_t):
                    continue
                if rt > instance.slots[slot - 1]:
                    continue
                dom.append((robot.id, slot))
        domains[task.id] = dom

    binary_constraints: list[BinaryConstraint] = []

    domain_sets: dict[str, set[tuple[str, int]]] = {
        task.id: set(domains[task.id]) for task in instance.tasks
    }
    task_ids = [task.id for task in instance.tasks]
    for i, tid_i in enumerate(task_ids):
        dom_i = domain_sets[tid_i]
        if not dom_i:
            continue
        for tid_k in task_ids[i + 1 :]:
            if not dom_i.isdisjoint(domain_sets[tid_k]):
                binary_constraints.append((tid_i, tid_k, _different_robot_slot))

    for task in instance.tasks:
        for pred_id in dict.fromkeys(task.after):
            binary_constraints.append((pred_id, task.id, _strictly_earlier_slot))

    return CSP(
        variables=variables,
        domains=domains,
        binary_constraints=binary_constraints,
        global_checks=[],
    )
