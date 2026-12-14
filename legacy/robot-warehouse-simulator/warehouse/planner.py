"""Tích hợp Base (B3): Module 1 tính round trip → Module 2 xếp lịch.

Scheduler KHÔNG được gán sẵn thời gian: thời lượng mỗi task = chi phí đường
depot → ô lấy hàng + ô lấy hàng → depot, do path planner tính.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path

from .csp import CSPResult, solve
from .grid import Grid
from .scheduling import build_schedule_csp
from .search import SearchResult, search

INF = float("inf")
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_instance(path: str | Path | None = None) -> dict:
    path = Path(path) if path else DATA_DIR / "base_instance.json"
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class TripInfo:
    task: str
    go: SearchResult
    back: SearchResult

    @property
    def reachable(self) -> bool:
        return self.go.found and self.back.found

    @property
    def duration(self) -> float:
        return self.go.cost + self.back.cost if self.reachable else INF

    @property
    def path(self) -> list:
        return self.go.path + self.back.path[1:] if self.reachable else []


@dataclass
class PlanResult:
    trips: dict[str, TripInfo]
    csp: CSPResult
    schedule: list[dict] = field(default_factory=list)
    message: str = ""

    @property
    def status(self) -> str:
        return self.csp.status


def compute_round_trips(instance: dict, algorithm: str = "astar") -> dict[str, TripInfo]:
    grid = Grid.from_dict(instance["map"])
    depot = tuple(instance["depot"])
    trips = {}
    for t in instance["tasks"]:
        p = tuple(t["pickup"])
        trips[t["id"]] = TripInfo(t["id"], search(grid, depot, p, algorithm), search(grid, p, depot, algorithm))
    return trips


def plan(instance: dict, algorithm: str = "astar", csp_method: str = "mrv_fc",
         time_limit: float | None = 5.0) -> PlanResult:
    trips = compute_round_trips(instance, algorithm)
    durations = {k: v.duration for k, v in trips.items()}
    csp = build_schedule_csp(instance["tasks"], instance["robots"], instance["slots"], durations)
    res = solve(csp, csp_method, time_limit)

    schedule = []
    slots = instance["slots"]
    starts = [sum(s["duration"] for s in slots[:i]) for i in range(len(slots))]
    if res.solved:
        for tid, (rid, si) in sorted(res.assignment.items(), key=lambda kv: (kv[1][1], kv[1][0], kv[0])):
            d = durations[tid]
            schedule.append({"task": tid, "robot": rid, "slot": slots[si]["id"], "slot_index": si,
                             "start": starts[si], "end": starts[si] + d, "duration": d,
                             "slot_end": starts[si] + slots[si]["duration"]})
        msg = f"Có lịch khả thi: {len(schedule)}/{len(instance['tasks'])} task được gán."
    elif res.status == "timeout":
        msg = "TIMEOUT: hết giới hạn thời gian, CHƯA kết luận được có lịch hay không."
    else:
        reasons = []
        for t in instance["tasks"]:
            if not trips[t["id"]].reachable:
                reasons.append(f"task {t['id']} không tới được (no path)")
            elif not csp.domains[t["id"]]:
                reasons.append(f"task {t['id']} cần {durations[t['id']]:g} phút, không slot hợp lệ nào đủ dài")
        msg = "VÔ NGHIỆM (đã chứng minh, không phải timeout)."
        if reasons:
            msg += " Lý do: " + "; ".join(reasons) + "."
    return PlanResult(trips, res, schedule, msg)


def with_slot_duration(instance: dict, slot_id: str, duration: int) -> dict:
    inst = copy.deepcopy(instance)
    for s in inst["slots"]:
        if s["id"] == slot_id:
            s["duration"] = duration
    return inst


def with_cell(instance: dict, cell: tuple[int, int], kind: str) -> dict:
    inst = copy.deepcopy(instance)
    rows = [list(r) for r in inst["map"]["rows"]]
    rows[cell[1]][cell[0]] = kind
    inst["map"]["rows"] = ["".join(r) for r in rows]
    return inst
