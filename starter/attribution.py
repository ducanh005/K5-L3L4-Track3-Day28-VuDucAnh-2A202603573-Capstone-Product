"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    s = value.strip()
    for pat, fmt in (
        (DATE_PATTERN, "%Y-%m-%d"),
        (r"^\d{2}/\d{2}/\d{4}$", "%d/%m/%Y"),
        (r"^\d{2}-\d{2}-\d{4}$", "%d-%m-%Y"),
    ):
        if re.match(pat, s):
            try:
                return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
            except ValueError:
                return None
    return None


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    checker = trace.get("checker") or {}
    if checker.get("read_from") != "state" and "state_pass" in checker and checker.get("pass") != checker["state_pass"]:
        return "CHECKER"
    if checker.get("pass"):
        return None
    steps = trace.get("steps") or {}
    gold = trace["gold"]
    slots = gold["slots"]
    voice = steps.get("voice")
    receipt = steps.get("receipt")
    if (
        not isinstance(voice, dict)
        or not isinstance(receipt, dict)
        or voice.get("order_id") != slots["voice_order_id"]
        or receipt.get("order_id") != slots["receipt_order_id"]
        or normalize_date(receipt.get("delivered_date")) != slots["delivered_date"]
    ):
        return "SENSE"
    dd = receipt.get("delivered_date")
    if dd is not None and (not isinstance(dd, str) or not re.match(DATE_PATTERN, dd)):
        return "CONTRACT"
    know = steps.get("knowledge")
    mem = steps.get("memory")
    if not isinstance(know, dict) or know.get("policy_id") != gold["policy_id"]:
        return "KNOW"
    if gold["outcome"] != "ASK_BACK" and (not isinstance(mem, dict) or mem.get("prior_comp") != gold["prior_comp"]):
        return "KNOW"
    dec = steps.get("decision")
    if not isinstance(dec, dict) or dec.get("outcome") != gold["outcome"] or dec.get("amount") != gold["amount"]:
        return "DECIDE"
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    table = {lab: 0 for lab in LABELS}
    for t in traces:
        lab = tag_failure(t)
        if lab is not None:
            table[lab] += 1
    return table


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    active = [lab for lab, cnt in table.items() if cnt > 0]
    if not active:
        return None
    return min(active, key=lambda lab: (-(table[lab] / fix_cost[lab]), lab))


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    out: dict[str, Counter] = {}
    for t in traces:
        lab = tag_failure(t)
        if lab is not None:
            out.setdefault(t["kind"], Counter())[lab] += 1
    return {kind: dict(cnt) for kind, cnt in out.items()}
