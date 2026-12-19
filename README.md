# Stock Agent
I am building a **production-style AI Stock Research Agent** as both a useful personal investment research tool and a side project for developing stronger **AI Engineering, MLE, Data Engineering, and Software Engineering** skills.

When helping me with this project, do not optimize only for getting features working. Help me learn and practice **production engineering habits** including Git workflows, Linux, Docker, testing, deployment, CI/CD, debugging, and system design.

# Roadmap
## MVP 1 — Production Data Pipeline
Build a reliable pipeline for collecting and storing market data.

## MVP 2 — AI Research Agent
Build an evidence-grounded AI agent for stock research.

## MVP 3 — Portfolio Copilot
Build a personalized portfolio monitoring and research system.

# First version

The goal is to help me research stocks and make my own investment decisions, not to
trade automatically. US stocks only, and no real-money account. IBKR paper trading
may come later.

It should answer two questions:

> Analyze NVDA. What changed since the last earnings report?

> Does the evidence lean long, lean short, or show no clear edge?

## Build order

| Step | Deliverable | Branch | Status |
| --- | --- | --- | --- |
| 1 | Financials for 5 stocks: SEC EDGAR → DuckDB | `feature/edgar-fundamentals` | Done |
| 2 | Quarterly analysis: growth, margins, calculated Q4 | `feature/financial-analysis` | Done |
| 3 | Daily prices | `feature/price-storage` | Done |
| 4 | Scorecard: revenue growth, operating margin change, price trend | `feature/signal-scorecard` | Next |
| 5 | Macro data and event calendar | `feature/macro-and-events` | Planned |
| 6 | News | `feature/news-storage` | Planned |
| 7 | LLM report with tool calling and sources | `feature/research-report` | Planned |
| 8 | Report evaluation with MLflow | `feature/report-evaluation` | Planned |
| 9 | Report page on my personal website | `feature/website-report` | Planned |

The rest of MVP 1 (scheduling, Docker, 20+ tickers, VM deployment) follows this
first version.

## Architecture

```text
Raw data                              Calculated       Output

financial_facts (done)     ┐
daily_prices (done)        ├────────→ signals ──┐
macro_observations         ┘                    ├──→ LLM report → report.json → website
events ─────────────────────────────────────────┤
news_articles + news_tickers ───────────────────┘
```

| Table | One row per | Status |
| --- | --- | --- |
| `financial_facts` | ticker, metric, period | Done |
| `daily_prices` | ticker, day | Done |
| `signals` | day, ticker, factor | Planned |
| `macro_observations` | data series, period, release date | Planned |
| `events` | scheduled event | Planned |
| `news_articles` | article | Planned |
| `news_tickers` | article, ticker | Planned |

## Design decisions

**Scorecard**

- Python calculates the scores. The LLM explains them and never does the math.
- Each factor scores -1, 0, or +1, with a reason and a source. Start with a few
  equally weighted factors, because many tuned weights would only fit the past.
- Market-wide factors such as rates are stored once, under the ticker `MARKET`.
- Each day adds new rows, so past scores can be reviewed and tested.
- The long/short view is calculated from the scores, not stored separately.
- A short view needs stronger evidence, because short losses are unlimited and
  borrowing shares costs money.

**Events**

- Earnings, CPI releases, Fed meetings, and quadruple witching (四巫日) are risk
  warnings. They never count toward long or short.

**News**

- Store every relevant article, remove exact duplicates, and filter when reading.
- Relevance and sentiment belong to an article and ticker pair, because the same
  news can be good for one company and bad for another.
- News gives the report context and is not part of the score at first.

**Testing the scores**

- Use only data that was public on the day being tested. October CPI, for example,
  is not known until November.
- Compare results with holding the S&P 500, then paper trade, before relying on them.

**Website**

- Start with a read-only page built from a daily `report.json`. API keys stay out of
  the browser, and portfolio data stays off the public page.

## Known limitations

- Calculated Q4 figures can be wrong if a company restated its annual total but not
  its quarters.
- Net income can swing because of investment gains or losses, so compare it with
  operating income.
- Alpha Vantage's free plan returns only the latest 100 trading days. Older days stay
  in the database, so history grows as the pipeline runs.
- Prices are not adjusted for stock splits, so a split looks like a sudden price drop.
  The price trend factor must handle this.

# Local setup

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp -n .env.example .env   # -n: never overwrite an existing .env

pytest
PYTHONPATH=src python -m stock_agent.main           # download financials and prices
PYTHONPATH=src python -m stock_agent.analyze NVDA   # what changed last quarter
```

Data is saved to `data/stock_agent.duckdb`. Running the pipeline again updates
existing rows instead of duplicating them.

## MVP 1 — Production Data Pipeline

### OKR 1: Build a reliable, reproducible stock-data pipeline

- [ ] Support 20+ tickers
- [ ] Daily scheduled run
- [ ] Logging and error handling
- [ ] Retry recoverable failures
- [x] Unit tests for core logic
- [ ] Run pipeline in Docker
- [x] Reproducible local setup
- [ ] Deploy to Ubuntu VM

## Github Issue
#1 Set up Python project structure

#2 Implement market data ingestion

#3 Add DuckDB storage

#4 Support configurable ticker list

#5 Add logging and error handling

#6 Add retry mechanism

#7 Add unit tests

#8 Dockerize pipeline

#9 Add daily scheduler

#10 Deploy to Ubuntu VM

## deployment workflow
GitHub Issue #2
      ↓
feature/market-data-ingestion
      ↓
code
      ↓
test
      ↓
commit
      ↓
PR
      ↓
Squash Merge
      ↓
Issue #2 closed
      ↓
delete branch

## relationship between issue and PR
MVP 1
└── OKR 1
    │
    ├── Issue #1
    │    └── feature/project-setup
    │         ├── commit
    │         └── commit
    │
    ├── Issue #2
    │    └── feature/market-data-ingestion
    │
    └── Issue #3
         └── feature/duckdb-storage
