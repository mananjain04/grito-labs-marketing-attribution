"""Generate a reproducible multi-channel marketing attribution dataset.

Modeled after an EdTech/Data Analytics platform (6-month window: Jan–Jun 2026)
with realistic star-schema tables:
  - campaigns.csv
  - customers.csv
  - channel_daily_metrics.csv
  - touchpoints.csv
"""

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

OUT_DIR = Path(__file__).resolve().parent

START_DATE = pd.Timestamp("2026-01-01")
END_DATE = pd.Timestamp("2026-06-30")
ALL_DATES = pd.date_range(START_DATE, END_DATE, freq="D")

# ── 1. Campaigns Dimension ───────────────────────────────────────────────────
CAMPAIGNS = [
    # Paid Search (high intent, strong closer)
    ("CMP-PS-01", "Search - SQL & Python Bootcamp", "Paid Search", "Conversion", "2026-01-01", "2026-06-30", 16000),
    ("CMP-PS-02", "Search - Data Analytics Career", "Paid Search", "Conversion", "2026-01-15", "2026-06-30", 12000),
    # Social Media (strong awareness / top-of-funnel, lower last-touch)
    ("CMP-SM-01", "LinkedIn - Analytics Case Studies", "Social Media", "Awareness", "2026-01-01", "2026-06-30", 14000),
    ("CMP-SM-02", "Instagram - Student Reels", "Social Media", "Awareness", "2026-02-01", "2026-06-30", 11000),
    # Email Marketing (nurture & high-efficiency closer)
    ("CMP-EM-01", "Email - Free Workshop Drip", "Email Marketing", "Retention", "2026-01-01", "2026-06-30", 5500),
    ("CMP-EM-02", "Email - Cohort Launch Promo", "Email Marketing", "Conversion", "2026-02-15", "2026-06-30", 4000),
    # Display Ads (high spend, weak conversion & low ROAS -> reallocation target)
    ("CMP-DA-01", "Display - Broad Retargeting", "Display Ads", "Awareness", "2026-01-01", "2026-06-30", 19000),
    ("CMP-DA-02", "Display - Tech News Banners", "Display Ads", "Awareness", "2026-01-01", "2026-06-30", 15000),
    # Organic Content (SEO/YouTube/Blog, lowest cost, high CLV)
    ("CMP-OC-01", "Organic - SEO Roadmap Guides", "Organic Content", "Organic", "2026-01-01", "2026-06-30", 3500),
    ("CMP-OC-02", "Organic - YouTube SQL Tutorials", "Organic Content", "Organic", "2026-01-01", "2026-06-30", 3000),
]

campaigns_df = pd.DataFrame(
    CAMPAIGNS,
    columns=["campaign_id", "campaign_name", "channel", "objective", "start_date", "end_date", "budget_usd"],
)

# Channel behavioral profiles for daily metrics
CHANNEL_METRICS = {
    "Paid Search":     {"ctr": 0.048, "cpc": 1.45, "cpm_factor": 1.0},
    "Social Media":    {"ctr": 0.019, "cpc": 0.85, "cpm_factor": 1.0},
    "Email Marketing": {"ctr": 0.062, "cpc": 0.35, "cpm_factor": 1.0},
    "Display Ads":     {"ctr": 0.006, "cpc": 1.95, "cpm_factor": 1.0},
    "Organic Content": {"ctr": 0.038, "cpc": 0.18, "cpm_factor": 1.0},
}

# ── 2. Channel Daily Metrics Fact Table ──────────────────────────────────────
daily_rows = []
for row in campaigns_df.itertuples(index=False):
    c_start = pd.Timestamp(row.start_date)
    c_end = pd.Timestamp(row.end_date)
    active_days = pd.date_range(c_start, c_end, freq="D")
    base_spend = row.budget_usd / len(active_days)
    prof = CHANNEL_METRICS[row.channel]

    for d in active_days:
        # Mild weekly + monthly seasonality (stronger in Mar/May cohort windows)
        dow_mult = 0.85 if d.dayofweek >= 5 else 1.06
        month_mult = {1: 0.92, 2: 0.98, 3: 1.12, 4: 1.00, 5: 1.10, 6: 0.95}[d.month]
        noise = rng.normal(1.0, 0.12)
        spend = max(1.0, round(base_spend * dow_mult * month_mult * noise, 2))
        cpc = max(0.08, prof["cpc"] * rng.normal(1.0, 0.08))
        clicks = max(1, int(round(spend / cpc)))
        ctr = max(0.002, prof["ctr"] * rng.normal(1.0, 0.10))
        impressions = max(clicks, int(round(clicks / ctr)))
        daily_rows.append({
            "date": d.strftime("%Y-%m-%d"),
            "channel": row.channel,
            "campaign_id": row.campaign_id,
            "impressions": impressions,
            "clicks": clicks,
            "spend_usd": spend,
        })

daily_df = pd.DataFrame(daily_rows)

# Rescale daily spend slightly so campaign totals match exact allocated budget_usd
totals = daily_df.groupby("campaign_id")["spend_usd"].transform("sum")
budget_map = campaigns_df.set_index("campaign_id")["budget_usd"].to_dict()
daily_df["spend_usd"] = (daily_df["spend_usd"] * daily_df["campaign_id"].map(budget_map) / totals).round(2)

# ── 3. Customers & Multi-Touch Journeys ──────────────────────────────────────
N_USERS = 4500

SEGMENTS = ["College Student", "Early-Career Pro", "Career Switcher"]
SEGMENT_P = [0.46, 0.34, 0.20]
REGIONS = ["India", "North America", "Europe", "APAC Other"]
REGION_P = [0.58, 0.18, 0.12, 0.12]

# Campaign lookup by channel
CAMPS_BY_CHANNEL = campaigns_df.groupby("channel")["campaign_id"].apply(list).to_dict()

# First-touch, middle-touch, and last-touch probabilities
# Reflects realistic funnel roles:
# - Social Media & Display Ads: heavy first-touch
# - Email & Organic: strong mid/nurture & high-efficiency closer
# - Paid Search: balanced mid & strong last-touch
FIRST_CH = ["Social Media", "Display Ads", "Paid Search", "Organic Content", "Email Marketing"]
FIRST_P  = [0.34, 0.24, 0.20, 0.15, 0.07]

MID_CH   = ["Email Marketing", "Social Media", "Organic Content", "Display Ads", "Paid Search"]
MID_P    = [0.30, 0.22, 0.20, 0.16, 0.12]

LAST_CH  = ["Paid Search", "Email Marketing", "Organic Content", "Social Media", "Display Ads"]
LAST_P   = [0.36, 0.28, 0.18, 0.12, 0.06]

# Base conversion probabilities depending on last-touch channel
CONV_PROB_BY_LAST = {
    "Paid Search": 0.30,
    "Email Marketing": 0.34,
    "Organic Content": 0.28,
    "Social Media": 0.12,
    "Display Ads": 0.06,
}

# Revenue (course purchase + upsells) by segment
BASE_ORDER_BY_SEG = {
    "College Student": 145,
    "Early-Career Pro": 285,
    "Career Switcher": 360,
}

# Repeat/CLV multiplier by first-touch channel (Organic & Email retain better)
CLV_MULT_BY_CH = {
    "Organic Content": 1.38,
    "Email Marketing": 1.32,
    "Paid Search": 1.20,
    "Social Media": 1.12,
    "Display Ads": 1.04,
}

# Average touchpoint cost proxy (for touchpoint-level cost records)
TP_COST_PROXY = {
    "Paid Search": 2.15,
    "Social Media": 1.30,
    "Email Marketing": 0.45,
    "Display Ads": 2.80,
    "Organic Content": 0.30,
}

customer_rows = []
touchpoint_rows = []
tp_counter = 1

for i in range(1, N_USERS + 1):
    user_id = f"USR-{i:05d}"
    segment = rng.choice(SEGMENTS, p=SEGMENT_P)
    region = rng.choice(REGIONS, p=REGION_P)

    # Journey length: 1 to 6 touchpoints (weighted toward 2-4)
    journey_len = int(rng.choice([1, 2, 3, 4, 5, 6], p=[0.18, 0.24, 0.25, 0.18, 0.10, 0.05]))

    # Start timestamp between Jan 1 and Jun 15 so journeys stay inside H1 2026
    start_offset_days = int(rng.integers(0, 165))
    current_ts = START_DATE + pd.Timedelta(days=start_offset_days, hours=int(rng.integers(7, 23)), minutes=int(rng.integers(0, 60)))

    channels = []
    for pos in range(journey_len):
        if pos == 0:
            ch = rng.choice(FIRST_CH, p=FIRST_P)
        elif pos == journey_len - 1:
            ch = rng.choice(LAST_CH, p=LAST_P)
        else:
            ch = rng.choice(MID_CH, p=MID_P)
        channels.append(ch)

    last_ch = channels[-1]
    first_ch = channels[0]

    # Multi-touch assist lift: longer journeys convert slightly better
    length_lift = 1.0 + 0.08 * (journey_len - 1)
    # Social/Organic early touch boost
    assist_lift = 1.15 if ("Social Media" in channels[:-1] or "Organic Content" in channels[:-1]) else 1.0
    p_conv = min(0.75, CONV_PROB_BY_LAST[last_ch] * length_lift * assist_lift)
    converted = int(rng.random() < p_conv)

    revenue = 0.0
    clv = 0.0
    if converted:
        base_rev = BASE_ORDER_BY_SEG[segment]
        revenue = round(max(49.0, base_rev * rng.normal(1.0, 0.18)), 2)
        clv = round(revenue * CLV_MULT_BY_CH[first_ch] * rng.uniform(0.95, 1.35), 2)

    customer_rows.append({
        "user_id": user_id,
        "acquisition_date": current_ts.strftime("%Y-%m-%d"),
        "cohort_month": current_ts.strftime("%Y-%m"),
        "segment": segment,
        "region": region,
        "converted": converted,
        "lifetime_value_usd": clv,
    })

    for pos, ch in enumerate(channels):
        if pos > 0:
            # 1 to 6 days between touches
            current_ts = current_ts + pd.Timedelta(days=int(rng.integers(1, 6)), hours=int(rng.integers(0, 12)))
            if current_ts > END_DATE:
                current_ts = END_DATE - pd.Timedelta(hours=int(rng.integers(1, 12)))

        camp_id = rng.choice(CAMPS_BY_CHANNEL[ch])
        is_last = (pos == journey_len - 1)
        tp_conv = 1 if (converted and is_last) else 0
        tp_rev = revenue if tp_conv == 1 else 0.0

        # Touchpoint type label
        if ch == "Email Marketing":
            tp_type = "email_click"
        elif ch == "Paid Search":
            tp_type = "search_ad_click"
        elif ch == "Social Media":
            tp_type = "social_click"
        elif ch == "Display Ads":
            tp_type = "display_click"
        else:
            tp_type = "organic_visit"

        duration = int(max(15, rng.normal(185 if ch in ("Organic Content", "Email Marketing") else 105, 45)))
        cost = round(max(0.05, TP_COST_PROXY[ch] * rng.normal(1.0, 0.15)), 2)

        touchpoint_rows.append({
            "touchpoint_id": f"TP-{tp_counter:06d}",
            "user_id": user_id,
            "timestamp": current_ts.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": ch,
            "campaign_id": camp_id,
            "touchpoint_type": tp_type,
            "session_duration_sec": duration,
            "cost_usd": cost,
            "converted": tp_conv,
            "revenue_usd": tp_rev,
        })
        tp_counter += 1

customers_df = pd.DataFrame(customer_rows)
touchpoints_df = pd.DataFrame(touchpoint_rows)

# Write CSVs
campaigns_df.to_csv(OUT_DIR / "campaigns.csv", index=False)
customers_df.to_csv(OUT_DIR / "customers.csv", index=False)
daily_df.to_csv(OUT_DIR / "channel_daily_metrics.csv", index=False)
touchpoints_df.to_csv(OUT_DIR / "touchpoints.csv", index=False)

print(f"Generated campaigns.csv ({len(campaigns_df)} rows)")
print(f"Generated customers.csv ({len(customers_df)} rows, {customers_df['converted'].sum()} converted)")
print(f"Generated channel_daily_metrics.csv ({len(daily_df)} rows, total spend=${daily_df['spend_usd'].sum():,.2f})")
print(f"Generated touchpoints.csv ({len(touchpoints_df)} rows, total rev=${touchpoints_df['revenue_usd'].sum():,.2f})")
