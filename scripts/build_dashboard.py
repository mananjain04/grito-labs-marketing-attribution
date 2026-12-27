"""Build self-contained offline-safe interactive dashboard HTML from dashboard/data.json."""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
OUT_HTML = ROOT / "dashboard" / "index.html"

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Grito Labs — Multi-Channel Marketing Attribution & ROI Dashboard</title>
<style>
  :root {{
    --bg: #f1f5f9;
    --surface: #ffffff;
    --ink: #0f172a;
    --muted: #475569;
    --border: #e2e8f0;
    --blue: #2563eb;
    --teal: #0d9488;
    --green: #16a34a;
    --purple: #7c3aed;
    --amber: #d97706;
    --red: #dc2626;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.5;
    padding: 24px;
  }}
  .container {{ max-width: 1220px; margin: 0 auto; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 12px; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 2px solid var(--border);
  }}
  header h1 {{ font-size: 1.65rem; font-weight: 800; letter-spacing: -0.02em; }}
  header p {{ color: var(--muted); font-size: 0.92rem; margin-top: 4px; }}
  .badge {{
    background: #dbeafe; color: #1e40af; padding: 6px 12px; border-radius: 999px;
    font-size: 0.78rem; font-weight: 700; white-space: nowrap;
  }}
  .kpi-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
    gap: 14px; margin-bottom: 24px;
  }}
  .kpi {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px 18px; box-shadow: 0 1px 2px rgba(15,23,42,0.04);
  }}
  .kpi .label {{ font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); font-weight: 600; }}
  .kpi .value {{ font-size: 1.55rem; font-weight: 800; margin-top: 4px; color: var(--ink); }}
  .kpi .sub {{ font-size: 0.8rem; color: var(--green); font-weight: 600; margin-top: 2px; }}
  .kpi .sub.neutral {{ color: var(--muted); font-weight: 500; }}
  .card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: 20px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(15,23,42,0.04);
    min-width: 0; max-width: 100%;
  }}
  .card-head {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; margin-bottom: 14px;
  }}
  .card h2 {{ font-size: 1.12rem; font-weight: 700; }}
  .card .hint {{ font-size: 0.82rem; color: var(--muted); }}
  .grid-2 {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 20px; }}
  .grid-2 > * {{ min-width: 0; }}
  @media (max-width: 900px) {{ .grid-2 {{ grid-template-columns: minmax(0, 1fr); }} }}
  @media (max-width: 600px) {{ body {{ padding: 12px; }} .card {{ padding: 14px; }} }}
  .tabs {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .tab {{
    border: 1px solid var(--border); background: #f8fafc; color: var(--muted);
    padding: 6px 12px; border-radius: 8px; font-size: 0.82rem; font-weight: 600; cursor: pointer;
    transition: all 0.15s ease;
  }}
  .tab.active {{ background: var(--blue); color: white; border-color: var(--blue); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.86rem; }}
  th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: right; white-space: nowrap; }}
  th:first-child, td:first-child {{ text-align: left; }}
  th {{ font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); background: #f8fafc; }}
  tbody tr:hover {{ background: #f8fafc; }}
  .grid-2 table {{ font-size: 0.8rem; }}
  .grid-2 th, .grid-2 td {{ padding: 8px 7px; }}
  .table-wrap {{ width: 100%; max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }}
  .bar-row {{ margin-bottom: 11px; }}
  .bar-meta {{ display: flex; justify-content: space-between; font-size: 0.84rem; margin-bottom: 4px; font-weight: 600; }}
  .bar-track {{ height: 12px; background: #e2e8f0; border-radius: 6px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 6px; transition: width 0.35s ease; }}
  .pill {{
    display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.73rem; font-weight: 700;
  }}
  .pill.high {{ background: #dcfce7; color: #166534; }}
  .pill.mod {{ background: #fef3c7; color: #92400e; }}
  .pill.low {{ background: #fee2e2; color: #991b1b; }}
  .pos {{ color: var(--green); font-weight: 700; }}
  .neg {{ color: var(--red); font-weight: 700; }}
  .chart-img {{ width: 100%; border-radius: 8px; border: 1px solid var(--border); margin-top: 8px; }}
  .callout {{
    background: #eff6ff; border-left: 4px solid var(--blue); padding: 14px 16px;
    border-radius: 6px; font-size: 0.88rem; color: #1e3a8a; margin-top: 12px;
  }}
  footer {{ text-align: center; color: var(--muted); font-size: 0.8rem; margin-top: 28px; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>Grito Labs — Multi-Channel Marketing Attribution &amp; ROI</h1>
      <p>Executive Analytics Dashboard &bull; H1 2026 (Jan 1 – Jun 30) &bull; SQLite SQL Window Functions + Python Pipeline</p>
    </div>
    <span class="badge">Reconciled: Exact Total Revenue</span>
  </header>

  <section class="kpi-grid" id="kpi-cards"></section>

  <section class="card">
    <div class="card-head">
      <div>
        <h2>Interactive Attribution Model Comparison</h2>
        <span class="hint">Switch models to see how channel credit &amp; ROAS shift across First-Touch, Last-Touch, Linear, and Position-Based (40/20/40)</span>
      </div>
      <div class="tabs" id="model-tabs">
        <button class="tab active" data-model="markov">Markov Chain (Data-Driven)</button>
        <button class="tab" data-model="position_based">Position-Based (40/20/40)</button>
        <button class="tab" data-model="first_touch">First-Touch</button>
        <button class="tab" data-model="last_touch">Last-Touch</button>
        <button class="tab" data-model="linear">Linear</button>
      </div>
    </div>
    <div class="grid-2">
      <div id="attr-bars"></div>
      <div class="table-wrap">
        <table id="attr-table">
          <thead>
            <tr>
              <th>Channel</th>
              <th>Spend</th>
              <th>Conv.</th>
              <th>Attributed Rev</th>
              <th>ROAS</th>
              <th>CAC</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
    <div class="callout">
      <strong>Key Insight:</strong> Under Last-Touch alone, <strong>Social Media</strong> looks unprofitable (0.97&times; ROAS).
      Under <strong>First-Touch</strong> (4.64&times;), <strong>Position-Based</strong> (2.84&times;), and data-driven <strong>Markov Chain</strong> (2.86&times;, 44.9% removal effect), Social Media is clearly a primary acquisition engine feeding <code>Paid Search</code> and <code>Email Marketing</code> conversions.
    </div>
  </section>

  <div class="grid-2">
    <section class="card">
      <div class="card-head">
        <div>
          <h2>Data-Driven Markov Chain (Removal Effects)</h2>
          <span class="hint">Exact absorbing matrix <code>(I &minus; Q)<sup>&minus;1</sup>R</code> &bull; Baseline conversion prob: <strong>33.82%</strong></span>
        </div>
      </div>
      <div class="table-wrap">
        <table id="markov-table">
          <thead>
            <tr>
              <th>Channel</th>
              <th>Prob w/o Ch.</th>
              <th>Removal Effect</th>
              <th>Share</th>
              <th>Markov Rev</th>
              <th>ROAS</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <div class="card-head">
        <div>
          <h2>Elasticity Sensitivity Analysis</h2>
          <span class="hint">Risk-adjusted lift range across diminishing-returns assumptions (&alpha;)</span>
        </div>
      </div>
      <div class="table-wrap">
        <table id="sens-table">
          <thead>
            <tr>
              <th>Scenario</th>
              <th>Proj. Rev</th>
              <th>Lift</th>
              <th>ROAS</th>
              <th>Lowest Ch.</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <div class="callout">
        <strong>Robustness Check:</strong> <strong>Display Ads</strong> remains the lowest-ROAS channel under <em>all 5 attribution models</em> and <em>all 3 elasticity scenarios</em> (&alpha; = 0.70, 0.85, 1.00).
      </div>
    </section>
  </div>

  <div class="grid-2">
    <section class="card">
      <div class="card-head">
        <div>
          <h2>Budget-Neutral Reallocation Strategy</h2>
          <span class="hint">Fixed total budget ($103,000.01) &bull; Diminishing returns (&alpha; = 0.85)</span>
        </div>
      </div>
      <div class="table-wrap">
        <table id="realloc-table">
          <thead>
            <tr>
              <th>Channel</th>
              <th>Current</th>
              <th>Shift</th>
              <th>Recommended</th>
              <th>Proj. Rev</th>
              <th>Proj. ROAS</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <div class="callout">
        <strong>Projected Lift:</strong> Shifting <strong>$15,000</strong> from Display Ads and <strong>$2,000</strong> from Social Media into Paid Search (+$7.5k), Email (+$5k), and Organic (+$4.5k) lifts revenue by <strong>+$68,955.15 (+19.19%)</strong> and blended ROAS from <strong>3.49&times; &rarr; 4.16&times;</strong>.
      </div>
    </section>

    <section class="card">
      <div class="card-head">
        <div>
          <h2>Top Converting Customer Journey Paths</h2>
          <span class="hint">Ordered chronologically via SQL <code>STRING_AGG</code></span>
        </div>
      </div>
      <div class="table-wrap">
        <table id="paths-table">
          <thead>
            <tr>
              <th>Journey Path</th>
              <th>Len</th>
              <th>Conv.</th>
              <th>Revenue</th>
              <th>AOV</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </section>
  </div>

  <section class="card">
    <div class="card-head">
      <div>
        <h2>Channel KPI Overview (Baseline &amp; Unit Economics)</h2>
        <span class="hint">Impressions, clicks, CTR, CPC, CAC, ROAS, and Customer Lifetime Value</span>
      </div>
    </div>
    <div class="table-wrap">
      <table id="kpi-table">
        <thead>
          <tr>
            <th>Channel</th>
            <th>Impressions</th>
            <th>Clicks</th>
            <th>CTR</th>
            <th>CPC</th>
            <th>Spend</th>
            <th>LT Conv</th>
            <th>CAC</th>
            <th>Avg CLV</th>
            <th>CLV:CAC</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <div class="card-head">
      <div>
        <h2>Campaign Performance Ranking</h2>
        <span class="hint">High (&ge;4.0&times; ROAS), Moderate (1.5–4.0&times;), and Underperformer (&lt;1.5&times;)</span>
      </div>
    </div>
    <div class="table-wrap">
      <table id="camp-table">
        <thead>
          <tr>
            <th>Campaign</th>
            <th>Channel</th>
            <th>Spend</th>
            <th>CTR</th>
            <th>Conv.</th>
            <th>Revenue</th>
            <th>ROAS</th>
            <th>Tier</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <div class="card-head">
      <div>
        <h2>Visual Analytics Gallery</h2>
        <span class="hint">Publication-ready charts generated by <code>scripts/build_all.py</code></span>
      </div>
    </div>
    <div class="grid-2">
      <img class="chart-img" src="../outputs/charts/01_attribution_comparison.png" alt="Attribution Comparison">
      <img class="chart-img" src="../outputs/charts/02_roas_and_cac.png" alt="ROAS and CAC">
      <img class="chart-img" src="../outputs/charts/03_top_journey_paths.png" alt="Top Journey Paths">
      <img class="chart-img" src="../outputs/charts/04_budget_reallocation.png" alt="Budget Reallocation">
      <img class="chart-img" src="../outputs/charts/06_markov_removal_effect.png" alt="Markov Removal Effect and Transition Matrix">
      <img class="chart-img" src="../outputs/charts/07_sensitivity_analysis.png" alt="Elasticity Sensitivity Analysis">
    </div>
    <img class="chart-img" style="margin-top: 16px;" src="../outputs/charts/05_monthly_trend.png" alt="Monthly Spend vs Revenue Trend">
  </section>

  <section class="card">
    <div class="card-head">
      <div>
        <h2>30 / 60 / 90-Day Execution &amp; Incrementality Roadmap</h2>
        <span class="hint">Translating attribution findings into measurable business execution</span>
      </div>
    </div>
    <div class="grid-2">
      <div class="callout" style="margin-top:0;">
        <strong>Days 1–30 · Reallocate &amp; Instrument</strong><br>
        Shift <strong>$15,000</strong> from Display Ads (1.31&times; PB ROAS) into Paid Search (+$7.5k), Email (+$5k), and Organic Content (+$4.5k). Standardize UTM parameters and server-side conversion tracking across all 5 channels.
      </div>
      <div class="callout" style="margin-top:0; border-left-color: var(--teal); background: #f0fdfa; color: #134e4a;">
        <strong>Days 31–60 · Optimize Funnels &amp; Test</strong><br>
        Run geo-holdout / A/B incrementality tests on the trimmed Display spend and scaled Email drip cohorts. Build retargeting audiences specifically from <code>Social Media</code> first-touch visitors (4.64&times; FT ROAS).
      </div>
    </div>
    <div class="callout" style="border-left-color: var(--green); background: #f0fdf4; color: #14532d;">
      <strong>Days 61–90 · Calibrate on Live CRM &amp; Scale</strong><br>
      Recalibrate the <strong>Markov Chain removal-effect model</strong> (already implemented in <code>scripts/markov_attribution.py</code>) on live CRM logs and validate against <strong>Shapley Value</strong> scoring. Track monthly blended ROAS against the <strong>4.16&times;</strong> base-case target (range: <strong>4.01&times;–4.32&times;</strong>).
    </div>
  </section>

  <footer>
    Grito Labs Corporate Project &bull; Data Model: 4-table Star Schema (SQLite 3.50) &bull; Reproducible via <code>python scripts/build_all.py</code>
  </footer>
</div>

<script>
const DATA = {json.dumps(DATA)};

const COLORS = {{
  "Paid Search": "#2563eb",
  "Email Marketing": "#0d9488",
  "Organic Content": "#16a34a",
  "Social Media": "#7c3aed",
  "Display Ads": "#dc2626"
}};

const fmtUSD = v => "$" + Number(v).toLocaleString("en-US", {{ minimumFractionDigits: 0, maximumFractionDigits: 0 }});
const fmtUSD2 = v => "$" + Number(v).toLocaleString("en-US", {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }});
const fmtNum = v => Number(v).toLocaleString("en-US");

// KPI Cards
const s = DATA.summary;
const kpiCards = [
  {{ label: "Total Revenue", value: fmtUSD2(s.total_revenue_usd), sub: `${{s.total_conversions}} conversions`, cls: "neutral" }},
  {{ label: "Total Spend", value: fmtUSD2(s.total_spend_usd), sub: `${{fmtNum(s.total_touchpoints)}} touchpoints`, cls: "neutral" }},
  {{ label: "Blended ROAS", value: `${{s.blended_roas.toFixed(2)}}×`, sub: `Projected: ${{s.projected_roas.toFixed(2)}}×`, cls: "" }},
  {{ label: "Projected Lift", value: `+${{s.revenue_lift_pct.toFixed(2)}}%`, sub: `+${{fmtUSD2(s.revenue_lift_usd)}}`, cls: "" }},
  {{ label: "Blended CAC", value: fmtUSD2(s.avg_cac_usd), sub: `Avg CLV: ${{fmtUSD2(s.avg_clv_usd)}}`, cls: "neutral" }},
  {{ label: "Total Users", value: fmtNum(s.total_users), sub: "Jan–Jun 2026 Cohort", cls: "neutral" }}
];
document.getElementById("kpi-cards").innerHTML = kpiCards.map(k => `
  <div class="kpi">
    <div class="label">${{k.label}}</div>
    <div class="value">${{k.value}}</div>
    <div class="sub ${{k.cls}}">${{k.sub}}</div>
  </div>
`).join("");

// Attribution model interactive rendering
function renderAttribution(model) {{
  const rows = [...DATA.attribution].sort((a, b) => b[model + "_rev"] - a[model + "_rev"]);
  const maxRev = Math.max(...rows.map(r => r[model + "_rev"]));
  document.getElementById("attr-bars").innerHTML = rows.map(r => {{
    const rev = r[model + "_rev"];
    const pct = (rev / maxRev * 100).toFixed(1);
    const roas = r[model + "_roas"].toFixed(2);
    return `
      <div class="bar-row">
        <div class="bar-meta">
          <span>${{r.channel}}</span>
          <span>${{fmtUSD(rev)}} (${{roas}}&times;)</span>
        </div>
        <div class="bar-track">
          <div class="bar-fill" style="width:${{pct}}%;background:${{COLORS[r.channel]}}"></div>
        </div>
      </div>
    `;
  }}).join("");

  document.querySelector("#attr-table tbody").innerHTML = rows.map(r => {{
    const conv = r[model + "_conv"];
    const rev = r[model + "_rev"];
    const roas = r[model + "_roas"];
    const cac = conv > 0 ? r.spend_usd / conv : 0;
    return `
      <tr>
        <td><strong>${{r.channel}}</strong></td>
        <td>${{fmtUSD(r.spend_usd)}}</td>
        <td>${{conv.toFixed(1)}}</td>
        <td>${{fmtUSD(rev)}}</td>
        <td><strong>${{roas.toFixed(2)}}&times;</strong></td>
        <td>${{fmtUSD2(cac)}}</td>
      </tr>
    `;
  }}).join("");
}}

document.querySelectorAll("#model-tabs .tab").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll("#model-tabs .tab").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    renderAttribution(btn.dataset.model);
  }});
}});
renderAttribution("markov");

// Markov Chain table
document.querySelector("#markov-table tbody").innerHTML = DATA.markov.map(m => `
  <tr>
    <td><strong>${{m.channel}}</strong></td>
    <td>${{(m.prob_without_channel * 100).toFixed(2)}}%</td>
    <td><strong>${{(m.removal_effect * 100).toFixed(1)}}%</strong></td>
    <td>${{m.markov_share_pct.toFixed(1)}}%</td>
    <td>${{fmtUSD(m.markov_rev)}}</td>
    <td><strong>${{m.markov_roas.toFixed(2)}}&times;</strong></td>
  </tr>
`).join("");

// Elasticity Sensitivity table
document.querySelector("#sens-table tbody").innerHTML = DATA.sensitivity.map(s => `
  <tr>
    <td><strong>${{s.scenario.replace(" / Linear", "").replace("alpha=", "&alpha;=")}}</strong></td>
    <td>${{fmtUSD(s.projected_rev_usd)}}</td>
    <td class="pos">+${{s.rev_lift_pct.toFixed(2)}}%</td>
    <td><strong>${{s.projected_roas.toFixed(2)}}&times;</strong></td>
    <td>${{s.lowest_roas_channel}} (${{s.display_ads_roas.toFixed(2)}}&times;)</td>
  </tr>
`).join("");

// Budget Reallocation table
document.querySelector("#realloc-table tbody").innerHTML = DATA.reallocation.map(r => {{
  const cls = r.spend_delta_usd >= 0 ? "pos" : "neg";
  const sign = r.spend_delta_usd >= 0 ? "+$" : "-$";
  return `
    <tr>
      <td><strong>${{r.channel}}</strong></td>
      <td>${{fmtUSD(r.spend_usd)}}</td>
      <td class="${{cls}}">${{sign}}${{Math.abs(r.spend_delta_usd).toLocaleString("en-US", {{maximumFractionDigits: 0}})}}</td>
      <td>${{fmtUSD(r.recommended_spend_usd)}}</td>
      <td>${{fmtUSD(r.projected_rev_usd)}}</td>
      <td><strong>${{r.projected_roas.toFixed(2)}}&times;</strong></td>
    </tr>
  `;
}}).join("");

// Top Paths
document.querySelector("#paths-table tbody").innerHTML = DATA.top_paths.slice(0, 10).map(p => `
  <tr>
    <td>${{p.journey_path}}</td>
    <td>${{p.path_length}}</td>
    <td><strong>${{p.conversions}}</strong></td>
    <td>${{fmtUSD(p.total_revenue_usd)}}</td>
    <td>${{fmtUSD2(p.avg_order_value_usd)}}</td>
  </tr>
`).join("");

// Channel KPIs
document.querySelector("#kpi-table tbody").innerHTML = DATA.channel_kpis.map(k => `
  <tr>
    <td><strong>${{k.channel}}</strong></td>
    <td>${{fmtNum(k.impressions)}}</td>
    <td>${{fmtNum(k.clicks)}}</td>
    <td>${{k.ctr_pct.toFixed(2)}}%</td>
    <td>${{fmtUSD2(k.cpc_usd)}}</td>
    <td>${{fmtUSD(k.spend_usd)}}</td>
    <td>${{k.last_touch_conversions}}</td>
    <td>${{fmtUSD2(k.cac_usd)}}</td>
    <td>${{fmtUSD2(k.avg_clv_usd)}}</td>
    <td><strong>${{k.clv_cac_ratio.toFixed(2)}}&times;</strong></td>
  </tr>
`).join("");

// Campaign Performance
document.querySelector("#camp-table tbody").innerHTML = DATA.campaign_performance.map(c => {{
  const tierCls = c.performance_tier === "High Performer" ? "high" : c.performance_tier === "Moderate Performer" ? "mod" : "low";
  return `
    <tr>
      <td><strong>${{c.campaign_name}}</strong></td>
      <td>${{c.channel}}</td>
      <td>${{fmtUSD(c.spend_usd)}}</td>
      <td>${{c.ctr_pct.toFixed(2)}}%</td>
      <td>${{c.conversions}}</td>
      <td>${{fmtUSD(c.revenue_usd)}}</td>
      <td><strong>${{c.roas.toFixed(2)}}&times;</strong></td>
      <td><span class="pill ${{tierCls}}">${{c.performance_tier}}</span></td>
    </tr>
  `;
}}).join("");
</script>
</body>
</html>
"""

OUT_HTML.write_text(html, encoding="utf-8")
print(f"Wrote self-contained dashboard: {OUT_HTML}")
