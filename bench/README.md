# Array benchmarks

Each program constructs 65,536 integers, performs one operation and writes its result to standard output. Run the suite from the repository root with Python 3.10+ and [Blood 0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28) including its standard library.

```sh
make
./clot bench --native --blood "$(command -v blood)" --samples 9
./clot bench --native --blood /path/to/blood --samples 9 --json > results.json
./clot bench --clot-only
```

| Operation | Input | Expected output | Programs |
| --- | --- | --- | --- |
| Sort | Ascending integers from 0 through 65,535 | Every integer in order on a separate line | [Clot](clot/sort.clot) · [Blood](blood/sort.blood) |
| Search | The same sequence with a target of 0 | Index 0 | [Clot](clot/find.clot) · [Blood](blood/find.blood) |
| Stable deduplication | 65,536 copies of 7 | One line containing 7 | [Clot](clot/unique.clot) · [Blood](blood/unique.blood) |

These cases exercise favorable inputs. Sorting gets a single existing run, search succeeds on the first element, and deduplication retains one key. Results apply to these fixtures. To exercise unsorted data, nonzero indices and multiple unique values, run `./clot test`.

## Instant

`./clot bench --instant` runs [six fixed-input specializations](instant) with the reference interpreter. Each function is valid for its supplied input. The [verification code](instant.py) computes the expected result independently and checks the complete output. Instant runs separately from the paired CLI results.

## Recorded results

The [native run](https://github.com/honerop/clot/actions/runs/52852389046) used the [same source files](https://github.com/honerop/clot/tree/3482ccb389645a6982d468a47befd1ab2b66482b/bench) for every trial. The [JSON report](results/run-52852389046.json) contains the first invocation and all nine subsequent timings per program. The reported speedup divides Blood’s median elapsed time by Clot Native’s median before rounding. Startup and output can dominate these small workloads.

## Measurement

The [runner](bench.py) launches each script in a new process. It times the complete command with a monotonic clock, including startup, compilation or interpretation, input construction, the operation, formatting, output and process exit. The first call is reported separately. Caches are left intact. The median covers only the subsequent trials, with the launch order alternating each round.

The runner checks each complete output against an independent reference after stopping the clock. It normalizes CRLF to LF and fails on any other mismatch or nonzero exit. JSON includes every timed sample in nanoseconds, reference output hashes and the exact UTF-8 source lengths with LF endings. Source sizes include the entry point and output formatting. With `make bench` or `./clot bench --native`, the runner uses the built C++17 interpreter at `build/clot`. Building that interpreter is outside the measurement. The Python interpreter uses Python built-ins. Blood uses its standard library.

The [reference interpreter run](results/run-52851670117.json) and its [CI log](https://github.com/honerop/clot/actions/runs/52851670117) preserve the baseline for comparison.

Without Blood on PATH the default command only records Clot timings and the source sizes of both programs. An explicit missing `--blood` path fails. The suite never fills missing timings with estimates.

Blood API references include [vectors](https://github.com/anomalyco/blood/blob/v0.0.28/std/vec.blood), [formatting](https://github.com/anomalyco/blood/blob/v0.0.28/std/text/fmt.blood) and [standalone scripts](https://github.com/anomalyco/blood/blob/v0.0.28/docs/guide/packages.md). The [upstream MIT notice](BLOOD-LICENSE.txt) covers adapted Blood material.
