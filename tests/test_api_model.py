import json

import pytest
from fastapi.testclient import TestClient
from model_server import ModelServer

from reliability_lab.api import create_app
from reliability_lab.contracts import Finding, RunRequest
from reliability_lab.model import Model
from reliability_lab.store import Store
from reliability_lab.workflow import execute_run


def test_api_idempotency_conflict_validation_and_metrics(tmp_path):
    store = Store(tmp_path)
    client = TestClient(create_app(store))
    headers = {"Idempotency-Key": "same"}
    first = client.post("/api/runs", json={}, headers=headers)
    assert first.status_code == 202
    assert client.post("/api/runs", json={}, headers=headers).json() == first.json()
    assert client.post("/api/runs", json={"seed": 12}, headers=headers).status_code == 409
    assert client.post("/api/runs", json={"scenario": "../../secret"}).status_code == 422
    assert client.get("/api/runs/missing").status_code == 404
    assert "lab_runs" in client.get("/metrics").text
    assert client.get("/").status_code == 200


FINDING = {
    "cause": "unknown",
    "explanation": "Insufficient evidence",
    "evidence_ids": ["metric.contract"],
}


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
def test_model_strict_json_cache_budget_and_no_credentials_in_events(
    tmp_path, monkeypatch, provider
):
    store = Store(tmp_path)
    run_id = store.create(RunRequest(mode="live").model_dump())
    monkeypatch.setenv("LAB_MAX_MODEL_CALLS", "1")
    monkeypatch.setenv("LAB_API_KEY", "test-secret")
    monkeypatch.setenv("LAB_MODEL_PROVIDER", provider)
    with ModelServer(FINDING) as api:
        monkeypatch.setenv("LAB_MODEL_BASE_URL", api.url)
        monkeypatch.setenv("ANTHROPIC_BASE_URL", api.url)
        model = Model(store, run_id)
        assert model.ask("review", {}, Finding).cause.value == "unknown"
        model.ask("review", {}, Finding)
        assert len(api.requests) == 1
        with pytest.raises(RuntimeError, match="budget"):
            model.ask("other-role", {}, Finding)
    _, headers, body = api.requests[0]
    assert "test-secret" in str(headers)
    assert body["max_tokens"] == 1200
    assert "evidence_ids" in json.dumps(body.get("response_format") or body.get("output_config"))
    events = store.events(run_id)
    assert "test-secret" not in json.dumps(events)
    usage = [e["detail"]["usage"] for e in events if e["role"] == "model_usage"]
    assert usage == [{"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120}]


def test_declined_reply_uses_the_budget_and_fails(tmp_path, monkeypatch):
    store = Store(tmp_path)
    run_id = store.create(RunRequest(mode="live").model_dump())
    monkeypatch.setenv("LAB_API_KEY", "k")
    monkeypatch.setenv("LAB_MODEL_PROVIDER", "anthropic")
    with ModelServer(FINDING, stop="refusal") as api:
        monkeypatch.setenv("ANTHROPIC_BASE_URL", api.url)
        with pytest.raises(RuntimeError, match="no demo fallback"):
            Model(store, run_id).ask("review", {}, Finding)
    assert len(api.requests) == 2


def test_live_failure_is_not_reported_as_demo_success(tmp_path, monkeypatch):
    store = Store(tmp_path)
    monkeypatch.setattr(
        Model, "ask", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("unavailable"))
    )
    run_id = store.create(RunRequest(mode="live").model_dump())
    with pytest.raises(RuntimeError):
        execute_run(store, run_id)
    assert store.get(run_id)["status"] == "failed"
    assert store.get(run_id)["result"] is None


def test_job_claim_and_recovery(tmp_path):
    store = Store(tmp_path)
    run_id = store.create(RunRequest().model_dump())
    assert store.claim() == run_id
    assert store.claim() is None
    store.recover()
    assert store.claim() == run_id
