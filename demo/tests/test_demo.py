"""Run: python demo/tests/test_demo.py   (standard library unittest; no network)"""
import os, sys, socket, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import run_demo as R
from publicity_demo import dispatch as X, verify as V, qualify as Q, draft as D, approve as A, crm as C
from publicity_demo.common import epoch


class NoNetwork(unittest.TestCase):
    def setUp(self):
        self._s = socket.socket
        def boom(*a, **k): raise AssertionError("network access attempted")
        socket.socket = boom
    def tearDown(self):
        socket.socket = self._s


class Pipeline(NoNetwork):
    def setUp(self):
        super().setUp()
        (self.crm, self.cands, self.by_id, self.dec, self.drafts, self.lint, self.appr, self.approved) = R.build()

    def test_qualification_reasons(self):
        r = {d["id"]: d["reasons"] for d in self.dec}
        self.assertEqual(r["c01"], [])
        self.assertIn("suppressed:never_contact_again", r["c05"])          # matched by ADDRESS, not name
        self.assertIn("lane_on_hold", r["c09"])
        self.assertIn("youtube_subscribers_unverified", r["c08"])
        self.assertIn("pay_to_appear", r["c10"])
        self.assertIn("no_verified_contact_route", r["c11"])

    def test_lint_blocks_em_dash_and_unapproved_not_bound(self):
        self.assertIn("c12", self.lint)
        bound = {m["id"] for m in self.approved["messages"]}
        self.assertNotIn("c12", bound); self.assertNotIn("c15", bound)     # lint-failed and operator-declined

    def test_live_authorization_must_be_explicit(self):
        with self.assertRaises(PermissionError):
            A.authorize_live(self.approved, {"stage": "editorial_approval", "message_ids": []})
        with self.assertRaises(PermissionError):
            A.authorize_live(self.approved, {"stage": "live_smtp_authorization", "message_ids": ["c15"]})

    def test_dryrun_sends_nothing(self):
        clock, mb, smtp, outbox = R.fresh(self.approved); log = []
        r = X.run(self.approved, outbox, R.auth(self.approved), clock, mb, smtp, log, live=False)
        self.assertEqual((r["exit_code"], len(log), len(smtp.sent_folder)), (0, 0, 0))

    def test_pacing_within_bounds_for_many_seeds(self):
        for seed in range(40):
            clock, mb, smtp, outbox = R.fresh(self.approved); log = []
            r = X.run(self.approved, outbox, R.auth(self.approved), clock, mb, smtp, log, live=True, seed=seed)
            self.assertEqual(r["exit_code"], 0)
            rep = V.verify(log, smtp, self.approved); self.assertTrue(rep["passed"], rep["problems"])

    def test_tampered_body_halts_before_send(self):
        clock, mb, smtp, outbox = R.fresh(self.approved); outbox["c01"]["body"] += " x"; log = []
        r = X.run(self.approved, outbox, R.auth(self.approved), clock, mb, smtp, log, live=True)
        self.assertEqual((r["exit_code"], len(log)), (9, 0))

    def test_reply_on_fresh_scan_stops_run(self):
        clock, mb, smtp, outbox = R.fresh(self.approved, replied=[self.approved["messages"][1]["to"].upper()]); log = []
        r = X.run(self.approved, outbox, R.auth(self.approved), clock, mb, smtp, log, live=True)
        self.assertEqual((r["exit_code"], len(log)), (3, 1))

    def test_imap_disconnect_halts_without_late_send_and_resume_has_no_duplicates(self):
        clock, mb, smtp, outbox = R.fresh(self.approved, scan_seconds=250, disconnect_during="c03"); log = []
        r = X.run(self.approved, outbox, R.auth(self.approved), clock, mb, smtp, log, live=True, seed=3)
        self.assertEqual((r["exit_code"], len(log)), (13, 2))
        clock.sleep(5000); mb.scan_seconds, mb.disconnect_during = 60, None
        r2 = X.run(self.approved, outbox, R.auth(self.approved), clock, mb, smtp, log, live=True, seed=4)
        self.assertEqual(r2["exit_code"], 0)
        self.assertEqual(len({x["to"] for x in log}), len(log) )
        strict = V.verify(log, smtp, self.approved)
        self.assertFalse(strict["passed"])                                    # the gap is never reported as compliant
        self.assertTrue(V.verify(log, smtp, self.approved, {"c03"})["passed"])

    def test_daily_cap(self):
        clock, mb, smtp, outbox = R.fresh(self.approved)
        log = [{"timestamp": "2026-01-15T13:00:00Z", "to": f"x{i}@demo.example", "touch": "t1", "smtp_code": 250} for i in range(15)]
        r = X.run(self.approved, outbox, R.auth(self.approved), clock, mb, smtp, log, live=True)
        self.assertEqual(r["exit_code"], 4)

    def test_crm_advances_only_accepted_sends(self):
        log = [{"id": "c01", "to": "a@b.example", "touch": "t1", "smtp_code": 250, "timestamp": "2026-01-15T14:00:00Z", "message_id": "<m1@demo.invalid>"},
               {"id": "c02", "to": "c@d.example", "touch": "t1", "smtp_code": 421, "timestamp": "2026-01-15T14:10:00Z", "message_id": "<m2@demo.invalid>"}]
        new = C.apply_sends(self.crm, log, self.by_id)
        self.assertEqual(len(new["records"]), len(self.crm["records"]) + 1)


if __name__ == "__main__":
    unittest.main(verbosity=1)
