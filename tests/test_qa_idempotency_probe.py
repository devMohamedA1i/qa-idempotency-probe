import json
import threading

from qa_idempotency_probe import IdempotentStore, probe
from qa_idempotency_probe.cli import main


def test_idempotent_handler_executes_once_per_key():
    counter = {"n": 0}
    lock = threading.Lock()

    def work(amount):
        with lock:
            counter["n"] += 1
            return {"charged": amount, "seq": counter["n"]}

    handler = IdempotentStore(work)
    requests = [{"key": f"k{i % 3}", "payload": 50} for i in range(30)]
    report = probe(handler, requests, workers=8)
    assert report["idempotent"] is True
    assert report["executions"] == 3
    assert report["inconsistent_keys"] == []


def test_naive_handler_detected():
    counter = {"n": 0}
    lock = threading.Lock()

    def naive(key, amount):
        with lock:
            counter["n"] += 1
            return {"charged": amount, "seq": counter["n"]}

    requests = [{"key": "same", "payload": 10} for _ in range(10)]
    report = probe(naive, requests, workers=4)
    assert report["idempotent"] is False
    assert report["inconsistent_keys"] == ["same"]


def test_cli(capsys):
    assert main(["--mode", "idempotent", "--requests", "20", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["idempotent"] is True
    assert main(["--mode", "naive", "--requests", "10", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["idempotent"] is False
