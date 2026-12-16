"""CLI for qa-idempotency-probe."""

from __future__ import annotations

import argparse
import json
import threading

from . import __version__
from .core import IdempotentStore, probe


def build_parser():
    p = argparse.ArgumentParser(
        prog="qa-idempotency-probe",
        description="Probe a demo handler for idempotency under concurrency.",
    )
    p.add_argument("--mode", choices=["idempotent", "naive"], default="idempotent")
    p.add_argument("--requests", type=int, default=20)
    p.add_argument("--keys", type=int, default=4)
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    counter = {"n": 0}
    lock = threading.Lock()

    def work(payload):
        with lock:
            counter["n"] += 1
            return {"charged": payload, "seq": counter["n"]}

    handler = (
        IdempotentStore(work) if args.mode == "idempotent" else (lambda key, payload: work(payload))
    )
    requests = [{"key": f"key-{i % args.keys}", "payload": 100} for i in range(args.requests)]
    report = probe(handler, requests, workers=8)
    print(
        json.dumps(report, indent=2, default=str)
        if args.json
        else f"idempotent={report['idempotent']} executions={report['executions']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
