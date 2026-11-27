// @vitest-environment jsdom
import { describe, it, expect, vi, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { FindingTable } from "../src/components";
import { distribution, type Finding, type Scan } from "../src/api";
const finding: Finding = {
  id: "f",
  rule: "Variable format string",
  evidence: "printf(label)",
  severity: "medium",
  cwe: "CWE-134",
  status: "open",
  origin: "rules",
  line: 4,
  remediation: "Use a fixed format string",
};
const scan: Scan = {
  id: "a",
  sample_id: "telemetry",
  created_at: "2024-03-01T16:00:00Z",
  duration_ms: 5,
  findings: [finding],
};
afterEach(cleanup);
describe("evidence triage", () => {
  it("counts only the observations in the selected scans", () => {
    expect(distribution([finding]).map((x) => x.count)).toEqual([
      0, 0, 1, 0, 0,
    ]);
  });
  it("opens the correct evidence and filters by severity", () => {
    const open = vi.fn();
    render(<FindingTable scans={[scan]} samples={[]} onSelect={open} />);
    fireEvent.click(screen.getByRole("button", { name: finding.rule }));
    expect(open).toHaveBeenCalledWith(finding, scan);
    fireEvent.change(screen.getByLabelText("Severity"), {
      target: { value: "critical" },
    });
    expect(screen.getByText("No findings match your filters.")).toBeTruthy();
  });
  it("renders an empty workspace without fabricated findings", () => {
    render(<FindingTable scans={[]} samples={[]} onSelect={() => {}} />);
    expect(screen.getByText("0 findings")).toBeTruthy();
  });
});
