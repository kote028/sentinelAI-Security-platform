// Bounded acceptance checks for one explicitly selected release and its fixture catalog.
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { setTimeout as pause } from "node:timers/promises";
import { chromium, request } from "playwright";

const frontend = new URL(process.env.FRONTEND_URL);
const api = new URL(process.env.API_BASE_URL);
const out = process.env.QA_EVIDENCE_DIR;
if (!out) throw new Error("Set QA_EVIDENCE_DIR to a dedicated run directory");
await mkdir(out, { recursive: true });
const run = {
  started: new Date().toISOString(),
  frontend: frontend.href,
  api: api.href,
  checks: [],
  timings: [],
  console: [],
  pageErrors: [],
};
const origins = new Set([frontend.origin, api.origin]);
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || undefined,
});
const clients = [];
async function client() {
  const context = await request.newContext({ timeout: 12000, maxRedirects: 0 });
  clients.push(context);
  return context;
}
async function call(context, method, path, status, options = {}) {
  await pause(320);
  const url = new URL(api.pathname.replace(/\/$/, "") + "/" + path, api.origin);
  const start = performance.now();
  const res = await context.fetch(url.href, { method, ...options });
  run.timings.push({
    operation: method + " " + path.replace(/[a-f\d-]{36}/gi, "{id}"),
    ms: +(performance.now() - start).toFixed(2),
    status: res.status(),
  });
  assert.equal(res.status(), status);
  return res;
}
async function check(name, func) {
  try {
    await func();
    run.checks.push({ name, status: "passed" });
  } catch (e) {
    run.checks.push({
      name,
      status: "failed",
      reason: String(e.message).split("\n").slice(0, 4).join(" ").slice(0, 300),
    });
  }
}
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1024 },
  });
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    return origins.has(url.origin) || ["data:", "blob:"].includes(url.protocol)
      ? route.continue()
      : route.abort();
  });
  page.on("console", (msg) => {
    if (msg.type() === "error")
      run.console.push({
        path: new URL(msg.location().url || frontend.href).pathname,
        message: msg
          .text()
          .replace(/https?:\/\/[^ ]+/g, "[url]")
          .slice(0, 200),
      });
  });
  page.on("pageerror", (err) => run.pageErrors.push(err.name));
  await check("Landing and protective response headers", async () => {
    const res = await page.goto(frontend.href);
    assert.equal(res.status(), 200);
    await page.getByRole("button", { name: "Open demo workspace" }).waitFor();
    assert.equal(res.headers()["x-content-type-options"], "nosniff");
    run.cspPresent = Boolean(res.headers()["content-security-policy"]);
    if (process.env.QA_DEV_SERVER !== "true") assert.ok(run.cspPresent);
    run.transport = new URL(page.url()).protocol;
    if (frontend.protocol === "https:") {
      const details = await res.securityDetails();
      assert.ok(details?.protocol.startsWith("TLS"));
      run.frontendTLS = details.protocol;
    }
  });
  await check("Guest workflow and responsive layout", async () => {
    await page.getByRole("button", { name: "Open demo workspace" }).click();
    await page
      .getByRole("button", { name: "Unbounded string copy" })
      .first()
      .waitFor();
    await page.screenshot({ path: join(out, "desktop.png") });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByLabel("Open navigation").click();
    await page.getByRole("link", { name: "Overview", exact: true }).click();
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    await page.screenshot({ path: join(out, "mobile.png") });
  });
  const a = await client(),
    b = await client();
  let project, scan;
  await check("Readiness and database schema", async () =>
    assert.equal(
      (await (await call(a, "GET", "health", 200)).json()).status,
      "ok",
    ),
  );
  await check("Unauthenticated denial", async () => {
    await call(a, "GET", "projects", 401);
  });
  await check("Guest project", async () => {
    await call(a, "POST", "guest", 201);
    const cookies = (await a.storageState()).cookies;
    const session = cookies.find((cookie) => cookie.name === "session");
    assert.ok(session?.httpOnly);
    assert.equal(session.sameSite, "Strict");
    assert.equal(session.path, "/api");
    assert.equal(session.domain, api.hostname);
    if (api.protocol === "https:") assert.ok(session.secure);
    assert.ok(!cookies.some((cookie) => cookie.name === "refresh"));
    project = (await (await call(a, "GET", "projects", 200)).json())[0].id;
  });
  await check("Bundled scan and stored evidence", async () => {
    scan = await (
      await call(a, "POST", `projects/${project}/scans`, 201, {
        data: { sample_id: "telemetry" },
      })
    ).json();
    const saved = await (
      await call(a, "GET", `projects/${project}/scans/${scan.id}`, 200)
    ).json();
    assert.deepEqual(saved.findings, scan.findings);
    assert.ok(saved.findings.some((f) => f.cwe === "CWE-120" && f.line > 0));
  });
  await check("ML inference", async () => {
    const p = await (
      await call(a, "POST", "inference", 200, {
        data: { sample_id: "telemetry" },
      })
    ).json();
    assert.ok(
      ["review", "no_signal"].includes(p.label) &&
        p.probability >= 0 &&
        p.probability <= 1,
    );
  });
  await check("Exact CVE demonstration", async () =>
    assert.equal(
      (await (await call(a, "GET", "intel/CVE-2022-37434", 200)).json()).id,
      "CVE-2022-37434",
    ),
  );
  await check("CycloneDX inventory", async () => {
    const bom = await (
      await call(a, "GET", `projects/${project}/lab/sbom`, 200)
    ).json();
    assert.equal(bom.bomFormat, "CycloneDX");
    assert.ok(bom.components.length);
  });
  await check("Signed-update scenarios", async () => {
    const boot = await (
      await call(a, "GET", `projects/${project}/lab/boot`, 200)
    ).json();
    assert.equal(boot.results.length, 7);
    assert.ok(boot.results.every((r) => r.passed));
  });
  await check("PDF report", async () =>
    assert.equal(
      (
        await (
          await call(
            a,
            "GET",
            `projects/${project}/scans/${scan.id}/report/pdf`,
            200,
          )
        ).body()
      )
        .subarray(0, 4)
        .toString(),
      "%PDF",
    ),
  );
  await check("Invalid sample rejection", async () => {
    await call(a, "POST", `projects/${project}/scans`, 422, {
      data: { sample_id: "unlisted-example" },
    });
  });
  await check("CORS policy", async () => {
    const r = await call(a, "POST", "guest", 403, {
      headers: { Origin: "https://unrelated.invalid" },
    });
    assert.equal(r.headers()["access-control-allow-origin"], undefined);
  });
  await check("Isolation between two test guests", async () => {
    await call(b, "POST", "guest", 201);
    await call(b, "GET", `projects/${project}/scans/${scan.id}`, 404);
  });
  await check("Browser errors", async () => {
    const unexpected = run.console.filter(
      (e) => !(e.path.endsWith("/me") && e.message.includes("401")),
    );
    assert.deepEqual(unexpected, []);
    assert.deepEqual(run.pageErrors, []);
  });
} finally {
  await Promise.all(clients.map((c) => c.dispose()));
  await browser.close();
  run.finished = new Date().toISOString();
  await writeFile(
    join(out, "observations.json"),
    JSON.stringify(run, null, 2) + "\n",
  );
}
if (run.checks.some((c) => c.status === "failed")) process.exitCode = 1;
