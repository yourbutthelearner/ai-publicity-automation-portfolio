"""Pure pacing arithmetic for the live dispatcher (added 2026-12-02 after the 926 s interval on Dec 2).

Requirement: the ACTUAL interval between consecutive SMTP acceptances (send_log timestamps) is within [DMIN, DMAX] (sender constants, 180-900 s).
Dec 2 failure: the dispatcher drew a delay of 867 s and slept it, then ran pre-send checks (mailbox scan, eligibility) and sender startup, which took 59 s
more, giving 926 s. A drawn sleep is not an interval. These helpers schedule against the previous acceptance time and gate the send on the projected interval.

No I/O, no clock reads: callers pass epochs (seconds). Deterministic under test."""
from __future__ import annotations

MIN_MARGIN_S = 5          # draw at least DMIN + this, so timestamp truncation and early completion can never reach DMIN
OVERHEAD_BUDGET_S = 120   # time reserved below DMAX for pre-send checks + sender startup (observed on Dec 2: 3-59 s)
STARTUP_BUDGET_S = 30     # worst-case sender startup + SMTP handshake allowed after the checks clear (observed 3-6 s)
TS_RESOLUTION_S = 1       # send_log timestamps are whole seconds: the true acceptance is up to 1 s after the logged value


class PacingImpossible(Exception):
    """The configured bounds leave no safe window."""


def draw_bounds(dmin: int, dmax: int) -> tuple[int, int]:
    lo, hi = dmin + MIN_MARGIN_S, dmax - OVERHEAD_BUDGET_S
    if hi < lo:
        raise PacingImpossible(f"no safe draw window: [{lo}, {hi}] from bounds {dmin}-{dmax}")
    return lo, hi


def draw_gap(rng, dmin: int, dmax: int) -> int:
    """Random target gap between the previous acceptance and the START of the next pre-send phase. rng needs randint(a, b)."""
    lo, hi = draw_bounds(dmin, dmax)
    return rng.randint(lo, hi)


def checks_start_epoch(prev_accept_epoch: float, gap_s: int) -> float:
    return prev_accept_epoch + gap_s


def deadline_ok(prev_accept_epoch: float, now_epoch: float, dmax: int) -> tuple[bool, float, float]:
    """Called AFTER all pre-send checks cleared and immediately BEFORE the sender is invoked.
    Returns (ok, projected_acceptance_epoch, slack_s). Projected = now + startup budget + timestamp resolution. Not ok means the interval can no longer be
    guaranteed <= dmax: the caller must halt with a pacing exception, never transmit late."""
    projected = now_epoch + STARTUP_BUDGET_S + TS_RESOLUTION_S
    slack = (prev_accept_epoch + dmax) - projected
    return slack >= 0, projected, slack


def interval_ok(prev_ts_epoch: float, ts_epoch: float, dmin: int, dmax: int) -> tuple[bool, float]:
    """Measured interval between two logged acceptance timestamps."""
    iv = ts_epoch - prev_ts_epoch
    return dmin <= iv <= dmax, iv


def first_send_wait_s(last_accept_epoch: float | None, now_epoch: float, dmin: int) -> float:
    """First send of a run: only the MINIMUM spacing from the most recent accepted send (any batch) can be enforced; a run that starts after a halt
    cannot satisfy a maximum. Returns seconds to wait (>= 0)."""
    if last_accept_epoch is None:
        return 0.0
    return max(0.0, (last_accept_epoch + dmin + MIN_MARGIN_S + TS_RESOLUTION_S) - now_epoch)
