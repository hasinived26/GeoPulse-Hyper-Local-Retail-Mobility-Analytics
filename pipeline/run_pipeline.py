"""Run the local GeoPulse pipeline: check, clean, validate, spatial join, validate, hand off.
Logs go to logs/pipeline_<time>.log and the last run summary to logs/last_run.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

from pipeline import steps

LOG_DIR = steps.ROOT / "logs"
STEP_NAMES = ["check_inputs", "clean", "validate_clean", "spatial_join", "validate_matches", "package_handoff"]


def build_plan(args):
    plan = {
        "check_inputs": lambda log: steps.check_inputs(log),
        "clean": lambda log: steps.clean(log, users=args.users),
        "validate_clean": lambda log: steps.validate_clean(log),
        "spatial_join": lambda log: steps.spatial_join(log, memory=args.memory),
        "validate_matches": lambda log: steps.validate_matches(
            log, min_people=args.min_people, dots_tolerance=args.tolerance),
        "package_handoff": lambda log: steps.package_handoff(log),
    }
    chosen = [n for n in STEP_NAMES if (not args.only or n in args.only) and n not in (args.skip or [])]
    return [(n, plan[n]) for n in chosen]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--users", type=int, default=182, help="how many GeoLife users to process")
    ap.add_argument("--memory", default="4g", help="Spark driver memory, e.g. 3g")
    ap.add_argument("--only", nargs="+", choices=STEP_NAMES, help="run only these steps")
    ap.add_argument("--skip", nargs="+", choices=STEP_NAMES, help="skip these steps")
    ap.add_argument("--retries", type=int, default=1, help="extra attempts for a failing step")
    ap.add_argument("--retry-wait", type=int, default=30, help="seconds between attempts")
    ap.add_argument("--min-people", type=int, default=10, help="minimum different people per store")
    ap.add_argument("--tolerance", type=float, default=0.02, help="allowed dots difference, Sedona vs pandas")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and stop")
    args = ap.parse_args(argv)

    plan = build_plan(args)
    if args.dry_run:
        print("Plan:", " -> ".join(n for n, _ in plan) or "(nothing)")
        return 0

    LOG_DIR.mkdir(exist_ok=True)
    started = datetime.now()
    log_path = LOG_DIR / f"pipeline_{started:%Y%m%d_%H%M%S}.log"
    log_file = log_path.open("a", encoding="utf-8")

    def log(msg: str) -> None:
        line = f"{datetime.now():%H:%M:%S} {msg}"
        print(line, flush=True)
        log_file.write(line + "\n")
        log_file.flush()

    report = {"started": started.isoformat(timespec="seconds"), "steps": [], "ok": True}
    log(f"pipeline start: {' -> '.join(n for n, _ in plan)}")
    for name, fn in plan:
        entry = {"step": name, "status": "failed", "seconds": 0, "attempts": 0}
        t0 = time.time()
        for attempt in range(1, args.retries + 2):
            entry["attempts"] = attempt
            log(f"[{name}] attempt {attempt}")
            try:
                entry["metrics"] = fn(log) or {}
                entry["status"] = "ok"
                entry.pop("error", None)
                break
            except Exception as exc:  # noqa: BLE001  (we want to report every kind of failure)
                entry["error"] = str(exc)
                log(f"[{name}] FAILED: {exc}")
                if not isinstance(exc, steps.StepError):
                    log(traceback.format_exc())
                if attempt <= args.retries:
                    log(f"[{name}] waiting {args.retry_wait}s before retrying")
                    time.sleep(args.retry_wait)
        entry["seconds"] = round(time.time() - t0, 1)
        report["steps"].append(entry)
        log(f"[{name}] {entry['status']} in {entry['seconds']}s")
        if entry["status"] != "ok":
            report["ok"] = False
            break

    report["finished"] = datetime.now().isoformat(timespec="seconds")
    (LOG_DIR / "last_run.json").write_text(json.dumps(report, indent=2, default=str))
    log("pipeline " + ("SUCCEEDED" if report["ok"] else "FAILED"))
    log_file.close()
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
