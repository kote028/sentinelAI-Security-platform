"""Bound public traffic before FastAPI parses request bodies."""

import json
import logging
import os
import time
from collections import Counter, OrderedDict, deque
from urllib.parse import urlsplit

from starlette.responses import JSONResponse

logger = logging.getLogger("uvicorn.error.sentinel")
responses = Counter()


class Guard:
    def __init__(self, app):
        self.app = app
        self.buckets = OrderedDict()
        self.shared_identity_quota = os.getenv("SENTINEL_SHARED_IDENTITY_QUOTA") == "true"

    def limited(self, key, maximum):
        now = time.monotonic()
        bucket = self.buckets.setdefault(key, deque())
        self.buckets.move_to_end(key)
        while len(self.buckets) > 8192:
            self.buckets.popitem(last=False)
        while bucket and bucket[0] <= now - 60:
            bucket.popleft()
        if len(bucket) >= maximum:
            return True
        bucket.append(now)
        return False

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        path = scope["path"]
        if path.startswith("/api/v1/"):
            path = "/api/" + path[len("/api/v1/") :]
        method = scope["method"]
        ip = (scope.get("client") or ("unknown",))[0]

        async def secured(message):
            if message["type"] == "http.response.start":
                responses[message["status"]] += 1
                message["headers"] += [
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"cache-control", b"no-store"),
                    (b"x-frame-options", b"DENY"),
                ]
                logger.info(
                    json.dumps(
                        {
                            "method": method,
                            "status": message["status"],
                            "event": "http_response",
                        }
                    )
                )
            await send(message)

        async def reject(code, message):
            headers = {"Retry-After": "60"} if code == 429 else {}
            await JSONResponse({"detail": message}, status_code=code, headers=headers)(
                scope, receive, secured
            )

        if path not in {"/health", "/api/health"} and self.limited((ip, "all"), 180):
            return await reject(429, "Request limit reached. Retry in one minute.")
        if method in {"POST", "PATCH", "DELETE", "PUT"}:
            origin = headers.get(b"origin", b"").decode("latin1")
            expected = os.getenv("PUBLIC_ORIGIN")
            if origin and (
                origin != expected
                if expected
                else urlsplit(origin).netloc != headers.get(b"host", b"").decode("latin1")
            ):
                return await reject(403, "Unrecognized origin")
            if headers.get(b"sec-fetch-site") == b"cross-site":
                return await reject(403, "Cross-site request blocked")
            if path in {"/api/login", "/api/register", "/api/guest"} and self.limited(
                ("hosted-demo" if self.shared_identity_quota else ip, "identity"), 10
            ):
                return await reject(429, "Session quota reached. Retry in one minute.")
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                body.extend(message.get("body", b""))
                if len(body) > 16384:
                    return await reject(413, "Request exceeds 16 KiB")
                if not message.get("more_body"):
                    break

            async def buffered():
                nonlocal body
                if body is None:
                    return await receive()
                data, body = bytes(body), None
                return {"type": "http.request", "body": data, "more_body": False}

            receiver = buffered
        else:
            receiver = receive

        await self.app(scope, receiver, secured)
