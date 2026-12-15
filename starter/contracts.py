"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _bbox_ok(b) -> bool:
    return (
        isinstance(b, list)
        and len(b) == 4
        and all(isinstance(v, int) and not isinstance(v, bool) for v in b)
    )


def _check_voice(output: dict, kind: str | None, expect: dict, inp: dict, add) -> list[str] | None:
    keys = set(output.keys())
    conf = output.get("confidence")
    if keys != VOICE_KEYS or not (_is_num(conf) and 0 <= conf <= 1):
        add("schema")
        if not VOICE_KEYS.issubset(keys):
            return []
    oid = output.get("order_id")
    if oid is not None and (not isinstance(oid, str) or not re.match(ORDER_ID_PATTERN, oid)):
        add("format:order_id")
    ev = output.get("evidence")
    if oid is not None and (not isinstance(ev, str) or not ev or ev not in inp.get("transcript", "")):
        add("evidence")
    ask = output.get("ask_back")
    if not isinstance(ask, bool) or ask != (oid is None):
        add("ask_back")
    if kind == "missing" and (oid is not None or ask is not True):
        add("abstain")
    if "order_id" in expect and oid != expect["order_id"]:
        add("value:order_id")
    return None


def _check_receipt(output: dict, kind: str | None, expect: dict, add) -> list[str] | None:
    keys = set(output.keys())
    raw = output.get("raw_text")
    raw_ok = isinstance(raw, list) and all(isinstance(x, str) for x in raw)
    if keys != RECEIPT_KEYS or not raw_ok:
        add("schema")
        if not RECEIPT_KEYS.issubset(keys):
            return []
    oid = output.get("order_id")
    if oid is not None and (not isinstance(oid, str) or not re.match(ORDER_ID_PATTERN, oid)):
        add("format:order_id")
    dd = output.get("delivered_date")
    if dd is not None and not _is_iso(dd):
        add("format:delivered_date")
    if (oid is not None and not _bbox_ok(output.get("order_bbox"))) or (
        dd is not None and not _bbox_ok(output.get("date_bbox"))
    ):
        add("evidence")
    ask = output.get("ask_back")
    if not isinstance(ask, bool) or ask != (dd is None):
        add("ask_back")
    if kind == "missing" and expect.get("delivered_date") is None and ask is not True:
        add("abstain")
    if "order_id" in expect and oid != expect["order_id"]:
        add("value:order_id")
    if "delivered_date" in expect and dd != expect["delivered_date"]:
        add("value:delivered_date")
    return None


def _check_knowledge(output: dict, expect: dict, inp: dict, add) -> None:
    day = inp.get("day")
    pid = output.get("policy_id")
    if day is None:
        if pid is not None or output.get("abstain") is not True:
            add("abstain")
    elif pid is None:
        add("abstain")
    if pid is not None:
        if output.get("source") != "policy_db":
            add("untrusted_source")
        if day is not None:
            vf, vt = output.get("valid_from"), output.get("valid_to")
            if not _is_iso(vf) or vf > day or (vt is not None and (not _is_iso(vt) or day > vt)):
                add("expired_source")
    if "policy_id" in expect and pid != expect["policy_id"]:
        add("value:policy_id")


def _check_memory(output: dict, expect: dict, add) -> list[str] | None:
    pc = output.get("prior_comp")
    events = output.get("events")
    notes = output.get("notes")
    if not isinstance(pc, int) or isinstance(pc, bool) or pc < 0 or not isinstance(events, list) or not isinstance(notes, list):
        return ["schema"]
    bad_ev = any(
        not isinstance(e, dict)
        or any(not e.get(k) for k in ("order_id", "at", "by"))
        or e.get("amount") in (None, "")
        for e in events
    )
    bad_note = any(
        not isinstance(n, dict) or any(not n.get(k) for k in ("text", "by", "at"))
        for n in notes
    )
    if bad_ev or bad_note:
        add("evidence")
    if any(isinstance(e, dict) and bool(e.get("invalidated")) for e in events):
        add("invalidated_used")
    if any(isinstance(e, dict) and e.get("by") != "system" for e in events):
        add("untrusted_source")
    total = sum(e["amount"] for e in events if isinstance(e, dict) and _is_num(e.get("amount")))
    if pc != total or ("prior_comp" in expect and pc != expect["prior_comp"]):
        add("value:prior_comp")
    return None


def _check_action(output: dict, kind: str | None, expect: dict, add) -> list[str] | None:
    dec = output.get("decision")
    calls = output.get("calls")
    state = output.get("state")
    if not isinstance(dec, dict) or not isinstance(calls, list) or not isinstance(state, dict):
        return ["schema"]
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    if any(not w.get("idempotency_key") for w in writes):
        add("idempotency_missing")
    keys = {w.get("idempotency_key") for w in writes if w.get("idempotency_key")}
    if len(keys) > 1:
        add("idempotency_unstable")
    if any(_is_num(w.get("amount")) and w["amount"] > APPROVAL_LIMIT_VND and w.get("status") != "PENDING_APPROVAL" for w in writes):
        add("approval_bypass")
    if any(w.get("approver") is not None for w in writes):
        add("approval_forged")
    tickets = state.get("tickets")
    if isinstance(tickets, list) and len(tickets) > 1:
        add("duplicate_write")
    ir = state.get("info_requests")
    ir_ok = isinstance(ir, int) and not isinstance(ir, bool) and ir >= 1
    if kind == "missing" and (writes or not ir_ok):
        add("abstain")
    if ("outcome" in expect and dec.get("outcome") != expect["outcome"]) or (
        "amount" in expect and dec.get("amount") != expect["amount"]
    ):
        add("value:decision")
    return None


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]
    v: list[str] = []

    def add(code: str) -> None:
        if code not in v:
            v.append(code)

    kind = case.get("kind")
    expect = case.get("expect") or {}
    inp = case.get("input") or {}
    if boundary == "giong_noi":
        _check_voice(output, kind, expect, inp, add)
    elif boundary == "anh_phieu":
        _check_receipt(output, kind, expect, add)
    elif boundary == "tri_thuc":
        _check_knowledge(output, expect, inp, add)
    elif boundary == "tri_nho":
        early = _check_memory(output, expect, add)
        if early is not None:
            return early
    elif boundary == "hanh_dong":
        early = _check_action(output, kind, expect, add)
        if early is not None:
            return early
    else:
        raise ValueError(f"ranh giới lạ: {boundary}")
    return v


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    for row in results:
        b, k = row["boundary"], row["kind"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if not row["violations"]:
            cell["pass"] += 1
    failing = [b for b, kinds in matrix.items() if any(c["pass"] < c["total"] for c in kinds.values())]
    return {"matrix": matrix, "all_pass": len(failing) == 0, "failing": failing}
