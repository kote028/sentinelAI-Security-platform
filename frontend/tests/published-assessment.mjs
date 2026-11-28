import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { chromium } from "playwright";

const target = new URL(process.env.FRONTEND_URL);
assert.equal(target.protocol, "https:");
const out = process.env.QA_EVIDENCE_DIR;
assert.ok(out);
await mkdir(out, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || undefined,
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1024 },
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (e) => {
    if (e.type() === "error") errors.push(e.text());
  });
  const start = performance.now();
  const response = await page.goto(target.href, {
    waitUntil: "domcontentloaded",
  });
  assert.equal(new URL(page.url()).origin, target.origin);
  assert.equal(response.status(), 200);
  assert.equal(response.headers()["x-content-type-options"], "nosniff");
  assert.ok(response.headers()["content-security-policy"]);
  const tls = await response.securityDetails();
  assert.ok(tls?.protocol.startsWith("TLS"));
  await page.getByRole("heading", { name: "Sample assessment" }).waitFor();
  await page.getByText("Unbounded string copy", { exact: true }).click();
  await page.getByText("CWE-120 · high · line 7", { exact: true }).waitFor();
  const readyMs = performance.now() - start;
  const assets = {};
  for (const name of ["telemetry.json", "telemetry.pdf"]) {
    const t = performance.now();
    const res = await page.request.get(
      new URL("/assessments/" + name, target).href,
    );
    const bytes = await res.body();
    assert.equal(res.status(), 200);
    assert.deepEqual(bytes, await readFile("public/assessments/" + name));
    assets[name] = {
      ms: +(performance.now() - t).toFixed(2),
      bytes: bytes.length,
      sha256: createHash("sha256").update(bytes).digest("hex"),
    };
  }
  await page.screenshot({ path: out + "/desktop.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.screenshot({ path: out + "/mobile.png", fullPage: true });
  assert.deepEqual(errors, []);
  const result = {
    utc: new Date().toISOString(),
    url: page.url(),
    scope: "Anonymous HTTPS frontend with published assessment",
    status: response.status(),
    tls: tls.protocol,
    readyMs: +readyMs.toFixed(2),
    assets,
    consoleErrors: errors,
    mobileOverflow: false,
  };
  await writeFile(
    out + "/observations.json",
    JSON.stringify(result, null, 2) + "\n",
  );
  console.log(JSON.stringify(result));
} finally {
  await browser.close();
}
