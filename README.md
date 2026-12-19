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



# First version: one question, end to end

> Analyze NVDA. What changed since the last earnings report?

The goal is to help me research stocks and make my own investment decisions, not to
find trades automatically. US stocks only, and no real-money account. IBKR paper
trading may come later.

The agent should:

1. Fetch the latest and historical financials.
2. Compare revenue, margins, and growth.
3. Search recent related news.
4. Write up the investment thesis and risks, with sources.

| Day | Deliverable | Suggested branch |
| --- | --- | --- |
| 1 | Financials for 5 stocks: SEC EDGAR → DuckDB | `feature/edgar-fundamentals` |
| 2 | Financial analysis functions (growth, margins, Q4) | `feature/financial-analysis` |
| 3 | LLM with tool calling | `feature/llm-tool-calling` |
| 4 | Research report with news and sources | `feature/research-report` |
| 5 | MLflow evaluation and a Streamlit UI | `feature/eval-and-ui` |

The rest of MVP 1 (scheduling, Docker, 20+ tickers, VM deployment) follows this
first version.

# Local setup

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp -n .env.example .env   # -n: never overwrite an existing .env

pytest
PYTHONPATH=src python -m stock_agent.main           # download financials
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
- [ ] Unit tests for core logic
- [ ] Run pipeline in Docker
- [ ] Reproducible local setup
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