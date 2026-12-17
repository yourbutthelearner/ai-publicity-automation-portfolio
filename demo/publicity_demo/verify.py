"""Post-dispatch verification: ledger vs simulated Sent folder vs approved hashes vs measured pacing."""
from .common import sha256, epoch
import pacing as pc


def verify(send_log, smtp, approved_doc, documented_interruptions=()):
    appr = {m["id"]: m for m in approved_doc["messages"]}
    rows, problems, prev = [], [], None
    for r in send_log:
        copies = [s for s in smtp.sent_folder if s["message_id"] == r["message_id"]]
        a = appr.get(r["id"])
        row = {"id": r["id"], "accepted": 200 <= r["smtp_code"] < 300, "sent_copies": len(copies),
               "hash_equal": bool(copies) and bool(a) and sha256(copies[0]["body"]) == a["draft_hash"],
               "recipient_ok": bool(copies) and copies[0]["to"] == r["to"]}
        if prev is not None:
            ok, iv = pc.interval_ok(prev, epoch(r["timestamp"]), 180, 900)
            row.update(interval_s=int(iv), interval_ok=ok)
            if not ok and r["id"] in documented_interruptions:
                row["interval_ok"] = "documented_interruption (NOT compliant pacing)"
            elif not ok:
                problems.append(f"{r['id']}: interval {int(iv)}s outside 180-900")
        prev = epoch(r["timestamp"])
        if row["sent_copies"] != 1: problems.append(f"{r['id']}: sent copies = {row['sent_copies']}")
        if not row["hash_equal"]: problems.append(f"{r['id']}: body hash differs from approved")
        rows.append(row)
    return {"rows": rows, "problems": problems, "passed": not problems and bool(rows)}
