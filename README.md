# AI-Assisted Publicity Automation: a safety-first outreach system

A portfolio extract of a real, working system I built with Claude Code to run publicity for a published book (*In the Shadow of Goliath*, 2026). The production system is private (it holds real contacts and correspondence). **This repository contains only synthetic data, a runnable simulation, and a few unmodified production modules.**

> Honest framing: this is a small, single-operator, file-based system, not a SaaS product. Its value is in the engineering discipline around an irreversible action (sending email to real people): qualification, human approval, content binding, rate/pacing control, fail-closed dispatch, verification and recovery.

## The problem
Book publicity is repetitive research plus high-stakes communication. Mistakes are public and irreversible: emailing someone who declined, sending a message the author never approved, exceeding a provider's rate limits, or double-sending after a crash. AI can draft and research quickly, but it must not be trusted to *authorize* sending.

## The solution in one picture
```mermaid
flowchart LR
  A[Research + prospect data] --> B[Qualification\ndedup, suppression, route, lane holds]
  B --> C[Drafting + deterministic QA]
  C --> D[/Human editorial approval/]
  D --> E[SHA-256 content binding]
  E --> F[Preflight + dry-run]
  F --> G[/Separate dated live authorization/]
  G --> H[Fail-closed dispatcher\nfresh mailbox scan, hash check,\ncap, pacing gate, locks]
  H --> I[(Send log)]
  I --> J[Verification\nSent copy, hash, intervals]
  J --> K[(CRM + follow-up schedule)]
  K --> B
```
Two human gates (D and G) are deliberately separate: approving *text* is not permission to *send*. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Try it in 60 seconds (no install, no network, no credentials)
Python 3.10+ recommended (developed and tested on 3.12); standard library only.
```bash
python demo/run_demo.py            # qualification -> drafting -> approval -> dry-run -> simulated dispatch -> verification -> follow-ups -> 3 failure scenarios
python demo/tests/test_demo.py     # 10 tests, incl. a test that fails if any socket is opened
python src/excerpts/test_pacing.py # unit tests of the real production pacing module
```
What you will see: 17 synthetic prospects reduced to 7 by qualification rules (each rejection explained), one draft blocked by QA, one declined by the "operator", 6 messages bound to hashes; a dry-run; a simulated paced dispatch with every interval inside 180-900 s; then failure injection: edited-after-approval body (halts, exit 9), late reply (halts, exit 3), IMAP disconnect mid-scan (halts *before* sending late, exit 13) followed by a separately authorized resume with the gap reported as a **non-compliant interruption**, never as compliant pacing. Details: [docs/DEMO.md](docs/DEMO.md).

## What is real here
| Path | What it is |
|---|---|
| `src/excerpts/pacing.py`, `followup_timing.py`, `test_pacing.py` | Unmodified production modules (test file: only the import-path line changed). Pure functions, no I/O. |
| `demo/` | A new, synthetic, simulation-only re-creation of the pipeline's control flow for demonstration. It is **not** the production dispatcher; it mirrors its gates and exit codes. |
| `docs/` | Architecture, safeguards and rationale, engineering history, my role, tech stack, security review. |

## Capabilities of the production system (summary)
Python 3.12, stdlib-only automation: prospect discovery and qualification across lanes; contact-route verification; duplicate/suppression checks against a JSON CRM (~450 outlet records) and an append-only send ledger; Claude-assisted drafting with deterministic QA; chat-based human approval; SHA-256 binding of approved text; production batches with read-only IMAP preflight; paced SMTP dispatch with locks, in-flight markers and a 15/UTC-day cap; threading for T1/T2/T3 follow-ups with timing rules; Sent-folder reconciliation; quota accounting; interrupted-run recovery; and a documented QA policy.

## Results and limitations
**Real production record (private project, verified against its send ledger and Sent folder):**
- Four completed fifteen-message campaign days (Dec 2, 3, 11 and 13, 2026): **60 SMTP-accepted messages**, each day reconciled against the Sent folder with body-hash, threading and interval checks. The ledger records 574 SMTP-accepted messages over the whole campaign (spring to December 2026).
- Automated qualification, T1/T2/T3 follow-up timing, duplicate and suppression checks, a daily quota, hash-bound approved messages, pacing enforcement, and recovery from an interrupted run (Dec 13).
- **SMTP acceptance is not proof of inbox delivery.** The system records acceptance plus a Sent-folder copy; it cannot see the recipient's inbox.
- Outcomes: the campaign's CRM records (Dec 2026) list 10 completed appearances, 7 booked interviews and 3 recorded interviews awaiting release, among about 450 outlet records. These came from a mix of automated outreach, inbound invitations and relationships I handled personally; **the automation did not independently produce each of them, and I claim no attribution or commercial return.** Booking and replies were handled by me, not by software.

**Synthetic demo results are not production results:** everything under `demo/` runs on fictional data and a simulated clock/SMTP/mailbox.

**Limitations:** single operator, no database or CI, hard-coded paths in dispatchers, no resumable mailbox scan, reply classification is human/AI-reviewed. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#limitations).

## My role
**Project owner, system architect, workflow designer, and AI-assisted developer.** I designed and directed the system, defined its workflows, operational requirements, and acceptance and safety requirements, supervised implementation with Claude Code, reviewed its outputs, and directed iterative engineering improvements after each incident. Claude Code generated much of the Python implementation; I did not hand-write that code. Details: [docs/ROLE.md](docs/ROLE.md).

## Documents
[Architecture and rationale](docs/ARCHITECTURE.md) | [Safeguards](docs/SAFEGUARDS.md) | [Demo guide](docs/DEMO.md) | [Engineering history](docs/ENGINEERING_HISTORY.md) | [My role](docs/ROLE.md) | [Tech stack](docs/TECH_STACK.md) | [Security review](docs/SECURITY_REVIEW.md) | [Rights notice](NOTICE.md)

## Rights
Provided for portfolio evaluation only. No license for reuse is granted; see [NOTICE.md](NOTICE.md).
