# API_SETUP.md — External Data & LLM Providers

## Summary: Which Keys Do You Need Now?
- **Immediate MVP / Demo Mode:** **Zero API keys required.** Set `DEMO_MODE=true` and `LLM_PROVIDER=mock`.
- **Optional Live LLM:** Add `GEMINI_API_KEY` (free tier) or `OPENROUTER_API_KEY` when testing Milestone 6.

---

## Provider Reference

| Provider | Purpose | API Key Required? | Env Variable | Official Docs |
| :--- | :--- | :--- | :--- | :--- |
| **Mock LLM** | Offline deterministic LLM responses | No | `LLM_PROVIDER=mock` | Built-in |
| **Google Gemini** | News sentiment & memo synthesis | Yes (Free tier available) | `GEMINI_API_KEY` | https://ai.google.dev/ |
| **OpenRouter** | Alternative LLM gateway | Yes | `OPENROUTER_API_KEY` | https://openrouter.ai/docs |
| **yfinance** | Historical prices & fundamentals | No | None | https://github.com/ranaroussi/yfinance |
| **GDELT Doc API** | Global financial news search | No | None | https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/ |
| **RSS Feeds** | Financial news fallback | No | None | Public RSS endpoints |
| **World Bank API** | Macroeconomic indicators (GDP, CPI) | No | None | https://datahelpdesk.worldbank.org/knowledgebase/topics/125589 |

---

## Free-Tier Limitations & Expected Failure Modes

1. **yfinance**: Unofficial Yahoo Finance wrapper. May return HTTP 429 (rate limit), delayed quotes, or missing fundamental statements for some NSE tickers.
   - *Fallback:* Return explicit `unavailable` fields or fall back to labeled `sample` data only when `DEMO_MODE=true`.
2. **GDELT / RSS**: Network timeouts or sparse results for niche tickers.
   - *Fallback:* Deduplicate available articles; if zero articles return, mark news coverage low in Reliability Score.
3. **World Bank API**: Annual/quarterly macro series have natural publication lag (not real-time).
   - *Fallback:* Record exact indicator year/date and mark freshness accordingly.
4. **Gemini / OpenRouter**: Free-tier RPM/TPM quota limits, network timeouts, or invalid JSON output.
   - *Fallback:* Bounded retries -> deterministic rule-based fallback for News/Synthesis -> never crash the pipeline.
