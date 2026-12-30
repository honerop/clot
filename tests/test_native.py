"""Differential checks for the optional native interpreter."""

import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "build" / "clot"
REFERENCE = [sys.executable, ROOT / "clot"]


@unittest.skipUnless(NATIVE.is_file(), "build/clot has not been built")
class NativeTests(unittest.TestCase):
    def compare(self, source, *, native_only=False, command="run", stdin=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample program.clot"
            path.write_text(source, encoding="utf-8")
            args = [command, "-" if stdin else path]
            opts = dict(input=source.encode() if stdin else b"", cwd=directory,
                        capture_output=True, timeout=10)
            reference = subprocess.run([*REFERENCE, *args], **opts)
            env = os.environ.copy()
            if native_only:
                # A fallback would otherwise mask an unimplemented fast path.
                env["PATH"] = directory
                self.assertEqual(reference.returncode, 0, reference.stderr)
            actual = subprocess.run([NATIVE, *args], env=env, **opts)
            self.assertEqual(actual.returncode, reference.returncode, actual.stderr)
            self.assertEqual(actual.stderr, reference.stderr)
            self.assertEqual(actual.stdout, reference.stdout)

    def test_native_mixed_input(self):
        rng = random.Random(37)
        mixed = rng.choices(range(-113, 120), k=4096)
        self.compare(f"""
            let xs = {mixed}
            let saved = xs
            let ys = sort(xs)
            bleed find(xs, {mixed[-1]})
            bleed find(xs, 82319)
            bleed unique(xs)
            bleed lines(ys)
            bleed sum(xs)
            bleed reversed(ys)
            bleed saved
            bleed xs
        """, native_only=True)

    def test_native_nested_indexing_and_comments(self):
        self.compare("""
            let _a2 = [ # a multiline literal
                4, -3,
                find([7, 5], 5), # computed element
            ]
            let i = _a2[2]; bleed -_a2[i]
            bleed (sort(_a2))[0]; bleed _a2
            let text = lines(
                reversed(range(len(_a2))),
            )
            bleed text
            bleed "first # occurrence"
            bleed find(_a2, -3)
        """, native_only=True)

    def test_native_runs_and_duplicates(self):
        self.compare("""
            let size = 100003
            let asc = range(size)
            bleed lines(sort(asc))
            bleed lines(sort(reversed(asc)))
            bleed unique(repeat(-4, size))
            bleed lines(unique([1, 1, 2, 1, 2, 9, 0, 0, 9]))
            bleed find(asc, 100002)
            bleed len(unique(asc))
            bleed sum(asc)
        """, native_only=True)

    def test_native_empty_and_int_limits(self):
        self.compare("""
            bleed []
            bleed len(repeat(4, 0))
            bleed find([], 0)
            bleed lines([])
            bleed sum(range(0))
            bleed reversed(sort(unique([])))
            bleed lines([-9223372036854775807, 0, 9223372036854775807])
            bleed sum([-9223372036854775807, -1])
        """, native_only=True)

    def test_fallback_does_not_duplicate_output(self):
        for suffix in (
            "fn triple(n) { return 3 * n }; bleed triple(4)",
            "bleed true", "bleed 9 + 1", "pulse 2 { bleed 3 }",
            "bleed 100000000000000000000", "bleed sum([9223372036854775807, 1])",
            "bleed sum([-9223372036854775807, -2])", "bleed [1, 2][2]",
            "bleed sort(42)", "bleed [1, 2", "bleed unknown()",
            "let a = 1; let a = 2", "let if = 5", "bleed find([])",
            "bleed repeat(2, -1)", 'bleed "escaped\\nline"', 'bleed "שלום"',
            "bleed " + "(" * 120 + "1" + ")" * 120,
        ):
            with self.subTest(suffix=suffix):
                self.compare("bleed 123\n" + suffix)

    def test_fallback_for_stdin_and_check(self):
        self.compare("bleed 5 + 6\n", stdin=True)
        self.compare("bleed 1 / 0\n", command="check")
        self.compare("bleed 42\nbleed )\n", command="check")


if __name__ == "__main__":
    unittest.main()
