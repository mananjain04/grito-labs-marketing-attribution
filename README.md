# Grito Labs — Multi-Channel Marketing Attribution & ROI Analytics

End-to-end **SQL & Marketing Analytics** solution for **Techfest IIT Bombay Corporate Project — Grito Labs (Task 1)**.  
Combines production-grade SQL attribution modeling (CTEs, window functions, `STRING_AGG`), a pre-executed Jupyter Notebook, a **7-slide Executive PDF Deck**, methodology documentation, and an interactive offline-safe HTML dashboard.

> **Quick Links:** [Executive PDF Deck](docs/Grito_Labs_Executive_Deck.pdf) · [SQL Queries](sql/attribution_analysis.sql) · [Jupyter Notebook](notebooks/attribution_analysis.ipynb) · [Methodology & ER Diagram](docs/METHODOLOGY.md) · [Interactive Dashboard](dashboard/index.html)

---

## Executive Summary (H1 2026)

| Metric | Baseline | After Reallocation (Fixed Budget) | Change |
|---|---:|---:|---:|
| **Total Spend** | `$103,000.01` | `$103,000.01` | `$0` (budget-neutral) |
| **Total Revenue** | `$359,235.39` | **`$428,190.54`** | **`+$68,955.15 (+19.19%)`** |
| **Blended ROAS** | `3.49×` | **`4.16×`** | **`+0.67×`** |
| **Conversions / Users** | `1,522 / 4,500` | — | `13,355` touchpoints |
| **Blended CAC / Avg CLV** | `$67.67 / $316+` | — | Reconciliation diff: **`$0.00`** |

### Key Analytical Insights
- **Last-Touch hides discovery value:** `Social Media` appears unprofitable under Last-Touch (`0.97× ROAS`) but drives the **#1 first-touch acquisition volume** (`4.64× FT ROAS`, 494 first-touch conversions) and feeds `Social Media -> Paid Search` (55 conversions) and `Social Media -> Email Marketing` (46 conversions).
- **Clear reallocation target:** `Display Ads` underperforms across every model (`0.22× LT`, `1.31× Position-Based ROAS`, `$178.59 PB CAC`).
- **Budget-neutral recommendation (`α = 0.85` diminishing returns):** Shift **`$15,000`** from Display Ads and **`$2,000`** from Social Media into **Paid Search (`+$7,500`)**, **Email Marketing (`+$5,000`)**, and **Organic Content (`+$4,500`)**.

---

## Visual Highlights

### 1. Attribution Model Comparison (`First-Touch`, `Last-Touch`, `Linear`, `Position-Based 40/20/40`)
![Attribution Comparison](outputs/charts/01_attribution_comparison.png)

### 2. Top Converting Customer Journey Paths
![Top Journey Paths](outputs/charts/03_top_journey_paths.png)

### 3. Budget-Neutral Reallocation & Projected Revenue Lift
![Budget Reallocation](outputs/charts/04_budget_reallocation.png)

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
├── notebooks/
│   └── attribution_analysis.ipynb      # Pre-executed Jupyter Notebook walkthrough
├── scripts/
│   ├── build_all.py                    # End-to-end runner: data -> SQLite -> SQL -> CSV -> charts -> JSON
│   ├── build_dashboard.py              # Builds offline-safe interactive HTML dashboard
│   ├── build_deck.py                   # Builds 7-slide Executive Presentation PDF
│   └── build_notebook.py               # Builds pre-executed Jupyter Notebook
├── outputs/
│   ├── 01_data_quality_checks.csv ... 09_budget_reallocation.csv
│   └── charts/                         # 5 high-resolution PNG visualizations
├── docs/
│   ├── Grito_Labs_Executive_Deck.pdf   # 7-slide executive presentation deck
│   └── METHODOLOGY.md                  # ER diagram, formulas, attribution logic, assumptions & limitations
└── dashboard/
    ├── data.json
    └── index.html                      # Interactive dashboard (open locally in any browser)
```

---

## How to Reproduce

```bash
python scripts/build_all.py
python scripts/build_dashboard.py
python scripts/build_deck.py
python scripts/build_notebook.py
```

*Note: Because no raw CSV was bundled in `PS_Grito_labs.pdf`, a reproducible synthetic star-schema dataset (`seed=42`) was engineered to reflect realistic EdTech/Analytics multi-channel funnel dynamics. All modeling assumptions and limitations are transparently documented in `docs/METHODOLOGY.md`.*
