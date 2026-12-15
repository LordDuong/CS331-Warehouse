"""Hàm thuần chuyển đổi và kiểm tra bảng danh sách task cho Tab 1 (MS14 §4.2, đặc tả §14.1)."""

from __future__ import annotations

import math
import numbers
import re
from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd

from warehouse import instance_io
from warehouse.models import Instance

TASK_COLUMNS: list[str] = [
    "Mã task",
    "Hàng",
    "Cột",
    "Robot được phép",
    "Slot sớm nhất",
    "Slot muộn nhất",
    "Làm sau",
]

_INT_RE = re.compile(r"[+-]?\d+")


def _is_blank(value: Any) -> bool:
    """Kiểm tra một ô dữ liệu trong bảng task có đang để trống hay không."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, tuple, set, frozenset, Mapping)):
        return len(value) == 0
    if isinstance(value, float):
        return math.isnan(value)
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _parse_int(value: Any, column: str, row_label: str) -> int:
    """Phân tích một giá trị nguyên hợp lệ cho tọa độ hoặc biên slot; báo lỗi tiếng Việt nếu sai."""
    if _is_blank(value):
        raise ValueError(f"{row_label}: thiếu giá trị số nguyên ở cột '{column}'.")
    if isinstance(value, bool):
        raise ValueError(f"{row_label}: cột '{column}' phải là số nguyên, nhận được {value!r}.")
    if isinstance(value, numbers.Integral):
        return int(value)
    if isinstance(value, numbers.Real):
        float_val = float(value)
        if math.isfinite(float_val) and float_val.is_integer():
            return int(float_val)
        raise ValueError(f"{row_label}: cột '{column}' phải là số nguyên, nhận được {value!r}.")
    if isinstance(value, str):
        text = value.strip()
        if _INT_RE.fullmatch(text):
            return int(text)
        raise ValueError(f"{row_label}: cột '{column}' phải là số nguyên, nhận được {value!r}.")
    raise ValueError(f"{row_label}: cột '{column}' phải là số nguyên, nhận được {value!r}.")


def _parse_csv_tokens(value: Any) -> list[str]:
    """Tách chuỗi phân tách bằng dấu phẩy thành danh sách mã đã bỏ khoảng trắng hai đầu."""
    if _is_blank(value):
        return []
    if isinstance(value, str):
        return [token.strip() for token in value.split(",") if token.strip()]
    if isinstance(value, Sequence):
        return [str(token).strip() for token in value if str(token).strip()]
    text = str(value).strip()
    return [text] if text else []


def tasks_to_rows(instance: Instance) -> list[dict[str, Any]]:
    """Chuyển danh sách task của ``instance`` thành các dòng dict cho trình sửa bảng (MS14 §4.2).

    Mỗi dòng có đúng 7 khóa thuộc ``TASK_COLUMNS``; cột ``Robot được phép`` và ``Làm sau`` được
    biểu diễn dưới dạng chuỗi phân tách bằng dấu phẩy (ví dụ ``"R1, R2"``, ``"A"``).
    """
    return [
        {
            "Mã task": task.id,
            "Hàng": int(task.pickup[0]),
            "Cột": int(task.pickup[1]),
            "Robot được phép": ", ".join(sorted(task.eligible)),
            "Slot sớm nhất": int(task.window[0]),
            "Slot muộn nhất": int(task.window[1]),
            "Làm sau": ", ".join(task.after),
        }
        for task in instance.tasks
    ]


def instance_with_task_rows(instance: Instance, rows: Sequence[Mapping[str, Any]]) -> Instance:
    """Tạo bản sao ``Instance`` mới với danh sách task đọc từ bảng chỉnh sửa (MS14 §4.2, §14.1).

    Hàm chuyển ``instance`` sang dict chuẩn hóa bằng ``instance_io.to_dict``, thay trường
    ``tasks`` rồi xác thực toàn bộ bằng ``instance_io.from_dict`` để giữ nguyên mọi quy tắc
    loader (ô lấy hàng là ô thường, mã duy nhất, robot hợp lệ, cửa sổ và thứ tự hợp lệ).

    Quy tắc phân tích từng dòng:
    - Bỏ qua dòng có cột ``Mã task`` trống.
    - Loại bỏ khoảng trắng thừa hai đầu.
    - Cột ``Robot được phép`` trống ⇒ bỏ khóa ``eligible`` (loader mặc định mọi robot).
    - Cả hai cột slot trống ⇒ bỏ khóa ``window`` (loader mặc định ``[1, m]``); chỉ điền một
      trong hai cận sẽ phát sinh ``ValueError``.
    - Cột ``Làm sau`` trống ⇒ ``after = []``.
    - Giá trị không phải số nguyên ở cột hàng/cột/slot sẽ phát sinh ``ValueError`` nêu rõ dòng.
    """
    parsed_tasks: list[dict[str, Any]] = []

    for row_idx, raw_row in enumerate(rows, start=1):
        raw_id = raw_row.get("Mã task")
        if _is_blank(raw_id):
            continue

        task_id = str(raw_id).strip()
        row_label = f"Dòng {row_idx} (task '{task_id}')"

        pickup_row = _parse_int(raw_row.get("Hàng"), "Hàng", row_label)
        pickup_col = _parse_int(raw_row.get("Cột"), "Cột", row_label)

        task_dict: dict[str, Any] = {
            "id": task_id,
            "pickup": [pickup_row, pickup_col],
        }

        eligible_tokens = _parse_csv_tokens(raw_row.get("Robot được phép"))
        if eligible_tokens:
            task_dict["eligible"] = eligible_tokens

        raw_lo = raw_row.get("Slot sớm nhất")
        raw_hi = raw_row.get("Slot muộn nhất")
        lo_blank = _is_blank(raw_lo)
        hi_blank = _is_blank(raw_hi)
        if lo_blank != hi_blank:
            raise ValueError(
                f"{row_label}: cần nhập cả 'Slot sớm nhất' và 'Slot muộn nhất', "
                "hoặc để trống cả hai để dùng cả ca."
            )
        if not lo_blank:
            lo_slot = _parse_int(raw_lo, "Slot sớm nhất", row_label)
            hi_slot = _parse_int(raw_hi, "Slot muộn nhất", row_label)
            task_dict["window"] = [lo_slot, hi_slot]

        task_dict["after"] = _parse_csv_tokens(raw_row.get("Làm sau"))
        parsed_tasks.append(task_dict)

    data = instance_io.to_dict(instance)
    data["tasks"] = parsed_tasks
    return instance_io.from_dict(data)
