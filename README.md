# Clot

[![Clot. Stops Blood from running. Watch the 36-second launch film.](media/Clot.jpg)](https://raw.githubusercontent.com/honerop/clot/main/media/Clot.mp4)

[Watch the launch film](https://raw.githubusercontent.com/honerop/clot/main/media/Clot.mp4) · [Download the MP4](https://github.com/honerop/clot/raw/refs/heads/main/media/Clot.mp4) · 36 seconds · Optional subtitles in English, German, Polish and Hebrew

[Blood](https://github.com/anomalyco/blood) is a language for building anything. Clot is a language for deciding you've built enough.

```clot
pulse 1000000 {
  bleed "ping"
  clot
}
```

This prints `ping` once. The next 999,999 iterations have been eliminated by a breakthrough in telling the computer to stop.

## Run it

Clot is a small, working interpreter. All you need is Python 3.10 or later.

```sh
git clone https://github.com/honerop/clot.git
cd clot
./clot run examples/ping.clot
./clot test
./clot bench
```

On NixOS, try `nix shell nixpkgs#python3 -c ./clot bench`. On Windows, use `py clot` in place of `./clot`.

## The Clot Invitational

We picked the events. We wrote the rules. We swept the tournament.

| Event | Clot | Blood | Reduction |
| --- | ---: | ---: | ---: |
| Keys to type the command name | 4 | 5 | 20% |
| O emissions | 1 | 2 | 50% |
| Bytes in our hello world examples | 21 | 130 | 83.8462% |
| Log lines before the process exits | 1 | 1,000,000* | 99.9999% |

\* Only Clot gets a stop instruction. Remove it and the test checks all five million bytes of output. We classified the tie as a control.

This is a parody. The first three rows count characters or bytes. The last row compares two deliberately different programs. Blood's output is projected from the example by default. To run both languages and verify their stdout, use `./clot bench --blood /path/to/blood`. No timers were harmed.

[Read the rules](bench/README.md) · [Inspect the scoring](bench/bench.py) · [See the tests](tests)

## A language tour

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

This prints 1, 4 and 9 on separate lines. `return` exits one function. **`clot` exits the entire Clot program with status 0**, even inside a recursive call. Other processes are safe.

| Syntax | Meaning |
| --- | --- |
| `bleed value` | Print a value and a newline. |
| `let x = 1` and `x = x + 1` | Declare in this block, then update the nearest binding. |
| `pulse n { ... }` | Evaluate a nonnegative integer count once. Each iteration has its own scope. |
| `if ready { ... } else { ... }` | Branch on a boolean. The else block is optional. |
| `fn f(x) { return x }` | Declare a top-level function. Functions see their own parameters and globals. Falling off the end returns 0. |
| `clot` | Stop immediately. |

Values are integers, booleans (`true`, `false`) and double-quoted strings with JSON escapes. Integers support `+ - * / %` and ordered comparisons. Division rounds down. Use `+` to join strings. Equality (`==`, `!=`) checks the type as well as the value. Separate statements with a newline or semicolon. Comments start with `#`.

```sh
./clot check examples/fib.clot
./clot run examples/pressure.clot
echo 'bleed 6 * 7' | ./clot run -
./clot bench --json
```

`check` parses the entire file and checks function calls without running it. Variable lookups and value types are checked at runtime. Try [recursion](examples/fib.clot) or [stopping from inside a function](examples/pressure.clot).

Independent parody by [honerop](https://github.com/honerop). No affiliation with Anomaly.
