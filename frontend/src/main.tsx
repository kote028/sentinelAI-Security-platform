import PublishedAssessment from "./PublishedAssessment";
import { lazy, Suspense, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  NavLink,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";
import {
  BookOpen,
  Boxes,
  Binary,
  ChartColumn,
  ChevronDown,
  Code2,
  Cpu,
  Download,
  FileText,
  FlaskConical,
  Folder,
  Grid2X2,
  KeyRound,
  LogOut,
  Menu,
  Moon,
  Play,
  Plus,
  ScanLine,
  Search,
  Settings,
  ShieldCheck,
  Sun,
  UserRound,
  X,
} from "lucide-react";
import {
  api,
  type Project,
  type Sample,
  type Finding,
  type Scan,
  type User,
  date,
} from "./api";
import {
  Brand,
  Chip,
  Empty,
  ErrorBox,
  FindingTable,
  Panel,
} from "./components";
import { Overview } from "./Overview";
import { Research, Intelligence, Assistant, type Lab } from "./Research";
import "./style.css";
const Source = lazy(() => import("./Source"));
const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: false, refetchOnWindowFocus: false, staleTime: 30000 },
  },
});
const groups = [
  {
    name: "Workspace",
    items: [
      ["overview", "Overview", Grid2X2],
      ["projects", "Projects", Folder],
      ["findings", "Findings", ShieldCheck],
      ["reports", "Reports", FileText],
    ],
  },
  {
    name: "Analysis tools",
    items: [
      ["scanner", "Source scanner", Code2],
      ["binary", "Firmware analyzer", Binary],
      ["intel", "CVE intelligence", Search],
      ["sbom", "SBOM explorer", Boxes],
    ],
  },
  {
    name: "Research lab",
    items: [
      ["parser", "Parser laboratory", FlaskConical],
      ["boot", "Secure boot", KeyRound],
      ["model", "Model evaluation", ChartColumn],
      ["assistant", "Evidence assistant", BookOpen],
    ],
  },
] as const;
function Welcome({ done }: { done: (user: User) => void }) {
  const [mode, setMode] = useState("guest"),
    [username, setName] = useState(""),
    [password, setPassword] = useState("");
  const sign = useMutation({
    mutationFn: async (action: string) => {
      await api(
        "/" + action,
        "POST",
        action === "guest" ? {} : { username, password },
      );
      const me = await api<User>("/me");
      if (action === "guest") {
        const projects = await api<Project[]>("/projects");
        const p =
          projects[0] ??
          (await api<Project>("/projects", "POST", {
            name: "Firmware review",
          }));
        const samples = await api<Sample[]>("/samples");
        if (
          samples[0] &&
          !(await api<Scan[]>("/projects/" + p.id + "/scans")).length
        )
          await api("/projects/" + p.id + "/scans", "POST", {
            sample_id: samples[0].id,
          });
      }
      return me;
    },
    onSuccess: done,
  });
  return (
    <main className="welcome">
      <div className="welcome-top">
        <Brand />
        <button onClick={() => setMode("login")}>Sign in</button>
      </div>
      <div className="welcome-box">
        <div className="welcome-intro">
          <span className="kicker">
            <Cpu size={18} />
            Embedded firmware security
          </span>
          <h1>
            Firmware evidence,
            <br />
            <em>in focus.</em>
          </h1>
          <p>
            Review source findings, inspect firmware metadata, and verify signed
            updates in one security workbench.
          </p>
          <Chip />
        </div>
        <div className="auth">
          <h2>
            {mode === "guest"
              ? "Explore SentinelAI"
              : mode === "login"
                ? "Welcome back"
                : "Create an account"}
          </h2>
          <p>
            {mode === "guest"
              ? "Start a private demo project with a real scan of a bundled C sample."
              : "Access your firmware security projects."}
          </p>
          {mode === "guest" ? (
            <>
              <button
                className="primary"
                disabled={sign.isPending}
                onClick={() => sign.mutate("guest")}
              >
                <Play size={17} />
                {sign.isPending
                  ? "Preparing workspace…"
                  : "Open demo workspace"}
              </button>
              <button className="linkbtn" onClick={() => setMode("register")}>
                Create an account
              </button>
            </>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                sign.mutate(mode);
              }}
            >
              <label>
                Username
                <input
                  required
                  autoComplete="username"
                  minLength={3}
                  maxLength={48}
                  pattern="[A-Za-z0-9_.\-]{3,48}"
                  title="3–48 letters, digits, periods, underscores or hyphens"
                  value={username}
                  onChange={(e) => setName(e.target.value)}
                />
              </label>
              <label>
                Password
                <input
                  type="password"
                  required
                  minLength={12}
                  maxLength={128}
                  autoComplete={
                    mode === "register" ? "new-password" : "current-password"
                  }
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
              <button disabled={sign.isPending} className="primary">
                {mode === "login" ? "Sign in" : "Register"}
              </button>
              <button
                type="button"
                className="linkbtn"
                onClick={() => setMode("guest")}
              >
                Back to demo
              </button>
            </form>
          )}
          <ErrorBox error={sign.error} />
        </div>
      </div>
    </main>
  );
}
function Workspace({ user, signout }: { user: User; signout: () => void }) {
  const nav = useNavigate(),
    location = useLocation(),
    page = location.pathname.slice(1) || "overview";
  const qc = useQueryClient(),
    [choice, choose] = useState(""),
    [sampleId, setSample] = useState(""),
    [projectName, setProjectName] = useState(""),
    [reviewer, setReviewer] = useState(""),
    [open, setOpen] = useState(false);
  const [theme, setTheme] = useState(
      () => localStorage.getItem("sentinel-theme") || "dark",
    ),
    [detail, setDetail] = useState<{ f: Finding; s: Scan } | null>(null);
  const projects = useQuery({
    queryKey: ["projects"],
    queryFn: () => api<Project[]>("/projects"),
  });
  const project =
      projects.data?.find((p) => p.id === choice) ?? projects.data?.[0],
    pid = project?.id;
  const samples = useQuery({
    queryKey: ["samples"],
    queryFn: () => api<Sample[]>("/samples"),
  });
  const sample =
    samples.data?.find((s) => s.id === sampleId) ?? samples.data?.[0];
  const scans = useQuery({
    queryKey: ["scans", pid],
    queryFn: () => api<Scan[]>("/projects/" + pid + "/scans"),
    enabled: !!pid,
  });
  const list = scans.data ?? [],
    fixtures = samples.data ?? [];
  const add = useMutation({
    mutationFn: () =>
      api<Project>("/projects", "POST", { name: projectName.trim() }),
    onSuccess: async (p) => {
      await qc.invalidateQueries({ queryKey: ["projects"] });
      choose(p.id);
      setProjectName("");
    },
  });
  const remove = useMutation({
    mutationFn: (id: string) => api("/projects/" + id, "DELETE"),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });
  const members = useQuery({
    queryKey: ["reviewers", pid],
    enabled:
      !!pid &&
      user.role === "member" &&
      (page === "projects" || page === "finding"),
    queryFn: () =>
      api<{ id: string; username: string; owner: boolean }[]>(
        "/projects/" + pid + "/members",
      ),
  });
  const invite = useMutation({
    mutationFn: () =>
      api("/projects/" + pid + "/members", "POST", {
        username: reviewer.trim(),
      }),
    onSuccess: () => {
      setReviewer("");
      members.refetch();
    },
  });
  const revoke = useMutation({
    mutationFn: (id: string) =>
      api("/projects/" + pid + "/members/" + id, "DELETE"),
    onSuccess: () => {
      members.refetch();
      qc.invalidateQueries({ queryKey: ["scans", pid] });
    },
  });
  const assign = useMutation({
    mutationFn: (id: string) =>
      api<{ assignee_id: string | null }>(
        "/projects/" + pid + "/findings/" + detail?.f.id + "/assignment",
        "PUT",
        { username: members.data?.find((m) => m.id === id)?.username ?? null },
      ),
    onSuccess: (r) => {
      setDetail((prev) =>
        prev ? { ...prev, f: { ...prev.f, assignee_id: r.assignee_id } } : null,
      );
      qc.invalidateQueries({ queryKey: ["scans", pid] });
    },
  });
  const last = list.find((s) => s.sample_id === sample?.id);
  const run = useMutation({
    mutationFn: () =>
      api<Scan>("/projects/" + pid + "/scans", "POST", {
        sample_id: sample?.id,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["scans", pid] }),
  });
  const patch = useMutation({
    mutationFn: (status: string) =>
      api("/projects/" + pid + "/findings/" + detail?.f.id, "PATCH", {
        status,
      }),
    onSuccess: (_, status) => {
      setDetail((prev) =>
        prev ? { ...prev, f: { ...prev.f, status } } : null,
      );
      qc.invalidateQueries({ queryKey: ["scans", pid] });
    },
  });
  const logout = useMutation({
    mutationFn: () => api("/logout", "POST", {}),
    onSuccess: signout,
  });
  const select = (f: Finding, s: Scan) => {
    patch.reset();
    setDetail({ f, s });
    nav("/finding");
  };
  function go(path: string) {
    setOpen(false);
    nav("/" + path);
  }
  function flip() {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    localStorage.setItem("sentinel-theme", next);
  }
  const pageName =
    groups.flatMap((g) => [...g.items]).find((item) => item[0] === page)?.[1] ??
    (page === "settings"
      ? "Settings"
      : page === "finding"
        ? "Finding details"
        : "Overview");
  return (
    <div className="shell" data-theme={theme}>
      {open && (
        <button
          className="scrim"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        />
      )}
      <aside className={open ? "sidebar active" : "sidebar"}>
        <div className="sidebar-brand">
          <Brand />
          <button
            className="mobile"
            aria-label="Close menu"
            onClick={() => setOpen(false)}
          >
            <X size={18} />
          </button>
        </div>
        <div className="product">Firmware security platform</div>
        <nav>
          {groups.map((g) => (
            <div className="navgroup" key={g.name}>
              <h2>{g.name}</h2>
              {g.items.map(([path, label, Icon]) => (
                <NavLink
                  key={path}
                  to={"/" + path}
                  className={({ isActive }) =>
                    isActive || (path === "overview" && page === "overview")
                      ? "navlink current"
                      : "navlink"
                  }
                  onClick={() => setOpen(false)}
                >
                  <Icon size={17} />
                  {label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidefoot">
          <NavLink
            to="/settings"
            className="navlink"
            onClick={() => setOpen(false)}
          >
            <Settings size={17} />
            Settings & docs
          </NavLink>
        </div>
      </aside>
      <main className="work">
        <header className="topbar">
          <button
            className="mobile"
            aria-label="Open navigation"
            onClick={() => setOpen(true)}
          >
            <Menu size={20} />
          </button>
          <div className="crumb">
            <span>Workbench</span>
            <i>/</i>
            <b>{pageName}</b>
          </div>
          <div className="top-actions">
            <label className="projectpick">
              <Folder size={14} />
              <select
                aria-label="Current project"
                value={pid ?? ""}
                onChange={(e) => {
                  choose(e.target.value);
                  setDetail(null);
                  if (page === "finding") go("findings");
                }}
              >
                {!project && <option value="">No project</option>}
                {projects.data?.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
              <ChevronDown size={13} />
            </label>
            <button
              className="iconbtn"
              onClick={flip}
              title="Change color theme"
              aria-label="Change color theme"
            >
              {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            </button>
            <button
              className="avatar"
              aria-label="Account settings"
              onClick={() => go("settings")}
            >
              <UserRound size={16} />
            </button>
          </div>
        </header>
        <div className="content">
          <ErrorBox error={projects.error || samples.error || scans.error} />
          {projects.isPending || (pid && scans.isPending) ? (
            <p role="status">Loading workspace…</p>
          ) : page === "projects" || (!pid && page !== "settings") ? (
            <>
              <div className="pagehead">
                <span className="kicker">
                  <Folder size={16} />
                  Workspace
                </span>
                <h1>Projects</h1>
                <p>
                  Select a project to review its own scan history and findings.
                </p>
              </div>
              <Panel title="New project">
                <form
                  className="inlineform"
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (projectName.trim()) add.mutate();
                  }}
                >
                  <input
                    required
                    maxLength={80}
                    placeholder="Project name"
                    aria-label="Project name"
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                  />
                  <button className="primary" disabled={add.isPending}>
                    <Plus size={16} />
                    Create project
                  </button>
                </form>
                <ErrorBox error={add.error} />
              </Panel>
              {project && user.role === "member" && (
                <Panel title={"Reviewers · " + project.name}>
                  {project.can_manage && (
                    <form
                      className="inlineform"
                      onSubmit={(e) => {
                        e.preventDefault();
                        invite.mutate();
                      }}
                    >
                      <input
                        required
                        value={reviewer}
                        maxLength={48}
                        onChange={(e) => setReviewer(e.target.value)}
                        placeholder="Registered username"
                        aria-label="Reviewer username"
                      />
                      <button disabled={invite.isPending}>
                        Grant review access
                      </button>
                    </form>
                  )}
                  {members.data?.map((m) => (
                    <div className="projectrow" key={m.id}>
                      <span>
                        {m.username}
                        {m.owner ? " · Owner" : ""}
                      </span>
                      {!m.owner && project.can_manage && (
                        <button
                          disabled={revoke.isPending}
                          onClick={() => revoke.mutate(m.id)}
                        >
                          Revoke access
                        </button>
                      )}
                    </div>
                  ))}
                  <ErrorBox
                    error={invite.error || revoke.error || members.error}
                  />
                </Panel>
              )}
              <Panel title="Your projects">
                {projects.data?.length ? (
                  projects.data.map((p) => (
                    <div className="projectrow" key={p.id}>
                      <button
                        className="scanitem"
                        onClick={() => {
                          choose(p.id);
                          go("overview");
                        }}
                      >
                        <Folder size={17} />
                        <strong>{p.name}</strong>
                      </button>
                      <button
                        aria-label={"Delete " + p.name}
                        disabled={remove.isPending || p.can_manage === false}
                        onClick={() => {
                          if (
                            window.confirm(
                              "Delete " + p.name + " and all its scan history?",
                            )
                          )
                            remove.mutate(p.id);
                        }}
                      >
                        Delete
                      </button>
                    </div>
                  ))
                ) : (
                  <Empty>Create your first project to run a scan.</Empty>
                )}
                <ErrorBox error={remove.error} />
              </Panel>
            </>
          ) : page === "overview" ? (
            <Overview
              scans={list}
              samples={fixtures}
              onSelect={select}
              onRun={() => go("scanner")}
            />
          ) : page === "scanner" ? (
            <>
              <div className="pagehead">
                <span className="kicker">
                  <Code2 size={16} />
                  Static analysis
                </span>
                <h1>Source scanner</h1>
                <p>Run bounded analysis against an approved C source sample.</p>
              </div>
              <Panel title="Bundled source">
                <div className="filters">
                  <select
                    aria-label="Source sample"
                    value={sample?.id ?? ""}
                    onChange={(e) => {
                      setSample(e.target.value);
                      run.reset();
                    }}
                  >
                    {fixtures.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                  <button
                    className="primary"
                    disabled={!sample || run.isPending}
                    onClick={() => run.mutate()}
                  >
                    <ScanLine size={16} />
                    {run.isPending ? "Scanning…" : "Run scan"}
                  </button>
                </div>
                <ErrorBox error={run.error} />
                {run.isSuccess && (
                  <p role="status" className="success">
                    Scan complete. View collected findings below.
                  </p>
                )}
                {sample && (
                  <Suspense fallback={<p>Loading code editor…</p>}>
                    <Source value={sample.source} />
                  </Suspense>
                )}
              </Panel>
              {last?.prediction && (
                <Panel title="ML review signal">
                  <p>
                    <strong>
                      {last.prediction.label === "review"
                        ? "Review suggested"
                        : "No review signal"}
                    </strong>{" "}
                    · Model score {last.prediction.probability.toFixed(3)} ·
                    Threshold {last.prediction.threshold.toFixed(3)}
                  </p>
                  <p className="sub">
                    {last.prediction.model} · {last.prediction.scope}
                  </p>
                </Panel>
              )}
              {last?.tools && (
                <Panel title="Analysis coverage">
                  <div className="toolmatrix">
                    {Object.entries(last.tools).map(([tool, status]) => (
                      <div key={tool}>
                        <strong>{tool}</strong>
                        <small>{status}</small>
                      </div>
                    ))}
                  </div>
                </Panel>
              )}
              <FindingTable
                scans={list.filter((s) => s.sample_id === sample?.id)}
                samples={fixtures}
                onSelect={select}
              />
            </>
          ) : page === "findings" ? (
            <>
              <div className="pagehead">
                <span className="kicker">
                  <ShieldCheck size={16} />
                  Triage
                </span>
                <h1>Vulnerability findings</h1>
                <p>Review evidence and update remediation status.</p>
              </div>
              <FindingTable scans={list} samples={fixtures} onSelect={select} />
            </>
          ) : page === "finding" ? (
            detail ? (
              <>
                <div className="pagehead">
                  <span className="kicker">
                    <ShieldCheck size={16} />
                    {detail.f.origin}
                  </span>
                  <h1>{detail.f.rule}</h1>
                  <p>
                    {detail.f.cwe} · {detail.s.sample_id} · Line {detail.f.line}
                  </p>
                </div>
                <Panel
                  title="Finding evidence"
                  action={
                    <span className={"tag " + detail.f.severity}>
                      {detail.f.severity}
                    </span>
                  }
                >
                  <pre>{detail.f.evidence}</pre>
                  <h3>Remediation</h3>
                  <p>{detail.f.remediation}</p>
                  <label>
                    Remediation status{" "}
                    <select
                      disabled={patch.isPending}
                      value={detail.f.status}
                      onChange={(e) => patch.mutate(e.target.value)}
                    >
                      {["open", "reviewing", "resolved"].map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                  </label>
                  {user.role === "member" && (
                    <label>
                      Assigned reviewer{" "}
                      <select
                        disabled={assign.isPending || members.isPending}
                        value={detail.f.assignee_id ?? ""}
                        onChange={(e) => assign.mutate(e.target.value)}
                      >
                        <option value="">Unassigned</option>
                        {members.data?.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.username}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  <ErrorBox
                    error={patch.error || assign.error || members.error}
                  />
                </Panel>
                <Panel title="Source location">
                  <Suspense fallback="Opening source…">
                    <Source
                      value={
                        fixtures.find((s) => s.id === detail.s.sample_id)
                          ?.source ?? ""
                      }
                      line={detail.f.line}
                    />
                  </Suspense>
                </Panel>
              </>
            ) : (
              <Panel title="Finding details">
                <button onClick={() => go("findings")}>Select a finding</button>
              </Panel>
            )
          ) : ["sbom", "boot", "binary", "parser", "model"].includes(page) &&
            pid ? (
            <Research key={page + pid} project={pid} lab={page as Lab} />
          ) : page === "intel" ? (
            <Intelligence />
          ) : page === "assistant" ? (
            <Assistant />
          ) : page === "reports" ? (
            <>
              <div className="pagehead">
                <span className="kicker">
                  <Download size={16} />
                  Exports
                </span>
                <h1>Security reports</h1>
                <p>Download evidence from a completed assessment.</p>
              </div>
              <Panel title="Assessment reports">
                {list.length ? (
                  list.map((s) => (
                    <div className="report" key={s.id}>
                      <div>
                        <strong>{s.sample_id}</strong>
                        <small>
                          {date(s.created_at)} · {s.duration_ms} ms
                        </small>
                      </div>
                      <div>
                        {["pdf", "json", "csv", "sarif"].map((fmt) => (
                          <a
                            className="button"
                            key={fmt}
                            href={
                              "/api/v1/projects/" +
                              pid +
                              "/scans/" +
                              s.id +
                              "/report/" +
                              fmt
                            }
                            download
                          >
                            {fmt.toUpperCase()}
                          </a>
                        ))}
                      </div>
                    </div>
                  ))
                ) : (
                  <Empty>
                    Complete a scan to generate your first assessment.
                  </Empty>
                )}
              </Panel>
            </>
          ) : page === "settings" ? (
            <>
              <div className="pagehead">
                <span className="kicker">
                  <Settings size={16} />
                  Preferences
                </span>
                <h1>Settings & documentation</h1>
              </div>
              <Panel title="Session">
                <p>
                  {user.username} · {user.role}
                </p>
                <button
                  disabled={logout.isPending}
                  onClick={() => logout.mutate()}
                >
                  <LogOut size={15} />
                  Sign out
                </button>
                <ErrorBox error={logout.error} />
              </Panel>
              <Panel title="Workbench guide">
                <p>
                  Choose a project, run a bundled source scan, and select a
                  finding to inspect evidence. Use the report screen to download
                  a copy for review.
                </p>
                <a href="/api/docs" target="_blank" rel="noreferrer">
                  Open API documentation
                </a>
              </Panel>
            </>
          ) : (
            <Panel title="Page unavailable">
              <button onClick={() => go("overview")}>Return to overview</button>
            </Panel>
          )}
        </div>
      </main>
    </div>
  );
}
function App() {
  const qc = useQueryClient(),
    nav = useNavigate();
  const session = useQuery({
    queryKey: ["me"],
    queryFn: () => api<User>("/me"),
  });
  if (session.isPending)
    return (
      <main className="startup">
        <Brand />
        <p role="status">Opening workbench…</p>
      </main>
    );
  return session.data ? (
    <Workspace
      user={session.data}
      signout={() => {
        qc.clear();
        nav("/");
      }}
    />
  ) : (
    <Welcome
      done={(user) => {
        qc.clear();
        qc.setQueryData(["me"], user);
        nav("/overview");
      }}
    />
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <QueryClientProvider client={queryClient}>
      {import.meta.env.VITE_PUBLISHED_EVIDENCE_ONLY === "true" ? (
        <PublishedAssessment />
      ) : (
        <App />
      )}
    </QueryClientProvider>
  </BrowserRouter>,
);
