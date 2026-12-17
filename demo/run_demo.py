"""End-to-end demonstration on synthetic data. Standard library only. No network, no credentials, no real contacts.
Usage:  python demo/run_demo.py            (all stages + failure scenarios)
        python demo/run_demo.py --quiet    (summary only)"""
import copy, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from publicity_demo.common import load, sha256, epoch, iso
from publicity_demo import qualify as Q, draft as D, approve as A, dispatch as X, verify as V, crm as C
from publicity_demo.sim import SimClock, SimMailbox, SimSMTP
import followup_timing as ft

START = epoch("2026-01-15T14:00:00Z")   # simulated UTC clock
AUTH_DAY = "2026-01-15"


def build():
    crm, cands = load("synthetic_crm.json"), load("synthetic_candidates.json")["candidates"]
    decisions = Q.qualify(cands, crm)
    by_id = {c["id"]: c for c in cands}
    drafts, lint_failures = [], {}
    for d in decisions:
        if d["ok"]:
            dr = D.render(by_id[d["id"]]); probs = D.lint(dr)
            (lint_failures.__setitem__(d["id"], probs) if probs else drafts.append(dr))
    approval = load("simulated_operator_approval.json")
    approved = A.bind(drafts, approval)
    return crm, cands, by_id, decisions, drafts, lint_failures, approval, approved


def auth(approved):
    return {"stage": "live_smtp_authorization", "utc_date": AUTH_DAY, "message_ids": [m["id"] for m in approved["messages"]]}


def fresh(approved, **mb):
    clock = SimClock(START)
    return clock, SimMailbox(**mb), SimSMTP(clock), {m["id"]: {k: m[k] for k in ("to", "subject", "body")} for m in approved["messages"]}


def main(quiet=False):
    say = (lambda *a: None) if quiet else print
    crm, cands, by_id, decisions, drafts, lint_failures, approval, approved = build()
    say("== 1. QUALIFICATION (%d candidates)" % len(cands))
    for d in decisions:
        say(f"   {d['id']} {d['outlet']:<28} {'QUALIFIED' if d['ok'] else 'REJECTED: ' + ', '.join(d['reasons'])}")
    say("== 2. DRAFTING + STRUCTURAL QA")
    say(f"   drafted {len(drafts)}; lint failures: {lint_failures}")
    say("== 3. EDITORIAL APPROVAL (simulated) + HASH BINDING")
    say(f"   approved by: {approved['approved_by']}; messages bound: {[m['id'] for m in approved['messages']]}; declined by operator: {approval['declined_ids']}")
    for m in approved["messages"][:2]:
        say(f"   {m['id']} {m['draft_hash'][:23]}...")
    authorization = A.authorize_live(approved, auth(approved))
    say("== 4. DRY-RUN DISPATCH (no send, same gates)")
    clock, mb, smtp, outbox = fresh(approved)
    log = []
    r = X.run(approved, outbox, authorization, clock, mb, smtp, log, live=False)
    say(f"   exit={r['exit_code']} would send: {[e['id'] for e in r['events'] if e['event']=='DRYRUN_WOULD_SEND']}; sent copies={len(smtp.sent_folder)}")
    say("== 5. SIMULATED 'LIVE' DISPATCH (fake SMTP, simulated clock)")
    clock, mb, smtp, outbox = fresh(approved)
    log = []
    r = X.run(approved, outbox, authorization, clock, mb, smtp, log, live=True, seed=7)
    for e in r["events"]:
        if e["event"] in ("SENT", "INTERVAL"):
            say("   ", e)
    say("== 6. POST-DISPATCH VERIFICATION")
    rep = V.verify(log, smtp, approved)
    say(f"   passed={rep['passed']} problems={rep['problems']}")
    say("== 7. CRM UPDATE + FOLLOW-UP SCHEDULING (uses production followup_timing)")
    new_crm = C.apply_sends(crm, log, by_id)
    for rec in new_crm["records"][-2:]:
        t1 = ft.parse_ts(rec["t1_sent_utc"]); t2 = ft.t2_earliest(t1)
        say(f"   {rec['outlet']}: T1 {rec['t1_sent_utc']} -> earliest T2 {rec['t2_earliest_utc']} -> if T2 sent then, earliest T3 {ft.t3_earliest(t1, t2).strftime('%Y-%m-%dT%H:%M:%SZ')}")
    results = {"normal": (r["exit_code"], rep["passed"])}

    say("== 8. FAILURE SCENARIOS (each must fail closed)")
    # B: body edited after approval
    clock, mb, smtp, outbox = fresh(approved); outbox["c02"]["body"] += "\nP.S. Unapproved change."
    log = []; rb = X.run(approved, outbox, authorization, clock, mb, smtp, log, live=True)
    say(f"   B tampered body      -> exit {rb['exit_code']} (9 = hash mismatch); messages sent before halt: {len(log)}; c02 sent: {any(x['id']=='c02' for x in log)}")
    # C: reply appears before 3rd send
    clock, mb, smtp, outbox = fresh(approved, replied=[approved["messages"][2]["to"]])
    log = []; rc = X.run(approved, outbox, authorization, clock, mb, smtp, log, live=True)
    say(f"   C late reply         -> exit {rc['exit_code']} (3 = reply on fresh scan); sent: {len(log)}; recipient #3 sent: {any(x['to']==approved['messages'][2]['to'] for x in log)}")
    # D: IMAP drop mid-scan => pacing exception, then separately authorized resume
    clock, mb, smtp, outbox = fresh(approved, scan_seconds=250, disconnect_during=approved["messages"][2]["id"])
    log = []; rd = X.run(approved, outbox, authorization, clock, mb, smtp, log, live=True, seed=3)
    say(f"   D IMAP disconnect    -> exit {rd['exit_code']} (13 = pacing exception, halted BEFORE sending late); sent so far: {len(log)}")
    clock.sleep(5000)                                                         # hours pass; operator issues a NEW authorization
    mb.scan_seconds, mb.disconnect_during = 60, None
    rr = X.run(approved, outbox, auth(approved), clock, mb, smtp, log, live=True, seed=4)
    boundary = [m["id"] for m in approved["messages"]][2]
    rep2 = V.verify(log, smtp, approved, documented_interruptions={boundary})
    say(f"      resumed run exit {rr['exit_code']}; total sent {len(log)}/{len(approved['messages'])}; interruption interval at {boundary}: {[r.get('interval_ok') for r in rep2['rows'] if r['id']==boundary]}")
    say(f"      no duplicates: {len({x['to'] for x in log}) == len(log)}; verification passed={rep2['passed']}")
    return {"normal": results["normal"], "B": rb["exit_code"], "C": rc["exit_code"], "D": rd["exit_code"], "resume": rr["exit_code"], "resume_passed": rep2["passed"]}


if __name__ == "__main__":
    out = main(quiet="--quiet" in sys.argv)
    print("SUMMARY", json.dumps(out))
