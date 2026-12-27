-- =============================================================================
-- Grito Labs | Multi-Channel Marketing Analytics & Attribution Framework
-- Dialect: SQLite 3.25+ / ANSI SQL compatible (CTEs + Window Functions)
-- =============================================================================

-- @query: 01_data_quality_checks
SELECT
    'touchpoints' AS table_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN user_id IS NULL OR channel IS NULL OR timestamp IS NULL THEN 1 ELSE 0 END) AS null_key_rows,
    COUNT(*) - COUNT(DISTINCT touchpoint_id) AS duplicate_ids,
    MIN(timestamp) AS min_date,
    MAX(timestamp) AS max_date
FROM touchpoints
UNION ALL
SELECT
    'channel_daily_metrics',
    COUNT(*),
    SUM(CASE WHEN date IS NULL OR channel IS NULL OR campaign_id IS NULL THEN 1 ELSE 0 END),
    0,
    MIN(date),
    MAX(date)
FROM channel_daily_metrics
UNION ALL
SELECT
    'customers',
    COUNT(*),
    SUM(CASE WHEN user_id IS NULL OR cohort_month IS NULL THEN 1 ELSE 0 END),
    COUNT(*) - COUNT(DISTINCT user_id),
    MIN(acquisition_date),
    MAX(acquisition_date)
FROM customers;

-- @query: 02_channel_kpis
WITH ad_metrics AS (
    SELECT
        channel,
        SUM(impressions) AS impressions,
        SUM(clicks) AS clicks,
        ROUND(SUM(spend_usd), 2) AS spend_usd
    FROM channel_daily_metrics
    GROUP BY channel
),
tp_metrics AS (
    SELECT
        t.channel,
        COUNT(*) AS touchpoints,
        COUNT(DISTINCT t.user_id) AS unique_users_reached,
        SUM(t.converted) AS last_touch_conversions,
        ROUND(SUM(t.revenue_usd), 2) AS last_touch_revenue_usd,
        ROUND(AVG(CASE WHEN t.converted = 1 THEN c.lifetime_value_usd END), 2) AS avg_clv_usd,
        ROUND(AVG(t.session_duration_sec), 1) AS avg_session_sec
    FROM touchpoints t
    LEFT JOIN customers c ON t.user_id = c.user_id
    GROUP BY t.channel
)
SELECT
    a.channel,
    a.impressions,
    a.clicks,
    ROUND(100.0 * a.clicks / NULLIF(a.impressions, 0), 2) AS ctr_pct,
    ROUND(a.spend_usd / NULLIF(a.clicks, 0), 2) AS cpc_usd,
    a.spend_usd,
    t.touchpoints,
    t.unique_users_reached,
    t.last_touch_conversions,
    ROUND(100.0 * t.last_touch_conversions / NULLIF(a.clicks, 0), 2) AS click_cvr_pct,
    ROUND(100.0 * t.last_touch_conversions / NULLIF(t.unique_users_reached, 0), 2) AS user_cvr_pct,
    t.last_touch_revenue_usd,
    ROUND(a.spend_usd / NULLIF(t.last_touch_conversions, 0), 2) AS cac_usd,
    ROUND(t.last_touch_revenue_usd / NULLIF(a.spend_usd, 0), 2) AS roas,
    t.avg_clv_usd,
    ROUND(t.avg_clv_usd / NULLIF(a.spend_usd / NULLIF(t.last_touch_conversions, 0), 0), 2) AS clv_cac_ratio,
    t.avg_session_sec
FROM ad_metrics a
JOIN tp_metrics t ON a.channel = t.channel
ORDER BY roas DESC;

-- @query: 03_campaign_performance
WITH camp_ads AS (
    SELECT
        campaign_id,
        SUM(impressions) AS impressions,
        SUM(clicks) AS clicks,
        ROUND(SUM(spend_usd), 2) AS spend_usd
    FROM channel_daily_metrics
    GROUP BY campaign_id
),
camp_tp AS (
    SELECT
        campaign_id,
        COUNT(*) AS touchpoints,
        SUM(converted) AS conversions,
        ROUND(SUM(revenue_usd), 2) AS revenue_usd
    FROM touchpoints
    GROUP BY campaign_id
)
SELECT
    c.campaign_id,
    c.campaign_name,
    c.channel,
    c.objective,
    a.spend_usd,
    a.impressions,
    a.clicks,
    ROUND(100.0 * a.clicks / NULLIF(a.impressions, 0), 2) AS ctr_pct,
    ROUND(a.spend_usd / NULLIF(a.clicks, 0), 2) AS cpc_usd,
    t.conversions,
    t.revenue_usd,
    ROUND(a.spend_usd / NULLIF(t.conversions, 0), 2) AS cac_usd,
    ROUND(t.revenue_usd / NULLIF(a.spend_usd, 0), 2) AS roas,
    CASE
        WHEN (t.revenue_usd / NULLIF(a.spend_usd, 0)) >= 4.0 THEN 'High Performer'
        WHEN (t.revenue_usd / NULLIF(a.spend_usd, 0)) >= 1.5 THEN 'Moderate Performer'
        ELSE 'Underperformer'
    END AS performance_tier
FROM campaigns c
JOIN camp_ads a ON c.campaign_id = a.campaign_id
LEFT JOIN camp_tp t ON c.campaign_id = t.campaign_id
ORDER BY roas DESC;

-- @query: 04_top_conversion_paths
WITH ordered_touches AS (
    SELECT
        t.touchpoint_id,
        t.user_id,
        t.channel,
        t.timestamp,
        c.converted,
        c.lifetime_value_usd
    FROM touchpoints t
    JOIN customers c ON t.user_id = c.user_id
    WHERE c.converted = 1
),
user_rev AS (
    SELECT
        user_id,
        SUM(revenue_usd) AS total_rev
    FROM touchpoints
    WHERE converted = 1
    GROUP BY user_id
),
paths AS (
    SELECT
        o.user_id,
        STRING_AGG(o.channel, ' -> ' ORDER BY o.timestamp ASC, o.touchpoint_id ASC) AS journey_path,
        COUNT(*) AS path_length,
        r.total_rev
    FROM ordered_touches o
    JOIN user_rev r ON o.user_id = r.user_id
    GROUP BY o.user_id, r.total_rev
)
SELECT
    journey_path,
    path_length,
    COUNT(*) AS conversions,
    ROUND(SUM(total_rev), 2) AS total_revenue_usd,
    ROUND(AVG(total_rev), 2) AS avg_order_value_usd
FROM paths
GROUP BY journey_path, path_length
ORDER BY conversions DESC, total_revenue_usd DESC
LIMIT 15;

-- @query: 05_journey_length_distribution
WITH user_stats AS (
    SELECT
        t.user_id,
        COUNT(*) AS touchpoints_count,
        c.converted,
        SUM(t.revenue_usd) AS user_revenue
    FROM touchpoints t
    JOIN customers c ON t.user_id = c.user_id
    GROUP BY t.user_id, c.converted
)
SELECT
    touchpoints_count,
    COUNT(*) AS users,
    SUM(converted) AS conversions,
    ROUND(100.0 * SUM(converted) / COUNT(*), 2) AS conversion_rate_pct,
    ROUND(SUM(user_revenue), 2) AS total_revenue_usd,
    ROUND(SUM(user_revenue) / NULLIF(SUM(converted), 0), 2) AS avg_order_value_usd
FROM user_stats
GROUP BY touchpoints_count
ORDER BY touchpoints_count;

-- @query: 06_attribution_model_comparison
WITH converting_users AS (
    SELECT
        user_id,
        SUM(revenue_usd) AS total_user_revenue
    FROM touchpoints
    WHERE converted = 1
    GROUP BY user_id
),
ranked_touches AS (
    SELECT
        t.touchpoint_id,
        t.user_id,
        t.channel,
        t.timestamp,
        u.total_user_revenue,
        ROW_NUMBER() OVER (PARTITION BY t.user_id ORDER BY t.timestamp ASC, t.touchpoint_id ASC) AS rn_asc,
        ROW_NUMBER() OVER (PARTITION BY t.user_id ORDER BY t.timestamp DESC, t.touchpoint_id DESC) AS rn_desc,
        COUNT(*) OVER (PARTITION BY t.user_id) AS journey_len
    FROM touchpoints t
    JOIN converting_users u ON t.user_id = u.user_id
),
attributed AS (
    SELECT
        channel,
        -- First-Touch: 100% credit to first interaction
        CASE WHEN rn_asc = 1 THEN 1.0 ELSE 0.0 END AS ft_conv,
        CASE WHEN rn_asc = 1 THEN total_user_revenue ELSE 0.0 END AS ft_rev,

        -- Last-Touch: 100% credit to final interaction before conversion
        CASE WHEN rn_desc = 1 THEN 1.0 ELSE 0.0 END AS lt_conv,
        CASE WHEN rn_desc = 1 THEN total_user_revenue ELSE 0.0 END AS lt_rev,

        -- Linear: equal credit across all touchpoints in journey
        1.0 / journey_len AS lin_conv,
        total_user_revenue / journey_len AS lin_rev,

        -- Position-Based (U-Shaped: 40% first, 40% last, 20% middle)
        CASE
            WHEN journey_len = 1 THEN 1.0
            WHEN journey_len = 2 THEN 0.5
            WHEN rn_asc = 1 OR rn_desc = 1 THEN 0.4
            ELSE 0.2 / (journey_len - 2)
        END AS pb_conv,
        CASE
            WHEN journey_len = 1 THEN total_user_revenue
            WHEN journey_len = 2 THEN total_user_revenue * 0.5
            WHEN rn_asc = 1 OR rn_desc = 1 THEN total_user_revenue * 0.4
            ELSE total_user_revenue * 0.2 / (journey_len - 2)
        END AS pb_rev
    FROM ranked_touches
),
spend AS (
    SELECT
        channel,
        ROUND(SUM(spend_usd), 2) AS spend_usd
    FROM channel_daily_metrics
    GROUP BY channel
)
SELECT
    a.channel,
    s.spend_usd,
    ROUND(SUM(a.ft_conv), 2) AS first_touch_conv,
    ROUND(SUM(a.ft_rev), 2) AS first_touch_rev,
    ROUND(SUM(a.ft_rev) / NULLIF(s.spend_usd, 0), 2) AS first_touch_roas,
    ROUND(SUM(a.lt_conv), 2) AS last_touch_conv,
    ROUND(SUM(a.lt_rev), 2) AS last_touch_rev,
    ROUND(SUM(a.lt_rev) / NULLIF(s.spend_usd, 0), 2) AS last_touch_roas,
    ROUND(SUM(a.lin_conv), 2) AS linear_conv,
    ROUND(SUM(a.lin_rev), 2) AS linear_rev,
    ROUND(SUM(a.lin_rev) / NULLIF(s.spend_usd, 0), 2) AS linear_roas,
    ROUND(SUM(a.pb_conv), 2) AS position_based_conv,
    ROUND(SUM(a.pb_rev), 2) AS position_based_rev,
    ROUND(SUM(a.pb_rev) / NULLIF(s.spend_usd, 0), 2) AS position_based_roas,
    ROUND(s.spend_usd / NULLIF(SUM(a.pb_conv), 0), 2) AS position_based_cac
FROM attributed a
JOIN spend s ON a.channel = s.channel
GROUP BY a.channel, s.spend_usd
ORDER BY position_based_roas DESC;

-- @query: 07_attribution_reconciliation
WITH converting_users AS (
    SELECT user_id, SUM(revenue_usd) AS total_user_revenue
    FROM touchpoints
    WHERE converted = 1
    GROUP BY user_id
),
ranked_touches AS (
    SELECT
        t.user_id,
        u.total_user_revenue,
        ROW_NUMBER() OVER (PARTITION BY t.user_id ORDER BY t.timestamp ASC, t.touchpoint_id ASC) AS rn_asc,
        ROW_NUMBER() OVER (PARTITION BY t.user_id ORDER BY t.timestamp DESC, t.touchpoint_id DESC) AS rn_desc,
        COUNT(*) OVER (PARTITION BY t.user_id) AS journey_len
    FROM touchpoints t
    JOIN converting_users u ON t.user_id = u.user_id
)
SELECT
    ROUND((SELECT SUM(revenue_usd) FROM touchpoints WHERE converted = 1), 2) AS actual_total_revenue,
    ROUND(SUM(CASE WHEN rn_asc = 1 THEN total_user_revenue ELSE 0 END), 2) AS first_touch_total,
    ROUND(SUM(CASE WHEN rn_desc = 1 THEN total_user_revenue ELSE 0 END), 2) AS last_touch_total,
    ROUND(SUM(total_user_revenue / journey_len), 2) AS linear_total,
    ROUND(SUM(
        CASE
            WHEN journey_len = 1 THEN total_user_revenue
            WHEN journey_len = 2 THEN total_user_revenue * 0.5
            WHEN rn_asc = 1 OR rn_desc = 1 THEN total_user_revenue * 0.4
            ELSE total_user_revenue * 0.2 / (journey_len - 2)
        END
    ), 2) AS position_based_total
FROM ranked_touches;

-- @query: 08_monthly_trends
WITH monthly_spend AS (
    SELECT
        SUBSTR(date, 1, 7) AS month,
        ROUND(SUM(spend_usd), 2) AS spend_usd,
        SUM(clicks) AS clicks,
        SUM(impressions) AS impressions
    FROM channel_daily_metrics
    GROUP BY SUBSTR(date, 1, 7)
),
monthly_conv AS (
    SELECT
        SUBSTR(timestamp, 1, 7) AS month,
        COUNT(DISTINCT user_id) AS active_users,
        SUM(converted) AS conversions,
        ROUND(SUM(revenue_usd), 2) AS revenue_usd
    FROM touchpoints
    GROUP BY SUBSTR(timestamp, 1, 7)
)
SELECT
    s.month,
    s.impressions,
    s.clicks,
    s.spend_usd,
    c.active_users,
    c.conversions,
    c.revenue_usd,
    ROUND(s.spend_usd / NULLIF(c.conversions, 0), 2) AS cac_usd,
    ROUND(c.revenue_usd / NULLIF(s.spend_usd, 0), 2) AS roas
FROM monthly_spend s
JOIN monthly_conv c ON s.month = c.month
ORDER BY s.month;
