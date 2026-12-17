# Demo guide

**Run:** `python demo/run_demo.py` (add `--quiet` for the summary line). **Test:** `python demo/tests/test_demo.py`.

The demo uses `demo/data/*.json` (fictional outlets, `.example` addresses) and a simulated clock, SMTP server and mailbox (`demo/publicity_demo/sim.py`). The package never imports `smtplib`, `imaplib` or opens a socket; a test replaces `socket.socket` with a function that raises and runs the whole pipeline.

| Stage | Module | Output you will see |
|---|---|---|
| 1 Qualification | `qualify.py` | per-prospect QUALIFIED/REJECTED with reasons (e.g. suppressed by shared address, lane on hold) |
| 2 Drafting + QA | `draft.py` | one draft blocked for a banned character |
| 3 Approval + binding | `approve.py` | simulated operator decision file; hashes bound |
| 4 Dry-run | `dispatch.py` (live=False) | "would send" list, zero sent |
| 5 Simulated dispatch | `dispatch.py` + `sim.py` + `pacing.py` (real) | SENT / INTERVAL events |
| 6 Verification | `verify.py` | Sent copy, hash, interval checks |
| 7 CRM + follow-ups | `crm.py` + `followup_timing.py` (real) | earliest T2 and T3 dates from actual timestamps |
| 8 Failure injection | `run_demo.py` | exit 9 (hash), 3 (reply), 13 (pacing) then a resume |

Exit codes mirror the production dispatcher where applicable. The simulation is a faithful sketch of control flow, not the production code.

**Things to modify to explore:** change a recipient in `synthetic_crm.json` to see a suppression; edit `scan_seconds` in `run_demo.py` to move the pacing margin; alter `simulated_operator_approval.json` to change which messages are bound.
