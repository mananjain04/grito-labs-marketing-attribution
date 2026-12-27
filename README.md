# Grito Labs — Multi-Channel Marketing Attribution & ROI Analytics

End-to-end **SQL, Data-Driven Markov Attribution & Marketing ROI Analytics** framework for **Techfest IIT Bombay Corporate Project — Grito Labs (Task 1)**.  
Combines production SQL attribution models (CTEs, window functions, `STRING_AGG`), an exact absorbing **Markov Chain removal-effect** model, **3-scenario elasticity sensitivity analysis**, automated **`pytest`** integrity checks, a pre-executed Jupyter Notebook, a **9-slide Executive PDF Deck**, and a **live interactive web dashboard**.

> **Live Dashboard:** **[mananjain04.github.io/grito-labs-marketing-attribution/dashboard/](https://mananjain04.github.io/grito-labs-marketing-attribution/dashboard/)**  
> **Quick Links:** [Executive PDF Deck (9 slides)](docs/Grito_Labs_Executive_Deck.pdf) · [SQL Queries](sql/attribution_analysis.sql) · [Markov Model](scripts/markov_attribution.py) · [Jupyter Notebook](notebooks/attribution_analysis.ipynb) · [Methodology & ER Diagram](docs/METHODOLOGY.md) · [Integrity Tests (`pytest`)](tests/test_integrity.py)

---

## Executive Summary (H1 2026)

| Metric | Baseline | Base Case (`α = 0.85`) | Sensitivity Range (`α = 0.70–1.00`) |
|---|---:|---:|---:|
| **Total Spend** | `$103,000.01` | `$103,000.01` (fixed) | `$103,000.01` (budget-neutral) |
| **Total Revenue** | `$359,235.39` | **`$428,190.53`** (`+$68,955.14`) | `$412,988.05 – $444,810.34` |
| **Revenue Lift** | — | **`+19.19%`** | **`+14.96%` to `+23.82%`** |
| **Blended ROAS** | `3.49×` | **`4.16×`** | **`4.01× – 4.32×`** |
| **Conversions / Users** | `1,522 / 4,500` | `33.82%` exact Markov base prob | `13,355` touchpoints |
| **Reconciliation Diff** | **`$0.00`** (all 5 models) | `7/7 pytest` checks passing | Display Ads lowest in **all** scenarios |

### Key Analytical Insights
- **Last-Touch hides discovery value:** `Social Media` looks unprofitable under Last-Touch (`0.97× ROAS`) but drives the **#1 first-touch acquisition volume** (`4.64× FT ROAS`), **2.84× Position-Based ROAS**, and **2.86× Markov Chain ROAS (44.89% removal effect)**.
- **Robust reallocation target:** `Display Ads` is the lowest-ROAS channel across **all 5 attribution models** (`FT`, `LT`, `Linear`, `Position-Based`, `Markov Chain`) and **all 3 elasticity scenarios** (`α = 0.70, 0.85, 1.00`).
- **Budget-neutral recommendation:** Shift **`$15,000`** from Display Ads and **`$2,000`** from Social Media into **Paid Search (`+$7,500`)**, **Email Marketing (`+$5,000`)**, and **Organic Content (`+$4,500`)**.

---

## Visual Highlights

### 1. Attribution Model Comparison (`4 SQL Models + Data-Driven Markov Chain`)
![Attribution Comparison](outputs/charts/01_attribution_comparison.png)

### 2. Markov Chain Removal Effect & Transition Probability Matrix
![Markov Removal Effect](outputs/charts/06_markov_removal_effect.png)

### 3. Top Converting Customer Journey Paths (SQL `STRING_AGG`)
![Top Journey Paths](outputs/charts/03_top_journey_paths.png)

### 4. Budget-Neutral Reallocation & Projected Revenue Lift
![Budget Reallocation](outputs/charts/04_budget_reallocation.png)

### 5. Elasticity Sensitivity Analysis (`α = 0.70, 0.85, 1.00`)
![Sensitivity Analysis](outputs/charts/07_sensitivity_analysis.png)

---

## Repository Structure

```text
grito-labs-marketing-attribution/
├── data/
│   ├── generate_data.py                # Reproducible star-schema dataset generator (seed=42)
│   ├── campaigns.csv                   # 10 campaigns across 5 acquisition channels
│   ├── customers.csv                   # 4,500 users with cohort, segment, region & CLV
│   ├── channel_daily_metrics.csv       # 1,720 daily impression/click/spend rows
│   ├── touchpoints.csv                 # 13,355 multi-channel touchpoint events
│   └── marketing.db                    # Indexed SQLite 3.50 database
├── sql/
│   └── attribution_analysis.sql        # 8 queries: quality, KPIs, campaigns, paths, 4 models, reconciliation
├── scripts/
│   ├── markov_attribution.py           # Exact absorbing Markov Chain attribution (I - Q)^-1 R
│   ├── build_all.py                    # End-to-end runner: data -> SQL -> Markov -> sensitivity -> 7 charts
│   ├── build_dashboard.py              # Builds interactive HTML dashboard (GitHub Pages + offline-safe)
│   ├── build_deck.py                   # Builds 9-slide Executive Presentation PDF
│   └── build_notebook.py               # Builds pre-executed Jupyter Notebook
├── tests/
│   └── test_integrity.py               # 7 automated pytest checks (integrity, reconciliation, Markov math)
├── notebooks/
│   └── attribution_analysis.ipynb      # Pre-executed Jupyter Notebook (18 cells, nbformat 4.5)
├── outputs/
│   ├── 01_data_quality_checks.csv ... 12_sensitivity_analysis.csv
│   └── charts/                         # 7 publication-grade PNG charts
├── docs/
│   ├── Grito_Labs_Executive_Deck.pdf   # 9-slide executive presentation deck
│   └── METHODOLOGY.md                  # ER diagram, formulas, Markov math, sensitivity & limitations
└── dashboard/
    ├── data.json
    └── index.html                      # Live interactive dashboard (served via GitHub Pages)
```

---

## How to Reproduce & Test

```bash
python scripts/build_all.py
python scripts/build_dashboard.py
python scripts/build_deck.py
python scripts/build_notebook.py
python -m pytest tests/test_integrity.py -v
```

*Note: Because no raw CSV was bundled in `PS_Grito_labs.pdf`, a reproducible synthetic star-schema dataset (`seed=42`) was engineered to reflect realistic EdTech/Analytics multi-channel funnel dynamics. All modeling assumptions and limitations are transparently documented in `docs/METHODOLOGY.md`.*
