def test_guest_isolation(client):
    assert client.get("/api/projects").status_code == 401
    assert client.post("/api/guest").status_code == 201
    pid = client.get("/api/projects").json()[0]["id"]
    assert client.post("/api/guest").status_code == 201
    assert client.delete("/api/projects/" + pid).status_code == 404
    assert client.post("/api/projects", json={"name": "Board review"}).status_code == 201
    assert client.post("/api/projects", json={"name": " "}).status_code == 422


def test_auth_rotation(client):
    creds = {"username": "analyst", "password": "testing-session-42"}
    assert client.post("/api/register", json=creds).status_code == 201
    assert client.post("/api/register", json=creds).status_code == 409
    assert client.post("/api/refresh").status_code == 200
    assert client.post("/api/logout").status_code == 200
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/login", json=creds).json()["role"] == "member"
    assert (
        client.post("/api/login", json={**creds, "password": "incorrect-key-000"}).status_code
        == 401
    )


def test_input_boundaries(client):
    assert (
        client.post("/api/guest", headers={"Origin": "https://unrelated.example"}).status_code
        == 403
    )
    assert client.post("/api/login", content=b"z" * 18000).status_code == 413
    secret = "123"
    response = client.post("/api/login", json={"username": "x", "password": secret})
    assert response.status_code == 422 and secret not in response.text
    assert client.get("/api/health").json()["status"] == "ok"


def test_profile_and_revocation(client):
    client.post("/api/guest")
    assert client.patch("/api/me", json={"username": "newguest"}).status_code == 403
    client.post("/api/register", json={"username": "membertwo", "password": "example-test-key-42"})
    assert client.patch("/api/me", json={"username": "renamed"}).json()["username"] == "renamed"
    refresh = client.cookies.get("refresh")
    client.cookies.delete("session")
    client.post("/api/logout")
    assert client.post("/api/refresh", headers={"cookie": "refresh=" + refresh}).status_code == 401
    assert "sentinel_http_responses_total" in client.get("/api/metrics").text
