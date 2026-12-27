# Multi-Channel Marketing Analytics & Attribution Framework

**Organization:** Grito Labs (Techfest IIT Bombay — Corporate Project Task 1)  
**Analysis Window:** H1 2026 (`2026-01-01` to `2026-06-30`)  
**Tech Stack:** SQLite 3.50 (ANSI SQL CTEs & Window Functions), Python (`pandas`, `numpy`, `matplotlib`), Interactive HTML Dashboard

---

## 1. Executive Summary

Across **4,500 users**, **13,355 multi-channel touchpoints**, and **$103,000.01** in marketing spend, **1,522 users converted**, generating **$359,235.39** in direct revenue (**3.49× blended ROAS**, **$67.67 blended CAC**, **$316+ average CLV**).

Traditional **Last-Touch attribution** dramatically misallocates credit—over-crediting closing channels (`Email Marketing` at 12.09×, `Paid Search` at 5.34×) while under-crediting top-of-funnel discovery (`Social Media` at 0.97× vs. **4.64× First-Touch** and **2.84× Position-Based**).

Applying a **budget-neutral reallocation** (keeping total spend fixed at **$103,000.01**) with a conservative diminishing-returns elasticity (`α = 0.85`):
- **Cut:** `Display Ads` (`-$15,000`, -44%) and `Social Media` tail (`-$2,000`, -8%)
- **Scale:** `Paid Search` (`+$7,500`, +27%), `Email Marketing` (`+$5,000`, +53%), and `Organic Content` (`+$4,500`, +69%)
- **Projected Impact:** Revenue increases from **$359,235.39 → $428,190.54** (**+$68,955.15 / +19.19%**), lifting blended ROAS from **3.49× → 4.16×**.

---

## 2. Data Model & Schema (Star Schema)

The dataset is modeled after an EdTech/Data Analytics platform using a normalized 4-table schema loaded into SQLite (`data/marketing.db`):

```mermaid
erDiagram
    CAMPAIGNS ||--o{ CHANNEL_DAILY_METRICS : "tracks daily"
    CAMPAIGNS ||--o{ TOUCHPOINTS : "generates"
    CUSTOMERS ||--o{ TOUCHPOINTS : "interacts via"

    CAMPAIGNS {
        string campaign_id PK
        string campaign_name
        string channel
        string objective
        date start_date
        date end_date
        float budget_usd
    }
    CUSTOMERS {
        string user_id PK
        date acquisition_date
        string cohort_month
        string segment
        string region
        int converted
        float lifetime_value_usd
    }
    CHANNEL_DAILY_METRICS {
        date date
        string channel
        string campaign_id FK
        int impressions
        int clicks
        float spend_usd
    }
    TOUCHPOINTS {
        string touchpoint_id PK
        string user_id FK
        datetime timestamp
        string channel
        string campaign_id FK
        string touchpoint_type
        int session_duration_sec
        float cost_usd
        int converted
        float revenue_usd
    }
```

### Data Source & Reproducibility
Because no raw dataset was bundled in `PS_Grito_labs.pdf`, a reproducible synthetic dataset (`data/generate_data.py`, fixed seed `42`) was engineered with realistic funnel behavior:
- **Social Media & Display Ads** weighted toward early discovery (First-Touch).
- **Email Marketing & Organic Content** weighted toward nurture and closing efficiency with higher CLV retention.
- **Paid Search** balanced across mid-funnel intent and Last-Touch conversions.

### Data Quality Validation (`sql/attribution_analysis.sql` → `01_data_quality_checks.csv`)
All three core tables (`touchpoints`, `channel_daily_metrics`, `customers`) passed zero-null primary key checks, zero duplicate ID checks, and date-range validation (`2026-01-01` to `2026-06-30`).

---

## 3. KPI Definitions

| KPI | Formula | Purpose |
|---|---|---|
| **CTR** | `Clicks / Impressions × 100` | Ad creative relevance & targeting quality |
| **CPC** | `Spend / Clicks` | Cost efficiency of driving traffic |
| **Click CVR** | `Conversions / Clicks × 100` | Post-click conversion efficiency |
| **User CVR** | `Conversions / Unique Users Reached × 100` | Funnel effectiveness per unique user |
| **CAC** | `Spend / Attributed Conversions` | Cost to acquire one paying customer |
| **ROAS** | `Attributed Revenue / Spend` | Gross revenue return per dollar spent |
| **CLV** | `AVG(lifetime_value_usd)` of converted users | Long-term customer revenue potential |
| **CLV:CAC** | `Avg CLV / CAC` | Sustainable unit economics ratio |

---

## 4. Attribution Methodology

Four deterministic rule-based models were implemented in pure SQL using window functions (`ROW_NUMBER()`, `COUNT() OVER`) in `sql/attribution_analysis.sql`:

1. **First-Touch Attribution:** Assigns **100%** credit to the earliest recorded touchpoint (`rn_asc = 1`). Reveals demand generation and discovery channels.
2. **Last-Touch Attribution:** Assigns **100%** credit to the final touchpoint before conversion (`rn_desc = 1`). Reveals direct closing channels but systematically ignores assists.
3. **Linear Attribution:** Distributes credit **equally** (`1 / N`) across all `N` touchpoints in the converting user's journey. Ensures no assisting touchpoint is zeroed out.
4. **Position-Based (U-Shaped: 40% / 20% / 40%) Attribution:** *(Primary Decision Model)*
   - 1-touch journey: `100%` to the single touchpoint.
   - 2-touch journey: `50%` First / `50%` Last.
   - ≥3-touch journey: `40%` First, `40%` Last, `20% / (N - 2)` to each intermediate assist touchpoint.
   - **Business Justification:** Balances credit between **acquisition** (`Social Media`, `Paid Search`) and **closing** (`Email Marketing`, `Paid Search`) while still rewarding nurture touchpoints.

### Reconciliation Guarantee
Query `07_attribution_reconciliation` empirically verifies that **every model sums to exact actual total revenue (`$359,235.39`)**, ensuring zero double-counting or revenue leakage.

---

## 5. Channel Performance Summary

| Channel | Spend | LT Conv | LT ROAS | FT ROAS | Linear ROAS | Position-Based ROAS | PB CAC |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Organic Content** | $6,500.06 | 268 | 9.74× | 8.26× | 10.05× | **9.49×** | $24.84 |
| **Email Marketing** | $9,499.94 | 492 | 12.09× | 2.94× | 8.51× | **7.91×** | $29.41 |
| **Paid Search** | $28,000.01 | 629 | 5.34× | 2.92× | 3.40× | **3.82×** | $62.69 |
| **Social Media** | $24,999.99 | 97 | 0.97× | 4.64× | 2.88× | **2.84×** | $83.25 |
| **Display Ads** | $34,000.01 | 36 | 0.22× | 2.34× | 1.35× | **1.31×** | $178.59 |

---

## 6. Budget Reallocation & Diminishing Returns

To avoid unrealistic linear scaling assumptions, projected revenue under the new spend allocation uses a conservative **power-law diminishing returns model** (`α = 0.85`):

$$\text{Projected Revenue}_c = \text{Current PB Revenue}_c \times \left(\frac{\text{Recommended Spend}_c}{\text{Current Spend}_c}\right)^{0.85}$$

| Channel | Current Spend | Change | Recommended Spend | Current PB Rev | Projected Rev | Projected ROAS |
|---|---:|---:|---:|---:|---:|---:|
| **Organic Content** | $6,500.06 | +$4,500 | $11,000.06 | $61,671.88 | $96,448.00 | 8.77× |
| **Email Marketing** | $9,499.94 | +$5,000 | $14,499.94 | $75,174.56 | $107,688.53 | 7.43× |
| **Paid Search** | $28,000.01 | +$7,500 | $35,500.01 | $106,882.41 | $130,772.37 | 3.68× |
| **Social Media** | $24,999.99 | -$2,000 | $22,999.99 | $70,999.03 | $66,141.20 | 2.88× |
| **Display Ads** | $34,000.01 | -$15,000 | $19,000.01 | $44,507.51 | $27,140.44 | 1.43× |
| **Total** | **$103,000.01** | **$0** | **$103,000.01** | **$359,235.39** | **$428,190.54** | **4.16×** |

---

## 7. Data-Driven Markov Chain Attribution (Removal Effect)

Implemented in `scripts/markov_attribution.py` using exact absorbing Markov chain algebra (**no Monte Carlo sampling noise**):
- Consecutive duplicate channel repeats are collapsed (`A -> A -> B` → `A -> B`).
- Transient states (`(start)` + 5 channels) and absorbing states (`(conversion)`, `(null)`) yield $B = (I - Q)^{-1}R$.
- Baseline conversion probability matches the exact empirical conversion rate: **`33.8222%`** (`1,522 / 4,500`).
- Removal effect per channel $c$: $RE_c = 1 - \frac{P(\text{conv} \mid -c)}{P(\text{conv})}$.

| Channel | Prob w/o Ch. | Removal Effect | Share (%) | Markov Rev | Markov ROAS | Markov CAC |
|---|---:|---:|---:|---:|---:|---:|
| **Organic Content** | 20.16% | 40.39% | 17.89% | $64,281.73 | **9.89×** | $23.87 |
| **Email Marketing** | 17.08% | 49.51% | 21.93% | $78,796.53 | **8.29×** | $28.46 |
| **Paid Search** | 14.34% | **57.59%** | 25.52% | $91,667.85 | **3.27×** | $72.09 |
| **Social Media** | 18.64% | 44.89% | 19.89% | $71,450.96 | **2.86×** | $82.58 |
| **Display Ads** | 22.55% | 33.32% | 14.76% | $53,038.32 | **1.56×** | $151.31 |

---

## 8. Elasticity Sensitivity Analysis

| Scenario | Elasticity (`α`) | Fixed Budget | Projected Rev | Lift ($) | Lift (%) | Blended ROAS | Lowest-ROAS Channel |
|---|---:|---:|---:|---:|---:|---:|---|
| **Conservative** | 0.70 | $103,000.01 | $412,988.05 | +$53,752.66 | +14.96% | 4.01× | Display Ads (1.56×) |
| **Base Case** | 0.85 | $103,000.01 | $428,190.53 | +$68,955.14 | +19.19% | 4.16× | Display Ads (1.43×) |
| **Optimistic / Linear** | 1.00 | $103,000.01 | $444,810.34 | +$85,574.95 | +23.82% | 4.32× | Display Ads (1.31×) |

*Robustness finding:* **Display Ads** remains the lowest-ROAS channel under **all 5 attribution models** and **all 3 elasticity scenarios**.

---

## 9. Automated Verification (`pytest`)

`tests/test_integrity.py` runs 7 automated checks verifying:
- Existence & non-emptiness of all required datasets, outputs, charts, PDF deck, notebook, and dashboard files
- Zero nulls, zero duplicate IDs, and foreign-key referential integrity in `marketing.db`
- Exact revenue reconciliation (`$0.00` discrepancy) across **all 5 attribution models**
- Markov transition matrix row sums (`= 1.0`) and exact baseline probability match
- Budget neutrality (`SUM(spend_delta) = 0.0`), sensitivity monotonicity, and Display Ads robustness
- Valid notebook JSON (`nbformat 4.5`) and zero broken image links across all 7 embedded dashboard charts

---

## 10. Key Assumptions & Limitations

1. **Deterministic lookback window:** All recorded touchpoints prior to conversion inside H1 2026 are included; offline/word-of-mouth touchpoints are unobserved.
2. **June right-censoring:** Simulated user cohorts enter between `2026-01-01` and `2026-06-15`, leaving fewer multi-week journeys completing before `2026-06-30`.
3. **Rule-based + algorithmic synergy:** Rule-based SQL models provide transparency, while Markov Chain provides data-driven path valuation; Shapley Value scoring and **geo-holdout A/B incrementality tests** are recommended before full live budget commitment.
4. **Synthetic dataset:** While structurally realistic, numbers should be recalibrated on live Grito Labs CRM/ad-platform logs in production.
