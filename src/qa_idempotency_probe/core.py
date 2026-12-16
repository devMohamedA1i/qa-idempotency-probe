"""Concurrent idempotency probing: replay same keys, detect double effects."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor


class IdempotentStore:
    """Reference idempotent handler: executes once per key, replays response."""

    def __init__(self, fn):
        self.fn = fn
        self._cache = {}
        self._lock = threading.Lock()
        self.executions = 0

    def __call__(self, key, payload):
        with self._lock:
            if key in self._cache:
                return self._cache[key]
            result = self.fn(payload)
            self.executions += 1
            self._cache[key] = result
            return result


def probe(handler, requests, workers=8):
    """requests: [{key, payload}]. Returns per-key execution observations.

    handler is called as handler(key, payload) for every request; the probe
    counts how often the underlying work ran by tracking distinct responses
    and (for IdempotentStore) its execution counter when present.
    """
    executor = ThreadPoolExecutor(max_workers=int(workers))
    futures = [executor.submit(handler, r.get("key"), r.get("payload")) for r in requests or []]
    responses = []
    for future in futures:
        try:
            responses.append(future.result())
        except Exception as exc:
            responses.append({"error": str(exc)})
    executor.shutdown(wait=True)
    by_key = {}
    for request, response in zip(requests or [], responses, strict=True):
        by_key.setdefault(str(request.get("key")), []).append(response)
    inconsistent = []
    for key, items in by_key.items():
        texts = {str(item) for item in items}
        if len(texts) > 1:
            inconsistent.append(key)
    executions = getattr(handler, "executions", None)
    return {
        "requests": len(requests or []),
        "distinct_keys": len(by_key),
        "inconsistent_keys": inconsistent,
        "idempotent": not inconsistent and _single_execution(handler, by_key, executions),
        "executions": executions,
        "responses_by_key": {k: v[0] for k, v in sorted(by_key.items())},
    }


def _single_execution(handler, by_key, executions):
    if executions is None:
        return all(len({str(x) for x in v}) == 1 for v in by_key.values())
    return executions <= len(by_key)
