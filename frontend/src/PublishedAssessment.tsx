import { useQuery } from "@tanstack/react-query";
import { Cpu } from "lucide-react";
import { Brand, Chip, ErrorBox } from "./components";
import type { Finding } from "./api";

interface Assessment {
  filename: string;
  sha256: string;
  findings: Finding[];
  created_at: string;
}
const repository = "https://github.com/kote028/sentinelAI-Security-platform";
export default function PublishedAssessment() {
  const report = useQuery({
    queryKey: ["published-assessment"],
    queryFn: async (): Promise<Assessment> => {
      const response = await fetch("/assessments/telemetry.json");
      if (!response.ok)
        throw new Error("Unable to read the published assessment.");
      return response.json();
    },
  });
  return (
    <main className="welcome">
      <div className="welcome-top">
        <Brand />
        <a href={repository}>Source repository</a>
      </div>
      <div className="welcome-box">
        <section className="welcome-intro">
          <span className="kicker">
            <Cpu size={18} />
            Embedded firmware security
          </span>
          <h1>
            Firmware security <em>workbench</em>
          </h1>
          <p>
            Inspect a recorded scan of the bundled telemetry firmware. Account
            access and new scans are pending backend deployment.
          </p>
          <Chip />
        </section>
        <section className="auth">
          <h2>Sample assessment</h2>
          <ErrorBox error={report.error} />
          {report.isPending && <p role="status">Loading assessment…</p>}
          {report.data && (
            <>
              <p>
                {report.data.filename} · {report.data.findings.length} suspected
                findings · {report.data.created_at.slice(0, 10)}
              </p>
              {report.data.findings.map((f) => (
                <details className="modeldetails" key={f.id}>
                  <summary>{f.rule}</summary>
                  <p>
                    {f.cwe} · {f.severity} · line {f.line}
                  </p>
                  <pre>{f.evidence}</pre>
                  <p>{f.remediation}</p>
                </details>
              ))}
              <p>
                <a href="/assessments/telemetry.pdf" download>
                  Download assessment (PDF)
                </a>
              </p>
              <a href={repository + "/blob/main/LIVE_TEST_REPORT.md"}>
                Read verification results
              </a>
            </>
          )}
        </section>
      </div>
    </main>
  );
}
