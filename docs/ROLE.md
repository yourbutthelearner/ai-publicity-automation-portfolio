# My role, and what was AI-generated

**Positioning: Project owner, system architect, workflow designer, and AI-assisted developer.**

I designed and directed the publicity automation system, defined its workflows and operational requirements, established its acceptance and safety requirements, supervised its implementation using Claude Code, reviewed outputs, and directed iterative engineering improvements. Claude Code (Anthropic's AI coding agent) generated much of the Python implementation. I am the sole approver of every outbound message.

## What I contributed
- **Product direction and architecture:** the objective, the lane/eligibility/exclusion model, the three separate approvals (editorial approval, production readiness, live authorization), the CRM-and-ledger design, and the requirement that follow-up dates derive only from SMTP-accepted sends.
- **Operational and safety requirements:** the daily cap, the actual-interval pacing requirement (180-900 s), duplicate/suppression/stop-on-reply controls, fail-closed behavior, locks, no blind retries, and honest reporting of interruptions.
- **Acceptance criteria and testing requirements:** what each batch had to prove before and after dispatch (hash equality, one Sent copy per acceptance, measured intervals, quota accounting); regression tests that reproduce past incidents.
- **Supervision and review:** I reviewed outputs, rejected or corrected work, and verified results against the ledger and Sent folder rather than trusting an agent's summary.
- **Incident response and iteration:** after the duplicate-send, pacing-overrun and interrupted-session incidents I decided the response and directed the engineering fixes recorded in [ENGINEERING_HISTORY.md](ENGINEERING_HISTORY.md).
- **Governance:** policies on QA scope, backup, security and what AI may and may not do autonomously; I handled editorial judgment and personal correspondence myself.

## What Claude Code generated
Most of the Python code (skills, dispatchers, timing/pacing/eligibility modules, verification and bookkeeping scripts), the unit and simulation tests, research and drafting assistance, documentation, and this portfolio's demo. I do not claim to have personally written that code.

## How AI was kept in a safe role
AI output is a proposal. Anything irreversible needs my explicit approval, enforced in code by separate gates, content hashes and fail-closed checks.
