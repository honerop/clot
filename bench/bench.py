"""Measure standalone Clot and Blood programs with identical output contracts."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
CLOT = HERE.parent / "clot"
NATIVE = HERE.parent / "build" / "clot"
N = 65_536


def cases():
    """Expected bytes come from a reference implementation, never either CLI."""
    return {
        "sort": ("ascending integers", "".join(f"{i}\n" for i in range(N)).encode()),
        "find": ("first element", b"0\n"),
        "unique": ("constant integers", b"7\n"),
    }


def run_checked(command, expected):
    start = time.perf_counter_ns()
    run = subprocess.run(command, cwd=HERE.parent, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, timeout=120)
    ns = time.perf_counter_ns() - start
    if run.returncode:
        reason = (run.stderr or run.stdout).decode("utf-8", "replace").strip()
        raise ValueError(f"{command[-1]} exited {run.returncode}: {reason}")
    if run.stdout.replace(b"\r\n", b"\n") != expected:
        raise ValueError(f"{command[-1]} produced incorrect output "
                         f"({len(run.stdout)} bytes, expected {len(expected)} with LF)")
    return ns


def measure(samples, blood, native=False):
    executable = [str(NATIVE)] if native else [sys.executable, str(CLOT)]
    commands = {"clot": [*executable, "run"]}
    if blood:
        commands["blood"] = [blood, "run"]
    rows = []
    for name, (case, expected) in cases().items():
        paths = {lang: HERE / lang / f"{name}.{lang}" for lang in ("clot", "blood")}
        lengths = {lang: len(path.read_text(encoding="utf-8").encode("utf-8"))
                   for lang, path in paths.items()}
        runs = {lang: [] for lang in commands}
        # Retain the first invocation separately. Reverse order on alternate rounds.
        for index in range(samples + 1):
            order = list(commands)
            if index % 2:
                order.reverse()
            for lang in order:
                runs[lang].append(run_checked([*commands[lang], str(paths[lang])], expected))
        results = {
            lang: {"first_ns": values[0], "samples_ns": values[1:],
                   "median_ns": statistics.median(values[1:])}
            for lang, values in runs.items()
        }
        rows.append({"task": name, "input": case, "elements": N, "source_bytes": lengths,
                     "output_bytes": len(expected), "sha256": hashlib.sha256(expected).hexdigest(),
                     "cli": results})
    return {"engine": "native" if native else "python",
            "system": f"{platform.system()} {platform.machine()}",
            "python": platform.python_version(), "samples": samples,
            "metric": "end-to-end CLI wall time including startup, input generation and stdout",
            "tasks": rows}


def display(report):
    print(f"Clot {report['engine']}  /  {N:,} integers  /  {report['samples']} timed runs after one initial run")
    print("Elapsed time includes CLI startup, input generation and stdout.")
    print("All executed programs passed full output verification. Times in milliseconds.")
    print(f"{'Task':<10}{'Program':<10}{'Bytes':>8}{'First':>13}{'Median':>13}   Input")
    for row in report["tasks"]:
        for lang, size in row["source_bytes"].items():
            m = row["cli"].get(lang)
            times = (f"{m['first_ns']/1e6:13.3f}{m['median_ns']/1e6:13.3f}" if m
                     else f"{'not run':>13}{'not run':>13}")
            print(f"{row['task']:<10}{lang:<10}{size:>8}{times}   {row['input']}")
    if "blood" not in report["tasks"][0]["cli"]:
        print("Blood source sizes only. Use --blood PATH to measure Blood on this machine.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="include all timings in nanoseconds")
    parser.add_argument("--samples", type=int, default=7, help="timed trials per task (default 7)")
    parser.add_argument("--instant", action="store_true", help="run Clot fixed-input specializations")
    parser.add_argument("--native", action="store_true", help="run build/clot (build with make)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--blood", metavar="PATH", help="Blood CLI (default: search PATH)")
    group.add_argument("--clot-only", action="store_true", help="skip the Blood subprocess")
    args = parser.parse_args()
    if args.instant and (args.native or args.blood):
        parser.error("--instant runs on the Clot reference interpreter only")
    if args.native and not NATIVE.is_file():
        parser.error("build/clot not found. Run make first.")
    if not 1 <= args.samples <= 100:
        parser.error("--samples must be between 1 and 100")
    blood = None
    if not args.clot_only and not args.instant:
        found = shutil.which(args.blood or "blood")
        if args.blood and not found:
            parser.error(f"Blood executable unavailable: {args.blood}")
        if found:
            blood = str(Path(found).absolute())
    try:
        if args.instant:
            from instant import exercise, display_instant
            report = exercise(run_checked, CLOT, N, args.samples)
        else:
            report = measure(args.samples, blood, args.native)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"Benchmark failed: {exc}\n")
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.instant:
        display_instant(report)
    else:
        display(report)


if __name__ == "__main__":
    main()
