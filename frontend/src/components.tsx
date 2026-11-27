import { useState, type ReactNode } from "react";
import {
  Cpu,
  ChevronLeft,
  ChevronRight,
  FileSearch,
  Search,
  TriangleAlert,
} from "lucide-react";
import { levels, type Finding, type Scan, type Sample, date } from "./api";
export function Brand() {
  return (
    <span className="brand">
      <span className="mark">
        <Cpu size={25} />
      </span>
      Sentinel<span>AI</span>
    </span>
  );
}
export function Chip() {
  return (
    <div className="circuit" aria-hidden="true">
      <div className="tracks"></div>
      <div className="chip">
        <Cpu size={44} strokeWidth={1.3} />
      </div>
    </div>
  );
}
export function Panel({
  title,
  action,
  children,
}: {
  title: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      <div className="panel-title">
        <h2>{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}
export function ErrorBox({ error }: { error: unknown }) {
  return error ? (
    <p role="alert" className="error">
      <TriangleAlert size={16} />
      {error instanceof Error ? error.message : String(error)}
    </p>
  ) : null;
}
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty">
      <FileSearch size={23} />
      <p>{children}</p>
    </div>
  );
}
export function FindingTable({
  scans,
  samples,
  onSelect,
}: {
  scans: Scan[];
  samples: Sample[];
  onSelect: (f: Finding, s: Scan) => void;
}) {
  const [search, setSearch] = useState(""),
    [level, setLevel] = useState("all"),
    [sort, setSort] = useState("severity"),
    [page, setPage] = useState(0);
  const rows = scans
    .flatMap((s) => (s.findings || []).map((f) => ({ f, s })))
    .filter(
      ({ f, s }) =>
        (level === "all" || f.severity.toLowerCase() === level) &&
        [f.rule, f.evidence, f.cwe, s.sample_id]
          .join(" ")
          .toLowerCase()
          .includes(search.toLowerCase()),
    );
  if (sort === "severity")
    rows.sort(
      (a, b) =>
        levels.indexOf(a.f.severity.toLowerCase()) -
        levels.indexOf(b.f.severity.toLowerCase()),
    );
  else rows.sort((a, b) => b.s.created_at.localeCompare(a.s.created_at));
  const current = Math.min(page, Math.max(0, Math.ceil(rows.length / 8) - 1));
  return (
    <Panel
      title="Finding register"
      action={<span className="count">{rows.length} findings</span>}
    >
      <div className="filters">
        <label className="search">
          <Search size={16} />
          <input
            aria-label="Search findings"
            value={search}
            onChange={(e) => {
              setPage(0);
              setSearch(e.target.value);
            }}
            placeholder="Search rules, evidence, CWE…"
          />
        </label>
        <select
          aria-label="Severity"
          value={level}
          onChange={(e) => {
            setPage(0);
            setLevel(e.target.value);
          }}
        >
          <option value="all">All severities</option>
          {levels.map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <select
          aria-label="Order findings"
          value={sort}
          onChange={(e) => setSort(e.target.value)}
        >
          <option value="severity">Highest severity</option>
          <option value="recent">Most recent</option>
        </select>
      </div>
      {rows.length ? (
        <>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Finding / artifact</th>
                  <th>Severity</th>
                  <th>Category</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {rows.slice(current * 8, current * 8 + 8).map(({ f, s }) => (
                  <tr key={f.id}>
                    <td>
                      <button
                        className="rowlink"
                        onClick={() => onSelect(f, s)}
                      >
                        {f.rule}
                      </button>
                      <small>
                        {samples.find((x) => x.id === s.sample_id)?.name ??
                          s.sample_id}{" "}
                        · L{f.line}
                      </small>
                    </td>
                    <td>
                      <span className={"tag " + f.severity.toLowerCase()}>
                        {f.severity}
                      </span>
                    </td>
                    <td>{f.cwe || "Unclassified"}</td>
                    <td>{f.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="pager">
            <small>
              Page {current + 1} of {Math.ceil(rows.length / 8)}
            </small>
            <button
              aria-label="Previous page"
              disabled={!current}
              onClick={() => setPage(current - 1)}
            >
              <ChevronLeft size={15} />
            </button>
            <button
              aria-label="Next page"
              disabled={(current + 1) * 8 >= rows.length}
              onClick={() => setPage(current + 1)}
            >
              <ChevronRight size={15} />
            </button>
          </div>
        </>
      ) : (
        <Empty>
          {search || level !== "all"
            ? "No findings match your filters."
            : "Completed scans and their findings appear here."}
        </Empty>
      )}
    </Panel>
  );
}
export function ScanList({
  scans,
  onOpen,
}: {
  scans: Scan[];
  onOpen: (s: Scan) => void;
}) {
  return scans.length ? (
    <div className="stack">
      {scans.map((s) => (
        <button key={s.id} className="scanitem" onClick={() => onOpen(s)}>
          <FileSearch size={19} />
          <span>
            <strong>{s.sample_id}</strong>
            <small>{date(s.created_at)}</small>
          </span>
          <span className="count">{s.findings?.length ?? 0} findings</span>
        </button>
      ))}
    </div>
  ) : (
    <Empty>Run a bundled sample to collect evidence.</Empty>
  );
}
