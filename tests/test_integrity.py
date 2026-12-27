"""Automated data integrity, reconciliation, Markov math, and artifact tests."""

import json
import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
CHARTS = OUT / "charts"
DASH = ROOT / "dashboard"


@pytest.fixture(scope="module")
def db_conn():
    conn = sqlite3.connect(DATA / "marketing.db")
    yield conn
    conn.close()


def test_required_artifacts_exist_and_nonempty():
    required = [
        "README.md",
        "data/generate_data.py",
        "data/campaigns.csv",
        "data/customers.csv",
        "data/channel_daily_metrics.csv",
        "data/touchpoints.csv",
        "data/marketing.db",
        "sql/attribution_analysis.sql",
        "notebooks/attribution_analysis.ipynb",
        "docs/METHODOLOGY.md",
        "docs/Grito_Labs_Executive_Deck.pdf",
        "dashboard/data.json",
        "dashboard/index.html",
        "outputs/01_data_quality_checks.csv",
        "outputs/02_channel_kpis.csv",
        "outputs/03_campaign_performance.csv",
        "outputs/04_top_conversion_paths.csv",
        "outputs/05_journey_length_distribution.csv",
        "outputs/06_attribution_model_comparison.csv",
        "outputs/07_attribution_reconciliation.csv",
        "outputs/08_monthly_trends.csv",
        "outputs/09_budget_reallocation.csv",
        "outputs/10_markov_attribution.csv",
        "outputs/11_markov_transition_matrix.csv",
        "outputs/12_sensitivity_analysis.csv",
        "outputs/charts/01_attribution_comparison.png",
        "outputs/charts/02_roas_and_cac.png",
        "outputs/charts/03_top_journey_paths.png",
        "outputs/charts/04_budget_reallocation.png",
        "outputs/charts/05_monthly_trend.png",
        "outputs/charts/06_markov_removal_effect.png",
        "outputs/charts/07_sensitivity_analysis.png",
    ]
    missing = [f for f in required if not (ROOT / f).is_file() or (ROOT / f).stat().st_size == 0]
    assert not missing, f"Missing or empty artifacts: {missing}"


def test_data_quality_zero_nulls_and_duplicates():
    dq = pd.read_csv(OUT / "01_data_quality_checks.csv")
    assert int(dq["null_key_rows"].sum()) == 0
    assert int(dq["duplicate_ids"].sum()) == 0


def test_referential_integrity(db_conn):
    orphan_users = db_conn.execute(
        "SELECT COUNT(*) FROM touchpoints t LEFT JOIN customers c ON t.user_id = c.user_id WHERE c.user_id IS NULL"
    ).fetchone()[0]
    orphan_camps = db_conn.execute(
        "SELECT COUNT(*) FROM touchpoints t LEFT JOIN campaigns c ON t.campaign_id = c.campaign_id WHERE c.campaign_id IS NULL"
    ).fetchone()[0]
    assert orphan_users == 0
    assert orphan_camps == 0


def test_exact_revenue_reconciliation_all_five_models():
    rec = pd.read_csv(OUT / "07_attribution_reconciliation.csv").iloc[0]
    actual = float(rec["actual_total_revenue"])
    for col in ("first_touch_total", "last_touch_total", "linear_total", "position_based_total"):
        assert abs(float(rec[col]) - actual) < 0.01, f"{col} does not reconcile to {actual}"

    markov = pd.read_csv(OUT / "10_markov_attribution.csv")
    assert abs(float(markov["markov_rev"].sum()) - actual) < 0.01, "Markov revenue does not reconcile"


def test_markov_transition_matrix_and_base_prob(db_conn):
    tm = pd.read_csv(OUT / "11_markov_transition_matrix.csv", index_col=0)
    row_sums = tm.sum(axis=1).values
    assert np.allclose(row_sums, 1.0, atol=1e-3), f"Row sums must equal 1.0: {row_sums}"

    total_users = db_conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    total_conv = db_conn.execute("SELECT SUM(converted) FROM customers").fetchone()[0]
    empirical_rate = total_conv / total_users

    markov = pd.read_csv(OUT / "10_markov_attribution.csv")
    base_prob = float(markov["base_conv_prob"].iloc[0])
    assert abs(base_prob - empirical_rate) < 1e-4, f"Markov base prob {base_prob} != empirical {empirical_rate}"
    assert (markov["removal_effect"] > 0).all()
    assert abs(float(markov["markov_share_pct"].sum()) - 100.0) < 0.05


def test_budget_neutrality_and_sensitivity_robustness():
    realloc = pd.read_csv(OUT / "09_budget_reallocation.csv")
    assert abs(float(realloc["spend_delta_usd"].sum())) < 1e-6
    assert abs(float(realloc["recommended_spend_usd"].sum()) - float(realloc["spend_usd"].sum())) < 1e-6

    sens = pd.read_csv(OUT / "12_sensitivity_analysis.csv")
    assert list(sens["alpha"]) == [0.70, 0.85, 1.00]
    # Monotonically increasing revenue & lift with higher elasticity
    assert sens["projected_rev_usd"].is_monotonic_increasing
    assert (sens["rev_lift_pct"] > 0).all()
    # Display Ads stays lowest-ROAS channel under every elasticity scenario
    assert (sens["lowest_roas_channel"] == "Display Ads").all()

    # Display Ads also lowest-ROAS under all 5 attribution models
    attr = pd.read_csv(OUT / "06_attribution_model_comparison.csv")
    for roas_col in ("first_touch_roas", "last_touch_roas", "linear_roas", "position_based_roas"):
        assert attr.loc[attr[roas_col].idxmin(), "channel"] == "Display Ads"
    markov = pd.read_csv(OUT / "10_markov_attribution.csv")
    assert markov.loc[markov["markov_roas"].idxmin(), "channel"] == "Display Ads"


def test_dashboard_and_notebook_integrity():
    data = json.loads((DASH / "data.json").read_text(encoding="utf-8"))
    for key in ("summary", "channel_kpis", "attribution", "markov", "sensitivity", "reallocation", "top_paths"):
        assert key in data and len(data[key]) > 0

    html = (DASH / "index.html").read_text(encoding="utf-8")
    imgs = re.findall(r'src="([^"]+)"', html)
    assert len(imgs) == 7, f"Expected all 7 charts embedded in dashboard, found {len(imgs)}"
    for src in imgs:
        assert (DASH / src).resolve().is_file(), f"Broken image path: {src}"

    nb = json.loads((ROOT / "notebooks" / "attribution_analysis.ipynb").read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4 and nb["nbformat_minor"] == 5
    assert len(nb["cells"]) >= 16
