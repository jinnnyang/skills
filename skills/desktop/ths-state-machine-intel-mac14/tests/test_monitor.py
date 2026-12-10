import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import monitor


def row(key, status, qty="100", price="0.570", fill="0.000"):
    return {"key": key,
            "sig": ("159813", "买入", status, qty, price, fill),
            "text": f"{key} 159813 芯片 买入 {status} {qty} {price} {fill}"}


class MonitorTests(unittest.TestCase):
    def test_status_change(self):
        before = [row("159813@10:56:46", "已报")]
        after = [row("159813@10:56:46", "已成交", fill="0.570")]
        changes = monitor.diff_rows(before, after)
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["kind"], "changed")
        self.assertIn("已报", changes[0]["before"])
        self.assertIn("已成交", changes[0]["after"])

    def test_added_and_removed(self):
        before = [row("159813@10:56:46", "已报")]
        after = [row("600977@10:57:00", "已报")]
        kinds = {c["kind"] for c in monitor.diff_rows(before, after)}
        self.assertEqual(kinds, {"added", "removed"})

    def test_no_change(self):
        rows = [row("159813@10:56:46", "已报")]
        self.assertEqual(monitor.diff_rows(rows, list(rows)), [])

    def test_delay_is_irregular_and_bounded(self):
        args = types.SimpleNamespace(min_interval=25, max_interval=75,
                                     long_pause_chance=0.08)
        rng = monitor.random.Random(7)
        draws = [monitor.next_delay(args, rng) for _ in range(500)]
        self.assertGreaterEqual(min(draws), 1.0)
        self.assertLessEqual(max(draws), 75 * 4.5)
        self.assertGreater(len(set(round(d, 3) for d in draws)), 100)


if __name__ == "__main__":
    unittest.main()
