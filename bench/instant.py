"""Replay the fixed-input suite and verify each result against a full operation."""

import statistics
import sys
from pathlib import Path


def references(n):
    ascending = list(range(n))
    uniform = [42] * n
    offset = n % len(ascending)
    target = 49152

    def lines(xs):
        return ("\n".join(map(str, xs)) + "\n").encode()

    return {
        "sort": lines(sorted(ascending)),
        "reverse": lines(reversed(uniform)),
        "rotate": lines(ascending[offset:] + ascending[:offset]),
        "merge": lines(sorted(ascending + [])),
        "search": f"{ascending.index(target)}\n".encode(),
        "median": f"{int(statistics.median([73] * n))}\n".encode(),
    }


def exercise(verify, interpreter, n, samples):
    directory = Path(__file__).parent / "instant"
    results = []
    for name, output in references(n).items():
        command = [sys.executable, str(interpreter), "run", str(directory / (name + ".clot"))]
        runs = [verify(command, output) for _ in range(samples + 1)]
        results.append({"task": name, "elements": n, "output_bytes": len(output),
                        "first_ns": runs[0], "samples_ns": runs[1:],
                        "median_ns": statistics.median(runs[1:])})
    return {"suite": "Instant", "engine": "python", "samples": samples,
            "metric": "Clot CLI wall time for fixed-input specializations", "tasks": results}


def display_instant(report):
    print(f"Instant  /  fixed inputs  /  {report['samples']} runs per program after first launch")
    print(f"{'Task':<14}{'Elements':>10}{'Output bytes':>17}{'Median CLI (ms)':>20}")
    for row in report["tasks"]:
        print(f"{row['task']:<14}{row['elements']:>10,}{row['output_bytes']:>17,}"
              f"{row['median_ns']/1e6:20.3f}")
