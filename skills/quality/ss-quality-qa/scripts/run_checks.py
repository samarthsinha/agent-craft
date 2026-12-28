#!/usr/bin/env python3
"""Runs a test command quietly and prints a short summary.

Usage: run_checks.py [--reports GLOB ...] [--log FILE] [--max N] -- COMMAND [ARG ...]

Full output goes to a log file. Only JUnit XML reports written during this run
are counted, so stale results can't look like a pass.

Exit code: the command's own; 1 if it succeeded but the reports contain
failures; 3 if it succeeded but no test ran.
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


def shorten(text, lines, width=200):
    text = ANSI.sub("", text)
    kept = [line.rstrip()[:width] for line in text.splitlines() if line.strip()]
    return kept[:lines]


def snapshot(patterns):
    """Maps each report to its modification time and size."""
    found = {}
    for pattern in patterns:
        for path in glob.glob(pattern, recursive=True):
            if os.path.isfile(path):
                info = os.stat(path)
                found[path] = (info.st_mtime_ns, info.st_size)
    return found


def read_reports(paths):
    total = skipped = 0
    failures, unreadable = [], []
    for path in sorted(paths):
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError) as error:
            unreadable.append(f"{path}: {error}")
            continue
        for case in (e for e in root.iter() if local_name(e.tag) == "testcase"):
            total += 1
            results = {local_name(child.tag): child for child in case}
            problem = results.get("failure")
            if problem is None:
                problem = results.get("error")
            if problem is not None:
                name = f"{case.get('classname', '')} > {case.get('name', '')}".strip(" >")
                failures.append((name, problem.get("message") or "", problem.text or ""))
            elif "skipped" in results:
                skipped += 1
    return total, skipped, failures, unreadable


def main():
    parser = argparse.ArgumentParser(description="Run a test command and print a short summary.")
    parser.add_argument("--reports", action="append", default=[], metavar="GLOB",
                        help="JUnit XML files, quoted; ** matches folders; may be repeated")
    parser.add_argument("--log", help="file for the full output (default: a new temporary file)")
    parser.add_argument("--max", type=int, default=10, help="failures to show (default 10)")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="after --, the command to run")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("no command given; put it after --")

    if args.log:
        log = open(args.log, "w+", encoding="utf-8", errors="replace")
    else:
        log = tempfile.NamedTemporaryFile("w+", prefix="checks-", suffix=".log", delete=False,
                                          encoding="utf-8", errors="replace")
    before = snapshot(args.reports)
    started = time.time()
    with log:
        try:
            code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
        except OSError as error:
            print(f"Could not start the command: {error}", file=sys.stderr)
            return 127
        log.seek(0)
        output = log.read()
    # A negative code means that a signal ended the command.
    code = 128 - code if code < 0 else code

    fresh = [path for path, state in snapshot(args.reports).items() if before.get(path) != state]
    total, skipped, failures, unreadable = read_reports(fresh)
    if code == 0 and (failures or unreadable):
        code = 1
    elif code == 0 and args.reports and total == skipped:
        code = 3

    print(f"{'PASS' if code == 0 else 'FAIL'}  exit {code}  {time.time() - started:.1f}s")
    if args.reports:
        print(f"tests {total}  passed {total - skipped - len(failures)}  "
              f"failed {len(failures)}  skipped {skipped}")
        if total == skipped:
            print("No test ran: check the command, and that --reports matches its output.")
    for name, message, detail in failures[:args.max]:
        print(f"\n- {name}")
        head = shorten(message, 3)
        # The detail often repeats the message, and holds expected and actual values.
        more = [line for line in shorten(detail, 12) if line.strip() not in {h.strip() for h in head}]
        for line in head + more[:8]:
            print(f"    {line}")
    if len(failures) > args.max:
        print(f"\n... and {len(failures) - args.max} more")
    for problem in unreadable:
        print(f"Unreadable report: {problem}")
    tail = [line for line in output.splitlines() if line.strip()][-20:]
    if code and not failures and tail:
        print("\nLast lines of output:")
        for line in tail:
            print(f"    {line[:200]}")
    print(f"\nFull log: {log.name}")
    return code


if __name__ == "__main__":
    sys.exit(main())
