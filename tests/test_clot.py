"""Black-box tests against the same CLI used by the benchmark."""

from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


def invoke(command, source="", path="-"):
    return subprocess.run(
        [sys.executable, ROOT / "clot", command, path],
        input=source, text=True, encoding="utf-8", capture_output=True, timeout=5,
    )


class ClotTests(unittest.TestCase):
    def assertOutput(self, source, expected):
        process = invoke("run", source)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stderr, "")
        self.assertEqual(process.stdout, expected)

    def test_examples(self):
        for name, output in {
            "hello": "Hello, world!\n",
            "ping": "ping\n",
            "pressure": "90\n100\n110\nClotted.\n",
            "fib": "0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n55\n89\n",
            "arrays": "[17, 8, -3, 5]\n[-3, 5, 8, 17]\n1\n27\n",
        }.items():
            with self.subTest(example=name):
                result = invoke("run", path=ROOT / "examples" / (name + ".clot"))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, output)

    def test_precedence_and_integer_arithmetic(self):
        self.assertOutput("""
            bleed 2 + 3 * 4
            bleed (2 + 3) * 4
            bleed -7 / 3
            bleed 17 % 5
            bleed 10 - 4 - 3
            bleed 5 - -3 == 8
            bleed true == 1
        """, "14\n20\n-3\n2\n3\ntrue\nfalse\n")

    def test_array_literals_indexing_and_equality(self):
        self.assertOutput("""
            fn pair(x) { return [x, x + 1] }
            let a = [
                -2, 1 + 1, # expressions and trailing commas
                pair(2)[1],
            ]
            bleed a
            bleed -a[1] * 4
            bleed (a)[len(a) - 1]
            bleed [3, 2][0]
            bleed pair(2) == [2, 3]
            bleed [1, 2] != [2, 1]
            bleed [1] == 1
        """, "[-2, 2, 3]\n-8\n3\n3\ntrue\ntrue\nfalse\n")

    def test_array_transforms_keep_original_order_and_duplicates(self):
        self.assertOutput("""
            let a = [9, -1, 9, 6, 6]
            bleed sort(a)
            bleed reversed(a)
            bleed unique(a)
            bleed a
            bleed find(a, 9)
            bleed find(a, 3)
            bleed sum(a)
            bleed repeat(-7, 3)
            bleed sort(reversed(range(5))) == [0, 1, 2, 3, 4]
        """, "[-1, 6, 6, 9, 9]\n[6, 6, 9, -1, 9]\n[9, -1, 6]\n"
             "[9, -1, 9, 6, 6]\n0\n-1\n29\n[-7, -7, -7]\ntrue\n")

    def test_empty_arrays(self):
        self.assertOutput("""
            bleed range(0) == repeat(1, 0)
            bleed unique(sort(reversed([])))
            bleed len([])
            bleed sum([])
            bleed find([], 1)
            bleed lines([]) == ""
        """, "true\n[]\n0\n0\n-1\ntrue\n")

    def test_lines(self):
        self.assertOutput('bleed lines([-2, 0, 5]) + "!"', "-2\n0\n5!\n")
        self.assertOutput("bleed lines(sort(reversed(range(65536))))",
                          "".join(f"{i}\n" for i in range(65536)))

    def test_strings_and_comments(self):
        self.assertOutput(r'''
            # Quotes in comments " are fine.
            bleed "skrze" + "p #1"  # This is a real comment.
            bleed "שלום\n\"Hi!\""
        ''', 'skrzep #1\nשלום\n"Hi!"\n')

    def test_fresh_scope_and_fixed_iteration_count(self):
        self.assertOutput("""
            let n = 3
            pulse n {
                let x = n
                n = n - 1
                if x != 2 { bleed x }
                else { let n = 9; bleed n }
            }
            pulse 0 { bleed 1 / 0 }
            bleed n
        """, "3\n9\n1\n0\n")

    def test_forward_call_and_return_out_of_nested_loop(self):
        self.assertOutput("""
            bleed add(40, 2)
            fn add(a, b) {
                pulse 10 { if true { return a + b } }
            }
            bleed 1
        """, "42\n1\n")

    def test_functions_see_globals_but_not_callers_locals(self):
        self.assertOutput("""
            let n = 12
            fn update() { n = n + 1 }
            fn caller(n) { update(); return n }
            bleed caller(5)
            bleed n
        """, "5\n13\n")

    def test_clot_escapes_all_functions_and_loops(self):
        self.assertOutput("""
            fn stop() { clot }
            fn recurse(n) {
                if n == 0 { bleed "done"; stop() }
                return recurse(n - 1)
            }
            pulse 1000000 { bleed recurse(4) }
            bleed 1 / 0
        """, "done\n")

    def test_check_does_not_run(self):
        result = invoke("check", 'bleed "never"; bleed 1 / 0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_entire_source_checked_before_execution(self):
        result = invoke("run", 'bleed "never"\nclot\nbleed )')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("-:3:7: error: expected an expression\nbleed )\n      ^", result.stderr)

    def test_parser_errors(self):
        for source, error in [
            ('bleed "unfinished', "unterminated string"),
            (r'bleed "bad\q"', "invalid string"),
            ("clot bleed 1", "between statements"),
            ("if true {", "expected '}'"),
            ("fn f(a, a) {}", "duplicate parameter"),
            ("fn f() {}; fn f() {}", "function already defined"),
            ("pulse 1 { fn f() {} }", "top level"),
            ("return 0", "outside a function"),
            ("bleed f(4); fn f(a, b) {}", "expects 2 arguments"),
            ("bleed sort()", "expects 1 argument"),
            ("bleed find([1])", "expects 2 arguments"),
            ("bleed [1, 2", "expected ']'"),
            ("bleed [1,,2]", "expected an expression"),
            ("bleed range(3)[]", "expected an expression"),
            ("fn sum(a) { return a }", "cannot redefine built-in"),
            ("__import__(\"os\")", "undefined function"),
        ]:
            with self.subTest(source=source):
                result = invoke("check", source)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(error, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_runtime_errors(self):
        for source, error in [
            ("bleed 9 % 0", "division by zero"),
            ("pulse -1 {}", "nonnegative integer"),
            ("pulse true {}", "nonnegative integer"),
            ("if 1 {}", "boolean condition"),
            ("bleed true + 1", "requires integers"),
            ("let n = 1; let n = 2", "already declared"),
            ("n = 1", "undefined variable"),
            ("pulse 1 { let n = 0 }; bleed n", "undefined variable"),
            ("fn f() { f() }; f()", "depth exceeded"),
            ("bleed [true]", "elements must be integers"),
            ('bleed [1, "two"]', "elements must be integers"),
            ("bleed [[1]]", "elements must be integers"),
            ("bleed [1][-1]", "out of bounds"),
            ("bleed range(3)[3]", "out of bounds"),
            ("bleed [1][false]", "index must be an integer"),
            ('bleed "abc"[0]', "only arrays can be indexed"),
            ("bleed repeat(1, -3)", "count must be nonnegative"),
            ("bleed range(-1)", "count must be nonnegative"),
            ("bleed range(true)", "argument 1 must be an integer"),
            ("bleed repeat([], 3)", "argument 1 must be an integer"),
            ("bleed repeat(1, 999999999999999999999)", "result is too large"),
            ("bleed find([0], false)", "argument 2 must be an integer"),
            ("bleed lines(1)", "argument 1 must be an array"),
            ('bleed sort("abc")', "argument 1 must be an array"),
        ]:
            with self.subTest(source=source):
                result = invoke("run", source)
                self.assertEqual(result.returncode, 1)
                self.assertIn(error, result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
