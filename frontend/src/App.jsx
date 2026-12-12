import React, { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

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
      .then((res) => res.json())
      .then(setHealth)
      .catch(() => setHealth({ status: "offline" }));
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${API_BASE}/api/v1/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker, exchange, period })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail?.[0]?.msg || "Request failed");
      }
      setReport(data);
    } catch (err) {
      setError(err.message || "Unable to reach backend");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container">
      <header className="header">
        <div>
          <h1 className="title">THE RESEARCH DESK</h1>
          <p className="subtitle">
            Multi-Agent AI Investment Research &amp; Decision Support System
          </p>
        </div>
        <div>
          {health?.status === "ok" ? (
            <span className="badge ok">
              API Online • {health.demo_mode ? "Demo Mode" : "Live Mode"} • LLM: {health.llm_provider}
            </span>
          ) : (
            <span className="badge warn">API Offline / Connecting...</span>
          )}
        </div>
      </header>

      <section className="card">
        <form onSubmit={handleSubmit} className="form-grid">
          <div>
            <label htmlFor="ticker">Stock Ticker</label>
            <input
              id="ticker"
              value={ticker}
              onChange={(e) => setTicker(e.target.value)}
              placeholder="e.g. RELIANCE, TCS, AAPL"
              required
            />
          </div>
          <div>
            <label htmlFor="exchange">Exchange</label>
            <select
              id="exchange"
              value={exchange}
              onChange={(e) => setExchange(e.target.value)}
            >
              <option value="NSE">NSE (India)</option>
              <option value="NASDAQ">NASDAQ (US)</option>
              <option value="NYSE">NYSE (US)</option>
            </select>
          </div>
          <div>
            <label htmlFor="period">Analysis Period</label>
            <select
              id="period"
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
            >
              <option value="3mo">3 Months</option>
              <option value="6mo">6 Months</option>
              <option value="1y">1 Year</option>
              <option value="2y">2 Years</option>
              <option value="5y">5 Years</option>
            </select>
          </div>
          <button type="submit" disabled={loading}>
            {loading ? "Running..." : "Run Research"}
          </button>
        </form>
        <p className="disclaimer">
          Educational research and decision-support only. Not an automated trading platform and not personalized financial advice.
        </p>
      </section>

      {error && (
        <section className="card" style={{ borderColor: "var(--red)" }}>
          <strong>Error:</strong> {error}
        </section>
      )}

      {report && (
        <section className="card">
          <div className="meta-row">
            <span><strong>Ticker:</strong> {report.normalized_ticker}</span>
            <span><strong>Exchange:</strong> {report.exchange}</span>
            <span><strong>Period:</strong> {report.period}</span>
            <span><strong>Run ID:</strong> {report.run_id.slice(0, 8)}</span>
            <span><strong>Timestamp:</strong> {new Date(report.report_timestamp).toLocaleString()}</span>
          </div>
          <p>{report.memo_summary}</p>
          <div style={{ marginTop: 16 }}>
            <strong>Agent Execution Status</strong>
            {report.agents.map((agent) => (
              <div key={agent.agent_name} className="agent-item">
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <strong>{agent.agent_name}</strong>
                  <span className="badge">{agent.status.toUpperCase()} • {agent.data_freshness}</span>
                </div>
                <p className="subtitle" style={{ marginTop: 4 }}>{agent.summary}</p>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
