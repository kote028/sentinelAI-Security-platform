export interface Project {
  can_manage?: boolean;
  id: string;
  name: string;
}
export interface User {
  username: string;
  role: string;
}
export interface Sample {
  id: string;
  name: string;
  source: string;
}
export interface Finding {
  assignee_id?: string | null;
  id: string;
  rule: string;
  severity: string;
  line: number;
  evidence: string;
  remediation: string;
  cwe: string;
  status: string;
  origin: string;
}
export interface Scan {
  id: string;
  sample_id: string;
  created_at: string;
  duration_ms: number;
  prediction?: {
    model: string;
    label: string;
    probability: number;
    threshold: number;
    scope: string;
  };
  tools?: Record<string, string>;
  findings: Finding[];
}
// The hint only enables a refresh attempt. The server authenticates both cookies.
const memberHint = "sentinel-member-session";
const identityPaths = new Set([
  "/guest",
  "/register",
  "/login",
  "/logout",
  "/refresh",
]);
let generation = 0;
let refreshFlight: Promise<boolean> | undefined;

function refreshSession(): Promise<boolean> {
  if (!refreshFlight) {
    refreshFlight = fetch("/api/v1/refresh", {
      method: "POST",
      credentials: "same-origin",
    })
      .then((response) => {
        if (response.ok) generation += 1;
        if (response.status === 401) localStorage.removeItem(memberHint);
        return response.ok;
      })
      .finally(() => {
        refreshFlight = undefined;
      });
  }
  return refreshFlight;
}

export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const startGeneration = generation;
  const send = () =>
    fetch("/api/v1" + path, {
      method,
      credentials: "same-origin",
      headers: method === "GET" ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  let response = await send();
  if (
    response.status === 401 &&
    !identityPaths.has(path) &&
    localStorage.getItem(memberHint) === "member" &&
    (generation !== startGeneration || (await refreshSession()))
  ) {
    response = await send();
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : "Request failed (" + response.status + ")",
    );
  }
  const result = response.status === 204 ? undefined : await response.json();
  if (path === "/me" || identityPaths.has(path)) {
    if (result?.role === "member") localStorage.setItem(memberHint, "member");
    else localStorage.removeItem(memberHint);
  }
  return result as T;
}
export const levels = ["critical", "high", "medium", "low", "info"];
export function distribution(findings: Finding[]) {
  return levels.map((level) => ({
    level,
    count: findings.filter((f) => f.severity.toLowerCase() === level).length,
  }));
}
export function date(value: string) {
  return new Date(
    value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value) ? value : value + "Z",
  ).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
