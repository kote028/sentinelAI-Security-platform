import {
  Activity,
  Crosshair,
  Layers,
  ScanLine,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Cell,
} from "recharts";
import { Chip, FindingTable, Panel, Empty } from "./components";
import { distribution, type Finding, type Scan, type Sample } from "./api";
const palette = ["#ff777d", "#ffa25e", "#e7ce71", "#65b9ff", "#929fc3"];
export function Overview({
  scans,
  samples,
  onSelect,
  onRun,
}: {
  scans: Scan[];
  samples: Sample[];
  onSelect: (f: Finding, s: Scan) => void;
  onRun: () => void;
}) {
  const findings = scans.flatMap((s) => s.findings || []),
    buckets = distribution(findings);
  const stats = [
    { name: "Total scans", value: scans.length, Icon: ScanLine },
    { name: "Total findings", value: findings.length, Icon: Layers },
    {
      name: "High & critical",
      value: buckets[0].count + buckets[1].count,
      Icon: ShieldAlert,
    },
    {
      name: "Resolved",
      value: findings.filter((f) => f.status === "resolved").length,
      Icon: ShieldCheck,
    },
  ];
  const grouped: Record<string, number> = {};
  for (const f of findings)
    grouped[f.cwe || "Unclassified"] =
      (grouped[f.cwe || "Unclassified"] || 0) + 1;
  return (
    <>
      <div className="hero">
        <div className="hero-content">
          <span className="kicker">
            <Crosshair size={15} /> Firmware assurance
          </span>
          <h1>Security overview</h1>
          <p>
            Inspect firmware findings, trace their evidence, and track
            remediation across scans.
          </p>
          <button className="primary" onClick={onRun}>
            <ScanLine size={17} />
            Open scanner
          </button>
        </div>
        <Chip />
      </div>
      <div className="stats">
        {stats.map(({ name, value, Icon }) => (
          <div className="stat" key={name}>
            <div>
              <span>{name}</span>
              <Icon size={18} />
            </div>
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      <div className="twocol">
        <Panel title="Severity distribution" action={<Activity size={17} />}>
          <div className="sub">Findings across project scans</div>
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%" minWidth={0}>
              <BarChart
                data={buckets}
                margin={{ top: 14, right: 12, left: -24, bottom: 0 }}
              >
                <CartesianGrid
                  vertical={false}
                  stroke="var(--edge)"
                  strokeDasharray="3 4"
                />
                <XAxis
                  dataKey="level"
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "var(--muted)", fontSize: 12 }}
                />
                <YAxis
                  allowDecimals={false}
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "var(--muted)", fontSize: 11 }}
                />
                <Tooltip
                  contentStyle={{
                    background: "var(--surface)",
                    borderColor: "var(--edge)",
                  }}
                  cursor={{ fill: "#7085a81b" }}
                />
                <Bar
                  dataKey="count"
                  name="Findings"
                  maxBarSize={42}
                  radius={[5, 5, 0, 0]}
                  isAnimationActive={false}
                >
                  {buckets.map((b, i) => (
                    <Cell key={b.level} fill={palette[i]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>
        <Panel
          title="Weakness categories"
          action={<span className="count">CWE</span>}
        >
          <div className="sub">Evidence grouped by classification</div>
          {findings.length ? (
            <div className="categories">
              {Object.entries(grouped)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 5)
                .map(([name, n]) => (
                  <div key={name}>
                    <div>
                      <span>{name}</span>
                      <b>{n}</b>
                    </div>
                    <div className="track">
                      <i style={{ width: (100 * n) / findings.length + "%" }} />
                    </div>
                  </div>
                ))}
            </div>
          ) : (
            <Empty>Scan findings populate this distribution.</Empty>
          )}
        </Panel>
      </div>
      <FindingTable scans={scans} samples={samples} onSelect={onSelect} />
    </>
  );
}
