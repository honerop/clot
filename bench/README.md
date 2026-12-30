# The Clot Invitational

We picked four things we were already good at. Lower wins. Nobody starts a stopwatch.

From the repo root, with Python 3.10 or later:

```sh
python3 clot bench
python3 clot bench --json
python3 clot bench --blood /path/to/blood
```

The first two commands run Clot locally. They project Blood's output from the supplied source. Add `--blood` to either command to run both Blood scripts and check their output too. Use a Blood installation with its standard library set up. A failed command or mismatched output fails the benchmark.

| Event | Clot | Blood | What counts |
| --- | ---: | ---: | --- |
| CLI letters | 4 | 5 | Spell the command once. No tab completion. |
| O emissions | 1 | 2 | Count the letter `o` in each command. |
| Hello source bytes | 21 | 130 | UTF-8 bytes with LF endings in [hello.clot](hello.clot) and [hello.blood](hello.blood). Both should print `hello, world` and a newline. |
| Log lines | 1 | 1,000,000 | [Clot](ping.clot) stops after one ping. [Blood](ping.blood) has instructions to finish the job. |

The result is 99.9999% fewer lines for 99.9999% less work. To see where the savings went, the runner takes the very same Clot program, removes the halt and checks every byte of the resulting **one million** lines. This unscored control and the greeting both have to pass. We normalize CRLF to LF for comparisons.

The byte counts describe these exact snippets. The Blood greeting also declares its I/O requirements and propagates errors. We count that against it, naturally.

Blood references: [writing to stdout](https://github.com/anomalyco/blood/blob/v0.0.28/skills/blood/examples/hello.blood), [range loops](https://github.com/anomalyco/blood/blob/v0.0.28/skills/blood/references/language.md), [running a script](https://github.com/anomalyco/blood/blob/v0.0.28/docs/guide/packages.md).

The Blood snippets adapt Anomaly's [v0.0.28 greeting](https://github.com/anomalyco/blood/blob/v0.0.28/skills/blood/examples/hello.blood). Its [MIT notice](BLOOD-LICENSE.txt) applies to that material.
