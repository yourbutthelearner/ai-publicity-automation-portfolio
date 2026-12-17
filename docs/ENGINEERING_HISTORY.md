# Engineering history: real problems and what changed

Dates are from the production project. Each entry names the defect, the root cause and the durable fix.

| When (2026) | Problem | Root cause | Resolution |
|---|---|---|---|
| Jun 26 | Duplicate sends from two overlapping processes | A background task's timeout was assumed to stop the process; it does not | Per-batch exclusive lock; "never assume a timeout killed a process"; later a project-wide dispatch lock |
| Oct 19 | Some follow-ups were wrongly exempted from the cadence | Routing folder/lane names were being read as media type | Explicit `true_media_type` required; a preflight scans runs and refuses ambiguous records |
| Nov 8-24 | Follow-up timing was loosely defined | Cadence config only anchored on the first touch | `followup_timing.py`: T2 >= T1+6 days; T3 >= max(T1+14, T2+8); only SMTP-accepted rows count; no inferred dates; unit tests |
| Nov 19 | A draft approved before a reply could still be sent | Send path trusted a stored approval status | `send_eligibility.py` re-reads the CRM on every call and fails closed (stop-on-reply) |
| Dec 2 | One interval measured 926 s against a 900 s limit | Dispatcher slept a drawn delay, then spent 59 s on checks and startup | `pacing.py`: schedule from the previous acceptance, gate on the projected interval, measure after sending; regression test of the exact 867+59 case |
| Dec 2-3 | Quota ambiguity between automated and personal mail | Both appear in the Sent folder | `quota_accounting.py`: three counts (automated, personal, total), ambiguous items flagged not exempted |
| Dec 11-13 | A word-limit check blocked approved near-standalone follow-ups only in preflight | Live path never enforced the limit; preflight did | A batch-scoped, hash-and-recipient-bound exception file with negative tests, instead of editing the shared template |
| Dec 13 | IMAP server dropped the connection mid-scan; retry re-ran the whole scan; the 900 s ceiling could no longer be met | Overhead reserve (120 s) smaller than real scan times (142-254 s) | Dispatcher halted before sending late (exit 13, nothing sent). Diagnosed; reserve raised for that run; a second dispatcher handoff verified the earlier session before continuing; the 5,110 s gap was documented as an interruption, not compliant pacing; resume used a separate authorization |
| Dec 13 | Excessive independent review cycles slowed routine work | Review applied by habit to every task | Written policy: automated gates by default; one focused review only for material production-path changes |

## Testing approach
Pure modules have unit tests (including regression tests that reproduce past incidents). Batch-scoped dispatchers were exercised with simulated two-run tests (over 100 cases) before live use. Production evidence per day: send ledger, Sent-folder verification, and quota report.

## What I would build next
A resumable mailbox scan, a relocatable dispatcher root, promotion of the two-run handoff into the shared template, CI, and a small database or SQLite ledger to replace lock files.
