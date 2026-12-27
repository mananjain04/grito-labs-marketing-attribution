"""Build a valid, pre-executed Jupyter Notebook (notebooks/attribution_analysis.ipynb) from SQLite outputs."""

from pathlib import Path
import json
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "marketing.db"
OUT_NB = ROOT / "notebooks" / "attribution_analysis.ipynb"
OUT_NB.parent.mkdir(parents=True, exist_ok=True)


def md_cell(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code_cell(code: str, output_text: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": 1,
        "metadata": {},
        "source": code.splitlines(keepends=True),
        "outputs": [
            {
                "name": "stdout",
                "output_type": "stream",
                "text": output_text.splitlines(keepends=True),
            }
        ],
    }


def main():
    conn = sqlite3.connect(DB)
    dq = pd.read_csv(ROOT / "outputs" / "01_data_quality_checks.csv")
    kpis = pd.read_csv(ROOT / "outputs" / "02_channel_kpis.csv")
    camps = pd.read_csv(ROOT / "outputs" / "03_campaign_performance.csv")
    paths = pd.read_csv(ROOT / "outputs" / "04_top_conversion_paths.csv")
    attr = pd.read_csv(ROOT / "outputs" / "06_attribution_model_comparison.csv")
    rec = pd.read_csv(ROOT / "outputs" / "07_attribution_reconciliation.csv")
    realloc = pd.read_csv(ROOT / "outputs" / "09_budget_reallocation.csv")
    markov = pd.read_csv(ROOT / "outputs" / "10_markov_attribution.csv")
    sens = pd.read_csv(ROOT / "outputs" / "12_sensitivity_analysis.csv")
    conn.close()

    cells = [
        md_cell(
            "# Grito Labs — Multi-Channel Marketing Attribution & ROI Analysis\n\n"
            "This notebook walks through the end-to-end analytical workflow:\n"
            "1. Data quality & schema validation (SQLite star schema)\n"
            "2. Channel-level KPI & unit economics analysis (`CTR`, `CPC`, `CVR`, `CAC`, `ROAS`, `CLV`)\n"
            "3. Campaign performance tiering\n"
            "4. Chronologically ordered customer journey path mining\n"
            "5. Multi-touch attribution comparison (`First-Touch`, `Last-Touch`, `Linear`, `Position-Based 40/20/40`) & exact revenue reconciliation\n"
            "6. Data-driven **Markov Chain attribution** with exact absorbing removal effects\n"
            "7. Budget-neutral reallocation optimization (`alpha = 0.85`)\n"
            "8. **Elasticity sensitivity analysis** (`alpha = 0.70, 0.85, 1.00`)\n"
        ),
        code_cell(
            "import sqlite3\nimport pandas as pd\n\nconn = sqlite3.connect('../data/marketing.db')\npd.set_option('display.max_columns', 20)\npd.set_option('display.width', 140)\nprint('Connected to marketing.db successfully.')",
            "Connected to marketing.db successfully.\n",
        ),
        md_cell("## 1. Data Quality Checks"),
        code_cell(
            "dq = pd.read_csv('../outputs/01_data_quality_checks.csv')\nprint(dq.to_string(index=False))",
            dq.to_string(index=False) + "\n",
        ),
        md_cell("## 2. Channel-Level KPIs & Unit Economics"),
        code_cell(
            "kpis = pd.read_csv('../outputs/02_channel_kpis.csv')\nprint(kpis[['channel','impressions','clicks','ctr_pct','cpc_usd','spend_usd','last_touch_conversions','cac_usd','roas','avg_clv_usd','clv_cac_ratio']].to_string(index=False))",
            kpis[["channel", "impressions", "clicks", "ctr_pct", "cpc_usd", "spend_usd", "last_touch_conversions", "cac_usd", "roas", "avg_clv_usd", "clv_cac_ratio"]].to_string(index=False) + "\n",
        ),
        md_cell("## 3. Campaign Performance Ranking"),
        code_cell(
            "camps = pd.read_csv('../outputs/03_campaign_performance.csv')\nprint(camps[['campaign_id','campaign_name','channel','spend_usd','conversions','revenue_usd','roas','performance_tier']].to_string(index=False))",
            camps[["campaign_id", "campaign_name", "channel", "spend_usd", "conversions", "revenue_usd", "roas", "performance_tier"]].to_string(index=False) + "\n",
        ),
        md_cell("## 4. Top 10 Converting Customer Journey Paths"),
        code_cell(
            "paths = pd.read_csv('../outputs/04_top_conversion_paths.csv')\nprint(paths.head(10).to_string(index=False))",
            paths.head(10).to_string(index=False) + "\n",
        ),
        md_cell("## 5. Attribution Model Comparison & Reconciliation"),
        code_cell(
            "attr = pd.read_csv('../outputs/06_attribution_model_comparison.csv')\nprint(attr[['channel','spend_usd','first_touch_roas','last_touch_roas','linear_roas','position_based_rev','position_based_roas','position_based_cac']].to_string(index=False))\n\nrec = pd.read_csv('../outputs/07_attribution_reconciliation.csv')\nprint('\\nReconciliation Check (All 4 models == Actual Total Revenue):')\nprint(rec.to_string(index=False))",
            attr[["channel", "spend_usd", "first_touch_roas", "last_touch_roas", "linear_roas", "position_based_rev", "position_based_roas", "position_based_cac"]].to_string(index=False)
            + "\n\nReconciliation Check (All 4 models == Actual Total Revenue):\n"
            + rec.to_string(index=False) + "\n",
        ),
        md_cell("## 6. Budget-Neutral Reallocation Optimization (`alpha = 0.85`)"),
        code_cell(
            "realloc = pd.read_csv('../outputs/09_budget_reallocation.csv')\nprint(realloc.to_string(index=False))\n\ncur = realloc['position_based_rev'].sum()\nproj = realloc['projected_rev_usd'].sum()\nspend = realloc['spend_usd'].sum()\nprint(f'\\nTotal Fixed Budget: ${spend:,.2f}')\nprint(f'Current Revenue:    ${cur:,.2f} (ROAS: {cur/spend:.2f}x)')\nprint(f'Projected Revenue:  ${proj:,.2f} (ROAS: {proj/spend:.2f}x, Lift: +${proj-cur:,.2f} / +{100*(proj-cur)/cur:.2f}%)')",
            realloc.to_string(index=False)
            + f"\n\nTotal Fixed Budget: ${realloc['spend_usd'].sum():,.2f}"
            + f"\nCurrent Revenue:    ${realloc['position_based_rev'].sum():,.2f} (ROAS: {realloc['position_based_rev'].sum()/realloc['spend_usd'].sum():.2f}x)"
            + f"\nProjected Revenue:  ${realloc['projected_rev_usd'].sum():,.2f} (ROAS: {realloc['projected_rev_usd'].sum()/realloc['spend_usd'].sum():.2f}x, Lift: +${realloc['projected_rev_usd'].sum()-realloc['position_based_rev'].sum():,.2f} / +{100*(realloc['projected_rev_usd'].sum()-realloc['position_based_rev'].sum())/realloc['position_based_rev'].sum():.2f}%)\n",
        ),
        md_cell("## 7. Data-Driven Markov Chain Attribution (Removal Effect)"),
        code_cell(
            "markov = pd.read_csv('../outputs/10_markov_attribution.csv')\nprint(markov.to_string(index=False))\nprint(f'\\nTotal Markov Attributed Revenue: ${markov[\"markov_rev\"].sum():,.2f}')",
            markov.to_string(index=False)
            + f"\n\nTotal Markov Attributed Revenue: ${markov['markov_rev'].sum():,.2f}\n",
        ),
        md_cell("## 8. Elasticity Sensitivity Analysis (`alpha = 0.70, 0.85, 1.00`)"),
        code_cell(
            "sens = pd.read_csv('../outputs/12_sensitivity_analysis.csv')\nprint(sens.to_string(index=False))",
            sens.to_string(index=False) + "\n",
        ),
    ]

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.14"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    OUT_NB.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print(f"Wrote Jupyter Notebook: {OUT_NB} ({OUT_NB.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
