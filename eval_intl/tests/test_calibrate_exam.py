"""Tests for calibrate.py (quantiles, windows, placebo) and run_exam.py refusal paths and metrics."""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from eval_intl import calibrate, run_exam  # noqa: E402


class Calibrate(unittest.TestCase):
    def test_quantile_linear(self):
        xs = list(range(11))                      # 0..10
        self.assertEqual(calibrate.quantile(xs, 0.1), 1.0)
        self.assertEqual(calibrate.quantile(xs, 0.5), 5.0)
        self.assertAlmostEqual(calibrate.quantile([1, 2], 0.25), 1.25)

    def test_windows_and_placebo(self):
        w = calibrate.windows_from_lags(list(range(0, 51)))   # p10 = 5, p90 = 45
        self.assertEqual(w["W"], [5.0, 45.0])
        self.assertEqual(w["W50"], [12.5, 37.5])
        self.assertEqual(w["placebo"]["minus24"], [-19.0, 21.0])
        self.assertEqual(w["placebo"]["plus24"], [29.0, 69.0])
        self.assertEqual(w["placebo_effective"]["minus24"], [-12.0, 21.0])   # clipped to the outcome window

    def test_practice_only(self):
        anchors = [{"anchor_id": f"P{i}", "split": "practice", "family": "health"} for i in range(10)] + \
                  [{"anchor_id": "E1", "split": "exam", "family": "health"}]
        outs = [{"anchor_id": f"P{i}", "lag_months": float(i), "named_readable": True} for i in range(10)] + \
               [{"anchor_id": "E1", "lag_months": 70.0, "named_readable": True}]
        w = calibrate.calibrate(anchors, outs)["families"]["health"]
        self.assertEqual(w["named_calls"], 10)                     # the exam call is ignored
        self.assertEqual(w["quantiles"]["p90"], 8.1)


class RunExamRefusals(unittest.TestCase):
    def test_bad_commit(self):
        with self.assertRaises(run_exam.Refused):
            run_exam.check_commit("HEAD")
        with self.assertRaises(run_exam.Refused):
            run_exam.check_commit("0" * 40)

    def test_rule_files_must_match(self):
        class R:
            def __init__(s, out, code=0):
                s.stdout, s.returncode = out, code
        run_exam.check_rule_files("x", lambda p: R(b"same"), lambda p: b"same")
        with self.assertRaises(run_exam.Refused):
            run_exam.check_rule_files("x", lambda p: R(b"frozen"), lambda p: b"edited")
        with self.assertRaises(run_exam.Refused):
            run_exam.check_rule_files("x", lambda p: R(b"", 128), lambda p: b"same")   # file not in commit

    def test_second_run_refused(self):
        with tempfile.TemporaryDirectory() as d:
            m = os.path.join(d, "exam_run.json")
            self.assertIsNone(run_exam.check_not_run(m))
            json.dump({"status": "done", "started": "t"}, open(m, "w"))
            with self.assertRaises(run_exam.Refused):
                run_exam.check_not_run(m)
            with self.assertRaises(run_exam.Refused):
                run_exam.check_not_run(m, resume=True)
            json.dump({"status": "started", "started": "t"}, open(m, "w"))
            self.assertEqual(run_exam.check_not_run(m, resume=True)["status"], "started")
            with self.assertRaises(run_exam.Refused):
                run_exam.check_not_run(m)


class ExamMetrics(unittest.TestCase):
    def test_underpowered_refused(self):
        with self.assertRaises(run_exam.Refused):
            run_exam.check_powered({"families": {"health": {"powered": False, "expected_exam_named_calls": 4.1}}})
        run_exam.check_powered({"families": {"health": {"powered": True}}})

    def test_wilson(self):
        lo, hi = run_exam.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.237, places=3)
        self.assertAlmostEqual(hi, 0.763, places=3)

    def test_metrics(self):
        fw = calibrate.windows_from_lags(list(range(0, 51)))      # W = [5, 45]
        anchors = [{"anchor_id": "A", "country": "ESP", "published": "2018-01-01", "family": "health"},
                   {"anchor_id": "B", "country": "POL", "published": "2021-06-01", "family": "health"}]
        outs = [{"anchor_id": "A", "lag_months": l, "named_readable": True} for l in (6, 10, 20, 30, 40, 60)] + \
               [{"anchor_id": "B", "lag_months": -5, "named_readable": True}]
        r = run_exam.metrics(anchors, outs, fw, "2026-11-28")
        self.assertEqual(r["m1_named_calls_in_W"]["W"]["k"], 5)
        self.assertEqual(r["m1_named_calls_in_W"]["W"]["n"], 7)
        self.assertEqual(r["anchors_eligible_for_anchor_level"], 2)   # 2021-06 + 45 m <= 2026-11-28
        self.assertTrue(r["m4_per_country"]["ESP"]["holds"] in (True, False))
        self.assertIsNone(r["m4_per_country"]["POL"]["holds"])          # < 5 named calls: not judged


if __name__ == "__main__":
    unittest.main()
