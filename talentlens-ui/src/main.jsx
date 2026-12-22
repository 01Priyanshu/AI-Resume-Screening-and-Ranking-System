import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";

import {
  LayoutDashboard,
  Users,
  Search,
  ChartNoAxesCombined,
  ShieldCheck,
  Database,
  Activity,
  ArrowRight,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  X,
  Layers,
  Code2,
  Zap,
  ExternalLink,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import "./styles.css";

const NAV = [
  ["Executive overview", LayoutDashboard],
  ["Profile explorer", Users],
  ["Evidence search", Search],
  ["Retrieval benchmarks", ChartNoAxesCombined],
  ["Responsible AI", ShieldCheck],
  ["Platform performance", Database],
];

const COLORS = ["#6759d1", "#3b82f6", "#e9a33d"];

const num = (v) =>
  v == null ? "—" : Number(v).toLocaleString("en-US");

const pct = (v) =>
  v == null ? "—" : `${(v * 100).toFixed(2)}%`;

const fixed = (v, digits = 2) =>
  v == null ? "—" : Number(v).toFixed(digits);

async function request(path, init) {
  const response = await fetch(path, init);

  if (!response.ok) {
    throw new Error(
      `Request failed (${response.status}): ${path}`
    );
  }

  return response.json();
}

function useResource(path) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");

    request(path)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [path, revision]);

  return {
    data,
    error,
    loading,
    refresh: () => setRevision((value) => value + 1),
  };
}

function Resource({ resource, children }) {
  if (resource.loading) {
    return <div className="empty">Loading data…</div>;
  }

  if (resource.error) {
    return (
      <div className="empty error">
        {resource.error}
        <button onClick={resource.refresh}>Retry</button>
      </div>
    );
  }

  return children(resource.data);
}

function Metric({ label, value, hint, icon: Icon }) {
  return (
    <section className="metric">
      <div className="metric-top">
        <span>{label}</span>
        {Icon && <div className="metric-icon"><Icon size={19} /></div>}
      </div>
      <strong>{value}</strong>
      <small>{hint}</small>
    </section>
  );
}

function Panel({ title, description, children }) {
  return (
    <section className="panel">
      <h3>{title}</h3>
      {description && <p className="muted">{description}</p>}
      {children}
    </section>
  );
}

function Tags({ values = [], tone = "" }) {
  return (
    <div className="tags">
      {values.length
        ? values.map((value) => (
            <span key={value} className={`tag ${tone}`}>
              {value}
            </span>
          ))
        : <span className="muted">None recorded</span>}
    </div>
  );
}

function Overview({ navigate }) {
  const overview = useResource("/api/overview");
  const roles = useResource("/api/roles");
  const scenarios = useResource("/api/scenarios");
  const skills = useResource("/api/skills");
  const ranking = useResource("/api/reports/ranking");

  return (
    <>
      <Resource resource={overview}>
        {(data) => (
          <div className="metrics">
            <Metric label="Synthetic profiles"
              value={num(data.total_profiles)}
              hint="Validated warehouse records" icon={Users} />
            <Metric label="Technical job families"
              value={num(data.job_families)}
              hint="Eight analytical reference groups" icon={Layers} />
            <Metric label="Skill annotations"
              value={num(data.skill_annotations)}
              hint="Extracted project evidence" icon={Code2} />
            <Metric label="Average skills"
              value={fixed(data.average_skills)}
              hint="Per synthetic profile" icon={Activity} />
          </div>
        )}
      </Resource>

      <div className="split">
        <Panel title="Profile distribution"
          description="Synthetic records by reference job family">
          <Resource resource={roles}>
            {(data) => (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={data} layout="vertical"
                  margin={{ left: 20, right: 20 }}>
                  <CartesianGrid horizontal={false} stroke="#eef0f6" />
                  <XAxis type="number" tickFormatter={num} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="role" width={115}
                    tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => num(v)} />
                  <Bar dataKey="profiles" fill="#6759d1"
                    radius={[0, 5, 5, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </Resource>
        </Panel>
        <Panel title="Scenario distribution"
          description="Composition of the generated corpus">
          <Resource resource={scenarios}>
            {(data) => (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie data={data} dataKey="profiles"
                    nameKey="scenario" innerRadius={65}
                    outerRadius={100} paddingAngle={3}>
                    {data.map((row, i) => (
                      <Cell key={row.scenario}
                        fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v) => num(v)} />
                  <Legend formatter={(v) => v.replaceAll("_", " ")} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </Resource>
        </Panel>
      </div>

      <div className="split">
        <Panel title="Most frequently demonstrated skills"
          description="Skill coverage within the synthetic corpus">
          <Resource resource={skills}>
            {(data) => (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={data.slice(0, 10)} layout="vertical">
                  <CartesianGrid horizontal={false} stroke="#eef0f6" />
                  <XAxis type="number" tickFormatter={num} tick={{ fontSize: 10 }} />
                  <YAxis type="category" dataKey="skill" width={120}
                    tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => num(v)} />
                  <Bar dataKey="profiles" fill="#3b82f6"
                    radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </Resource>
        </Panel>
        <Panel title="Retrieval intelligence"
          description="Controlled scenario benchmark">
          <Resource resource={ranking}>
            {(data) => (
              <>
                <div className="highlight">
                  <span>Hybrid NDCG@10</span>
                  <strong>{fixed(
                    data.results.hybrid.summary.ndcg_at_10, 4
                  )}</strong>
                  <small>Compared with BM25:
                    {" "}{fixed(data.results.bm25.summary.ndcg_at_10, 4)}
                  </small>
                </div>
                <div className="fact">
                  <span>Evaluation queries</span>
                  <b>{num(data.queries)}</b>
                </div>
                <div className="fact">
                  <span>Retrieval methods</span>
                  <b>{num(data.retrieval_methods)}</b>
                </div>
                <button className="primary"
                  onClick={() => navigate("Retrieval benchmarks")}>
                  View benchmark comparisons <ArrowRight size={16} />
                </button>
              </>
            )}
          </Resource>
        </Panel>
      </div>
    </>
  );
}

function ProfileDetail({ id, close }) {
  const profile = useResource(`/api/profiles/${id}`);

  return (
    <div className="overlay" onClick={close}>
      <section className="drawer"
        onClick={(event) => event.stopPropagation()}>
        <div className="toolbar">
          <div>
            <small className="muted">Synthetic profile</small>
            <h2>{id}</h2>
          </div>
          <button className="icon-button" onClick={close}>
            <X size={21} />
          </button>
        </div>

        <Resource resource={profile}>
          {(data) => (
            <>
              <div className="notice">
                This is a fictional record. It is not a real applicant.
              </div>
              <h3>{data.actual_role}</h3>
              <p className="muted">
                Generated scenario: {data.scenario.replaceAll("_", " ")}
              </p>

              <h3>Demonstrated skills</h3>
              <Tags values={data.demonstrated_skills} tone="green" />

              <h3>Supporting text evidence</h3>
              {Object.entries(data.extraction.evidence).map(
                ([skill, evidence]) => (
                  <div className="evidence" key={skill}>
                    <strong>{skill}</strong>
                    {evidence.map((row, i) => (
                      <p key={i}>
                        Line {row.line_number}: {row.text}
                      </p>
                    ))}
                  </div>
                )
              )}

              <h3>Source document</h3>
              <pre className="document">{data.text}</pre>
            </>
          )}
        </Resource>
      </section>
    </div>
  );
}

function Profiles({ open }) {
  const [page, setPage] = useState(0);
  const limit = 15;

  const profiles = useResource(
    `/api/profiles?limit=${limit}&offset=${page * limit}`
  );

  return (
    <Panel title="Synthetic profile catalog"
      description="Inspect generated documents and their extracted evidence">
      <Resource resource={profiles}>
        {(data) => (
          <>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Profile identifier</th>
                    <th>Technical focus</th>
                    <th>Generated scenario</th>
                    <th>Demonstrated skills</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {data.records.map((row) => (
                    <tr key={row.candidate_id}>
                      <td><b>{row.candidate_id}</b></td>
                      <td>{row.actual_role}</td>
                      <td>{row.scenario.replaceAll("_", " ")}</td>
                      <td><Tags values={row.demonstrated_skills} /></td>
                      <td>
                        <button onClick={() => open(row.candidate_id)}>
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <button onClick={() => setPage(page - 1)}
                disabled={page === 0}>
                <ChevronLeft size={16} /> Previous
              </button>
              <span>Page {num(page + 1)}</span>
              <button onClick={() => setPage(page + 1)}
                disabled={data.records.length < limit || (page + 1) * limit >= 100000}>
                Next <ChevronRight size={16} />
              </button>
            </div>
          </>
        )}
      </Resource>
    </Panel>
  );
}

function EvidenceSearch({ open }) {
  const [query, setQuery] = useState("Python SQL Pandas statistics");
  const [limit, setLimit] = useState(10);
  const [results, setResults] = useState(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  const roles = useResource("/api/job-families");

  async function search(event) {
    event.preventDefault();
    setPending(true);
    setError("");

    try {
      setResults(await request("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, limit }),
      }));
    } catch (err) {
      setError(err.message);
      setResults(null);
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <Panel title="Technical evidence search"
        description="Search the synthetic corpus by canonical technical skills">
        <div className="notice">
          Coverage measures documented skill overlap, not suitability for employment.
        </div>
        <Resource resource={roles}>
          {(data) => (
            <div className="tags choices">
              {data.map((role) => (
                <button key={role.role}
                  onClick={() => setQuery(role.reference_skills.join(", "))}>
                  {role.role}
                </button>
              ))}
            </div>
          )}
        </Resource>
        <form className="search-form" onSubmit={search}>
          <label>
            Technical skills
            <textarea value={query}
              maxLength={500}
              onChange={(event) => setQuery(event.target.value)}
              required />
          </label>
          <div className="toolbar">
            <label>
              Result limit
              <select value={limit}
                onChange={(event) => setLimit(Number(event.target.value))}>
                {[5, 10, 20, 50].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </label>
            <button className="primary" disabled={pending}>
              <Search size={17} />
              {pending ? "Searching…" : "Search synthetic profiles"}
            </button>
          </div>
        </form>
        {error && <div className="notice error">{error}</div>}
      </Panel>

      {results && (
        <Panel title="Evidence coverage results"
          description={`${results.results.length} records · ${results.method}`}>
          <Tags values={results.reference_skills} />
          {results.results.length === 0 && (
            <div className="empty">No matching skill evidence.</div>
          )}
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Profile</th>
                  <th>Skill overlap</th>
                  <th>Matched evidence</th>
                  <th>Missing reference skills</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {results.results.map((row) => (
                  <tr key={row.candidate_id}>
                    <td>{row.candidate_id}</td>
                    <td>
                      <b>{pct(row.evidence_coverage)}</b>
                      <div className="progress">
                        <div style={{
                          width: `${row.evidence_coverage * 100}%`
                        }} />
                      </div>
                    </td>
                    <td><Tags values={row.matched_skills} tone="green" /></td>
                    <td><Tags values={row.missing_reference_skills} /></td>
                    <td>
                      <button onClick={() => open(row.candidate_id)}>
                        Evidence
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </>
  );
}

function Benchmarks() {
  const ranking = useResource("/api/reports/ranking");
  const optimization = useResource("/api/reports/optimization");

  return (
    <>
      <div className="notice">
        Offline benchmark results on generated role scenarios.
        These do not establish real-world hiring effectiveness.
      </div>
      <Resource resource={ranking}>
        {(data) => {
          const rows = Object.entries(data.results).map(
            ([method, result]) => ({
              method,
              ...result.summary,
            })
          );

          return (
            <>
              <div className="metrics">
                <Metric label="Indexed profiles"
                  value={num(data.profiles_indexed)}
                  hint="Synthetic corpus" icon={Database} />
                <Metric label="Evaluation queries"
                  value={num(data.queries)}
                  hint="Identical query workload" icon={Search} />
                <Metric label="Retrieval algorithms"
                  value={num(data.retrieval_methods)}
                  hint="Lexical, evidence and latent methods" icon={Layers} />
                <Metric label="Hybrid NDCG improvement"
                  value={`${fixed(data.hybrid_ndcg_improvement_vs_bm25_pct)}%`}
                  hint="Relative to BM25" icon={Zap} />
              </div>

              <div className="split">
                <Panel title="Ranking quality"
                  description="NDCG@10 comparison">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={rows}>
                      <CartesianGrid vertical={false} stroke="#eef0f6" />
                      <XAxis dataKey="method" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 1]} />
                      <Tooltip />
                      <Bar dataKey="ndcg_at_10" fill="#6759d1"
                        radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </Panel>
                <Panel title="Retrieval latency"
                  description="Median milliseconds · lower is better">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={rows}>
                      <CartesianGrid vertical={false} stroke="#eef0f6" />
                      <XAxis dataKey="method" tick={{ fontSize: 11 }} />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="median_latency_ms" fill="#3b82f6"
                        radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </Panel>
              </div>

              <Panel title="Information retrieval evaluation">
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Method</th>
                        <th>Precision@10</th>
                        <th>NDCG@10</th>
                        <th>MRR@10</th>
                        <th>Recall@100</th>
                        <th>Median latency</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rows.map((row) => (
                        <tr key={row.method}>
                          <td><b>{row.method}</b></td>
                          <td>{pct(row.precision_at_10)}</td>
                          <td>{fixed(row.ndcg_at_10, 4)}</td>
                          <td>{fixed(row.mrr_at_10, 4)}</td>
                          <td>{pct(row.recall_at_100)}</td>
                          <td>{fixed(row.median_latency_ms)} ms</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Panel>
            </>
          );
        }}
      </Resource>
      <Panel title="Two-stage retrieval optimization">
        <Resource resource={optimization}>
          {(data) => (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Configuration</th>
                    <th>NDCG@10</th>
                    <th>Latency (ms)</th>
                    <th>Speedup</th>
                    <th>Original result overlap</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(data.results).map(([method, row]) => (
                    <tr key={method}>
                      <td><b>{method.replaceAll("_", " ")}</b></td>
                      <td>{fixed(row.ndcg_at_10, 4)}</td>
                      <td>{fixed(row.median_latency_ms)}</td>
                      <td>{fixed(row.speedup)}×</td>
                      <td>{pct(row.baseline_result_overlap)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Resource>
      </Panel>
    </>
  );
}

function ResponsibleAI() {
  const audit = useResource("/api/reports/responsible_ai");

  return (
    <Resource resource={audit}>
      {(data) => {
        const challenge = data.challenge_evaluation;
        const counter = data.counterfactual_evaluation;

        return (
          <>
            <div className="notice">
              Controlled diagnostic tests only. These do not certify
              fairness or suitability for employment decisions.
            </div>
            <div className="metrics">
              <Metric label="Challenge cases"
                value={num(challenge.total_cases)}
                hint="Manually authored stress examples" icon={ShieldCheck} />
              <Metric label="Exact matches"
                value={`${challenge.exact_matches}/${challenge.total_cases}`}
                hint="Evidence extraction challenge set" icon={Code2} />
              <Metric label="Challenge-set F1"
                value={pct(challenge.evidence_extraction.f1)}
                hint="Micro-averaged extraction performance" icon={Activity} />
              <Metric label="Counterfactual pairs"
                value={num(counter.paired_synthetic_profiles)}
                hint="Fictional identity perturbations" icon={Users} />
            </div>

            <Panel title="Robustness challenge cases">
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Case</th>
                      <th>Status</th>
                      <th>Expected skills</th>
                      <th>Extracted skills</th>
                      <th>Missed skills</th>
                    </tr>
                  </thead>
                  <tbody>
                    {challenge.cases.map((row) => (
                      <tr key={row.case}>
                        <td>{row.case.replaceAll("_", " ")}</td>
                        <td>
                          <span className={
                            `status ${row.exact_match ? "ok" : "warn"}`
                          }>
                            {row.exact_match ? "Exact" : "Review"}
                          </span>
                        </td>
                        <td><Tags values={row.expected} /></td>
                        <td><Tags values={row.evidence_prediction} /></td>
                        <td><Tags values={row.missed_skills} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>

            <Panel title="Counterfactual score invariance"
              description={counter.limitation}>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Method</th>
                      <th>Unchanged scores</th>
                      <th>Invariance</th>
                      <th>Maximum score difference</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(counter.retrieval_score_invariance)
                      .map(([method, row]) => (
                        <tr key={method}>
                          <td>{method}</td>
                          <td>{row.unchanged_scores}/{row.pairs}</td>
                          <td>{pct(row.score_invariance_rate)}</td>
                          <td>{row.maximum_absolute_score_difference}</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          </>
        );
      }}
    </Resource>
  );
}

function Platform() {
  const dataset = useResource("/api/reports/dataset");
  const extraction = useResource("/api/reports/extraction");
  const warehouse = useResource("/api/reports/warehouse");

  return (
    <>
      <Resource resource={warehouse}>
        {(data) => (
          <div className="metrics">
            <Metric label="Warehouse throughput"
              value={num(Math.round(data.profiles_per_second))}
              hint="Profiles per second" icon={Zap} />
            <Metric label="Ingestion time"
              value={`${fixed(data.ingestion_seconds, 3)}s`}
              hint="JSONL and Parquet reconciliation" icon={Activity} />
            <Metric label="Warehouse size"
              value={`${fixed(data.warehouse_size_mib)} MiB`}
              hint="DuckDB storage" icon={Database} />
            <Metric label="Identifier reconciliation"
              value={data.identifier_reconciliation ? "100%" : "Failed"}
              hint="Source and extracted-feature validation"
              icon={ShieldCheck} />
          </div>
        )}
      </Resource>

      <div className="split">
        <Panel title="Dataset generation">
          <Resource resource={dataset}>
            {(data) => (
              <>
                <div className="fact">
                  <span>Profiles</span><b>{num(data.total_profiles)}</b>
                </div>
                <div className="fact">
                  <span>Generation time</span>
                  <b>{fixed(data.generation_seconds)} s</b>
                </div>
                <div className="fact">
                  <span>Generation throughput</span>
                  <b>{num(Math.round(data.profiles_per_second))}/sec</b>
                </div>
                <div className="fact">
                  <span>Data size</span><b>{data.file_size_mib} MiB</b>
                </div>
                <div className="fact">
                  <span>Random seed</span><b>{data.seed}</b>
                </div>
              </>
            )}
          </Resource>
        </Panel>
        <Panel title="Skill extraction pipeline">
          <Resource resource={extraction}>
            {(data) => (
              <>
                <div className="fact">
                  <span>Profiles analyzed</span>
                  <b>{num(data.profiles_processed)}</b>
                </div>
                <div className="fact">
                  <span>Extraction throughput</span>
                  <b>{num(Math.round(data.profiles_per_second))}/sec</b>
                </div>
                <div className="fact">
                  <span>Feature storage</span>
                  <b>{fixed(data.feature_file_size_mib)} MiB</b>
                </div>
                <div className="fact">
                  <span>Baseline false positives</span>
                  <b>{num(data.keyword_baseline.false_positives)}</b>
                </div>
                <div className="fact">
                  <span>Evidence false positives</span>
                  <b>{num(data.evidence_aware_extraction.false_positives)}</b>
                </div>
                <p className="muted">{data.evaluation_scope}</p>
              </>
            )}
          </Resource>
        </Panel>
      </div>
      <Panel title="Engineering architecture">
        <div className="architecture">
          {[
            "Synthetic JSONL",
            "Evidence extraction",
            "Parquet features",
            "DuckDB warehouse",
            "FastAPI",
            "React dashboard",
          ].map((stage, i, stages) => (
            <React.Fragment key={stage}>
              <div>{stage}</div>
              {i < stages.length - 1 && <ArrowRight size={18} />}
            </React.Fragment>
          ))}
        </div>
      </Panel>
    </>
  );
}

function App() {
  const [page, setPage] = useState("Executive overview");
  const [selected, setSelected] = useState(null);

  const health = useResource("/api/health");

  const descriptions = {
    "Executive overview": "Corpus analytics and retrieval performance.",
    "Profile explorer": "Inspect generated technical profiles and source evidence.",
    "Evidence search": "Explore technical skill overlap in a controlled corpus.",
    "Retrieval benchmarks": "Compare ranking quality and computational cost.",
    "Responsible AI": "Inspect controlled robustness and identity perturbation tests.",
    "Platform performance": "Data engineering, storage and extraction metrics.",
  };

  function navigate(nextPage) {
    setPage(nextPage);
    window.scrollTo({ top: 0 });
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo"><Layers size={25} /></div>
          <div>
            <strong>TalentLens</strong>
            <small>Recruitment Intelligence</small>
          </div>
        </div>

        <div className="nav-heading">ANALYTICS WORKSPACE</div>

        <nav>
          {NAV.map(([label, Icon]) => (
            <button key={label}
              className={page === label ? "active" : ""}
              onClick={() => navigate(label)}>
              <Icon size={18} /> {label}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="workspace">
            <ShieldCheck size={20} />
            <div>
              <strong>Synthetic workspace</strong>
              <small>Research demonstration</small>
            </div>
          </div>

          <a href="/docs" target="_blank" rel="noreferrer">
            REST API documentation <ExternalLink size={13} />
          </a>

          <div className="author">
            <div className="avatar">PP</div>
            <div>
              <strong>Priyanshu Patra</strong>
              <small>Developer · V2.0</small>
            </div>
          </div>
        </div>
      </aside>

      <div className="main">
        <header>
          <span>Analytics workspace / <b>{page}</b></span>
          <div className="header-status">
            <span className={
              health.data?.status === "ready"
                ? "status ok" : "status warn"
            }>
              {health.data?.status === "ready"
                ? "API connected" : "API unavailable"}
            </span>
            <button className="icon-button" title="Refresh connection"
              onClick={health.refresh}>
              <RefreshCw size={15} />
            </button>
          </div>
        </header>

        <main>
          <div className="page-heading">
            <div>
              <h1>{page}</h1>
              <p>{descriptions[page]}</p>
            </div>
            <span className="tag">Synthetic data</span>
          </div>

          {page === "Executive overview" && (
            <Overview navigate={navigate} />
          )}
          {page === "Profile explorer" && (
            <Profiles open={setSelected} />
          )}
          {page === "Evidence search" && (
            <EvidenceSearch open={setSelected} />
          )}
          {page === "Retrieval benchmarks" && <Benchmarks />}
          {page === "Responsible AI" && <ResponsibleAI />}
          {page === "Platform performance" && <Platform />}

          <footer>
            <span>TalentLens V2 · Developed by Priyanshu Patra</span>
            <span>Synthetic retrieval research · Not for hiring decisions</span>
          </footer>
        </main>
      </div>

      {selected && (
        <ProfileDetail id={selected}
          close={() => setSelected(null)} />
      )}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);