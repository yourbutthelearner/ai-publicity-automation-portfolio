# Architecture

## Components
```mermaid
flowchart TB
  subgraph Data[File-based state - no database]
    CRM[(CRM JSON: outlet + contact identity, status, touches, evidence)]
    LOG[(Append-only send log JSONL)]
    THR[(Thread map: Message-IDs)]
    APP[(approved.json: text + SHA-256)]
  end
  subgraph Logic[Pure, unit-tested modules]
    EL[send_eligibility\nfail-closed stop-on-reply]
    HC[history_check\nname/alias/address matching]
    FT[followup_timing\nT2/T3 earliest time]
    PC[pacing\nactual-interval arithmetic]
    QA[quota_accounting\n3-way daily count]
  end
  subgraph IO[Side-effecting - supervised]
    DSP[Dispatcher: one touch per run]
    SND[Canonical sender: SMTP + Sent copy]
    IMAP[Read-only IMAP scan: readonly select, BODY.PEEK]
  end
  Operator((Operator)) -->|editorial approval| APP
  Operator -->|dated live authorization| DSP
  CRM --> EL & HC & FT
  APP --> DSP
  DSP --> EL & PC & IMAP
  DSP --> SND --> LOG & THR
  LOG --> QA & FT
  LOG --> VER[Post-dispatch verification] --> CRM
```
Design choices:
- **Plain files and pure functions.** Timing, pacing, eligibility are pure functions of data, so they are deterministic and unit-testable. Side effects (IMAP, SMTP) are confined to a small dispatcher.
- **The ledger is the source of truth for "sent".** Follow-up dates and quotas derive from SMTP-accepted rows, never from plans or dry-runs.
- **Separation of duties.** The AI drafts and prepares; the human approves text; a different explicit action authorizes sending.

## Limitations
No database, locking is by lock files, the dispatcher hard-codes a root path, mailbox scans are not resumable, there is no CI, and relationship classification of replies is human/AI-reviewed rather than automated.
