# Safeguards and why they exist

| Safeguard | Mechanism | Failure it prevents |
|---|---|---|
| Qualification with recorded reasons | Normalized name, alias and **address** matching against the CRM; hard-skip statuses; verified route required; held lanes; YouTube minimum for YouTube-first formats | Contacting someone who declined, renamed outlets, shared inboxes |
| Deterministic draft QA | Lint (banned characters, length) before approval | Style/policy regressions that slip past review |
| Human editorial approval | Operator approves exact text | AI-authored content going out unreviewed |
| SHA-256 content binding | Hash of approved text stored; dispatcher recomputes from what will actually be sent | Text edited after approval |
| Separate live authorization | A different, dated object naming the messages; wrong stage or unapproved ids raise `PermissionError` | Treating "approved text" as "permission to send"; stale authorizations |
| Dry-run first | Same gates, no transmission | Surprises on the live path |
| Fresh read-only mailbox scan before each send | Reply/bounce/opt-out found at send time halts the run | Following up on someone who replied an hour ago |
| Daily cap | Count accepted sends per UTC day across all batches | Provider reputation damage, runaway loops |
| **Actual-interval pacing** | Schedule from the previous acceptance timestamp; gate the send on the projected interval; measure after | A drawn sleep is not an interval: a 867 s draw plus 59 s of checks gave 926 s on one production day |
| Halt before sending late | `deadline_ok` false -> exit 13, nothing sent | Silent limit breaches |
| Locks and in-flight marker | Exclusive lock; marker written before SMTP, cleared only on a definitive outcome | Concurrent runs; duplicate sends after an ambiguous outcome |
| No blind retry of ambiguous SMTP | Marker stays, run blocks | Double delivery |
| Verification | One Sent copy per acceptance, body hash equals approved, measured intervals | Ledger/mailbox drift |
| Honest reporting | Interruption gaps reported as non-compliant, never as passing | Metrics that look better than reality |
| Ledger-driven CRM updates | Only accepted sends advance a record | Phantom "sent" states |
| Streamlined QA policy | Automated gates by default; independent review only for material production-path changes | Review loops that consume hours without adding evidence |

Every item above is exercised in `demo/tests/test_demo.py` or `src/excerpts/test_pacing.py`.
