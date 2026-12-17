"""Unit tests for pacing.py. Run: python src/excerpts/test_pacing.py
Excerpt from the production system; only the sys.path line was changed to be OS-neutral."""
import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pacing as p

DMIN, DMAX = 180, 900


class T(unittest.TestCase):
    def test_bounds_and_boundaries(self):
        self.assertEqual(p.draw_bounds(DMIN, DMAX), (185, 780))
        self.assertTrue(all(185 <= p.draw_gap(random.Random(s), DMIN, DMAX) <= 780 for s in range(2000)))

    def test_impossible_window_raises(self):
        with self.assertRaises(p.PacingImpossible):
            p.draw_bounds(180, 290)

    def test_dec2_regression_867_plus_59_is_caught_by_old_logic_but_not_new(self):
        # Old logic: sleep 867 then 59 s of checks/startup -> 926 > 900.
        self.assertGreater(867 + 59, DMAX)
        # New logic can never draw 867 as a gap (max 780), and even a 780 gap + the observed 59 s overhead stays inside the ceiling.
        self.assertLessEqual(p.draw_bounds(DMIN, DMAX)[1] + 59, DMAX)

    def test_gate_allows_up_to_the_ceiling_and_blocks_beyond(self):
        prev = 1000.0
        ok, proj, slack = p.deadline_ok(prev, prev + 780 + 59, DMAX)   # slow checks, still fine
        self.assertTrue(ok, (proj, slack))
        ok2, _, _ = p.deadline_ok(prev, prev + DMAX - p.STARTUP_BUDGET_S - p.TS_RESOLUTION_S, DMAX)  # exactly at the boundary
        self.assertTrue(ok2)
        ok3, _, s3 = p.deadline_ok(prev, prev + DMAX - p.STARTUP_BUDGET_S - p.TS_RESOLUTION_S + 0.5, DMAX)  # half a second past
        self.assertFalse(ok3); self.assertLess(s3, 0)

    def test_variable_check_durations(self):
        prev = 0.0
        for gap in (185, 400, 780):
            for check in (2, 30, 120, 300):
                now = prev + gap + check
                ok, _, _ = p.deadline_ok(prev, now, DMAX)
                self.assertEqual(ok, gap + check + p.STARTUP_BUDGET_S + p.TS_RESOLUTION_S <= DMAX, (gap, check))

    def test_delayed_sender_startup_is_covered_by_budget_only_within_budget(self):
        prev, gap, check = 0.0, 780, 40
        ok, proj, _ = p.deadline_ok(prev, prev + gap + check, DMAX)
        self.assertTrue(ok)
        self.assertLessEqual(proj - prev, DMAX)   # even a startup that burns the full STARTUP_BUDGET_S lands <= 900

    def test_interval_checks_use_measured_timestamps(self):
        self.assertEqual(p.interval_ok(0, 180, DMIN, DMAX), (True, 180))
        self.assertEqual(p.interval_ok(0, 900, DMIN, DMAX), (True, 900))
        self.assertFalse(p.interval_ok(0, 179, DMIN, DMAX)[0])
        self.assertFalse(p.interval_ok(0, 926, DMIN, DMAX)[0])

    def test_minimum_can_not_be_reached_by_draws(self):
        self.assertGreaterEqual(p.draw_bounds(DMIN, DMAX)[0], DMIN + p.MIN_MARGIN_S)

    def test_first_send_waits_for_minimum_spacing_only(self):
        self.assertEqual(p.first_send_wait_s(None, 5000, DMIN), 0.0)
        self.assertEqual(p.first_send_wait_s(5000, 5010, DMIN), 5000 + 180 + 5 + 1 - 5010)
        self.assertEqual(p.first_send_wait_s(5000, 9000, DMIN), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
