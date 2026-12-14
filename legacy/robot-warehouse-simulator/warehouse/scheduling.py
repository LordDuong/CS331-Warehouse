"""Mô hình hoá bài toán xếp lịch Base thành CSP (dùng bộ giải M2).

Biến:    mỗi task
Miền:    các cặp (robot, chỉ số slot)
Ràng buộc đơn (lọc miền trước):
    - robot đủ điều kiện làm task (task.robots, nếu có)
    - robot sẵn sàng trong slot (robot.slots, nếu có)
    - chuyến đi về nằm gọn trong slot: round_trip ≤ độ dài slot
    - time window: task phải xong trước hết slot `deadline_slot`
Ràng buộc đôi:
    - mỗi robot tối đa 1 task mỗi slot  → (robot, slot) khác nhau
    - thứ tự: task có "after": [A] phải ở slot muộn hơn A
"""
from __future__ import annotations

from .csp import CSP, Constraint

INF = float("inf")


def slot_index(slots: list[dict], slot_id) -> int:
    if isinstance(slot_id, int):
        return slot_id
    for i, s in enumerate(slots):
        if s["id"] == slot_id:
            return i
    raise ValueError(f"Không có slot {slot_id}")


def build_schedule_csp(tasks: list[dict], robots: list[dict], slots: list[dict],
                       durations: dict[str, float]) -> CSP:
    variables = [t["id"] for t in tasks]
    domains: dict[str, list[tuple[str, int]]] = {}
    for t in tasks:
        dur = durations.get(t["id"], INF)
        eligible = set(t.get("robots") or [r["id"] for r in robots])
        deadline = slot_index(slots, t["deadline_slot"]) if t.get("deadline_slot") is not None else len(slots) - 1
        dom = []
        for r in robots:
            if r["id"] not in eligible:
                continue
            avail = r.get("slots")
            for si, s in enumerate(slots):
                if avail is not None and s["id"] not in avail and si not in avail:
                    continue
                if si > deadline:
                    continue
                if dur > s["duration"]:
                    continue
                dom.append((r["id"], si))
        domains[t["id"]] = dom

    constraints: list[Constraint] = []
    ids = variables
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            constraints.append(Constraint(ids[i], ids[j], lambda a, b: a != b, "1 task/robot/slot"))
    for t in tasks:
        for before in t.get("after", []) or []:
            constraints.append(Constraint(before, t["id"], lambda a, b: a[1] < b[1], f"{t['id']} sau {before}"))
    return CSP(variables, domains, constraints)
