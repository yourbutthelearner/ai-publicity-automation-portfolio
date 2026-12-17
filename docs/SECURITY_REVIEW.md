# Security and privacy review (pre-publication)

Scope: every file in this repository, reviewed before first publication.

| Check | Method | Result |
|---|---|---|
| Credentials/tokens/keys | Regex for token prefixes, private-key blocks, `password`; exact-value comparison against every string value in the private sender config | None found |
| Real outlets, contacts, addresses | Compared all text against every outlet name, alias, contact name and email address in the private CRM | None (one generic word, "editor", is a false positive) |
| Non-synthetic email addresses | Regex: any address not ending in `.example` or `.invalid` | None |
| Local paths / personal config | Search for user-profile paths and account names | None |
| Production logs, mailbox data, approvals | Manual inventory: no `.jsonl` logs, `.eml`, `approved.json` from production, scheduling links or manuscripts | None present |
| Third-party copyright | Only original code, synthetic text, and unmodified excerpts of my own code. The book title is named; no book text or publisher assets | None |
| Network behavior of the demo | No `smtplib`/`imaplib`/socket imports; a test makes any socket call raise | Pass |
| Git history | Fresh repository, single new commit; no history copied from the private repository | Pass |
| Excerpts of production code | Read in full (`pacing.py`, `followup_timing.py`, `test_pacing.py`): no credentials, addresses, names or paths; they mention relative file names (`research/send_log.jsonl`, `execution/sequences.json`), incident dates and a policy date | Accepted: internal design detail only |
| Identity | Git author is the account's GitHub noreply address; the author's name appears in `NOTICE.md` by choice | Intended |
| Residual risk | Aggregate figures describe the real system (60 accepted messages over four documented days, 574 in the ledger, ~450 CRM records, status counts) and are stated with their limits. No per-contact data. | Accepted by the owner |

Re-run before any future public update: `python demo/tests/test_demo.py`, then repeat this review.
