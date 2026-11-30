# SentinelAI release verification

## Public full-stack deployment

Verified on November 30, 2026 using anonymous Chromium, scoped guest sessions, and a generated member account. [Live workbench](https://sentinelai-security-platform.vercel.app/) · [Backend readiness](https://sentinelai-api-w592.onrender.com/health) · [OpenAPI documentation](https://sentinelai-api-w592.onrender.com/docs)

All 15 release checks passed against the Vercel frontend and Render API. A second browser journey registered a member, rotated an expired session, updated remediation status and downloaded a report. The API used the restricted Neon PostgreSQL role and Alembic revision `5788fc7a2527`. The desktop connection negotiated TLS 1.3. Chromium reported one expected HTTP 401 when checking for an existing session on the anonymous landing page and zero uncaught page errors. [Full run and individual timings](reports/hosted-qa/observations.json) · [Provider measurements and database privileges](reports/hosted-qa/provider.json)

| Hosted operation | One observed request |
| --- | ---: |
| Database readiness | 266.39 ms |
| Create bundled scan | 177.79 ms |
| Read stored findings | 144.62 ms |
| ML inference | 126.99 ms |
| Seven signed-update scenarios | 493.74 ms |
| PDF report | 276.72 ms |

The first readiness request during rollout took 18.30 seconds. Render later reported 86,962,180 bytes of memory and 0.0459 CPU at 10:53:30 UTC. These are individual observations. The two guest sessions verified cross-project denial, restricted sample selection, CSRF origin rejection and a bounded inference request. [Desktop screenshot](reports/hosted-qa/desktop.png) · [Mobile screenshot](reports/hosted-qa/mobile.png)

## Earlier frontend-only milestone

Tested https://sentinelai-security-platform.vercel.app/ at 18:50 UTC on November 28, 2026. The assessment became interactive and its finding expanded in 3,531 ms in one observation. The JSON took 279 ms to fetch and compare, and the PDF took 507 ms. Both matched the local release files byte for byte. Chromium recorded zero console errors or uncaught page errors. At 390 pixels wide the page fit without horizontal document overflow. These timings describe one client and one run. [Raw evidence](reports/vercel-qa/observations.json) · [Desktop screenshot](reports/vercel-qa/desktop.png) · [Mobile screenshot](reports/vercel-qa/mobile.png)

The Vercel project was published using its CLI on the verified personal Hobby team. The CLI could not connect the GitHub repository for automatic deployments. Source pushes and frontend deployments currently use separate commands. The first GitHub CI run passed the backend and frontend jobs, then failed to resolve the configured Trivy Action tag. The workflow now references its verified release commit.

## Targets and method

The native frontend ran on http://localhost:5173, with the API at http://localhost:8000/api/v1, Swagger at http://localhost:8000/docs and readiness at http://localhost:8000/health. A second Chromium run exercised the built frontend through Nginx on loopback port 18081 against a disposable database. The restricted PostgreSQL regression used a separate temporary cluster. The tests generated member credentials in memory and selected only bundled samples. [Native observations](reports/development-qa/observations.json) · [Nginx observations](reports/release-qa-local/observations.json) · [Route probes](reports/development-qa/route-probes.json)

| Check | Local outcome and scope |
|---|---|
| 1. Frontend and HTTPS | Landing page returned 200 and the demo control was accessible by role. Both local targets used HTTP. Public HTTPS, certificate validity and full WCAG conformance remain unverified. |
| 2. Health | Both /health and /api/v1/health returned 200 with mode bundled-samples. |
| 3. Database | The health query checked the users table. Alembic migrations applied on fresh PostgreSQL. All 12 API tests passed with the restricted database role. Neon connectivity is pending. |
| 4. Authentication and authorization | Playwright registered a generated account and verified session refresh after removing its access cookie. Anonymous project reads returned 401. Reviewer grants and revocation passed API tests. |
| 5. Guest access | Guest enrollment returned 201 and populated its own project. |
| 6. Source scan | A scan of telemetry returned 201 and line-numbered CWE-120 evidence. The browser also scanned telemetry-checked. |
| 7. ML inference | The CPU inference endpoint returned a review classification and a bounded probability for telemetry. Classification quality is documented separately in the model card. |
| 8. Finding storage | A new API read returned the findings from the completed scan. The browser updated remediation status. |
| 9. CVE intelligence | Exact lookup of CVE-2022-37434 returned the bundled attributed snapshot. This check does not establish current upstream feed availability. |
| 10. SBOM | The sample returned a CycloneDX document with components. |
| 11. Secure boot | All seven host-side update scenarios reported their expected outcomes. |
| 12. Reports | Playwright downloaded JSON. The API returned PDF bytes with the expected signature. Integration tests also exercised SARIF and CSV. |
| 13. Responsive design | Desktop at 1440 × 1024 and mobile at 390 × 844 rendered. Mobile navigation worked without horizontal document overflow. |
| 14. Browser console | The final evidence runs recorded the expected anonymous /me 401 on entry, zero unexpected console errors and zero uncaught page errors. |
| 15. API errors | An unlisted sample returned 422. An inaccessible scan returned 404. |
| 16. CORS | A foreign-Origin state change returned 403. The preflight regression verified no access grant for that origin. Browser traffic uses a same-origin API proxy. |
| 17. Rate limiting | Disposable-client tests exercised the identity quota across versioned and compatibility routes and observed 429. A normal guest workflow passed after the proxy correction. |
| 18. Public demo restrictions | The server accepted a catalog identifier and rejected an unlisted identifier. No uploaded program or external target was executed. Actual public configuration remains pending. |
| 19. Data isolation | A second generated guest received 404 when requesting the first guest's scan. Separate regression tests covered project and report isolation. |
| 20. Performance and resources | Client wall times and API-process measurements are below. Hosting utilization, concurrency capacity and cold starts remain unmeasured. |

## Measurements

Single localhost requests measured by Playwright included **7.01 ms** to create a scan, **4.89 ms** to retrieve it, **5.64 ms** for inference, **26.53 ms** for the seven boot scenarios and **10.86 ms** for the PDF. These observations exclude the test runner's intentional pause between requests. They are individual observations on small fixtures.

The API process at the end of the production-route rehearsal had 95,880 KiB RSS, a 127,160 KiB peak RSS and three threads. A separate four-request probe consumed 20 ms of development API process CPU time at 10 ms timer resolution. This excludes the browser, proxy and database processes. [Resource snapshot](reports/release-qa-local/api-process.json)

## Failures and remediation

- The first production rehearsal saw 429 responses for normal dashboard reads after the preceding browser journey. Increased the short Nginx burst allowance from 24 to 48 while preserving its sustained rate and independent application quotas. The same two-stage run then passed.
- Nginx's static-location header configuration overrode inherited headers. Added explicit protective headers there and checked the actual HTML response. Early API rejections now also pass through the security-header and metrics middleware. Identity quota responses include Retry-After.
- Original API routes used /api, /api/docs and /api/health. Added the requested API v1 contract and root documentation and health routes, preserving the existing client endpoints. Both API prefixes share the identity quota.
- The Python suite collected 47 tests, with 45 passed and two optional research tests skipped. Six frontend tests and the production frontend build passed. The FastAPI test client issued an HTTPX deprecation warning.

## Screenshots

![Desktop guest workspace during native local QA](reports/development-qa/desktop.png)

![Mobile guest workspace during native local QA](reports/development-qa/mobile.png)

## Reproduction and hosted follow-up

With development services running, use `frontend/tests/browser.mjs` and `frontend/tests/release-evidence.mjs` from the frontend directory. Supply FRONTEND_URL, API_BASE_URL and QA_EVIDENCE_DIR, plus QA_DEV_SERVER=true for Vite. Set CHROMIUM_PATH if using system Chromium. For the production proxy rehearsal, build the frontend and run `QA_EVIDENCE_DIR=reports/release-qa-local .venv/bin/python scripts/production_smoke.py` from the repository root. Use a separate evidence directory for authorized public URLs. Check TLS, cloud account identities, managed database connectivity, cold starts and provider usage before recording a hosted pass.

## Hosted Docker verification

GitHub Actions built the demo images, started the Compose stack, served the database-backed health endpoint, passed the Chromium journey and passed the configured critical image scan. The separate repository scan identified CVE-2026-68770 in the optional Sentence Transformers 3.4.1 dependency. The research requirements now pin 5.6.0, the scanner’s first listed fixed release. Earlier semantic evaluation measurements refer to the version recorded in the retrieval README. [Docker and source scan jobs](https://github.com/kote028/sentinelAI-Security-platform/actions/runs/46177925983)

All five verification jobs passed on the updated commit add048d, including the source rescan and both Docker profiles. The optional VPS deployment job was skipped. [Complete verification run](https://github.com/kote028/sentinelAI-Security-platform/actions/runs/46178274519)

## Hosted quota and upstream checks

The initial bounded login-validation probe returned HTTP 422 on all eleven requests. The Render profile now shares its ten-per-minute identity budget across proxy peers in the API process. The repeated probe stopped at HTTP 429 with Retry-After of 60 seconds. During busy periods, one visitor can consume this shared demo budget. The hosted intelligence API also fetched a non-bundled CVE and returned NVD, FIRST EPSS and CISA KEV source dates. [API contract and quota observations](reports/hosted-qa/api-contract.json) · [Independent feed check](reports/live-feed-check.json)

The hosted browser journey intermittently timed out waiting for a scan confirmation, and an earlier container run timed out after refreshing a member session. The backend now commits transactions before responding to clients. Browser test failures now record HTTP methods, routes and statuses for diagnosis. No credentials are included.

The final Render revision `7155faa` passed all 15 release checks, the independent Chromium guest/member journey and the bounded quota probe. The separate live feed recheck returned EPSS and KEV dates, while NVD was unavailable and CVSS was null. An earlier production request for the same identifier obtained all three feeds. [Final browser and API run](reports/hosted-qa/final/observations.json) · [Final quota and feed check](reports/hosted-qa/final/api-contract.json)
