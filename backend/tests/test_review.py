import pytest

from security import lab


def test_review_workflow(client):
    client.post("/api/guest")
    path = "/api/projects/" + client.get("/api/projects").json()[0]["id"]
    sample = client.get("/api/samples").json()[0]["id"]
    assert client.post(path + "/scans", json={"sample_id": "../../etc/passwd"}).status_code == 422
    scan = client.post(path + "/scans", json={"sample_id": sample}).json()
    assert scan["prediction"]["threshold"] == 0.5
    assert scan["sha256"] and len(scan["findings"]) >= 2
    assert client.get(path + "/scans").json()[0] == scan
    url = path + "/scans/" + scan["id"]
    fpath = path + "/findings/" + scan["findings"][0]["id"]
    assert client.patch(fpath, json={"status": "resolved"}).json()["status"] == "resolved"
    assert client.get(url).json()["findings"][0]["status"] == "resolved"
    for fmt, signature in [
        ("pdf", b"%PDF"),
        ("csv", b"sample"),
        ("sarif", b"{"),
        ("json", b"{"),
    ]:
        resp = client.get(url + "/report/" + fmt)
        assert resp.content.startswith(signature)
    client.post("/api/guest")
    for route in [url, path + "/scans", url + "/report/pdf", path + "/lab/binary"]:
        assert client.get(route).status_code == 404
    assert client.patch(fpath, json={"status": "open"}).status_code == 404


def test_research_api(client):
    client.post("/api/guest")
    path = "/api/projects/" + client.get("/api/projects").json()[0]["id"] + "/lab/"
    assert all(x["passed"] for x in client.get(path + "boot").json()["results"])
    assert client.get(path + "sbom").json()["components"]
    assert client.get(path + "binary").json()["format"].startswith("ELF")
    assert client.get(path + "parser").json()["checks"] > 0
    assert client.get("/api/model").json()["models"]["tfidf_logistic"]
    assert client.get("/api/intel/xyz").status_code == 422
    assert client.get("/api/intel/CVE-2022-37434").json()["id"] == "CVE-2022-37434"
    assert client.post("/api/assistant", json={"question": "anti-rollback"}).json()["citations"]
    assert client.post("/api/inference", json={"sample_id": "telemetry"}).json()["label"] in {
        "review",
        "no_signal",
    }


def test_sample_boundary():
    with pytest.raises(ValueError):
        lab.scan("../x")


def test_durable_queue(client, monkeypatch):
    from backend.app.workers.queue import process_one

    client.post("/api/guest")
    path = "/api/projects/" + client.get("/api/projects").json()[0]["id"]
    assert client.post(path + "/jobs", json={"sample_id": "telemetry"}).status_code == 503
    monkeypatch.setenv("QUEUE_ENABLED", "true")
    job = client.post(path + "/jobs", json={"sample_id": "telemetry"}).json()
    assert job["state"] == "queued"
    assert process_one()
    assert not process_one()
    done = client.get(path + "/jobs/" + job["id"]).json()
    assert done["state"] == "completed" and done["scan_id"]
    events = client.get(path + "/jobs/" + job["id"] + "/events").text
    assert "completed" in events
    comp = client.get(
        path + "/comparison", params={"before": done["scan_id"], "after": done["scan_id"]}
    )
    assert comp.json()["counts"]["retained"] >= 2


def test_explicit_reviewer_access(client):
    owner = {"username": "projectlead", "password": "projectlead-sample-key"}
    reviewer = {"username": "boardreview", "password": "boardreview-sample-key"}
    reviewer_id = client.post("/api/register", json=reviewer).json()["id"]
    client.post("/api/register", json=owner)
    pid = client.post("/api/projects", json={"name": "Review team"}).json()["id"]
    path = "/api/projects/" + pid
    scan = client.post(path + "/scans", json={"sample_id": "telemetry"}).json()
    fid = scan["findings"][0]["id"]
    assignment = path + "/findings/" + fid + "/assignment"
    assert client.put(assignment, json={"username": "boardreview"}).status_code == 422
    assert client.post(path + "/members", json={"username": "boardreview"}).status_code == 201
    client.post("/api/login", json=reviewer)
    assert client.get(path + "/scans").status_code == 200
    assert client.delete(path).status_code == 404
    assert (
        client.put(assignment, json={"username": "boardreview"}).json()["assignee_id"]
        == reviewer_id
    )
    assert client.get(path + "/scans").json()[0]["findings"][0]["assignee_id"] == reviewer_id
    client.post("/api/assistant", json={"question": "What is secure boot?"})
    assert len(client.get("/api/assistant/history").json()) == 1
    client.post("/api/login", json=owner)
    assert client.get("/api/assistant/history").json() == []
    assert client.delete(path + "/members/" + reviewer_id).status_code == 204
    assert client.get(path + "/scans").json()[0]["findings"][0]["assignee_id"] is None
    client.post("/api/login", json=reviewer)
    assert client.get(path + "/scans").status_code == 404
