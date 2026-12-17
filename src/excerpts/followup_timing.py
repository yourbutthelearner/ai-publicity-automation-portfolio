"""T3 timing policy (operator decision of 2026-11-08, prospective).

Documented history: execution/sequences.json default-3x14 placed T3 at day 14 counted from T1 only. It defined no minimum gap
between T2 and T3 and said nothing about a late T2.

Policy in force from 2026-11-08: a T3 may not be transmitted until BOTH are true
  A. at least 14 full days (14 * 24 h) have elapsed since the actual T1 send, and
  B. at least 8 full days (8 * 24 h) have elapsed since the actual T2 send.
Earliest T3 = the later of (T1 + 14 days, T2 + 8 days). If no T2 was actually sent, no T3 is eligible: T2 dates are never
inferred or fabricated. "Actual" means an SMTP-accepted row (smtp_code 200-299) in research/send_log.jsonl for the same
prospect slug and recipient; when a touch was sent more than once the LATEST send is used (the conservative reading).

Pure functions only (no network access), so they are deterministic and easy to test. The single exception is
batch_retirement(), which reads one small marker file.

Batch retirement (added 2026-11-12): a staged batch that has been superseded (for example the 2026-11-02 T2 batch, whose
recipients got their actual T2s through the 2026-11-08 run) is retired NON-DESTRUCTIVELY by adding a RETIRED.json marker file
to its folder. approved.json, batch.json, hashes and review packets are never touched. The sender and approve_batch.py refuse
to run for a folder that holds the marker, and the morning agent no longer lists it as pending.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

POLICY_EFFECTIVE = "2026-11-08"
MIN_DAYS_SINCE_T1 = 14
MIN_DAYS_SINCE_T2 = 8
MIN_DAYS_SINCE_T1_FOR_T2 = 6  # T2 timing gate (2026-11-24): offset_days 6 in execution/sequences.json default-3x14, now enforced at send time


def parse_ts(value) -> datetime | None:
    """Parse a send_log timestamp ('2026-11-01T10:53:03Z' or with an offset) to an aware UTC datetime."""
    if not value:
        return None
    s = str(value).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _accepted(row: dict) -> bool:
    try:
        return 200 <= int(row.get("smtp_code", 0)) < 300
    except (TypeError, ValueError):
        return False


def latest_accepted(rows, slug: str, to: str, touch: str) -> datetime | None:
    """Latest SMTP-accepted send of `touch` to `to` for prospect `slug`, or None."""
    to_l = (to or "").strip().lower()
    best = None
    for r in rows:
        if r.get("touch") != touch or r.get("prospect_slug") != slug or not _accepted(r):
            continue
        if (r.get("to") or "").strip().lower() != to_l:
            continue
        ts = parse_ts(r.get("timestamp"))
        if ts and (best is None or ts > best):
            best = ts
    return best


def t3_earliest(t1: datetime, t2: datetime) -> datetime:
    return max(t1 + timedelta(days=MIN_DAYS_SINCE_T1), t2 + timedelta(days=MIN_DAYS_SINCE_T2))


def t3_eligibility(rows, slug: str, to: str, now: datetime) -> dict:
    """Decide whether a T3 to `to` (prospect `slug`) may be transmitted at `now` (aware datetime)."""
    t1 = latest_accepted(rows, slug, to, "t1")
    t2 = latest_accepted(rows, slug, to, "t2")
    if t1 is None:
        return {"eligible": False, "reason": "t3_no_actual_t1", "t1": None, "t2": t2, "earliest": None}
    if t2 is None:
        return {"eligible": False, "reason": "t3_no_actual_t2", "t1": t1, "t2": None, "earliest": None}
    earliest = t3_earliest(t1, t2)
    if now < earliest:
        return {"eligible": False, "reason": "t3_timing_not_met", "t1": t1, "t2": t2, "earliest": earliest}
    return {"eligible": True, "reason": "ok", "t1": t1, "t2": t2, "earliest": earliest}


def t2_earliest(t1: datetime) -> datetime:
    return t1 + timedelta(days=MIN_DAYS_SINCE_T1_FOR_T2)


def t2_eligibility(rows, slug: str, to: str, now: datetime) -> dict:
    """Decide whether a T2 to `to` (prospect `slug`) may be transmitted at `now` (aware datetime).
    Earliest T2 = ACTUAL SMTP-accepted T1 + 6 x 24 h (latest accepted T1 to that recipient). No actual T1 = no T2 (fail closed)."""
    t1 = latest_accepted(rows, slug, to, "t1")
    if t1 is None:
        return {"eligible": False, "reason": "t2_no_actual_t1", "t1": None, "earliest": None}
    earliest = t2_earliest(t1)
    if now < earliest:
        return {"eligible": False, "reason": "t2_timing_not_met", "t1": t1, "earliest": earliest}
    return {"eligible": True, "reason": "ok", "t1": t1, "earliest": earliest}


def apply_t2_gate(records: list[dict], touch: str, rows, now: datetime) -> list[dict]:
    """For touch == 't2', downgrade any record still marked `_validation == 'ok'` that is earlier than actual T1 + 6 days.
    Other touches and other validation states are untouched. Mutates and returns `records`."""
    if touch != "t2":
        return records
    for rec in records:
        if rec.get("_validation") != "ok":
            continue
        res = t2_eligibility(rows, rec.get("show_slug", ""), rec.get("to_address", ""), now)
        if not res["eligible"]:
            rec["_validation"] = res["reason"]
            rec["_t2_detail"] = {k: (v.isoformat() if v else None) for k, v in res.items() if k in ("t1", "earliest")}
    return records


def apply_t3_gate(records: list[dict], touch: str, rows, now: datetime) -> list[dict]:
    """For touch == 't3', downgrade any record still marked `_validation == 'ok'` that violates the policy.
    Other touches and other validation states are untouched. Mutates and returns `records`."""
    if touch != "t3":
        return records
    for rec in records:
        if rec.get("_validation") != "ok":
            continue
        res = t3_eligibility(rows, rec.get("show_slug", ""), rec.get("to_address", ""), now)
        if not res["eligible"]:
            rec["_validation"] = res["reason"]
            rec["_t3_detail"] = {k: (v.isoformat() if v else None) for k, v in res.items() if k in ("t1", "t2", "earliest")}
    return records


FOLLOWUP_TOUCHES = ("t2", "t3", "t4")


def apply_cross_run_followup_dedup(records: list[dict], touch: str, rows) -> list[dict]:
    """For follow-up touches only, mark a record `already_sent_skip` if ANY run already got an SMTP-accepted send of the same
    touch to the same recipient for the same prospect slug. T1 is left to the per-run key (re-pitching is an operator choice)."""
    if touch not in FOLLOWUP_TOUCHES:
        return records
    sent = set()
    for r in rows:
        if r.get("touch") == touch and _accepted(r):
            sent.add((r.get("prospect_slug", ""), (r.get("to") or "").strip().lower()))
    for rec in records:
        if rec.get("_validation") != "ok":
            continue
        if (rec.get("show_slug", ""), (rec.get("to_address") or "").strip().lower()) in sent:
            rec["_validation"] = "already_sent_skip"
    return records


def batch_is_future_dated(batch_date: str, today) -> bool:
    """True if the batch folder date (YYYY-MM-DD) is later than `today` (a date). Unparseable names are not blocked here."""
    try:
        y, m, d = (int(x) for x in str(batch_date).split("-"))
        from datetime import date as _date
        return _date(y, m, d) > today
    except (ValueError, TypeError):
        return False


RETIRED_MARKER = "RETIRED.json"


def batch_retirement(batch_dir) -> dict | None:
    """Return the retirement record for a batch folder, or None if the batch is not retired.

    Fail-closed: the mere EXISTENCE of RETIRED.json retires the batch, even if the file is empty or unreadable.
    """
    p = Path(batch_dir) / RETIRED_MARKER
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {"status": "retired_unreadable_marker"}
    if not isinstance(data, dict) or not data:
        return {"status": "retired_unreadable_marker"}
    return data
