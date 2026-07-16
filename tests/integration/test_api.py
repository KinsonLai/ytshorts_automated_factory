"""Integration tests for the FastAPI API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from avc.api.app import create_app
    app = create_app()
    return TestClient(app)


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_list_jobs_empty(client):
    resp = client.get("/api/v1/jobs")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_specs_empty(client):
    resp = client.get("/api/v1/specs")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_nonexistent_job(client):
    resp = client.get("/api/v1/jobs/nonexistent")
    assert resp.status_code == 404
