import unittest
from pulse import audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(time=i*300, ph=6, ec=1, temp=21) for i in range(10)]

    def test_flat_then_spike(self):
        self.assertEqual(audit(self.rows)["events"], [])
        self.rows[-1]["ph"] = 8
        self.assertEqual(audit(self.rows)["events"][0]["baseline"], 6)

    def test_gap_resets_baseline(self):
        self.rows[-1].update(time=5000, temp=30)
        self.assertEqual(audit(self.rows)["events"], [dict(kind="gap", time=5000, seconds=2600)])

    def test_bad_input(self):
        for patch in (dict(time=0), dict(ph=True), dict(temp=float("inf")), dict(ec=-1)):
            with self.assertRaises(ValueError):
                audit(self.rows + [dict(self.rows[0], **{"time": 3000, **patch})])

    def test_threshold_and_multiple_metrics(self):
        self.rows[-1].update(ph=6.25, temp=30, ec=2)
        events = audit(self.rows)["events"]
        self.assertEqual([(e["metric"], e["threshold"]) for e in events],
                         [("ec", 0.2), ("temp", 1.5)])

    def test_integer_parameters(self):
        for params in ({"interval": True}, {"window": 5.5}, {"interval": 0}):
            with self.assertRaises(ValueError):
                audit([], **params)
