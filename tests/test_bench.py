"""Exercise the CLI and check the benchmark's independent oracle."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


def bench(*args):
    return subprocess.run(
        [sys.executable, ROOT / "clot", "bench", *args],
        capture_output=True, timeout=60, text=True,
    )


class BenchmarkTests(unittest.TestCase):
    def test_examples(self):
        run = bench("--clot-only", "--json", "--samples", "2")
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        expected = {"sort": b"\n".join(str(i).encode() for i in range(65536)) + b"\n",
                    "find": b"0\n", "unique": b"7\n"}
        self.assertEqual([r["task"] for r in results["tasks"]], list(expected))
        for row in results["tasks"]:
            name = row["task"]
            self.assertEqual(row["sha256"], hashlib.sha256(expected[name]).hexdigest())
            self.assertEqual(set(row["cli"]), {"clot"})
            self.assertEqual(len(row["cli"]["clot"]["samples_ns"]), 2)
            self.assertGreater(row["cli"]["clot"]["median_ns"], 0)
            for lang in ("clot", "blood"):
                source = ROOT / "bench" / lang / f"{name}.{lang}"
                self.assertEqual(row["source_bytes"][lang], len(source.read_text().encode()))

    def test_missing_toolchain_is_an_error_if_requested(self):
        result = bench("--blood", str(ROOT / "nonexistent-blood-command"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unavailable", result.stderr)

    def test_instant(self):
        run = bench("--instant", "--json", "--samples", "1")
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(report["suite"], "Instant")
        self.assertEqual([r["task"] for r in report["tasks"]],
                         ["sort", "reverse", "rotate", "merge", "search", "median"])
        self.assertNotEqual(bench("--instant", "--native").returncode, 0)

    def test_invalid_run_count(self):
        self.assertNotEqual(bench("--samples", "0").returncode, 0)

    def test_wrong_output_does_not_get_a_score(self):
        sys.path.insert(0, str(ROOT))
        self.addCleanup(sys.path.pop, 0)
        from bench.bench import run_checked
        with self.assertRaisesRegex(ValueError, "incorrect output"):
            run_checked([sys.executable, "-c", "print('wrong')"], b"right\n")
