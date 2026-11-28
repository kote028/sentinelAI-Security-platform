"""Exercise built assets and the real API via the checked-in Nginx routing rules."""

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from contextlib import ExitStack, contextmanager

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def service(args, env):
    process = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL)
    try:
        yield process
    finally:
        process.terminate()
        process.wait(timeout=8)


def ready(url):
    for _ in range(60):
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError(f"Service failed readiness check at {url}")


def main():
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as services:
        work = Path(tmp)
        env = {
            **os.environ,
            "DATABASE_URL": f"sqlite:///{work}/qa.sqlite",
            "COOKIE_SECURE": "false",
            "PUBLIC_ORIGIN": "http://127.0.0.1:18081",
            "FRONTEND_URL": "http://127.0.0.1:18081",
        }
        if not env.get("CHROMIUM_PATH") and shutil.which("chromium"):
            env["CHROMIUM_PATH"] = shutil.which("chromium")
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True, env=env)
        api_process = services.enter_context(
            service(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.app.main:app",
                    "--port",
                    "18080",
                    "--no-access-log",
                ],
                env,
            )
        )
        ready("http://127.0.0.1:18080/api/health")
        server = (
            (ROOT / "infrastructure/nginx.conf")
            .read_text()
            .replace("listen 8080", "listen 127.0.0.1:18081")
            .replace("http://api:8000", "http://127.0.0.1:18080")
            .replace("/usr/share/nginx/html", str(ROOT / "frontend/dist"))
        )
        template = f"""daemon off; pid {work}/nginx.pid; error_log stderr warn;
events {{ worker_connections 128; }}
http {{
  include /etc/nginx/mime.types;
  access_log off;
  client_body_temp_path {work}/body;
  proxy_temp_path {work}/proxy;
  fastcgi_temp_path {work}/fastcgi;
  uwsgi_temp_path {work}/uwsgi;
  scgi_temp_path {work}/scgi;
  {server}
}}"""
        conf = work / "nginx.conf"
        conf.write_text(template)
        services.enter_context(service(["nginx", "-p", tmp, "-c", str(conf)], env))
        ready(env["FRONTEND_URL"] + "/api/health")
        subprocess.run(["node", "tests/browser.mjs"], cwd=ROOT / "frontend", env=env, check=True)
        if out := env.get("QA_EVIDENCE_DIR"):
            import json

            env["API_BASE_URL"] = env["FRONTEND_URL"] + "/api/v1"
            env["QA_EVIDENCE_DIR"] = str(Path(out).resolve())
            probe = subprocess.run(
                ["node", "tests/release-evidence.mjs"], cwd=ROOT / "frontend", env=env
            )
            fields = Path(f"/proc/{api_process.pid}/status").read_text().splitlines()
            observed = {
                line.split(":")[0]: line.split(":", 1)[1].strip()
                for line in fields
                if line.startswith(("VmRSS:", "VmHWM:", "Threads:"))
            }
            (Path(out) / "api-process.json").write_text(json.dumps(observed, indent=2) + "\n")
            probe.check_returncode()


if __name__ == "__main__":
    main()
