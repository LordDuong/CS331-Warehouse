"""Kiểm tra độc lập 6 điều kiện hợp lệ của thời gian biểu Base (MS14 §4.3, ASSIGNMENT Figure 1)."""

from __future__ import annotations

from dataclasses import dataclass

from warehouse.models import Instance, Plan, TimetableRow


@dataclass(frozen=True)
class Check:
    """Kết quả một mục kiểm tra ràng buộc trên thời gian biểu Base (MS14 §4.3)."""

    label: str
    ok: bool
    detail: str = ""


def base_checks(instance: Instance, plan: Plan) -> list[Check]:
    """Kiểm tra độc lập 6 ràng buộc Base chỉ từ ``plan.timetable``, ``instance`` và ``plan.legs``.

    Trả về danh sách rỗng nếu ``plan.status != "solved"``. Không gọi ``scheduling``, ``csp`` hay
    ``plan_base`` để bảo đảm tính kiểm chứng độc lập (MS14 §4.3, đặc tả §2 B2).
    """
    if plan.status != "solved":
        return []

    task_rows: list[TimetableRow] = [row for row in plan.timetable if row.activity == "task"]
    tasks_by_id = {task.id: task for task in instance.tasks}
    robots_by_id = {robot.id: robot for robot in instance.robots}

    # 1. Mọi task được giao đúng một lần
    counts: dict[str, int] = {task.id: 0 for task in instance.tasks}
    unknown_ids: list[str] = []
    for row in task_rows:
        if row.task_id is None:
            unknown_ids.append("(no id)")
        elif row.task_id not in counts:
            unknown_ids.append(row.task_id)
        else:
            counts[row.task_id] += 1

    c1_issues: list[str] = []
    missing = [task.id for task in instance.tasks if counts[task.id] == 0]
    if missing:
        c1_issues.append(f"not assigned: {', '.join(missing)}")
    duplicates = [
        f"{task.id} ({counts[task.id]} times)" for task in instance.tasks if counts[task.id] > 1
    ]
    if duplicates:
        c1_issues.append(f"assigned more than once: {', '.join(duplicates)}")
    if unknown_ids:
        c1_issues.append(f"unknown task ids: {', '.join(unknown_ids)}")

    check_1 = Check(
        label="Every task is assigned exactly once",
        ok=not c1_issues,
        detail="; ".join(c1_issues),
    )

    # 2. Không robot nào làm hai task trong một slot
    by_robot_slot: dict[tuple[str, int], list[str]] = {}
    for row in task_rows:
        by_robot_slot.setdefault((row.robot, row.slot), []).append(row.task_id or "?")

    c2_issues = [
        f"{robot_id} in slot {slot}: {', '.join(tids)}"
        for (robot_id, slot), tids in by_robot_slot.items()
        if len(tids) > 1
    ]
    check_2 = Check(
        label="No robot does two tasks in one slot",
        ok=not c2_issues,
        detail="; ".join(c2_issues),
    )

    # 3. Đúng cửa sổ slot và robot đủ điều kiện
    c3_issues: list[str] = []
    for row in task_rows:
        if row.task_id is None or row.task_id not in tasks_by_id:
            continue
        task = tasks_by_id[row.task_id]
        e_t, l_t = task.window
        if not (e_t <= row.slot <= l_t):
            c3_issues.append(f"{task.id}: slot {row.slot} is outside the window [{e_t}, {l_t}]")
        if row.robot not in task.eligible:
            allowed = ", ".join(sorted(task.eligible))
            c3_issues.append(f"{task.id}: robot {row.robot} is not eligible ({allowed})")

    check_3 = Check(
        label="Correct slot window and eligible robot",
        ok=not c3_issues,
        detail="; ".join(c3_issues),
    )

    # 4. Robot chỉ làm việc trong slot sẵn sàng
    c4_issues: list[str] = []
    for row in task_rows:
        robot = robots_by_id.get(row.robot)
        if robot is None:
            c4_issues.append(f"{row.robot}: this robot is not in the instance")
        elif row.slot not in robot.available:
            task_label = f" (task {row.task_id})" if row.task_id is not None else ""
            c4_issues.append(f"{row.robot}: not available in slot {row.slot}{task_label}")

    check_4 = Check(
        label="Robots only work in their available slots",
        ok=not c4_issues,
        detail="; ".join(c4_issues),
    )

    # 5. Thứ tự trước–sau được tôn trọng
    slots_by_task: dict[str, list[int]] = {}
    for row in task_rows:
        if row.task_id is not None:
            slots_by_task.setdefault(row.task_id, []).append(row.slot)

    c5_issues: list[str] = []
    for row in task_rows:
        if row.task_id is None or row.task_id not in tasks_by_id:
            continue
        task = tasks_by_id[row.task_id]
        for pred_id in task.after:
            for pred_slot in slots_by_task.get(pred_id, ()):
                if not (pred_slot < row.slot):
                    c5_issues.append(
                        f"{task.id} (slot {row.slot}) must come after {pred_id} (slot {pred_slot})"
                    )

    check_5 = Check(
        label="Precedence is respected",
        ok=not c5_issues,
        detail="; ".join(c5_issues),
    )

    # 6. Đi-về vừa độ dài slot
    c6_issues: list[str] = []
    for row in task_rows:
        if row.task_id is None or row.task_id not in tasks_by_id:
            continue
        if not (1 <= row.slot <= instance.m):
            c6_issues.append(
                f"{row.task_id}: slot {row.slot} is outside the range [1, {instance.m}]"
            )
            continue
        out_leg = plan.legs.get(("depot", row.task_id))
        back_leg = plan.legs.get((row.task_id, "depot"))
        if out_leg is None or back_leg is None or out_leg.time is None or back_leg.time is None:
            c6_issues.append(f"{row.task_id}: no round trip in the leg table")
            continue
        round_trip = out_leg.time + back_leg.time
        slot_len = instance.slots[row.slot - 1]
        if round_trip > slot_len:
            c6_issues.append(
                f"{row.task_id}: round trip {round_trip} min > Slot {row.slot} ({slot_len} min)"
            )

    check_6 = Check(
        label="Round trips fit their slots",
        ok=not c6_issues,
        detail="; ".join(c6_issues),
    )

    return [check_1, check_2, check_3, check_4, check_5, check_6]
