"""Experiment 2 – So sánh 3 phương pháp CSP (Base, B5).

Cùng instance cho cả 3 phương pháp; cả ca khả thi lẫn vô nghiệm; tăng dần số task,
robot, ràng buộc. Đo: trạng thái, số lần gọi đệ quy, số lần backtrack, thời gian.
Không mặc định heuristic luôn nhanh hơn — xem số liệu.

Instance sinh theo seed: thời lượng task (thay cho round trip) ngẫu nhiên, slot
cố định, thêm ràng buộc thứ tự và hạn chót. Ca "vô nghiệm" được tạo bằng cách
thêm task vượt sức chứa (số task > robot × slot) hoặc ràng buộc mâu thuẫn.

Chạy: python experiments/exp2_csp.py
"""
from __future__ import annotations

import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common import PALETTE, RESULTS, save, style_axes  # noqa: E402
from warehouse.csp import METHODS, solve  # noqa: E402
from warehouse.scheduling import build_schedule_csp  # noqa: E402

TIME_LIMIT = 2.0
LABEL = {"bt": "Backtracking", "mrv": "BT + MRV", "mrv_fc": "BT + MRV + FC"}


def make_instance(n_tasks: int, n_robots: int, n_slots: int, n_order: int, seed: int, infeasible: bool):
    rng = random.Random(seed)
    slots = [{"id": f"S{i + 1}", "duration": rng.choice([16, 20, 24])} for i in range(n_slots)]
    robots = [{"id": f"R{i + 1}"} for i in range(n_robots)]
    tasks, durations = [], {}
    for i in range(n_tasks):
        tid = f"T{i + 1}"
        t = {"id": tid}
        if rng.random() < 0.3:
            t["deadline_slot"] = rng.randrange(n_slots)
        if rng.random() < 0.25:
            t["robots"] = rng.sample([r["id"] for r in robots], k=max(1, n_robots // 2))
        tasks.append(t)
        durations[tid] = rng.randint(6, 22)
    ids = [t["id"] for t in tasks]
    for _ in range(n_order):
        a, b = rng.sample(ids, 2)
        if ids.index(a) < ids.index(b):
            next(t for t in tasks if t["id"] == b).setdefault("after", []).append(a)
    if infeasible:
        # vô nghiệm "khó": thêm chuỗi thứ tự dài hơn số slot (pigeonhole theo thời gian)
        chain = ids[: n_slots + 1]
        for x, y in zip(chain, chain[1:]):
            t = next(t for t in tasks if t["id"] == y)
            t.setdefault("after", [])
            if x not in t["after"]:
                t["after"].append(x)
            t.pop("deadline_slot", None)
    return build_schedule_csp(tasks, robots, slots, durations)


def run() -> pd.DataFrame:
    rows = []
    configs = [(4, 2, 2, 1), (6, 2, 3, 2), (8, 3, 3, 3), (10, 3, 4, 4), (12, 4, 4, 5), (16, 4, 5, 6), (20, 5, 5, 8)]
    for n_tasks, n_robots, n_slots, n_order in configs:
        for infeasible in (False, True):
            for seed in range(3):
                csp = make_instance(n_tasks, n_robots, n_slots, n_order, 7919 * n_tasks + seed, infeasible)
                for m in METHODS:
                    r = solve(csp, m, TIME_LIMIT)
                    rows.append({"tasks": n_tasks, "robots": n_robots, "slots": n_slots, "order_constraints": n_order,
                                 "designed": "vô nghiệm" if infeasible else "thường", "seed": seed, **r.as_row()})
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, kind in zip(axes, ("thường", "vô nghiệm")):
        sub = df[df.designed == kind].groupby(["tasks", "method"]).recursive_calls.mean().reset_index()
        for i, m in enumerate(METHODS):
            d = sub[sub.method == m]
            ax.plot(d.tasks, d.recursive_calls, marker="o", color=PALETTE[i], label=LABEL[m], lw=2)
        ax.set_yscale("log")
        ax.set_title(f"Số lần gọi đệ quy · instance {kind}", loc="left", fontsize=11)
        ax.set_xlabel("số task")
        style_axes(ax)
    axes[0].legend(frameon=False, fontsize=9)
    fig.tight_layout()
    out = RESULTS / "exp2_csp.png"
    fig.savefig(out, dpi=150)
    print(f"→ {out.relative_to(RESULTS.parent)}")


def check_agreement(df: pd.DataFrame) -> None:
    """3 phương pháp phải cùng kết luận (trừ khi có phương pháp timeout)."""
    g = df.groupby(["tasks", "designed", "seed"]).status.apply(lambda s: set(s) - {"timeout"})
    bad = g[g.apply(len) > 1]
    print(f"Cùng kết luận khả thi/vô nghiệm: {len(g) - len(bad)}/{len(g)} instance"
          f" · số lần timeout: {(df.status == 'timeout').sum()}")


if __name__ == "__main__":
    df = run()
    save(df, "exp2_csp_raw")
    summary = df.groupby(["tasks", "designed", "method"]).agg(
        solved=("status", lambda s: (s == "solved").sum()), infeasible=("status", lambda s: (s == "infeasible").sum()),
        timeout=("status", lambda s: (s == "timeout").sum()), calls=("recursive_calls", "mean"),
        backtracks=("backtracks", "mean"), runtime_ms=("runtime_ms", "mean")).round(2).reset_index()
    save(summary, "exp2_csp_summary")
    print(summary.to_string(index=False))
    check_agreement(df)
    plot(df)
