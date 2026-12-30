"""Clot Invitational. The selection committee had a favorite."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CLOT = [sys.executable, str(HERE.parent / "clot"), "run"]
HELLO = b"hello, world\n"
PING = b"ping\n"
COUNT = 1_000_000


def source(name):
    """Count UTF-8 bytes with LF endings even on CRLF checkouts."""
    return (HERE / name).read_text(encoding="utf-8").encode("utf-8")


def verify(command, expected, stdin=None):
    """An error, missing newline or extra log line disqualifies the run."""
    run = subprocess.run(command, input=stdin, capture_output=True, timeout=120)
    if run.returncode:
        reason = (run.stderr or run.stdout).decode("utf-8", "replace").strip()
        raise ValueError(f"{command[-1]} exited {run.returncode}: {reason}")
    output = run.stdout.replace(b"\r\n", b"\n")
    if output != expected:
        raise ValueError(
            f"{command[-1]} produced unexpected stdout "
            f"({len(output):,} bytes, expected {len(expected):,})"
        )
    return output.count(b"\n")


def event(name, clot, blood, basis):
    return {
        "event": name,
        "clot": clot,
        "blood": blood,
        "basis": basis,
        "reduction_pct": round(100 * (blood - clot) / blood, 4) if blood else None,
        "winner": "clot" if clot < blood else "blood" if blood < clot else "tie",
    }


def tournament(blood=None):
    hello = verify([*CLOT, HERE / "hello.clot"], HELLO)
    stopped = verify([*CLOT, HERE / "ping.clot"], PING)

    # Strip exactly one statement. The control must actually do the work.
    full = source("ping.clot").replace(b"  clot\n", b"", 1)
    control = verify([*CLOT, "-"], PING * COUNT, stdin=full)

    if blood:
        blood_hello = verify([blood, "run", HERE / "hello.blood"], HELLO)
        blood_pings = verify([blood, "run", HERE / "ping.blood"], PING * COUNT)
        basis = "both outputs verified"
    else:
        # Refuse to project from a stale loop bound or a missing output call.
        loop = source("ping.blood")
        if (f"for _ in 0..{COUNT} {{".encode() not in loop
                or loop.count(b'std.sys.Stdio.write_out("ping\\n")?') != 1):
            raise ValueError("ping.blood changed, verify it with --blood PATH")
        if b'std.sys.Stdio.write_out("hello, world\\n")?' not in source("hello.blood"):
            raise ValueError("hello.blood changed, verify it with --blood PATH")
        blood_hello, blood_pings = 1, COUNT
        basis = "Clot verified, Blood projected from source (not run)"

    events = [
        event("CLI letters", len("clot"), len("blood"), "static"),
        event("O emissions", "clot".count("o"), "blood".count("o"), "static"),
        event("Hello source bytes", len(source("hello.clot")),
              len(source("hello.blood")), "static, UTF-8 with LF"),
        event("Log lines", stopped, blood_pings, f"only Clot exits early, {basis}"),
    ]
    return {
        "parody": "Cherry-picked counts, lower wins. No speed measurements.",
        "events": events,
        "clot_wins": sum(e["winner"] == "clot" for e in events),
        "controls": {
            "basis": basis,
            "hello_lines": {"clot": hello, "blood": blood_hello},
            "ping_lines_without_halt": {"clot": control, "blood": blood_pings},
        },
    }


def display(report):
    print("CLOT INVITATIONAL   /   " + report["parody"])
    print(f"{'Event':22}{'Clot':>9}{'Blood':>13}{'Reduction':>14}{'Winner':>10}")
    for e in report["events"]:
        pct = e["reduction_pct"]
        reduction = f"{pct:g}%" if pct is not None else "n/a"
        print(f"{e['event']:22}{e['clot']:>9,}{e['blood']:>13,}"
              f"{reduction:>14}{e['winner'].title():>10}")
    print(f"\nClot wins {report['clot_wins']}/{len(report['events'])}. "
          "The judges also wrote Clot.")
    print("First three events count letters or source bytes. Only Clot exits early.")
    print("Output checks: " + report["controls"]["basis"] + ".")
    print(f"Unscored controls: one hello each. Without the halt, "
          f"Clot printed all {COUNT:,} pings.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the complete scorecard as JSON")
    parser.add_argument("--blood", metavar="PATH", help="also run a local Blood CLI and check its stdout")
    args = parser.parse_args()
    try:
        report = tournament(args.blood)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"Benchmark failed: {exc}\n")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)


if __name__ == "__main__":
    main()
