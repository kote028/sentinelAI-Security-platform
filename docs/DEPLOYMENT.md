# Single-host deployment
The delivered configuration targets an existing Linux VPS with Docker Engine and the Compose plugin. The bundled frontend, API, PostgreSQL, migration job and database-backed worker share a private Compose network. Only the web proxy binds to the host loopback interface. No hosted service has been provisioned.

1. Install Docker Engine, its Compose plugin and a host TLS proxy. Confirm with `docker info` and `docker compose version`. DNS and inbound TCP 80/443 must reach the host for Caddy's automatic certificate flow.
2. Run `python3 scripts/setup_env.py` once. Set PUBLIC_ORIGIN in the resulting mode-0600 .env to your exact HTTPS origin without a trailing slash. Keep COOKIE_SECURE=true. POSTGRES_PASSWORD is generated locally in URL-safe hex. Store a separate recovery copy.
3. Run `docker compose up --build -d --wait`. Inspect migration and worker logs. PostgreSQL data persists in the pgdata volume.
4. Set PUBLIC_HOST in Caddy's service environment and load infrastructure/Caddyfile on the same host. Configure the firewall so only the intended TLS endpoint and your administration channel are public.
5. Visit /api/health, register a guest, run both C samples, inspect provenance and download a PDF. Try to open the first session's report from a second guest and confirm HTTP 404. Check /api/docs, secure cookie flags and signature rejection in the boot lab. Run frontend/tests/browser.mjs with FRONTEND_URL set to the deployment origin.

For local HTTP use `make demo` and visit http://localhost:8080. That override sets a different origin and cookie policy. The native development server uses SQLite and Vite. Background jobs require the PostgreSQL profile. The API process applies bounded in-memory rate limits. Behind this proxy the application may share a quota across visitors, in addition to the reverse proxy's own limits.

## Release and rollback
Record the source commit and current image IDs, back up PostgreSQL using pg_dump and test restoring into a disposable database. Release only a reviewed commit that passed all verification jobs. Use a new checkout for rebuilds. To roll back application code, redeploy the previous verified checkout and its images. For an incompatible schema change, stop writers, restore the matching backup into a separate database and repoint the application. Retain the original volume for investigation.

The owner must authorize any remote publication, account authentication or resource creation. A public URL and live smoke result belong here only after verification.

Optional GitHub release automation requires a trusted self-hosted runner labeled sentinelai-release on that VPS, a protected production environment with required reviewers, and the environment variable SENTINEL_ENV_FILE naming a pre-existing secret file on the host. A maintainer may dispatch verification on main with deploy=true. Container, source-security, backend and client checks must pass before the release job can run. The host's TLS proxy and backup policy are managed separately.

Compose generates separate migration-owner and application-role credentials. The PostgreSQL initialization SQL runs on a new volume and gives sentinel_app data manipulation privileges on tables, with database administration reserved for the owner. For an existing installation, provision this role and grant the same privileges on existing tables before switching API credentials. Keep both database values URL-safe.

The independent research configuration `make research-container` builds a compiler and QEMU image. Runtime networking is disabled and a bounded temporary filesystem holds the compiler output. Its fixed entry point compiles the checked-in parser contract and boots the bundled Cortex-M3 application. It prints the measured results to stdout. This optional image build requires network access to Debian repositories and the digest-checked Monocypher source archive. The full Zephyr west workspace and ML training remain separate local workflows.

## Verification on this workstation
Docker Compose v5.8.0 parsed both configurations. Docker Engine was unavailable, and installing it required administrator authentication. The release images, Compose startup, remote TLS endpoint and hosted CI results are unverified here. An equivalent native smoke test exercised Nginx's production routes, the built frontend and the API via Chromium.
