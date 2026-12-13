# trade-triage-data

[![CI](https://github.com/ronyGralnic/trade-triage-data/actions/workflows/ci.yml/badge.svg)](https://github.com/ronyGralnic/trade-triage-data/actions/workflows/ci.yml)
[![Monthly data refresh](https://github.com/ronyGralnic/trade-triage-data/actions/workflows/refresh.yml/badge.svg)](https://github.com/ronyGralnic/trade-triage-data/actions/workflows/refresh.yml)

**Live dashboard: https://ronygralnic.github.io/trade-triage-data/** · [data catalog](https://ronygralnic.github.io/trade-triage-data/catalog/)

A supply-chain analyst has a government list of 2,000+ "critical" products and must pick 20 to work
on first. This project ranks them by combining three open sources: **is it critical** (the US
critical-supply-chain list), **is world supply concentrated** (CEPII BACI trade flows), and **is it
bought from geopolitically distant countries** (UN General Assembly voting). It answers one question
on the way: *is China's supply chain more exposed than America's?*

![dashboard](docs/screenshot.png)

## Numbers

Every number below is read from [`results/results.json`](results/results.json) by `triage readme`;
CI fails if they drift apart.

<!-- numbers:start -->
| Number | Value |
|---|---|
| Data | **synthetic** (generated files) |
| CHN imports critical + concentrated + distant, 2024 | 0.0% |
| USA imports critical + concentrated + distant, 2024 | 0.7% |
| More exposed economy | USA |
| Threshold pairs where that holds | 65% of 40 |
| Distance threshold (fitted on US distant share) | 3.55 |
| US distant share after fitting (target) | 15.3% (14%) |
| Early warning, average precision: model / level baseline | 0.797 / 0.587 |
<!-- numbers:end -->

## How it works

```mermaid
flowchart LR
  S[BACI · UN votes · US list · HS concordance] -->|fetch + SHA-256| R[(raw)]
  R -->|DuckDB 2.0| L[(Parquet lake)]
  L -->|dbt: models + data tests| W[(warehouse)]
  W --> C[calibrate] & M[early-warning model] & T[top-20 + explanations]
  C & M & T --> J[results.json] --> D[dashboard + catalog]
```

More in [docs/architecture.md](docs/architecture.md) and the decisions in [docs/adr](docs/adr).

1. **Concentrated:** the top 3 exporters hold at least 90% of world exports (Europe-30 counted as one).
2. **Distant:** more than half of an importer's purchases of the product come from partners whose UN
   ideal point is further away than a threshold. The threshold is fitted on **one** published number
   (the US distant share) and every other published number is an out-of-sample check.
3. **Early warning:** gradient boosting predicts which products become concentrated within 3 years,
   tested on later years only, against the rule "already close to the line".
4. **Explanations:** a local open model (Ollama, structured outputs) rephrases the facts; four automatic
   checks reject any answer with a number or a country that is not in the facts.

## Run it

```bash
uv sync --locked --all-groups
uv run triage all --synthetic       # whole pipeline on a synthetic world, ~1 minute, no download
uv run pytest                       # tests + coverage floor
docker compose up                   # same, in Docker; dashboard on http://localhost:8000
```

Real data: `uv run triage fetch`, place the two manual files (see `config/sources.toml`), then
`uv run triage lock` and `uv run triage all`. The monthly workflow does this on its own and opens a
pull request.

## How do we know the numbers are right?

- Every raw file is pinned by SHA-256; a changed source stops the run.
- 40 dbt data tests: unique grains, shares between 0 and 1, "the money survives every join",
  Europe never imports from itself, 99% of the critical list converts to HS 1992.
- The replication table compares our 2024 numbers with McKinsey Global Institute's, out of sample.
- The early-warning model is scored on years it never saw, against a baseline.
- Explanations are checked against their facts before they are shown.

## What's new here

**DuckDB 2.0 (LTS, October 2026)**, [announcement](https://duckdb.org/2026/10/21/announcing-duckdb-200).
`NEAREST` joins match each trade year to the nearest UN session; a statement **trigger** keeps the
history of every source version the warehouse loaded; `$variables` carry the country and year into
the top-20 query. *Question to learn from:* why does `con.sql("SELECT $year")` fail in Python while
`con.execute("SELECT $year")` works?

## How AI was used

Cursor's agent wrote first drafts of several modules; I reviewed every diff. The clearest catch:
the agent's model evaluation used a random split, which leaks the future into training; I replaced
it with a time split and a stronger baseline ([docs/ai-review.md](docs/ai-review.md)). A real join
bug that I wrote myself was caught by data tests ([postmortem](docs/postmortems/2026-12-critical-fanout.md)).

## Data and licences

| Source | Licence |
|---|---|
| [CEPII BACI](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/baci_webpage.html) | Etalab 2.0 |
| [UN General Assembly ideal points](https://doi.org/10.7910/DVN/LEJUQZ) (Bailey, Strezhnev, Voeten) | CC0 / MIT (GitHub copy) |
| [ITA draft list of critical supply chains](https://www.trade.gov/data-visualization/draft-list-critical-supply-chains) | US public domain |
| [UNSD HS conversion tables](https://unstats.un.org/unsd/classifications/Econ) | UNSD |

Comparison figures: McKinsey Global Institute, as reported in the press. Code: MIT.
