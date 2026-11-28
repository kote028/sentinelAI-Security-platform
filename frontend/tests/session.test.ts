// @vitest-environment jsdom
import { it, expect, vi, afterEach } from "vitest";
import { api } from "../src/api";
afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});
const reply = (status: number, body: unknown) =>
  Response.json(body, { status });
it("rotates an expired member session once across concurrent calls", async () => {
  let complete!: () => void;
  const waiting = new Promise<void>((resolve) => {
    complete = resolve;
  });
  let current = false;
  const fetcher = vi.fn(async (path: string) => {
    if (path === "/api/v1/me") return reply(200, { role: "member" });
    if (path === "/api/v1/refresh") {
      await waiting;
      current = true;
      return reply(200, { role: "member" });
    }
    return current
      ? reply(200, ["result"])
      : reply(401, { detail: "Session expired" });
  });
  vi.stubGlobal("fetch", fetcher);
  await api("/me");
  const entries = Promise.all([api("/samples"), api("/projects")]);
  await vi.waitFor(() =>
    expect(
      fetcher.mock.calls.filter(([path]) => path === "/api/v1/refresh"),
    ).toHaveLength(1),
  );
  complete();
  expect(await entries).toEqual([["result"], ["result"]]);
  expect(
    fetcher.mock.calls.filter(([path]) => path === "/api/v1/refresh"),
  ).toHaveLength(1);
});
it("keeps guest expiration and failed sign-in separate from refresh", async () => {
  const fetcher = vi.fn(async (path: string) =>
    path === "/api/v1/guest"
      ? reply(201, { role: "guest" })
      : reply(401, { detail: "Unauthorized" }),
  );
  vi.stubGlobal("fetch", fetcher);
  await api("/guest", "POST", {});
  await expect(api("/samples")).rejects.toThrow("Unauthorized");
  await expect(api("/login", "POST", {})).rejects.toThrow("Unauthorized");
  expect(fetcher.mock.calls.some(([path]) => path === "/api/v1/refresh")).toBe(
    false,
  );
});
