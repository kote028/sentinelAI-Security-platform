export interface Project {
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
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const response = await fetch("/api" + path, {
    method,
    credentials: "same-origin",
    headers: method === "GET" ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : "Request failed (" + response.status + ")",
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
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
