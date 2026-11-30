import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { chromium } from "playwright";

const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || undefined,
});
const failures = [];
function capture(page) {
  page.on("response", response => {
    if (response.status() >= 400) {
      const path = new URL(response.url()).pathname.replace(/[0-9a-f-]{36}/gi, "{id}");
      failures.push({ method: response.request().method(), path, status: response.status() });
    }
  });
}
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1024 },
    deviceScaleFactor: 1,
  });
  capture(page);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(process.env.FRONTEND_URL || "http://127.0.0.1:5173");
  await page.getByRole("button", { name: "Open demo workspace" }).click();
  await page.getByRole("heading", { name: "Security overview" }).waitFor();
  await page
    .getByRole("button", { name: "Unbounded string copy" })
    .first()
    .waitFor();
  if (process.env.SCREENSHOT_PATH)
    await page.screenshot({
      path: process.env.SCREENSHOT_PATH,
      fullPage: true,
    });
  await page
    .getByRole("button", { name: "Unbounded string copy" })
    .first()
    .click();
  await page.locator(".monaco-editor").waitFor();
  const changed = page.waitForResponse(
    (r) => r.request().method() === "PATCH" && r.status() === 200,
  );
  await page.getByLabel("Remediation status").selectOption("resolved");
  await changed;
  await page.getByRole("link", { name: "Reports", exact: true }).click();
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("link", { name: "JSON", exact: true }).first().click(),
  ]);
  assert.equal(await download.failure(), null);
  await page.getByRole("link", { name: "Secure boot", exact: true }).click();
  await page.getByRole("button", { name: "Run simulation" }).click();
  await page.locator(".scenarios summary").first().click();
  await page.getByText("Decision", { exact: true }).first().waitFor();
  await page.getByRole("link", { name: "Source scanner", exact: true }).click();
  await page.getByLabel("Source sample").selectOption("telemetry-checked");
  await page.getByRole("button", { name: "Run scan", exact: true }).click();
  await page.getByText("Scan complete.", { exact: false }).waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByLabel("Open navigation").click();
  await page.getByRole("link", { name: "Overview", exact: true }).click();
  await page.getByRole("heading", { name: "Security overview" }).waitFor();
  assert.equal(
    await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth,
    ),
    false,
  );
  const member = await browser.newPage();
  capture(member);
  member.on("pageerror", (e) => errors.push(e.message));
  await member.goto(process.env.FRONTEND_URL || "http://127.0.0.1:5173");
  await member.getByRole("button", { name: "Create an account" }).click();
  await member.getByLabel("Username").fill("ui-" + randomUUID());
  await member.getByLabel("Password").fill(randomUUID());
  await member.getByRole("button", { name: "Register" }).click();
  await member.getByRole("heading", { name: "Your projects" }).waitFor();
  await member.context().clearCookies({ name: "session" });
  const rotated = member.waitForResponse(
    (r) => r.url().endsWith("/api/v1/refresh") && r.status() === 200,
  );
  await member.reload();
  await rotated;
  await member.getByRole("heading", { name: "Your projects" }).waitFor();
  assert.deepEqual(errors, []);
  console.log(
    "PASS guest scan, evidence inspection, remediation, report download, boot scenarios, second scan, mobile navigation and expired member session rotation.",
  );
} catch (error) {
  console.error("HTTP diagnostics", JSON.stringify(failures));
  throw error;
} finally {
  await browser.close();
}
