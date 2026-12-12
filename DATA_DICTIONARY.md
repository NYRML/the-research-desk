# DATA_DICTIONARY.md — Core Schemas & Fields

| Field | Type | Description |
| :--- | :--- | :--- |
| `ticker` | `string` | Original ticker entered by user (e.g., `RELIANCE`, `AAPL`) |
| `normalized_ticker` | `string` | Exchange-normalized ticker (e.g., `RELIANCE.NS`, `AAPL`) |
| `exchange` | `string` | Selected exchange (`NSE`, `NASDAQ`, `NYSE`) |
| `period` | `string` | Analysis window (`3mo`, `6mo`, `1y`, `2y`, `5y`) |
| `data_freshness` | `enum` | `live`, `delayed`, `historical`, `sample`, `unavailable` |
| `retrieved_at` | `datetime` | UTC ISO-8601 retrieval timestamp |
| `reliability_score` | `object` | Overall `0-100` score + `source_quality`, `freshness`, `coverage`, `agreement` |
