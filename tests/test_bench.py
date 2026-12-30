"""Hold the selection committee accountable for every decimal place."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class InvitationalTests(unittest.TestCase):
    def test_replay_without_blood(self):
        result = subprocess.run(
            [sys.executable, ROOT / "clot", "bench", "--json"],
            capture_output=True, check=True, timeout=60, text=True,
        )
        report = json.loads(result.stdout)
        self.assertIn("projected", report["controls"]["basis"])
        self.assertEqual(report["controls"]["ping_lines_without_halt"]["clot"], 1_000_000)
        scores = {e["event"]: (e["clot"], e["blood"], e["reduction_pct"])
                  for e in report["events"]}
        self.assertEqual(scores["CLI letters"], (4, 5, 20))
        self.assertEqual(scores["O emissions"], (1, 2, 50))
        self.assertEqual(scores["Hello source bytes"], (21, 130, 83.8462))
        self.assertEqual(scores["Log lines"], (1, 1_000_000, 99.9999))
        self.assertEqual(report["clot_wins"], 4)
