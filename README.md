# US Federal Contracts & Grants Intelligence (USASpending.gov & Grants.gov, MCP-Ready)

Zero-browser, zero-API-key regulatory & procurement intelligence Actor querying **official US federal APIs** (`api.usaspending.gov` and `api.grants.gov`) for:
- **Federal Contract Awards** (`Award ID`, recipient name, USD award amount, awarding agency & sub-agency, start/end dates, NAICS code, description, direct USASpending URL)
- **Federal Grant Opportunities** (open/forecasted grants, opportunity number, agency, close date, CFDA numbers, direct Grants.gov URL)
- **LLM-ready Markdown summaries** built for **GovCon agencies, B2B sales teams, startups chasing non-dilutive funding, research universities, n8n, Clay, and MCP agents**.

## Modes
- **`both`** — queries BOTH Grants.gov and USASpending.gov for the same keyword and merges results.
- **`contracts`** — filters federal contract awards by keyword, recipient, minimum USD award amount, and date range (sorted largest first).
- **`grants`** — filters open or forecasted US federal grant opportunities by keyword, status, and agency code (`NSF`, `DOD`, `HHS`, `DOE`, `NASA`, etc.).

## Example Input
```json
{
  "mode": "both",
  "keyword": "artificial intelligence",
  "oppStatuses": "posted",
  "minAwardAmount": 100000,
  "limit": 15,
  "includeMarkdownSummary": true
}
```

## Pricing (Pay Per Event)
- `actor-start`: `$0.001` per run (`$1.00 / 1,000` runs)
- `contract-record`: `$0.004` per federal contract record (`$4.00 / 1,000`)
- `grant-record`: `$0.004` per federal grant record (`$4.00 / 1,000`)
