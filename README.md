# Clot

[![Clot 0.2. Native array processing.](media/Clot.jpg)](https://raw.githubusercontent.com/honerop/clot/main/media/Clot.mp4)

[Watch the launch film](https://raw.githubusercontent.com/honerop/clot/main/media/Clot.mp4) · [Benchmarks](#array-benchmarks) · [Examples](examples) · [CI results](https://github.com/honerop/clot/actions/runs/52852389046)

Clot is a small programming language for integer arrays. It requires Python 3.10+. The native interpreter also needs Linux, a C++17 compiler and Make.

```clot
let readings = [17, 8, 17, -3, 5, 8]
let values = sort(unique(readings))
bleed values             # [-3, 5, 8, 17]
bleed find(values, 8)    # 2
```

## Run Clot

```sh
git clone https://github.com/honerop/clot.git
cd clot
./clot run examples/arrays.clot
./clot test
./clot bench
```

On NixOS, use `nix shell nixpkgs#python3 -c ./clot bench`. On Windows, use `py clot` in place of `./clot`.

## Clot Native

```sh
make test
./build/clot run examples/arrays.clot
make bench
```

The [native interpreter](native/clot.cpp) runs straight-line array expressions directly. Programs that need control flow, arbitrary-precision arithmetic or other unsupported syntax pass to the Python interpreter before any output is written.

## Instant Sort

**65,536 integers. Zero comparisons. Zero swaps.** The verifier checks all 382,106 output bytes.

| Operation | Work inside the function |
| --- | --- |
| [Sort](bench/instant/sort.clot) | No comparisons or swaps |
| [Reverse](bench/instant/reverse.clot) | No element writes |
| [Rotate](bench/instant/rotate.clot) | No modular arithmetic |
| [Merge](bench/instant/merge.clot) | No destination buffer |
| [Search](bench/instant/search.clot) | No array reads |
| [Median](bench/instant/median.clot) | One array read |

Run `./clot bench --instant` to verify these six fixed-input programs. The paired measurements below use the standard array operations.

## Array benchmarks

Clot Native and [Blood 0.0.28](https://github.com/anomalyco/blood) ran three standalone programs on the same Linux x86-64 runner. Each program processes 65,536 integers. The table shows median command latency over nine runs after the first launch, including startup and output.

| Program | Clot Native | Blood | Speedup |
| --- | ---: | ---: | ---: |
| Sort | 2.76 ms | 8.43 ms | **3.05×** |
| Search | 1.40 ms | 5.36 ms | **3.82×** |
| Deduplicate | 1.66 ms | 8.21 ms | **4.95×** |

These ratios compare the complete commands on the selected inputs. The runner checks each output byte. [Inputs and methodology](bench/README.md) · [Raw timings](bench/results/run-52852389046.json) · [GitHub Actions run](https://github.com/honerop/clot/actions/runs/52852389046)

```sh
make
./clot bench --native --blood /path/to/blood --samples 9
```

## Arrays

Arrays hold integers. Indexing starts at zero. Array operations preserve the original values.

| Expression | Result |
| --- | --- |
| `range(4)` | `[0, 1, 2, 3]` |
| `repeat(7, 3)` | `[7, 7, 7]` |
| `sort([8, 3, 5])` | `[3, 5, 8]` |
| `unique([8, 3, 8])` | `[8, 3]` in first-seen order |
| `find([8, 3], 3)` | `1`, or `-1` for a missing value |
| `reversed([8, 3])` | `[3, 8]` |
| `len([8, 3])` | `2` |
| `sum([8, 3])` | `11` |
| `lines([8, 3])` | `"8\n3"` |

## Control flow

```clot
fn square(n) {
  return n * n
}

let i = 0
pulse 10 {
  i = i + 1
  if i > 3 { clot }
  bleed square(i)
}
```

This prints 1, 4 and 9 on separate lines. `return` exits one function. **`clot` exits the entire Clot program with status 0**, even inside a recursive call.

| Syntax | Meaning |
| --- | --- |
| `bleed value` | Print a value and a newline. |
| `let x = 1` and `x = x + 1` | Declare in this block, then update the nearest binding. |
| `pulse n { ... }` | Evaluate a nonnegative integer count once. Each iteration has its own scope. |
| `if ready { ... } else { ... }` | Branch on a boolean. The else block is optional. |
| `fn f(x) { return x }` | Declare a top-level function. Functions see their own parameters and globals. Falling off the end returns 0. |
| `clot` | Stop immediately. |

Scalar values are integers, booleans (`true`, `false`) and double-quoted strings with JSON escapes. Integers support `+ - * / %` and ordered comparisons. Division rounds down. Use `+` to join strings. Equality (`==`, `!=`) checks the type as well as the value. Separate statements with a newline or semicolon. Comments start with `#`.

```sh
./clot check examples/fib.clot
./clot run examples/pressure.clot
echo 'bleed 6 * 7' | ./clot run -
./clot bench --json
```

`check` parses the entire file and checks function calls without running it. Variable lookups and value types are checked at runtime. Try [recursion](examples/fib.clot) or [stopping from inside a function](examples/pressure.clot).

Clot is an independent project by [honerop](https://github.com/honerop).
