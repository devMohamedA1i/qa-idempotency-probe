# qa-idempotency-probe

Automated harness replaying requests concurrently to detect race conditions and double-writes (missing idempotency). A Python package for property testing, fuzzing, and load simulation that runs locally, with a test suite designed to pass completely offline.

## Problem

Idempotency keys only matter under retries and races. This probe replays keyed requests concurrently and flags handlers that execute repeatedly or answer inconsistently.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Probe the idempotent demo handler:

```bash
qa-idempotency-probe --mode idempotent --requests 20 --keys 4 --json
```

3. Probe a naive (double-charging) handler:

```bash
qa-idempotency-probe --mode naive --requests 20 --json
```

## Architecture

`IdempotentStore` dedupes by key under a lock and counts real executions. `probe` fans requests across threads, then checks per-key response consistency and execution counts (≤ distinct keys) to verdict idempotency.

## Usage

```python
from qa_idempotency_probe import IdempotentStore, probe

report = probe(handler, requests, workers=8)
print(report["idempotent"])
```

CLI flags: `--mode {idempotent,naive}`, `--requests`, `--keys`, and `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).
