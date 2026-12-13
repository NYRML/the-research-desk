import React, { useEffect, useMemo, useState } from "react";
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis,
  Tooltip, CartesianGrid
} from "recharts";
import {
  Activity, BrainCircuit, Building2, Globe2, Newspaper,
  Search, TrendingUp, ShieldCheck, Clock3, AlertCircle,
  CheckCircle2, Wifi, WifiOff
} from "lucide-react";
import "./styles/index.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const AGENT_META = {
  market: { title: "Market Intelligence", icon: Activity, description: "Price action and technical indicators" },
  news: { title: "News & Sentiment", icon: Newspaper, description: "News coverage and sentiment analysis" },
  fundamental: { title: "Fundamental Analysis", icon: Building2, description: "Financial health and valuation" },
  macro: { title: "Macroeconomic Analysis", icon: Globe2, description: "Economic conditions and external risks" },
  ml: { title: "ML Prediction Engine", icon: BrainCircuit, description: "Experimental five-day directional model" }
};

const number = (v, digits = 2) =>
  typeof v === "number" && Number.isFinite(v) ? v.toFixed(digits) : "N/A";

const titleCase = (value = "") =>
  String(value).replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase());

function getAgentKey(name = "") {
  const n = name.toLowerCase();
  if (n.includes("market")) return "market";
  if (n.includes("news")) return "news";
  if (n.includes("fundamental")) return "fundamental";
  if (n.includes("macro")) return "macro";
  if (n.includes("ml") || n.includes("machine")) return "ml";
  return n;
}

function Metric({ label, value, hint }) {
  return (
    <div className="metric">
      <span className="metric-label">{label}</span>
      <strong className="metric-value">{value ?? "N/A"}</strong>
      {hint && <span className="metric-hint">{hint}</span>}
    </div>
  );
}

function Status({ value }) {
  const status = String(value || "unknown").toLowerCase();
  return <span className={`status status-${status}`}>{titleCase(status)}</span>;
}

function SectionTitle({ icon: Icon, title, subtitle }) {
  return (
    <div className="section-title">
      <div className="section-icon"><Icon size={18} /></div>
      <div>
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
    </div>
  );
}

function AgentCard({ agent }) {
  const key = getAgentKey(agent.agent_name);
  const meta = AGENT_META[key] || {
    title: titleCase(agent.agent_name), icon: Activity, description: ""
  };
  const Icon = meta.icon;
  const finding = agent.data?.finding || {};
  const findings = finding.key_findings || [];
  const positives = finding.positive_evidence || [];
  const negatives = finding.negative_evidence || [];
  const risks = finding.risks || [];
  const missing = finding.missing_information || [];

  return (
    <article className="agent-card">
      <div className="agent-heading">
        <div className="agent-identity">
          <div className="agent-icon"><Icon size={19} /></div>
          <div>
            <h3>{meta.title}</h3>
            <p>{meta.description}</p>
          </div>
        </div>
        <Status value={agent.status} />
      </div>

      {agent.summary && <p className="agent-summary">{agent.summary}</p>}

      {findings.length > 0 && (
        <div className="finding-list">
          {findings.map((item, i) => <p key={i}>• {item}</p>)}
        </div>
      )}

      {(positives.length > 0 || negatives.length > 0 || risks.length > 0) && (
        <div className="evidence-grid">
          {positives.length > 0 && (
            <div>
              <span className="evidence-label positive">Positive evidence</span>
              {positives.map((x, i) => <p key={i}>{x}</p>)}
            </div>
          )}
          {negatives.length > 0 && (
            <div>
              <span className="evidence-label negative">Negative evidence</span>
              {negatives.map((x, i) => <p key={i}>{x}</p>)}
            </div>
          )}
          {risks.length > 0 && (
            <div>
              <span className="evidence-label warning">Risks</span>
              {risks.map((x, i) => <p key={i}>{x}</p>)}
            </div>
          )}
        </div>
      )}

      {missing.length > 0 && (
        <p className="missing-info">Missing information: {missing.join(", ")}</p>
      )}

      {agent.error && <p className="error-text">{agent.error}</p>}

      <div className="agent-footer">
        <span>Freshness: {titleCase(agent.data_freshness || "unknown")}</span>
        {finding.confidence_score != null && (
          <span>Agent confidence: {number(finding.confidence_score, 0)}%</span>
        )}
      </div>
    </article>
  );
}

function MarketPanel({ agent }) {
  const data = agent?.data || {};
  const indicators = data.indicators || {};
  const bars = (data.bars || [])
    .map(b => ({
      date: b.date || b.timestamp || "",
      close: Number(b.close)
    }))
    .filter(b => b.date && Number.isFinite(b.close));

  return (
    <section className="panel">
      <SectionTitle icon={TrendingUp} title="Market overview" subtitle="Historical closing prices and technical indicators" />

      {bars.length > 1 ? (
        <div className="chart-wrap">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={bars}>
              <defs>
                <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#5b9cff" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#5b9cff" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#253246" />
              <XAxis dataKey="date" tick={{ fill: "#8392a8", fontSize: 11 }} minTickGap={35} />
              <YAxis domain={["auto", "auto"]} tick={{ fill: "#8392a8", fontSize: 11 }} />
              <Tooltip
                contentStyle={{ background: "#111a27", border: "1px solid #2b3b52", borderRadius: 8 }}
                labelStyle={{ color: "#aab8ca" }}
              />
              <Area type="monotone" dataKey="close" stroke="#65a4ff" strokeWidth={2}
                fill="url(#priceFill)" dot={false} name="Close" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="empty-state">Price history is unavailable for this research run.</div>
      )}

      <div className="metrics-grid">
        {Object.entries(indicators).slice(0, 8).map(([key, value]) => (
          <Metric key={key} label={titleCase(key)} value={typeof value === "number" ? number(value) : String(value ?? "N/A")} />
        ))}
      </div>
    </section>
  );
}

function MLPanel({ agent }) {
  const data = agent?.data || {};
  const prediction = String(data.prediction || "unavailable").toUpperCase();
  const evaluation = data.evaluation || {};
  const probabilities = data.model_estimated_probabilities || {};

  return (
    <section className="panel">
      <SectionTitle icon={BrainCircuit} title="Machine-learning outlook" subtitle="Five-trading-day directional classification" />

      {data.available ? (
        <>
          <div className="prediction-row">
            <div>
              <span className="metric-label">Model prediction</span>
              <div className={`prediction-value prediction-${prediction.toLowerCase()}`}>{prediction}</div>
            </div>
            <div className="model-tag">{titleCase(data.model_name || "Model")}</div>
          </div>

          <div className="metrics-grid">
            <Metric label="Test accuracy" value={evaluation.accuracy != null ? `${number(evaluation.accuracy * 100, 1)}%` : "N/A"} />
            <Metric label="Balanced accuracy" value={evaluation.balanced_accuracy != null ? `${number(evaluation.balanced_accuracy * 100, 1)}%` : "N/A"} />
            <Metric label="Macro F1" value={evaluation.macro_f1 != null ? number(evaluation.macro_f1, 3) : "N/A"} />
            <Metric label="Test samples" value={evaluation.test_sample_count ?? "N/A"} />
          </div>

          <h3 className="subheading">Model-estimated class probabilities</h3>
          <p className="muted small">These probabilities are not calibrated and should not be interpreted as guaranteed chances of a market move.</p>
          <div className="probability-list">
            {Object.entries(probabilities).map(([label, value]) => (
              <div className="probability-row" key={label}>
                <span>{titleCase(label)}</span>
                <strong>{number(Number(value) * 100, 1)}%</strong>
              </div>
            ))}
          </div>
          {data.limitations?.length > 0 && (
            <div className="limitations">
              <strong>Model limitations</strong>
              {data.limitations.map((item, i) => <p key={i}>• {item}</p>)}
            </div>
          )}
        </>
      ) : (
        <div className="empty-state">
          <AlertCircle size={20} />
          <div>
            <strong>Prediction unavailable</strong>
            <p>{data.unavailable_reason || agent?.summary || "Insufficient data or model unavailable."}</p>
          </div>
        </div>
      )}
    </section>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);
  const [ticker, setTicker] = useState("RELIANCE");
  const [exchange, setExchange] = useState("NSE");
  const [period, setPeriod] = useState("1y");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then(res => {
        if (!res.ok) throw new Error("API unavailable");
        return res.json();
      })
      .then(setHealth)
      .catch(() => setHealth({ status: "offline" }));
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setReport(null);

    try {
      const res = await fetch(`${API_BASE}/api/v1/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ticker: ticker.trim().toUpperCase(),
          exchange,
          period
        })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : data.detail?.[0]?.msg || "Research request failed"
        );
      }
      setReport(data);
    } catch (err) {
      setError(err.message || "Unable to reach backend");
    } finally {
      setLoading(false);
    }
  }

  const agents = report?.agents || [];
  const findAgent = key => agents.find(a => getAgentKey(a.agent_name) === key);
  const completedCount = agents.filter(a => a.status === "completed").length;
  const marketAgent = findAgent("market");
  const newsAgent = findAgent("news");
  const fundamentalAgent = findAgent("fundamental");
  const macroAgent = findAgent("macro");
  const mlAgent = findAgent("ml");

  const news = newsAgent?.data?.articles || [];
  const sentiment = newsAgent?.data?.overall_sentiment;
  const metrics = fundamentalAgent?.data?.metrics || {};
  const macroIndicators = macroAgent?.data?.indicators || [];

  const currency = marketAgent?.data?.currency || fundamentalAgent?.data?.currency || "";

  const instrumentStatus = String(report?.instrument_status || "UNVERIFIED").toUpperCase();
  const instrumentBlocked = Boolean(report && !report.demo_mode && instrumentStatus !== "VALIDATED");
  const instrumentVerified = Boolean(report && !report.demo_mode && instrumentStatus === "VALIDATED");
  const instrumentBannerClass = instrumentBlocked
    ? "instrument-blocked"
    : instrumentVerified
      ? "instrument-verified"
      : "instrument-demo";

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark"><Activity size={22} /></div>
          <div>
            <h1>THE RESEARCH DESK</h1>
            <p>AI-powered investment research workspace</p>
          </div>
        </div>
        <div className="connection">
          {health?.status === "ok" ? <Wifi size={15} /> : <WifiOff size={15} />}
          <span>{health?.status === "ok" ? "API CONNECTED" : "API OFFLINE"}</span>
          {health?.status === "ok" && <span className="mode-pill">{health.demo_mode ? "DEMO" : "LIVE"} DATA</span>}
        </div>
      </header>

      <section className="hero">
        <div>
          <span className="eyebrow">RESEARCH WORKSPACE / EQUITY INTELLIGENCE</span>
          <h2>Understand the signal.<br /><span>Examine the evidence.</span></h2>
          <p>Coordinate five specialist agents to build a structured, evidence-backed view of a listed company.</p>
        </div>
        <div className="hero-note">
          <ShieldCheck size={20} />
          <span>Decision support, not automated trading</span>
        </div>
      </section>

      <section className="search-panel">
        <div className="search-heading">
          <div>
            <h2>Start a research run</h2>
            <p>Choose a ticker, exchange and historical period.</p>
          </div>
          <Search size={21} />
        </div>
        <form onSubmit={handleSubmit} className="research-form">
          <div className="field">
            <label htmlFor="ticker">Stock ticker</label>
            <input id="ticker" value={ticker} onChange={e => setTicker(e.target.value)}
              placeholder="RELIANCE" required />
          </div>
          <div className="field">
            <label htmlFor="exchange">Exchange</label>
            <select id="exchange" value={exchange} onChange={e => setExchange(e.target.value)}>
              <option value="NSE">NSE · India</option>
              <option value="NASDAQ">NASDAQ · US</option>
              <option value="NYSE">NYSE · US</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="period">Historical period</label>
            <select id="period" value={period} onChange={e => setPeriod(e.target.value)}>
              <option value="3mo">3 months</option>
              <option value="6mo">6 months</option>
              <option value="1y">1 year · Recommended</option>
              <option value="2y">2 years</option>
              <option value="5y">5 years</option>
            </select>
          </div>
          <button className="run-button" type="submit" disabled={loading || health?.status !== "ok"}>
            {loading ? <><span className="spinner" /> Analysing...</> : <><Search size={17} /> Run research</>}
          </button>
        </form>
        <p className="form-note">A one-year history is recommended for the ML model. Shorter periods may not contain enough labelled observations.</p>
        {error && <div className="error-banner"><AlertCircle size={18} /> {error}</div>}
      </section>

      {loading && (
        <div className="loading-panel">
          <div className="loading-spinner" />
          <h3>Research workflow in progress</h3>
          <p>Retrieving data and coordinating specialist agents. This may take a little time.</p>
        </div>
      )}

      {report && !loading && (
        <>
          <section className="report-heading">
            <div>
              <span className="eyebrow">RESEARCH REPORT</span>
              <h2>{report.normalized_ticker} <span className="exchange-label">{report.exchange}</span></h2>
              <p>{report.period} historical analysis · Run {report.run_id?.slice(0, 8)}</p>
            </div>
            <div className="report-time"><Clock3 size={15} /> {new Date(report.report_timestamp).toLocaleString()}</div>
          </section>

          <section className="overview-grid">
            <Metric label="Agents completed" value={`${completedCount}/${agents.length}`} hint="Specialist execution" />
            <Metric label="Data mode" value={report.demo_mode ? "DEMO" : "LIVE"} hint="Market data environment" />
            <Metric label="LLM provider" value={titleCase(report.llm_provider || "N/A")} hint={report.llm_model || "Configured provider"} />
            <Metric label="Currency" value={currency || "N/A"} hint="Market data currency" />
          </section>

          <section className={`instrument-banner ${instrumentBannerClass}`}>
            {instrumentBlocked ? <AlertCircle size={19} /> : <ShieldCheck size={19} />}
            <div>
              <strong>
                {instrumentBlocked
                  ? `RESEARCH BLOCKED · ${instrumentStatus}`
                  : instrumentVerified
                    ? "INSTRUMENT VERIFIED"
                    : "DEMO MODE · SYNTHETIC DATA"}
              </strong>
              <p>
                {report.instrument_message ||
                  (instrumentBlocked
                    ? "The listing could not be verified. Research agents were not run."
                    : instrumentVerified
                      ? "The selected ticker and exchange were verified."
                      : "This report uses synthetic sample data. The instrument listing is unverified.")}
              </p>
            </div>
          </section>

          {report.memo_summary && (
            <section className="summary-panel">
              <div className="summary-label"><CheckCircle2 size={17} /> WORKFLOW SUMMARY</div>
              <p>{report.memo_summary}</p>
            </section>
          )}

          <MarketPanel agent={marketAgent} />

          <div className="two-column">
            <section className="panel">
              <SectionTitle icon={Newspaper} title="News intelligence" subtitle="Retrieved news and sentiment assessment" />
              <Metric label="Overall sentiment" value={sentiment ? titleCase(sentiment) : "N/A"} />
              <p className="muted small">{newsAgent?.summary || "No news summary available."}</p>
              <div className="article-list">
                {news.slice(0, 5).map((article, i) => (
                  <div className="article" key={article.url || i}>
                    <strong>{article.title || "Untitled article"}</strong>
                    <p>{article.source || article.publisher || "News source"} {article.published_at ? `· ${article.published_at}` : ""}</p>
                    {article.url && <a href={article.url} target="_blank" rel="noreferrer">Read source ↗</a>}
                  </div>
                ))}
                {news.length === 0 && <div className="empty-state">No news articles were returned for this run.</div>}
              </div>
            </section>

            <section className="panel">
              <SectionTitle icon={Building2} title="Fundamental snapshot" subtitle="Reported financial and valuation metrics" />
              <div className="data-list">
                {Object.entries(metrics).filter(([, v]) => v != null).slice(0, 12).map(([key, value]) => (
                  <div className="data-row" key={key}>
                    <span>{titleCase(key)}</span>
                    <strong>{typeof value === "number" ? number(value) : String(value)}</strong>
                  </div>
                ))}
                {Object.keys(metrics).length === 0 && <div className="empty-state">Fundamental metrics unavailable.</div>}
              </div>
            </section>
          </div>

          <section className="panel">
            <SectionTitle icon={Globe2} title="Macroeconomic context" subtitle="Country-level indicators from the macro data provider" />
            {macroIndicators.length > 0 ? (
              <div className="macro-grid">
                {macroIndicators.map((item, i) => (
                  <div className="macro-item" key={item.name || item.indicator || i}>
                    <span>{titleCase(item.name || item.indicator || "Indicator")}</span>
                    <strong>{item.value != null ? `${number(item.value)}${item.unit ? ` ${item.unit}` : ""}` : "Unavailable"}</strong>
                    <small>{item.year || item.date || ""}</small>
                  </div>
                ))}
              </div>
            ) : <div className="empty-state">Macroeconomic indicators unavailable for this run.</div>}
          </section>

          <MLPanel agent={mlAgent} />

          <section className="panel">
            <SectionTitle icon={Activity} title="Agent execution log" subtitle="Status and data freshness for each specialist" />
            <div className="execution-list">
              {agents.map(agent => (
                <div className="execution-row" key={agent.agent_name}>
                  <div>
                    <strong>{AGENT_META[getAgentKey(agent.agent_name)]?.title || titleCase(agent.agent_name)}</strong>
                    <span>{titleCase(agent.data_freshness || "unknown")} data</span>
                  </div>
                  <Status value={agent.status} />
                </div>
              ))}
            </div>
          </section>

          <footer className="report-footer">
            <p>{report.disclaimer || "For educational research and decision-support purposes only. Not personalized financial advice."}</p>
            <p>Generated by The Research Desk · AI-assisted, evidence-oriented analysis</p>
          </footer>
        </>
      )}

      {!report && !loading && (
        <div className="welcome-panel">
          <div className="welcome-icon"><BrainCircuit size={28} /></div>
          <h2>Your research workspace is ready.</h2>
          <p>Enter a ticker above to run the five-agent research workflow and generate a structured report.</p>
          <div className="agent-preview">
            {Object.entries(AGENT_META).map(([key, item]) => {
              const Icon = item.icon;
              return <div key={key}><Icon size={17} /><span>{item.title}</span></div>;
            })}
          </div>
        </div>
      )}

      <footer className="app-footer">
        THE RESEARCH DESK <span>·</span> EDUCATIONAL DECISION SUPPORT SYSTEM
      </footer>
    </main>
  );
}