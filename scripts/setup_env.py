"""Generate a local Compose credential once without emitting it."""

import os
import secrets
from pathlib import Path

try:
    fd = os.open(".env", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    pass
else:
    with os.fdopen(fd, "w") as f:
        template = Path(".env.example").read_text()
        for key in ("POSTGRES_PASSWORD", "SENTINEL_RUNTIME_PASSWORD"):
            template = template.replace(key + "=\n", key + "=" + secrets.token_hex(32) + "\n")
        f.write(template)
