# Technology stack

| Area | Choice | Why |
|---|---|---|
| Language | Python 3.12, standard library only | No dependency risk; scripts remain runnable years later |
| State | JSON, JSONL (append-only), Markdown | Human-auditable, diffable, restorable from Git |
| Mail | SMTP submission and IMAP (read-only: `readonly` select, `BODY.PEEK`) via `smtplib`/`imaplib` in production | Works with ordinary hosted mailboxes; reads cannot mutate flags |
| Integrity | SHA-256 content hashes | Detect post-approval edits |
| Testing | `unittest`, deterministic simulated clock, injected faults | Reproduce incidents without touching real systems |
| AI | Claude Code for development, research and drafting; human approval for external actions | Speed with a controlled authority boundary |
| Automation extras | Windows Task Scheduler for a read-only daily audit; Playwright (optional) for form submissions with approval | |
| Platform | Windows 11 / PowerShell; Git | |

This portfolio demo needs only Python (no installs).
