import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Binary,
  BookOpen,
  Boxes,
  ChartNoAxesColumn,
  FlaskConical,
  KeyRound,
  Play,
  Search,
  Send,
} from "lucide-react";
import { api } from "./api";
import { Empty, ErrorBox, Panel } from "./components";

type Value =
  string | boolean | number | null | Value[] | { [key: string]: Value };
function human(key: string) {
  return key.replace(/[_-]/g, " ");
}
export function Evidence({ value }: { value: Value }) {
  if (value === null) return <span className="sub">Unknown</span>;
  if (Array.isArray(value))
    return value.length ? (
      <ul className="evidence-list">
        {value.map((entry, i) => (
          <li key={i}>
            <Evidence value={entry} />
          </li>
        ))}
      </ul>
    ) : (
      <span className="sub">None recorded</span>
    );
  if (typeof value === "object")
    return (
      <dl className="evidence">
        {Object.entries(value).map(([k, v]) => (
          <div key={k}>
            <dt>{human(k)}</dt>
            <dd>
              <Evidence value={v} />
            </dd>
          </div>
        ))}
      </dl>
    );
  if (typeof value === "string" && value.startsWith("https://"))
    return (
      <a href={value} rel="noreferrer" target="_blank">
        {new URL(value).hostname}
      </a>
    );
  return (
    <span>{typeof value === "boolean" ? (value ? "Yes" : "No") : value}</span>
  );
}
function records(value: Value): value is { [key: string]: Value } {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function BootTrace({ value }: { value: Value }) {
  if (!records(value) || !Array.isArray(value.results))
    return <Evidence value={value} />;
  return (
    <>
      <p className="sub">{String(value.mode)}</p>
      <div className="scenarios">
        {value.results.filter(records).map((row) => (
          <details key={String(row.scenario)}>
            <summary>
              <strong>{human(String(row.scenario))}</strong>
              <span className={"tag " + (row.passed ? "low" : "critical")}>
                {row.passed ? "Check passed" : "Check failed"}
              </span>
            </summary>
            <dl className="evidence">
              <div>
                <dt>Decision</dt>
                <dd>{String(row.decision)}</dd>
              </div>
              <div>
                <dt>Active slot</dt>
                <dd>{String(row.active_slot)}</dd>
              </div>
            </dl>
            <ol className="timeline">
              {Array.isArray(row.log) &&
                row.log.map((step, i) => <li key={i}>{String(step)}</li>)}
            </ol>
          </details>
        ))}
      </div>
    </>
  );
}
function ExternalRecall({
  result,
  name,
}: {
  result: Value | undefined;
  name: string;
}) {
  if (
    !result ||
    !records(result) ||
    !result.metrics ||
    !records(result.metrics)
  )
    return null;
  const matrix = result.metrics.confusion_matrix;
  if (!Array.isArray(matrix) || !Array.isArray(matrix[1])) return null;
  const [missed, detected] = matrix[1];
  if (typeof missed !== "number" || typeof detected !== "number") return null;
  return (
    <p>
      <strong>{name}</strong> detected{" "}
      <strong>
        {detected} / {detected + missed}
      </strong>{" "}
      labeled positive functions.
    </p>
  );
}
const modelNames: Record<string, string> = {
  tfidf_logistic: "TF-IDF + logistic regression",
  xgboost: "XGBoost",
  codebert: "CodeBERT",
};
export function ModelResults({ value }: { value: Value }) {
  if (!records(value) || !value.models || !records(value.models))
    return <Evidence value={value} />;
  const metrics = [
    ["precision", "Precision"],
    ["recall", "Recall"],
    ["macro_f1", "Macro F1"],
    ["median_inference_ms", "Single-function median (ms)"],
    ["batch_inference_ms_per_function", "Batched time per function (ms)"],
  ];
  return (
    <>
      {value.external_juliet && (
        <section className="external-study">
          <h3>External recall on NIST Juliet</h3>
          <ExternalRecall
            name="TF-IDF baseline"
            result={value.external_juliet}
          />
          <ExternalRecall name="CodeBERT" result={value.external_codebert} />
        </section>
      )}
      <h3 className="comparison-title">Held-out training-corpus comparison</h3>
      <p>{String(value.scope)}</p>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Model</th>
              {metrics.map(([key, label]) => (
                <th key={key}>{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(value.models).map(
              ([name, model]) =>
                records(model) && (
                  <tr key={name}>
                    <td>{modelNames[name] ?? human(name)}</td>
                    {metrics.map(([key]) => (
                      <td key={key}>
                        {typeof model[key] === "number"
                          ? model[key].toFixed(3)
                          : "—"}
                      </td>
                    ))}
                  </tr>
                ),
            )}
          </tbody>
        </table>
      </div>
      <details className="modeldetails">
        <summary>Evaluation data and reproducibility</summary>
        <Evidence value={value} />
      </details>
    </>
  );
}
const configs = {
  binary: {
    title: "Firmware binary analyzer",
    text: "Inspect the headers, sections, and strings of a bundled object file.",
    Icon: Binary,
  },
  sbom: {
    title: "SBOM explorer",
    text: "Inspect version and license evidence from the bundled release manifest.",
    Icon: Boxes,
  },
  parser: {
    title: "Parser laboratory",
    text: "Review recorded input-validation checks for the bundled parser.",
    Icon: FlaskConical,
  },
  boot: {
    title: "Secure boot laboratory",
    text: "Run the software simulation to inspect signature checks and update decisions.",
    Icon: KeyRound,
  },
  model: {
    title: "Model evaluation",
    text: "Inspect measured performance and the evaluation scope of the review model.",
    Icon: ChartNoAxesColumn,
  },
};
export type Lab = keyof typeof configs;
export function Research({ lab, project }: { lab: Lab; project: string }) {
  const { title, text, Icon } = configs[lab];
  const [filter, setFilter] = useState("");
  const result = useQuery({
    queryKey: ["lab", project, lab],
    queryFn: () =>
      api<Value>(
        lab === "model" ? "/model" : "/projects/" + project + "/lab/" + lab,
      ),
    enabled: lab !== "boot",
    retry: false,
  });
  const data = result.data;
  const bom =
    lab === "sbom" && data && typeof data === "object" && !Array.isArray(data)
      ? (data as { [key: string]: Value })
      : undefined;
  const items = bom && Array.isArray(bom.components) ? bom.components : [];
  return (
    <>
      <div className="pagehead">
        <span className="kicker">
          <Icon size={16} />
          Research workbench
        </span>
        <h1>{title}</h1>
        <p>{text}</p>
      </div>
      <Panel
        title={
          lab === "boot" ? "Boot verification scenarios" : "Recorded evidence"
        }
        action={
          lab === "boot" ? (
            <button
              className="primary"
              disabled={result.isFetching}
              onClick={() => result.refetch()}
            >
              <Play size={16} />
              Run simulation
            </button>
          ) : null
        }
      >
        <ErrorBox error={result.error} />
        {result.isFetching ? (
          <p role="status">Loading evidence…</p>
        ) : data !== undefined ? (
          bom ? (
            <>
              <div className="filters">
                <label className="search">
                  <Search size={15} />
                  <input
                    placeholder="Search components"
                    aria-label="Search components"
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                  />
                </label>
                <a
                  href={"/api/v1/projects/" + project + "/lab/sbom"}
                  download="sbom.json"
                  className="button"
                >
                  Download JSON
                </a>
              </div>
              <p className="sub">
                {String(bom.bomFormat)} {String(bom.specVersion)} · Bundled
                manifest
              </p>
              <Evidence
                value={items.filter((v) =>
                  JSON.stringify(v)
                    .toLowerCase()
                    .includes(filter.toLowerCase()),
                )}
              />
            </>
          ) : lab === "boot" ? (
            <BootTrace value={data} />
          ) : lab === "model" ? (
            <ModelResults value={data} />
          ) : (
            <Evidence value={data} />
          )
        ) : !result.error ? (
          <Empty>Run the simulation to collect boot decisions and logs.</Empty>
        ) : null}
      </Panel>
    </>
  );
}
export function Intelligence() {
  const [id, setId] = useState("CVE-2022-37434");
  const result = useMutation({
    mutationFn: (value: string) =>
      api<Value>("/intel/" + encodeURIComponent(value)),
  });
  return (
    <>
      <div className="pagehead">
        <span className="kicker">
          <Search size={16} />
          Intelligence
        </span>
        <h1>Vulnerability intelligence</h1>
        <p>
          Look up an exact CVE identifier and inspect the available source
          evidence.
        </p>
      </div>
      <Panel title="CVE lookup">
        <form
          className="inlineform"
          onSubmit={(e) => {
            e.preventDefault();
            result.mutate(id.trim().toUpperCase());
          }}
        >
          <input
            required
            aria-label="CVE identifier"
            pattern="[Cc][Vv][Ee]-[0-9]{4}-[0-9]{4,}"
            value={id}
            onChange={(e) => setId(e.target.value)}
          />
          <button className="primary" disabled={result.isPending}>
            <Search size={16} />
            Search
          </button>
        </form>
        <ErrorBox error={result.error} />
        {result.isPending ? (
          <p role="status">Retrieving intelligence…</p>
        ) : result.data ? (
          <Evidence value={result.data} />
        ) : null}
      </Panel>
    </>
  );
}
export function Assistant() {
  const [q, setQ] = useState("");
  const conversation = useQuery({
    queryKey: ["assistant-history"],
    queryFn: () =>
      api<
        {
          q: string;
          answer: string;
          citations: { title: string; url: string }[];
        }[]
      >("/assistant/history"),
  });
  const history = conversation.data ?? [];
  const ask = useMutation({
    mutationFn: (question: string) =>
      api<{ answer: string; citations: { title: string; url: string }[] }>(
        "/assistant",
        "POST",
        { question },
      ),
    onSuccess: () => {
      conversation.refetch();
      setQ("");
    },
  });
  return (
    <>
      <div className="pagehead">
        <span className="kicker">
          <BookOpen size={16} />
          Security guidance
        </span>
        <h1>Evidence assistant</h1>
        <p>
          Ask about secure coding, boot verification, and remediation. Follow
          citations to inspect the underlying guidance.
        </p>
      </div>
      <Panel title="Conversation">
        <ErrorBox error={conversation.error} />
        {history.map(({ q: query, answer, citations }, i) => (
          <article key={i} className="conversation">
            <h3>{query}</h3>
            <p>{answer}</p>
            {citations.map((c) => (
              <a href={c.url} key={c.url} target="_blank" rel="noreferrer">
                {c.title}
              </a>
            ))}
          </article>
        ))}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (q.trim()) ask.mutate(q.trim());
          }}
        >
          <label htmlFor="ask">Security question</label>
          <textarea
            id="ask"
            value={q}
            maxLength={1000}
            required
            onChange={(e) => setQ(e.target.value)}
            placeholder="How does anti-rollback protection work?"
          />
          <button className="primary" disabled={ask.isPending}>
            <Send size={15} />
            Ask assistant
          </button>
        </form>
        <ErrorBox error={ask.error} />
      </Panel>
    </>
  );
}
