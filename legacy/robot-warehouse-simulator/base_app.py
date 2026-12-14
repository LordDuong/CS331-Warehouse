"""Giao diện demo Base (Streamlit) – chạy đúng kịch bản 4 bước của đề.

Chạy:  streamlit run base_app.py

1. Load kho mẫu, tính đường cho mọi task.
2. Hiện lịch khả thi, vẽ từng chuyến đi về trong slot của nó.
3. Đổi Slot 1 từ 16 xuống 15 phút → hệ thống báo vô nghiệm.
4. Khôi phục Slot 1, sửa vật cản hoặc robot → tính lại.
"""
from __future__ import annotations

import time

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Rectangle

from warehouse.csp import METHODS
from warehouse.planner import load_instance, plan, with_cell, with_slot_duration

ALGO_LABEL = {"astar": "A*", "ucs": "UCS", "bfs": "BFS", "dfs": "DFS", "greedy": "Greedy Best-First"}
CSP_LABEL = {"mrv_fc": "Backtracking + MRV + FC", "mrv": "Backtracking + MRV", "bt": "Backtracking"}
TASK_COLORS = ["#FF5A1F", "#3E6E8E", "#4E8B6E", "#8A5CF6", "#C77700", "#C8102E", "#0E7490", "#6B7280"]

st.set_page_config(page_title="Warehouse Robot Simulator – Base", layout="wide")
st.markdown("""<style>
h1,h2,h3{font-family:'Inter Tight',Inter,sans-serif;letter-spacing:-.02em}
.block-container{padding-top:1.5rem}
</style>""", unsafe_allow_html=True)

base = load_instance()

SCENARIOS = {
    "custom": "Tự chỉnh (dùng sidebar)",
    "s12": "Bước 1–2 · Lịch khả thi",
    "s3": "Bước 3 · Slot 1 = 15 phút",
    "s4a": "Bước 4a · Thêm vật cản (5,9)",
    "s4b": "Bước 4b · Thêm robot R3",
}

st.title("Warehouse Robot Simulator — Base")
scenario = st.radio("Kịch bản demo", list(SCENARIOS), format_func=SCENARIOS.get, horizontal=True, index=1)

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Cấu hình")
    algo = st.selectbox("Thuật toán tìm đường", list(ALGO_LABEL), format_func=ALGO_LABEL.get)
    method = st.selectbox("Phương pháp CSP", list(CSP_LABEL), format_func=CSP_LABEL.get)
    if scenario != "custom":
        st.caption("Đang chạy kịch bản demo. Chọn 'Tự chỉnh' ở trên để sửa các ô dưới đây.")
    slot1 = st.number_input("Thời lượng Slot 1 (phút)", 1, 60, base["slots"][0]["duration"],
                            help="Bước 3 của demo: đổi 16 → 15 để thấy vô nghiệm", disabled=scenario != "custom")
    slot2 = st.number_input("Thời lượng Slot 2 (phút)", 1, 60, base["slots"][1]["duration"], disabled=scenario != "custom")
    n_robots = st.slider("Số robot", 1, 4, len(base["robots"]), disabled=scenario != "custom")
    time_limit = st.number_input("Giới hạn thời gian CSP (giây)", 0.01, 30.0, 5.0)
    st.subheader("Sửa vật cản")
    if "edits" not in st.session_state:
        st.session_state.edits = {}
    c1, c2 = st.columns(2)
    ex = c1.number_input("x", 0, 9, 3)
    ey = c2.number_input("y", 0, 9, 8)
    kind = st.radio("Loại ô", ["#", "s", "."], horizontal=True,
                    format_func={"#": "Kệ / vật cản", "s": "Ô chậm", ".": "Ô thường"}.get)
    b1, b2 = st.columns(2)
    if b1.button("Đặt ô", use_container_width=True, disabled=scenario != "custom"):
        st.session_state.edits[(int(ex), int(ey))] = kind
    if b2.button("Khôi phục bản đồ", use_container_width=True, disabled=scenario != "custom"):
        st.session_state.edits = {}
    if st.session_state.edits:
        st.caption("Đã sửa: " + ", ".join(f"{k}→{v}" for k, v in st.session_state.edits.items()))

# ---------------------------------------------------------------- build instance
edits = dict(st.session_state.edits)
if scenario != "custom":  # kịch bản demo ghi đè sidebar
    slot1, slot2, n_robots, edits = 16, 20, 2, {}
    if scenario == "s3":
        slot1 = 15
    elif scenario == "s4a":
        edits = {(5, 9): "#"}
    elif scenario == "s4b":
        n_robots = 3
inst = with_slot_duration(base, "Slot 1", int(slot1))
inst = with_slot_duration(inst, "Slot 2", int(slot2))
for cell, k in edits.items():
    if tuple(cell) != tuple(inst["depot"]):
        inst = with_cell(inst, cell, k)
inst["robots"] = [{"id": f"R{i + 1}"} for i in range(n_robots)]
res = plan(inst, algo, method, time_limit)

# ---------------------------------------------------------------- header
NOTES = {
    "s12": "Kho mẫu: A cần 16 phút và phải ở Slot 1; D phải làm sau B. Bấm ▶ Chạy mô phỏng để xem robot đi.",
    "s3": "Slot 1 chỉ còn 15 phút, nhưng chuyến đi về của A tốn 16 phút → không còn giá trị hợp lệ cho A.",
    "s4a": "Đặt kệ tại (5,9) chắn đường tới C. Path planner tính lại: C phải đi vòng, tốn 22 phút > Slot 2 (20).",
    "s4b": "Bỏ vật cản, thêm robot R3. Scheduler tính lại với 3 robot: lịch vẫn hợp lệ, R3 để trống vì 4 task đã vừa với 2 robot (CSP chỉ cần lịch khả thi, không tối ưu).",
}
if scenario != "custom":
    st.info(NOTES[scenario] + " (Kịch bản demo đang ghi đè các ô Slot, số robot, vật cản ở sidebar; chọn 'Tự chỉnh' để dùng sidebar.)")
st.caption("Module 1 tìm đường cho từng task → Module 2 xếp lịch (robot, slot) từ chi phí round trip. "
           "Scheduler chỉ dùng thời gian do path planner tính.")
with st.expander("Kịch bản demo 4 bước", expanded=False):
    st.markdown("1. Load kho mẫu, tính đường cho mọi task.\n"
                "2. Hiện lịch khả thi, vẽ từng chuyến đi về trong slot.\n"
                "3. Đổi **Slot 1 từ 16 xuống 15 phút** → hệ thống báo vô nghiệm (task A cần 16 phút, bắt buộc ở Slot 1).\n"
                "4. Khôi phục Slot 1, sửa vật cản hoặc số robot → tính lại.")

if res.status == "solved":
    st.success(res.message)
elif res.status == "timeout":
    st.warning(res.message)
else:
    st.error(res.message)

left, right = st.columns([1, 1.25])

# ---------------------------------------------------------------- map
ROBOT_COLORS = ["#16181B", "#7C3AED", "#0E7490", "#B45309"]


def robot_positions(minute: float) -> dict:
    """Vị trí từng robot tại phút `minute`, suy ra từ lịch + đường đi (đi vào ô tốn cost(ô) phút)."""
    from warehouse.grid import Grid
    g = Grid.from_dict(inst["map"])
    depot = tuple(inst["depot"])
    pos = {r["id"]: (depot, None) for r in inst["robots"]}
    for row in res.schedule:
        path = res.trips[row["task"]].path
        if not (row["start"] <= minute < row["end"]) or not path:
            continue
        elapsed, cur = minute - row["start"], path[0]
        for c in path[1:]:
            elapsed -= g.cost(c)
            if elapsed < 0:
                break
            cur = c
        pos[row["robot"]] = (cur, row["task"])
    return pos


def draw_map(minute: float | None = None):
    rows = inst["map"]["rows"]
    H, W = len(rows), len(rows[0])
    fig, ax = plt.subplots(figsize=(5.2, 5.2))
    colors = {".": "#FFFFFF", "s": "#FBE6D8", "#": "#3A3F45", "D": "#3E6E8E"}
    for y in range(H):
        for x in range(W):
            k = rows[y][x]
            ax.add_patch(Rectangle((x, H - 1 - y), 1, 1, facecolor=colors.get(k, "#fff"),
                                   edgecolor="#D5D9DD", hatch="///" if k == "s" else None, lw=1))
    dx, dy = inst["depot"]
    ax.text(dx + .5, H - 1 - dy + .5, "D", ha="center", va="center", color="white", weight="bold")
    for i, t in enumerate(inst["tasks"]):
        col = TASK_COLORS[i % len(TASK_COLORS)]
        trip = res.trips[t["id"]]
        if trip.reachable:
            xs = [c[0] + .5 + (i - 1.5) * .07 for c in trip.path]
            ys = [H - 1 - c[1] + .5 + (i - 1.5) * .07 for c in trip.path]
            ax.plot(xs, ys, color=col, lw=2.2, alpha=.35 if minute is not None else .9)
        px, py = t["pickup"]
        ax.add_patch(Rectangle((px + .12, H - 1 - py + .12), .76, .76, facecolor=col, edgecolor="none"))
        ax.text(px + .5, H - 1 - py + .5, t["id"], ha="center", va="center", color="white", weight="bold")
    if minute is not None:
        for j, (rid, (c, task)) in enumerate(robot_positions(minute).items()):
            idle = task is None
            n = len(inst["robots"])
            ox = ((j % 2) - 0.5) * .46 if idle and n > 1 else 0
            oy = (0.5 - (j // 2)) * .46 if idle and n > 2 else 0
            rad = .23 if idle and n > 1 else .38
            cx, cy = c[0] + .5 + ox, H - 1 - c[1] + .5 + oy
            ax.add_patch(plt.Circle((cx, cy), rad, facecolor="white", edgecolor=ROBOT_COLORS[j % 4], lw=2.5, zorder=5))
            ax.text(cx, cy, rid, ha="center", va="center", fontsize=6 if idle else 7, weight="bold", zorder=6)
        ax.set_title(f"Phút {minute:g}", loc="left", fontsize=11)
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect("equal")
    ax.set_xticks(range(W)); ax.set_yticks(range(H)); ax.set_yticklabels(list(range(H - 1, -1, -1)))
    ax.tick_params(labelsize=7)
    return fig


total_minutes = sum(s["duration"] for s in inst["slots"])
with left:
    st.subheader("Bản đồ và robot")
    if res.schedule:
        c1, c2 = st.columns([1, 2])
        run = c1.button("▶ Chạy", use_container_width=True, type="primary")
        minute = c2.slider("Phút", 0, int(total_minutes), 0, label_visibility="collapsed")
    else:
        run, minute = False, None
    holder = st.empty()
    if run:
        for m in range(0, int(total_minutes) + 1):
            fig = draw_map(m)
            holder.pyplot(fig)
            plt.close(fig)
            time.sleep(0.25)
    else:
        fig = draw_map(minute)
        holder.pyplot(fig)
        plt.close(fig)
    st.caption("Ô sọc = ô chậm (5 phút) · ô đen = kệ · D = depot · đường màu = chuyến đi về của từng task · "
               "vòng tròn = robot (đứng ở depot khi rảnh). Kéo thanh Phút để xem từng thời điểm.")

# ---------------------------------------------------------------- tables
with right:
    st.subheader(f"Kết quả tìm đường ({ALGO_LABEL[algo]})")
    rows_t = []
    for t in inst["tasks"]:
        tr = res.trips[t["id"]]
        rows_t.append({"Task": t["id"], "Ô lấy hàng": tuple(t["pickup"]),
                       "Đi (phút)": tr.go.cost if tr.go.found else "no path",
                       "Về (phút)": tr.back.cost if tr.back.found else "no path",
                       "Round trip": tr.duration if tr.reachable else "∞",
                       "Số bước": (tr.go.steps + tr.back.steps) if tr.reachable else None,
                       "Node mở rộng": tr.go.expanded + tr.back.expanded,
                       "Runtime (ms)": round(tr.go.runtime_ms + tr.back.runtime_ms, 3),
                       "Ràng buộc": ("xong trước " + t["deadline_slot"]) if t.get("deadline_slot")
                       else ("sau " + ", ".join(t["after"]) if t.get("after") else "")})
    st.dataframe(pd.DataFrame(rows_t), hide_index=True, use_container_width=True)

    st.subheader("Thời gian biểu")
    slots = inst["slots"]
    total = sum(s["duration"] for s in slots)
    fig2, ax2 = plt.subplots(figsize=(7, 1 + 0.6 * len(inst["robots"])))
    start = 0
    for s in slots:
        ax2.axvline(start, color="#9AA1A9", lw=1.5)
        ax2.text(start + .3, -0.62, f"{s['id']} · {s['duration']}′", fontsize=8, color="#4A5058", va="bottom")
        start += s["duration"]
    ax2.axvline(start, color="#9AA1A9", lw=1.5)
    robot_ids = [r["id"] for r in inst["robots"]]
    for row in res.schedule:
        yi = robot_ids.index(row["robot"])
        col = TASK_COLORS[[t["id"] for t in inst["tasks"]].index(row["task"]) % len(TASK_COLORS)]
        ax2.barh(yi, row["duration"], left=row["start"], height=.55, color=col)
        ax2.text(row["start"] + .4, yi, f"{row['task']} · {row['duration']:g}′", va="center", color="white",
                 fontsize=9, weight="bold")
    ax2.set_yticks(range(len(robot_ids))); ax2.set_yticklabels(robot_ids)
    ax2.set_xlim(0, total); ax2.set_ylim(len(robot_ids) - 0.5, -1.0); ax2.set_xlabel("phút")
    if not res.schedule:
        ax2.text(total / 2, (len(robot_ids) - 1) / 2, "Không có lịch", ha="center", va="center", color="#C8102E",
                 fontsize=14, weight="bold")
    st.pyplot(fig2)
    if res.schedule:
        st.dataframe(pd.DataFrame(res.schedule)[["task", "robot", "slot", "start", "end", "duration"]],
                     hide_index=True, use_container_width=True)

    st.subheader("So sánh 3 phương pháp CSP trên instance này")
    cmp_rows = []
    for m in METHODS:
        r = plan(inst, algo, m, time_limit)
        cmp_rows.append({"Phương pháp": CSP_LABEL[m], "Trạng thái": r.status,
                         "Gọi đệ quy": r.csp.recursive_calls, "Backtrack": r.csp.backtracks,
                         "Thời gian (ms)": round(r.csp.runtime_ms, 3)})
    st.dataframe(pd.DataFrame(cmp_rows), hide_index=True, use_container_width=True)