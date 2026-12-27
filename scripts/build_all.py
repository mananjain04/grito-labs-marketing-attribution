"""Run end-to-end SQL attribution pipeline, budget optimization, and chart generation."""

from pathlib import Path
import json
import re
import sqlite3
import subprocess
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

from markov_attribution import compute_markov_attribution

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SQL_FILE = ROOT / "sql" / "attribution_analysis.sql"
OUT_DIR = ROOT / "outputs"
CHARTS_DIR = OUT_DIR / "charts"
DASH_DIR = ROOT / "dashboard"

OUT_DIR.mkdir(parents=True, exist_ok=True)
CHARTS_DIR.mkdir(parents=True, exist_ok=True)
DASH_DIR.mkdir(parents=True, exist_ok=True)

# ── Palette (clean executive slate + indigo/teal/amber/rose) ─────────────────
PALETTE = {
    "Paid Search": "#2563EB",
    "Email Marketing": "#0D9488",
    "Organic Content": "#16A34A",
    "Social Media": "#7C3AED",
    "Display Ads": "#DC2626",
}
MODEL_COLORS = {
    "First-Touch": "#7C3AED",
    "Last-Touch": "#2563EB",
    "Linear": "#0D9488",
    "Position-Based": "#D97706",
    "Markov Chain": "#0F172A",
}

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "#F8FAFC",
    "axes.edgecolor": "#CBD5E1",
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
    "font.family": "DejaVu Sans",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
})


def generate_data():
    subprocess.run([sys.executable, str(DATA_DIR / "generate_data.py")], check=True)


def build_sqlite_db() -> Path:
    db_path = DATA_DIR / "marketing.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    for name in ("campaigns", "customers", "channel_daily_metrics", "touchpoints"):
        df = pd.read_csv(DATA_DIR / f"{name}.csv")
        df.to_sql(name, conn, index=False, if_exists="replace")
    # Helpful indexes for analytical query speed
    conn.execute("CREATE INDEX idx_tp_user_ts ON touchpoints(user_id, timestamp)")
    conn.execute("CREATE INDEX idx_tp_channel ON touchpoints(channel)")
    conn.execute("CREATE INDEX idx_dm_channel_date ON channel_daily_metrics(channel, date)")
    conn.commit()
    conn.close()
    return db_path


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    pattern = re.compile(r"--\s*@query:\s*(\w+)\s*\n(.*?)(?=(?:--\s*@query:)|\Z)", re.S)
    return [(m.group(1), m.group(2).strip().rstrip(";")) for m in pattern.finditer(sql_text)]


def compute_budget_reallocation(attr_df: pd.DataFrame) -> pd.DataFrame:
    """Budget-neutral reallocation using Position-Based ROAS with diminishing returns.

    Shifts ~45% of Display Ads spend into higher-efficiency channels while
    applying a conservative elasticity factor (alpha = 0.85) so marginal ROAS
    decays realistically as spend scales up.
    """
    alpha = 0.85
    df = attr_df[["channel", "spend_usd", "position_based_rev", "position_based_roas", "position_based_conv"]].copy()
    total_budget = df["spend_usd"].sum()

    # Proposed reallocation shifts (sum = 0)
    shifts = {
        "Display Ads": -15000.0,     # -44% (lowest ROAS, high CAC)
        "Social Media": -2000.0,     # -8%  (keep strong top-of-funnel assist, trim lowest-efficiency tail)
        "Paid Search": 7500.0,       # +27% (strong balanced ROAS & volume)
        "Email Marketing": 5000.0,   # +53% (high efficiency closer/nurture)
        "Organic Content": 4500.0,   # +69% (highest ROI SEO & YouTube assets)
    }
    df["spend_delta_usd"] = df["channel"].map(shifts)
    df["recommended_spend_usd"] = df["spend_usd"] + df["spend_delta_usd"]

    assert abs(df["recommended_spend_usd"].sum() - total_budget) < 1e-6, "Reallocation must be budget-neutral"

    # Diminishing-returns projection: rev_new = rev_old * (spend_new / spend_old)^alpha
    df["projected_rev_usd"] = (
        df["position_based_rev"] * (df["recommended_spend_usd"] / df["spend_usd"]) ** alpha
    ).round(2)
    df["rev_delta_usd"] = (df["projected_rev_usd"] - df["position_based_rev"]).round(2)
    df["projected_roas"] = (df["projected_rev_usd"] / df["recommended_spend_usd"]).round(2)
    return df.sort_values("projected_roas", ascending=False).reset_index(drop=True)


def compute_sensitivity_analysis(realloc_df: pd.DataFrame) -> pd.DataFrame:
    """3-scenario elasticity sensitivity analysis (Conservative, Base, Optimistic)."""
    scenarios = [
        ("Conservative (alpha=0.70)", 0.70),
        ("Base Case (alpha=0.85)", 0.85),
        ("Optimistic / Linear (alpha=1.00)", 1.00),
    ]
    total_spend = float(realloc_df["spend_usd"].sum())
    base_rev = float(realloc_df["position_based_rev"].sum())
    rows = []
    for label, alpha in scenarios:
        proj_by_ch = realloc_df["position_based_rev"] * (
            realloc_df["recommended_spend_usd"] / realloc_df["spend_usd"]
        ) ** alpha
        proj_roas_by_ch = proj_by_ch / realloc_df["recommended_spend_usd"]
        lowest_ch = realloc_df.loc[proj_roas_by_ch.idxmin(), "channel"]
        total_proj = float(proj_by_ch.sum())
        lift_usd = total_proj - base_rev
        rows.append({
            "scenario": label,
            "alpha": alpha,
            "total_spend_usd": round(total_spend, 2),
            "baseline_rev_usd": round(base_rev, 2),
            "projected_rev_usd": round(total_proj, 2),
            "rev_lift_usd": round(lift_usd, 2),
            "rev_lift_pct": round(100.0 * lift_usd / base_rev, 2),
            "baseline_roas": round(base_rev / total_spend, 2),
            "projected_roas": round(total_proj / total_spend, 2),
            "display_ads_roas": round(float(proj_roas_by_ch[realloc_df["channel"] == "Display Ads"].iloc[0]), 2),
            "lowest_roas_channel": lowest_ch,
        })
    return pd.DataFrame(rows)


def make_charts(
    kpis_df: pd.DataFrame,
    attr_df: pd.DataFrame,
    markov_df: pd.DataFrame,
    tm_df: pd.DataFrame,
    paths_df: pd.DataFrame,
    realloc_df: pd.DataFrame,
    sens_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
):
    # Merge Markov revenue onto attr_df for unified 5-model chart
    attr_5 = attr_df.merge(markov_df[["channel", "markov_rev", "markov_roas"]], on="channel", how="left")

    # 1. Attribution Model Revenue Comparison (5 Models including Markov Chain)
    fig, ax = plt.subplots(figsize=(11.2, 5.6))
    channels = attr_5["channel"].tolist()
    x = np.arange(len(channels))
    w = 0.16
    models = [
        ("First-Touch", "first_touch_rev"),
        ("Last-Touch", "last_touch_rev"),
        ("Linear", "linear_rev"),
        ("Position-Based", "position_based_rev"),
        ("Markov Chain", "markov_rev"),
    ]
    for i, (label, col) in enumerate(models):
        ax.bar(x + (i - 2.0) * w, attr_5[col], width=w, label=label, color=MODEL_COLORS[label], edgecolor="white", linewidth=0.5)
    max_rev = max(attr_5[col].max() for _, col in models)
    ax.set_ylim(0, max_rev * 1.18)
    ax.set_xticks(x)
    ax.set_xticklabels(channels, fontsize=9.5)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set_title("Attributed Revenue by Channel Across 5 Attribution Models (SQL + Markov Chain)")
    ax.set_ylabel("Attributed Revenue (USD)")
    ax.legend(frameon=True, facecolor="white", ncol=5, loc="upper center", fontsize=8.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "01_attribution_comparison.png", dpi=160)
    plt.close()

    # 2. Channel ROAS & CAC (Position-Based vs Last-Touch)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.9))
    order = attr_df.sort_values("position_based_roas", ascending=True)
    y = np.arange(len(order))
    h = 0.36
    ax1.barh(y - h / 2, order["last_touch_roas"], height=h, color="#94A3B8", label="Last-Touch ROAS")
    ax1.barh(y + h / 2, order["position_based_roas"], height=h, color="#2563EB", label="Position-Based ROAS")
    ax1.axvline(1.0, color="#DC2626", linestyle="--", linewidth=1, label="Break-even (1.0x)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(order["channel"])
    ax1.set_xlabel("ROAS (Revenue / Spend)")
    ax1.set_title("ROAS: Last-Touch vs Position-Based")
    ax1.legend(fontsize=8, facecolor="white")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    order_cac = kpis_df.sort_values("cac_usd", ascending=False)
    colors = [PALETTE[c] for c in order_cac["channel"]]
    bars = ax2.barh(order_cac["channel"], order_cac["cac_usd"], color=colors, height=0.55)
    for b in bars:
        val = b.get_width()
        ax2.text(val + 1.5, b.get_y() + b.get_height() / 2, f"${val:,.0f}", va="center", fontsize=8.5)
    ax2.set_xlim(0, order_cac["cac_usd"].max() * 1.16)
    ax2.set_xlabel("Customer Acquisition Cost (USD)")
    ax2.set_title("Last-Touch CAC by Channel")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "02_roas_and_cac.png", dpi=160)
    plt.close()

    # 3. Top 10 Customer Journey Paths
    top_p = paths_df.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    bars = ax.barh(top_p["journey_path"], top_p["conversions"], color="#0D9488", height=0.62)
    for b, rev in zip(bars, top_p["total_revenue_usd"]):
        ax.text(b.get_width() + 0.5, b.get_y() + b.get_height() / 2, f"{int(b.get_width())}  (${rev:,.0f})", va="center", fontsize=8.5)
    ax.set_xlim(0, top_p["conversions"].max() * 1.24)
    ax.set_xlabel("Conversions")
    ax.set_title("Top 10 High-Impact Converting Customer Journey Paths")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "03_top_journey_paths.png", dpi=160)
    plt.close()

    # 4. Budget Reallocation: Current vs Recommended Spend & Projected Revenue
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.9))
    r = realloc_df.sort_values("spend_usd", ascending=False)
    xr = np.arange(len(r))
    wr = 0.36
    ax1.bar(xr - wr / 2, r["spend_usd"], width=wr, color="#94A3B8", label="Current Spend")
    ax1.bar(xr + wr / 2, r["recommended_spend_usd"], width=wr, color="#2563EB", label="Recommended Spend")
    ax1.set_xticks(xr)
    ax1.set_xticklabels(r["channel"], rotation=15, ha="right", fontsize=8.5)
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax1.set_title("Budget-Neutral Spend Reallocation")
    ax1.set_ylabel("Budget (USD)")
    ax1.legend(facecolor="white", fontsize=8.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2.bar(xr - wr / 2, r["position_based_rev"], width=wr, color="#CBD5E1", label="Current Attributed Rev")
    ax2.bar(xr + wr / 2, r["projected_rev_usd"], width=wr, color="#16A34A", label="Projected Rev (alpha=0.85)")
    ax2.set_xticks(xr)
    ax2.set_xticklabels(r["channel"], rotation=15, ha="right", fontsize=8.5)
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.set_title("Projected Revenue Lift by Channel")
    ax2.set_ylabel("Revenue (USD)")
    ax2.legend(facecolor="white", fontsize=8.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "04_budget_reallocation.png", dpi=160)
    plt.close()

    # 5. Monthly Spend vs Revenue Trend
    fig, ax1 = plt.subplots(figsize=(9.5, 4.6))
    xm = np.arange(len(monthly_df))
    ax1.bar(xm, monthly_df["spend_usd"], width=0.45, color="#CBD5E1", label="Monthly Spend (USD)")
    ax1.set_xticks(xm)
    ax1.set_xticklabels(monthly_df["month"])
    ax1.set_ylabel("Spend (USD)", color="#475569")
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2 = ax1.twinx()
    ax2.plot(xm, monthly_df["revenue_usd"], color="#2563EB", marker="o", linewidth=2.4, label="Monthly Revenue (USD)")
    ax2.set_ylabel("Revenue (USD)", color="#2563EB")
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.grid(False)
    ax1.set_title("Monthly Marketing Spend vs. Revenue (H1 2026)")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", facecolor="white")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "05_monthly_trend.png", dpi=160)
    plt.close()

    # 6. Markov Chain Removal Effect & Transition Matrix Heatmap
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.0), gridspec_kw={"width_ratios": [1.0, 1.35]})
    m_ord = markov_df.sort_values("removal_effect", ascending=True)
    m_colors = [PALETTE[c] for c in m_ord["channel"]]
    bars = ax1.barh(m_ord["channel"], m_ord["removal_effect"] * 100.0, color=m_colors, height=0.55)
    for b, sh in zip(bars, m_ord["markov_share_pct"]):
        val = b.get_width()
        ax1.text(val + 0.8, b.get_y() + b.get_height() / 2, f"{val:.1f}% ({sh:.1f}% share)", va="center", fontsize=8.3)
    ax1.set_xlim(0, 78)
    ax1.set_xlabel("Removal Effect (% drop in conversion prob.)")
    ax1.set_title("Markov Removal Effect by Channel")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Heatmap of active transient -> all (exclude absorbing self-loop rows)
    tm_sub = tm_df.drop(index=["(conversion)", "(null)"], errors="ignore")
    mat = tm_sub.values
    im = ax2.imshow(mat, cmap="Blues", aspect="auto", vmin=0, vmax=0.4)
    ax2.set_xticks(np.arange(len(tm_sub.columns)))
    ax2.set_xticklabels([c.replace(" Marketing", "").replace(" Content", "") for c in tm_sub.columns], rotation=28, ha="right", fontsize=8)
    ax2.set_yticks(np.arange(len(tm_sub.index)))
    ax2.set_yticklabels([r.replace(" Marketing", "").replace(" Content", "") for r in tm_sub.index], fontsize=8)
    for r_i in range(mat.shape[0]):
        for c_i in range(mat.shape[1]):
            v = mat[r_i, c_i]
            if v >= 0.01:
                ax2.text(c_i, r_i, f"{v:.2f}", ha="center", va="center", fontsize=7.2, color="white" if v > 0.22 else "#0F172A")
    ax2.grid(False)
    ax2.set_title("Markov Transition Probability Matrix")
    fig.colorbar(im, ax=ax2, fraction=0.038, pad=0.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "06_markov_removal_effect.png", dpi=160)
    plt.close()

    # 7. Elasticity Sensitivity Analysis (3 Scenarios)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7))
    labels = ["Baseline\n(Current)", "Conservative\n(alpha=0.70)", "Base Case\n(alpha=0.85)", "Optimistic\n(alpha=1.00)"]
    revs = [float(sens_df["baseline_rev_usd"].iloc[0])] + sens_df["projected_rev_usd"].tolist()
    roas_vals = [float(sens_df["baseline_roas"].iloc[0])] + sens_df["projected_roas"].tolist()
    bar_cols = ["#94A3B8", "#D97706", "#2563EB", "#16A34A"]

    b1 = ax1.bar(labels, revs, color=bar_cols, width=0.58)
    for b in b1:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 5000, f"${b.get_height():,.0f}", ha="center", fontsize=8.5, fontweight="bold")
    ax1.set_ylim(0, max(revs) * 1.18)
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax1.set_title("Projected Total Revenue")
    ax1.set_ylabel("Total Revenue (USD)")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    b2 = ax2.bar(labels, roas_vals, color=bar_cols, width=0.58)
    for b in b2:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.08, f"{b.get_height():.2f}x", ha="center", fontsize=9, fontweight="bold")
    ax2.set_ylim(0, max(roas_vals) * 1.22)
    ax2.set_title("Blended ROAS (Fixed Budget)")
    ax2.set_ylabel("Blended ROAS (Revenue / Spend)")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "07_sensitivity_analysis.png", dpi=160)
    plt.close()


def main():
    print("=== 1. Generating dataset ===")
    generate_data()

    print("=== 2. Building SQLite database ===")
    db_path = build_sqlite_db()

    print("=== 3. Executing SQL queries ===")
    sql_text = SQL_FILE.read_text(encoding="utf-8")
    queries = parse_named_queries(sql_text)
    results = {}
    conn = sqlite3.connect(db_path)
    for name, q in queries:
        df = pd.read_sql_query(q, conn)
        df.to_csv(OUT_DIR / f"{name}.csv", index=False)
        results[name] = df
        print(f"  -> {name}.csv ({len(df)} rows)")
    conn.close()

    print("=== 4. Checking attribution revenue reconciliation ===")
    rec = results["07_attribution_reconciliation"].iloc[0]
    actual = float(rec["actual_total_revenue"])
    for col in ("first_touch_total", "last_touch_total", "linear_total", "position_based_total"):
        diff = abs(float(rec[col]) - actual)
        assert diff < 0.05, f"Reconciliation failed for {col}: {rec[col]} vs {actual}"
    print(f"  [PASS] All 4 models reconcile to actual total revenue: ${actual:,.2f}")

    print("=== 5. Running Markov Chain attribution ===")
    markov_df, tm_df = compute_markov_attribution(db_path)
    markov_df.to_csv(OUT_DIR / "10_markov_attribution.csv", index=False)
    tm_df.to_csv(OUT_DIR / "11_markov_transition_matrix.csv")
    markov_diff = abs(float(markov_df["markov_rev"].sum()) - actual)
    assert markov_diff < 0.05, f"Markov reconciliation failed: diff={markov_diff}"
    print(f"  [PASS] Markov Chain reconciles to ${actual:,.2f} (diff=${markov_diff:.2f})")

    print("=== 6. Computing budget reallocation & sensitivity analysis ===")
    realloc_df = compute_budget_reallocation(results["06_attribution_model_comparison"])
    realloc_df.to_csv(OUT_DIR / "09_budget_reallocation.csv", index=False)
    sens_df = compute_sensitivity_analysis(realloc_df)
    sens_df.to_csv(OUT_DIR / "12_sensitivity_analysis.csv", index=False)
    cur_rev = realloc_df["position_based_rev"].sum()
    proj_rev = realloc_df["projected_rev_usd"].sum()
    lift_usd = proj_rev - cur_rev
    lift_pct = 100.0 * lift_usd / cur_rev
    total_spend = realloc_df["spend_usd"].sum()
    print(f"  Total Budget (fixed): ${total_spend:,.2f}")
    print(f"  Current Revenue: ${cur_rev:,.2f} (Blended ROAS: {cur_rev / total_spend:.2f}x)")
    print(f"  Base Case Projected (alpha=0.85): ${proj_rev:,.2f} (ROAS: {proj_rev / total_spend:.2f}x, +{lift_pct:.2f}%)")
    for srow in sens_df.itertuples(index=False):
        print(f"    - {srow.scenario}: ${srow.projected_rev_usd:,.2f} (+{srow.rev_lift_pct:.2f}%), ROAS={srow.projected_roas:.2f}x, lowest={srow.lowest_roas_channel} ({srow.display_ads_roas:.2f}x)")

    print("=== 7. Generating charts ===")
    make_charts(
        results["02_channel_kpis"],
        results["06_attribution_model_comparison"],
        markov_df,
        tm_df,
        results["04_top_conversion_paths"],
        realloc_df,
        sens_df,
        results["08_monthly_trends"],
    )

    print("=== 8. Exporting dashboard/data.json ===")
    # Merge Markov columns onto attribution rows so dashboard model switcher supports all 5 models cleanly
    attr_merged = results["06_attribution_model_comparison"].merge(
        markov_df[["channel", "markov_conv", "markov_rev", "markov_roas", "markov_cac", "removal_effect", "markov_share_pct"]],
        on="channel",
        how="left",
    )
    summary = {
        "total_users": int(pd.read_csv(DATA_DIR / "customers.csv").shape[0]),
        "total_touchpoints": int(pd.read_csv(DATA_DIR / "touchpoints.csv").shape[0]),
        "total_conversions": int(results["02_channel_kpis"]["last_touch_conversions"].sum()),
        "total_spend_usd": round(float(total_spend), 2),
        "total_revenue_usd": round(actual, 2),
        "blended_roas": round(actual / total_spend, 2),
        "projected_revenue_usd": round(float(proj_rev), 2),
        "projected_roas": round(float(proj_rev) / total_spend, 2),
        "revenue_lift_usd": round(float(lift_usd), 2),
        "revenue_lift_pct": round(float(lift_pct), 2),
        "avg_clv_usd": round(float(pd.read_csv(DATA_DIR / "customers.csv").query("converted == 1")["lifetime_value_usd"].mean()), 2),
        "avg_cac_usd": round(float(total_spend / results["02_channel_kpis"]["last_touch_conversions"].sum()), 2),
    }
    payload = {
        "summary": summary,
        "data_quality": results["01_data_quality_checks"].to_dict(orient="records"),
        "channel_kpis": results["02_channel_kpis"].to_dict(orient="records"),
        "campaign_performance": results["03_campaign_performance"].to_dict(orient="records"),
        "top_paths": results["04_top_conversion_paths"].to_dict(orient="records"),
        "journey_lengths": results["05_journey_length_distribution"].to_dict(orient="records"),
        "attribution": attr_merged.to_dict(orient="records"),
        "markov": markov_df.to_dict(orient="records"),
        "transition_matrix": tm_df.reset_index().to_dict(orient="records"),
        "reconciliation": results["07_attribution_reconciliation"].to_dict(orient="records")[0],
        "monthly_trends": results["08_monthly_trends"].to_dict(orient="records"),
        "reallocation": realloc_df.to_dict(orient="records"),
        "sensitivity": sens_df.to_dict(orient="records"),
    }
    (DASH_DIR / "data.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("=== DONE ===")


if __name__ == "__main__":
    main()
