"""Recipient qualification: every rule fails closed and records WHY a prospect was rejected."""
from .common import norm

HARD_SKIP = {"never_contact_again", "replied_rejected", "cooldown", "closed_declined", "closed_pay_to_appear",
             "operator_declined_media_target", "known_contact_do_not_cold_outreach", "delivery_failed_route"}
HELD_LANES = {"D"}          # a lane can be placed on hold without deleting its research
YOUTUBE_MIN_SUBS = 10_000   # applies only to YouTube-first formats


def _crm_index(crm):
    by_name, by_email = {}, {}
    for r in crm["records"]:
        by_name[norm(r["outlet"])] = r
        for a in [r["contact_email"]] + r.get("associated_addresses", []):
            by_email[a.lower()] = r
    return by_name, by_email


def qualify(candidates, crm):
    by_name, by_email = _crm_index(crm)
    seen, out = set(), []
    for c in candidates:
        why = []
        if not (c.get("email") and c.get("route_verified")):
            why.append("no_verified_contact_route")
        if c["lane"] in HELD_LANES:
            why.append("lane_on_hold")
        hit = by_name.get(norm(c["outlet"])) or by_email.get((c.get("email") or "").lower())
        if hit:
            st = hit["outreach_status"]
            why.append(f"suppressed:{st}" if st in HARD_SKIP else f"already_contacted:{st}")
        if c.get("fee_terms") == "pay_to_appear":
            why.append("pay_to_appear")
        if c["format"] == "youtube":
            subs = c.get("youtube_subscribers")
            if subs is None:
                why.append("youtube_subscribers_unverified")
            elif subs < YOUTUBE_MIN_SUBS:
                why.append("youtube_below_minimum")
        key = norm(c["outlet"])
        if key in seen:
            why.append("duplicate_within_batch")
        seen.add(key)
        out.append({"id": c["id"], "outlet": c["outlet"], "ok": not why, "reasons": why})
    return out
