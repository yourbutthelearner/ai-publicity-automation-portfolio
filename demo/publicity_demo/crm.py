"""CRM bookkeeping: only messages with SMTP acceptance evidence advance a record, then follow-up dates come from ACTUAL timestamps."""
import copy
from .common import iso  # imports first: puts the production excerpts on sys.path
import followup_timing as ft


def apply_sends(crm, send_log, id_to_candidate):
    new = copy.deepcopy(crm)
    for r in send_log:
        if not (200 <= r["smtp_code"] < 300):
            continue
        c = id_to_candidate[r["id"]]
        t1 = ft.parse_ts(r["timestamp"])
        new["records"].append({"outreach_id": "out-" + r["id"], "outlet": c["outlet"], "contact_email": c["email"], "associated_addresses": [],
                               "outreach_status": "pitched_waiting", "touches_sent": 1, "last_touch": "t1", "t1_sent_utc": r["timestamp"],
                               "t1_message_id": r["message_id"], "t2_earliest_utc": ft.t2_earliest(t1).strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "cadence_active": True})
    new.setdefault("change_log", []).append("demo: recorded accepted sends only")
    return new
