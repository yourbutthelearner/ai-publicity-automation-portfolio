"""Fail-closed dispatcher modelled on the production dispatcher. Exit codes mirror production where applicable:
3 reply found on fresh scan, 4 daily cap, 5 lock/in-flight, 9 hash/authorization mismatch, 13 pacing exception."""
import random
from .common import sha256, epoch
from .sim import MailboxDisconnect
import pacing as pc

DMIN, DMAX, CAP = 180, 900, 15


def run(approved_doc, outbox, authorization, clock, mailbox, smtp, send_log, live, seed=1, overhead_budget=None):
    """outbox: id -> message actually about to be transmitted (what the sender would read). send_log: list, append-only."""
    saved = pc.OVERHEAD_BUDGET_S
    if overhead_budget is not None:
        pc.OVERHEAD_BUDGET_S = overhead_budget
    try:
        return _run(approved_doc, outbox, authorization, clock, mailbox, smtp, send_log, live, seed)
    finally:
        pc.OVERHEAD_BUDGET_S = saved


def _run(approved_doc, outbox, authorization, clock, mailbox, smtp, send_log, live, seed):
    rng, events, state = random.Random(seed), [], {"exit": 0}
    log = lambda e, **k: events.append({"event": e, "t": int(clock.now()), **k})
    day = authorization["utc_date"]
    prev = epoch(send_log[-1]["timestamp"]) if send_log else None
    for i, m in enumerate(m for m in approved_doc["messages"] if m["id"] in authorization["message_ids"]):
        if any(r["to"] == m["to"] and r["touch"] == "t1" for r in send_log):
            log("SKIP_ALREADY_ACCEPTED", id=m["id"]); continue                       # duplicate prevention
        if prev is None:
            pass
        elif i == 0 or not any(e["event"] == "SENT" for e in events):
            clock.sleep(pc.first_send_wait_s(prev, clock.now(), DMIN))            # first send of a run: minimum spacing only
        else:
            clock.sleep(max(0, pc.checks_start_epoch(prev, pc.draw_gap(rng, DMIN, DMAX)) - clock.now()))
        accepted_today = sum(1 for r in send_log if r["timestamp"][:10] == day and 200 <= r["smtp_code"] < 300)
        if accepted_today >= CAP:
            log("STOP_CAP"); state["exit"] = 4; break
        if sha256(outbox[m["id"]]["body"]) != m["draft_hash"]:
            log("STOP_HASH_MISMATCH", id=m["id"]); state["exit"] = 9; break         # content differs from what the operator approved
        for attempt in (1, 2):                                                      # production retries by redoing the WHOLE scan
            try:
                replied = mailbox.scan(clock, m["id"]); break
            except MailboxDisconnect:
                log("SCAN_DISCONNECT", id=m["id"], attempt=attempt)
        else:
            log("STOP_SCAN_FAILED"); state["exit"] = 6; break
        if m["to"].lower() in replied:
            log("STOP_REPLY_FOUND", id=m["id"]); state["exit"] = 3; break
        if prev is not None and any(e["event"] == "SENT" for e in events):
            ok, projected, slack = pc.deadline_ok(prev, clock.now(), DMAX)
            if not ok:
                log("STOP_PACING_EXCEPTION", id=m["id"], slack_s=int(slack)); state["exit"] = 13; break   # halt BEFORE sending late
        if not live:
            log("DRYRUN_WOULD_SEND", id=m["id"]); continue
        res = smtp.send(outbox[m["id"]])
        row = {"timestamp": res["timestamp"], "batch_date": day, "id": m["id"], "to": m["to"], "touch": "t1",
               "smtp_code": res["smtp_code"], "message_id": res["message_id"]}
        send_log.append(row)
        if prev is not None and any(e["event"] == "SENT" for e in events):
            ok, iv = pc.interval_ok(prev, epoch(row["timestamp"]), DMIN, DMAX)
            log("INTERVAL", id=m["id"], seconds=int(iv), within_bounds=ok)
            if not ok:
                state["exit"] = 13; break                                           # measured breach is recorded and halts
        prev = epoch(row["timestamp"])
        log("SENT", id=m["id"], message_id=res["message_id"])
    return {"exit_code": state["exit"], "events": events}
