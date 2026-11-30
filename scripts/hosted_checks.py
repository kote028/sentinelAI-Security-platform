"""Check a released SentinelAI API using one disposable guest and public metadata."""

import argparse
import json
import time
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener


def verify(origin):
    if urlsplit(origin).scheme != "https" or urlsplit(origin).path or not urlsplit(origin).hostname:
        raise ValueError("Expected the deployment HTTPS origin")
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    observations = {"utc": datetime.now(timezone.utc).isoformat(), "origin": origin}

    def call(path, payload=None):
        request = Request(origin + path, data=payload, headers={"Content-Type": "application/json"})
        try:
            response = opener.open(request, timeout=45)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.headers, response.read(1000000)

    for path in ("/health", "/docs", "/api/openapi.json"):
        status, _, data = call(path)
        assert status == 200, (path, status)
        observations[path] = status
    schema = json.loads(data)
    operations = sorted(schema["paths"])
    assert not any(
        "multipart/form-data" in method.get("requestBody", {}).get("content", {})
        for path in schema["paths"].values()
        for method in path.values()
        if isinstance(method, dict)
    )
    observations["published_api_paths"] = operations
    status, _, _ = call("/api/v1/guest", b"{}")
    assert status == 201, status
    status, _, body = call("/api/v1/intel/CVE-2023-38545")
    record = json.loads(body)
    assert status == 200 and record["id"] == "CVE-2023-38545"
    observations["upstream_lookup"] = {
        k: record.get(k)
        for k in (
            "id",
            "mode",
            "status",
            "cvss",
            "nvd_modified",
            "epss_date",
            "kev_date",
            "queried_at",
        )
    }
    statuses = []
    for _ in range(11):
        status, headers, _ = call("/api/v1/login", b"{}")
        statuses.append(status)
        if status == 429:
            assert int(headers["Retry-After"]) > 0
            observations["retry_after_seconds"] = int(headers["Retry-After"])
            break
        assert status == 422, status
        time.sleep(0.3)
    assert statuses[-1] == 429, statuses
    observations["bounded_identity_quota_probe"] = statuses
    return observations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(verify(args.origin), indent=2) + "\n")
