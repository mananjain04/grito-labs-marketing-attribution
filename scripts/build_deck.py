"""Generate an executive presentation deck PDF (landscape 16:9-style) using ReportLab."""

from pathlib import Path
import json

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
CHARTS = ROOT / "outputs" / "charts"
OUT_PDF = ROOT / "docs" / "Grito_Labs_Executive_Deck.pdf"

NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
TEAL = colors.HexColor("#0D9488")
GREEN = colors.HexColor("#16A34A")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")

PAGE_W, PAGE_H = landscape(letter)
MARGIN = 0.5 * inch

styles = getSampleStyleSheet()
title_style = ParagraphStyle("DeckTitle", parent=styles["Title"], fontSize=28, leading=34, textColor=NAVY, alignment=0, spaceAfter=10)
subtitle_style = ParagraphStyle("DeckSubtitle", parent=styles["Normal"], fontSize=13, leading=18, textColor=SLATE, spaceAfter=18)
h1_style = ParagraphStyle("SlideH1", parent=styles["Heading1"], fontSize=18, leading=22, textColor=NAVY, spaceAfter=6)
kicker_style = ParagraphStyle("Kicker", parent=styles["Normal"], fontSize=8.5, textColor=BLUE, fontName="Helvetica-Bold", spaceAfter=2)
body_style = ParagraphStyle("DeckBody", parent=styles["Normal"], fontSize=9.5, leading=14, textColor=NAVY)
muted_style = ParagraphStyle("DeckMuted", parent=styles["Normal"], fontSize=8, leading=11, textColor=SLATE)
kpi_label = ParagraphStyle("KpiLabel", parent=styles["Normal"], fontSize=7.5, textColor=SLATE, fontName="Helvetica-Bold", alignment=1)
kpi_val = ParagraphStyle("KpiVal", parent=styles["Normal"], fontSize=16, leading=20, textColor=NAVY, fontName="Helvetica-Bold", alignment=1)
kpi_sub = ParagraphStyle("KpiSub", parent=styles["Normal"], fontSize=7.5, textColor=GREEN, alignment=1)


def header_footer(canvas, doc):
    canvas.saveState()
    page_num = doc.page
    if page_num > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.6)
        canvas.line(MARGIN, 0.42 * inch, PAGE_W - MARGIN, 0.42 * inch)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(SLATE)
        canvas.drawString(MARGIN, 0.25 * inch, "Grito Labs  |  Multi-Channel Marketing Attribution & ROI Analytics")
        canvas.drawRightString(PAGE_W - MARGIN, 0.25 * inch, f"Slide {page_num}")
    else:
        canvas.setFillColor(BLUE)
        canvas.rect(0, PAGE_H - 0.14 * inch, PAGE_W, 0.14 * inch, fill=1, stroke=0)
    canvas.restoreState()


def make_table(rows, col_widths, highlight_col=None):
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.2),
        ("FONTSIZE", (0, 1), (-1, -1), 8.2),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    if highlight_col is not None:
        style.append(("FONTNAME", (highlight_col, 1), (highlight_col, -1), "Helvetica-Bold"))
        style.append(("TEXTCOLOR", (highlight_col, 1), (highlight_col, -1), BLUE))
    t.setStyle(TableStyle(style))
    return t


def build():
    s = DATA["summary"]
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=landscape(letter),
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=0.45 * inch,
        bottomMargin=0.52 * inch,
        title="Grito Labs - Multi-Channel Marketing Attribution & ROI Deck",
    )
    story = []

    # ── Slide 1: Cover ────────────────────────────────────────────────────────
    story.append(Spacer(1, 1.3 * inch))
    story.append(Paragraph("TECHFEST IIT BOMBAY  ·  CORPORATE PROJECT  ·  GRITO LABS", kicker_style))
    story.append(Paragraph("Multi-Channel Marketing Attribution &amp; ROI Analytics", title_style))
    story.append(Paragraph(
        "SQL-driven multi-touch attribution framework, customer journey path analysis, "
        "and budget-neutral optimization strategy (H1 2026).",
        subtitle_style,
    ))
    story.append(Spacer(1, 0.25 * inch))
    cover_meta = Table(
        [
            [Paragraph("DATA SCOPE", kpi_label), Paragraph("STACK &amp; TESTS", kpi_label), Paragraph("MODELS COMPARED", kpi_label), Paragraph("PROJECTED LIFT", kpi_label)],
            [Paragraph(f"{s['total_users']:,} Users · {s['total_touchpoints']:,} Touches", kpi_sub),
             Paragraph("SQLite 3.50 · Python · pytest", kpi_sub),
             Paragraph("FT · LT · Linear · PB · Markov", kpi_sub),
             Paragraph(f"+14.96% to +23.82% (Fixed)", kpi_sub)],
        ],
        colWidths=[2.45 * inch] * 4,
    )
    cover_meta.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(cover_meta)
    story.append(Spacer(1, 0.9 * inch))
    story.append(Paragraph(
        "Prepared by: Manan Jain  |  Repo: github.com/mananjain04/grito-labs-marketing-attribution  |  "
        "Live Dashboard: mananjain04.github.io/grito-labs-marketing-attribution/dashboard/",
        muted_style,
    ))
    story.append(PageBreak())

    # ── Slide 2: Executive Summary ────────────────────────────────────────────
    story.append(Paragraph("01  ·  EXECUTIVE SUMMARY", kicker_style))
    story.append(Paragraph("Last-Touch Misallocates Credit — Reallocation Unlocks +19.19% Revenue", h1_style))
    story.append(Spacer(1, 0.12 * inch))
    kpi_tbl = Table(
        [
            [Paragraph("TOTAL REVENUE", kpi_label), Paragraph("TOTAL SPEND", kpi_label), Paragraph("BLENDED ROAS", kpi_label), Paragraph("BLENDED CAC", kpi_label), Paragraph("PROJECTED REV", kpi_label)],
            [Paragraph(f"${s['total_revenue_usd']:,.2f}", kpi_val),
             Paragraph(f"${s['total_spend_usd']:,.2f}", kpi_val),
             Paragraph(f"{s['blended_roas']:.2f}x", kpi_val),
             Paragraph(f"${s['avg_cac_usd']:,.2f}", kpi_val),
             Paragraph(f"${s['projected_revenue_usd']:,.2f}", kpi_val)],
            [Paragraph(f"{s['total_conversions']:,} conversions", kpi_sub),
             Paragraph("10 campaigns · 5 channels", kpi_sub),
             Paragraph(f"Target: {s['projected_roas']:.2f}x", kpi_sub),
             Paragraph(f"Avg CLV: ${s['avg_clv_usd']:,.2f}", kpi_sub),
             Paragraph(f"+${s['revenue_lift_usd']:,.2f} (+{s['revenue_lift_pct']:.2f}%)", kpi_sub)],
        ],
        colWidths=[1.96 * inch] * 5,
    )
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 0.25 * inch))

    bullets = [
        ("<b>Problem:</b> Traditional Last-Touch attribution credits only the final click before conversion, making upper-funnel discovery look unprofitable and starving future demand.",),
        ("<b>Core Finding:</b> <b>Social Media</b> appears weak under Last-Touch (<b>0.97x ROAS</b>) but drives the largest first-touch acquisition volume (<b>4.64x FT ROAS</b>, 494 first-touch conversions). <b>Display Ads</b> underperforms across all models (<b>1.31x Position-Based ROAS</b>, $178.59 PB CAC).",),
        ("<b>Reconciliation Guarantee:</b> All 5 attribution models (First-Touch, Last-Touch, Linear, Position-Based 40/20/40, and data-driven Markov Chain) sum identically to <b>$359,235.39</b> actual revenue ($0.00 discrepancy, verified via <code>pytest</code>).",),
        ("<b>Recommendation:</b> Execute a budget-neutral shift of <b>$15,000</b> from Display Ads and <b>$2,000</b> from Social Media into <b>Paid Search (+$7.5k)</b>, <b>Email (+$5k)</b>, and <b>Organic (+$4.5k)</b>. Under conservative diminishing returns (alpha = 0.85), revenue rises by <b>+$68,955.15 (+19.19%)</b>.",),
    ]
    for (b,) in bullets:
        story.append(Paragraph(f"•  {b}", body_style))
        story.append(Spacer(1, 0.1 * inch))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph(
        "<b>Data Note:</b> Because no raw CSV was bundled in PS_Grito_labs.pdf, a reproducible 4-table star-schema dataset "
        "(seed=42) was engineered in Python and queried entirely via SQLite 3.50.",
        muted_style,
    ))
    story.append(PageBreak())

    # ── Slide 3: Channel KPIs & Unit Economics ────────────────────────────────
    story.append(Paragraph("02  ·  CHANNEL PERFORMANCE & UNIT ECONOMICS", kicker_style))
    story.append(Paragraph("Baseline Funnel Metrics Across 5 Acquisition Channels", h1_style))
    story.append(Spacer(1, 0.1 * inch))
    kpi_rows = [["Channel", "Impressions", "Clicks", "CTR", "CPC", "Spend", "LT Conv", "LT CAC", "LT ROAS", "Avg CLV", "CLV:CAC"]]
    for k in DATA["channel_kpis"]:
        kpi_rows.append([
            k["channel"], f"{k['impressions']:,}", f"{k['clicks']:,}", f"{k['ctr_pct']:.2f}%",
            f"${k['cpc_usd']:.2f}", f"${k['spend_usd']:,.0f}", f"{k['last_touch_conversions']:,}",
            f"${k['cac_usd']:.2f}", f"{k['roas']:.2f}x", f"${k['avg_clv_usd']:.2f}", f"{k['clv_cac_ratio']:.2f}x",
        ])
    story.append(make_table(kpi_rows, [1.45*inch, 0.9*inch, 0.72*inch, 0.62*inch, 0.62*inch, 0.85*inch, 0.72*inch, 0.78*inch, 0.75*inch, 0.85*inch, 0.74*inch], highlight_col=10))
    story.append(Spacer(1, 0.18 * inch))
    story.append(Image(str(CHARTS / "02_roas_and_cac.png"), width=9.6 * inch, height=4.09 * inch))
    story.append(PageBreak())

    # ── Slide 4: Multi-Touch Attribution Comparison (5 Models) ───────────────
    story.append(Paragraph("03  ·  ATTRIBUTION MODEL COMPARISON", kicker_style))
    story.append(Paragraph("Comparing 4 SQL Rule-Based Models + Data-Driven Markov Chain", h1_style))
    story.append(Spacer(1, 0.08 * inch))
    attr_rows = [["Channel", "Spend", "FT ROAS", "LT ROAS", "Lin ROAS", "PB Rev", "PB ROAS", "Markov Rev", "Markov ROAS", "Markov CAC"]]
    for a in DATA["attribution"]:
        attr_rows.append([
            a["channel"], f"${a['spend_usd']:,.0f}", f"{a['first_touch_roas']:.2f}x", f"{a['last_touch_roas']:.2f}x",
            f"{a['linear_roas']:.2f}x", f"${a['position_based_rev']:,.0f}", f"{a['position_based_roas']:.2f}x",
            f"${a['markov_rev']:,.0f}", f"{a['markov_roas']:.2f}x", f"${a['markov_cac']:.2f}",
        ])
    story.append(make_table(attr_rows, [1.4*inch, 0.85*inch, 0.78*inch, 0.78*inch, 0.78*inch, 0.95*inch, 0.82*inch, 0.98*inch, 0.92*inch, 0.92*inch], highlight_col=8))
    story.append(Spacer(1, 0.14 * inch))
    story.append(Image(str(CHARTS / "01_attribution_comparison.png"), width=8.6 * inch, height=4.3 * inch))
    story.append(PageBreak())

    # ── Slide 5: Markov Chain Removal Effect & Transition Matrix ─────────────
    story.append(Paragraph("04  ·  DATA-DRIVEN MARKOV CHAIN ATTRIBUTION", kicker_style))
    story.append(Paragraph("Removal Effects Confirm Paid Search, Email &amp; Social Drive Conversion", h1_style))
    story.append(Spacer(1, 0.08 * inch))
    m_rows = [["Channel", "Base Conv. Prob.", "Prob. w/o Channel", "Removal Effect", "Share (%)", "Attributed Conv.", "Markov Rev", "Markov ROAS"]]
    for m in DATA["markov"]:
        m_rows.append([
            m["channel"], f"{m['base_conv_prob']*100:.2f}%", f"{m['prob_without_channel']*100:.2f}%",
            f"{m['removal_effect']*100:.2f}%", f"{m['markov_share_pct']:.2f}%", f"{m['markov_conv']:.1f}",
            f"${m['markov_rev']:,.2f}", f"{m['markov_roas']:.2f}x",
        ])
    story.append(make_table(m_rows, [1.45*inch, 1.15*inch, 1.2*inch, 1.15*inch, 0.85*inch, 1.15*inch, 1.15*inch, 1.0*inch], highlight_col=3))
    story.append(Spacer(1, 0.12 * inch))
    story.append(Image(str(CHARTS / "06_markov_removal_effect.png"), width=9.6 * inch, height=3.93 * inch))
    story.append(PageBreak())

    # ── Slide 6: Customer Journey Paths ───────────────────────────────────────
    story.append(Paragraph("05  ·  CUSTOMER JOURNEY PATH ANALYSIS", kicker_style))
    story.append(Paragraph("Social Media &amp; Display Open the Funnel; Paid Search &amp; Email Close It", h1_style))
    story.append(Spacer(1, 0.08 * inch))
    story.append(Image(str(CHARTS / "03_top_journey_paths.png"), width=9.4 * inch, height=4.83 * inch))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(
        "<b>SQL Technique:</b> Paths extracted using SQLite 3.50 <code>STRING_AGG(channel, ' -> ' ORDER BY timestamp, touchpoint_id)</code> "
        "to guarantee strict chronological ordering across all multi-touch journeys.",
        muted_style,
    ))
    story.append(PageBreak())

    # ── Slide 7: Budget Reallocation & Projected Lift ─────────────────────────
    story.append(Paragraph("06  ·  BUDGET REALLOCATION STRATEGY", kicker_style))
    story.append(Paragraph("Budget-Neutral Optimization: +$68,955.15 Revenue (+19.19%) at Fixed Spend", h1_style))
    story.append(Spacer(1, 0.08 * inch))
    r_rows = [["Channel", "Current Spend", "Shift", "Rec. Spend", "Current PB Rev", "Proj. Rev (a=0.85)", "Rev Delta", "Proj. ROAS"]]
    for r in DATA["reallocation"]:
        d_str = f"+${r['spend_delta_usd']:,.0f}" if r["spend_delta_usd"] >= 0 else f"-${abs(r['spend_delta_usd']):,.0f}"
        rd_str = f"+${r['rev_delta_usd']:,.2f}" if r["rev_delta_usd"] >= 0 else f"-${abs(r['rev_delta_usd']):,.2f}"
        r_rows.append([
            r["channel"], f"${r['spend_usd']:,.2f}", d_str,
            f"${r['recommended_spend_usd']:,.2f}", f"${r['position_based_rev']:,.2f}",
            f"${r['projected_rev_usd']:,.2f}", rd_str, f"{r['projected_roas']:.2f}x",
        ])
    story.append(make_table(r_rows, [1.35*inch, 1.1*inch, 0.9*inch, 1.1*inch, 1.25*inch, 1.45*inch, 1.1*inch, 0.9*inch], highlight_col=7))
    story.append(Spacer(1, 0.14 * inch))
    story.append(Image(str(CHARTS / "04_budget_reallocation.png"), width=9.6 * inch, height=4.09 * inch))
    story.append(PageBreak())

    # ── Slide 8: Elasticity Sensitivity Analysis ──────────────────────────────
    story.append(Paragraph("07  ·  ELASTICITY SENSITIVITY ANALYSIS", kicker_style))
    story.append(Paragraph("Reallocation Remains Highly Profitable Across All Elasticity Scenarios", h1_style))
    story.append(Spacer(1, 0.08 * inch))
    s_rows = [["Scenario", "Alpha", "Fixed Budget", "Baseline Rev", "Projected Rev", "Lift ($)", "Lift (%)", "Proj. ROAS", "Lowest Ch."]]
    for sc in DATA["sensitivity"]:
        s_rows.append([
            sc["scenario"], f"{sc['alpha']:.2f}", f"${sc['total_spend_usd']:,.2f}", f"${sc['baseline_rev_usd']:,.2f}",
            f"${sc['projected_rev_usd']:,.2f}", f"+${sc['rev_lift_usd']:,.2f}", f"+{sc['rev_lift_pct']:.2f}%",
            f"{sc['projected_roas']:.2f}x", f"{sc['lowest_roas_channel']} ({sc['display_ads_roas']:.2f}x)",
        ])
    story.append(make_table(s_rows, [1.9*inch, 0.55*inch, 1.0*inch, 1.0*inch, 1.05*inch, 0.95*inch, 0.72*inch, 0.8*inch, 1.5*inch], highlight_col=7))
    story.append(Spacer(1, 0.14 * inch))
    story.append(Image(str(CHARTS / "07_sensitivity_analysis.png"), width=9.6 * inch, height=4.03 * inch))
    story.append(Spacer(1, 0.08 * inch))
    story.append(Paragraph(
        "<b>Robustness Conclusion:</b> Even under conservative diminishing returns (alpha=0.70), revenue increases by +$53,752.66 (+14.96%), "
        "and <b>Display Ads</b> stays the lowest-ROAS channel under every scenario and every attribution model.",
        muted_style,
    ))
    story.append(PageBreak())

    # ── Slide 9: Monthly Trend & 30/60/90 Roadmap ─────────────────────────────
    story.append(Paragraph("08  ·  EXECUTION ROADMAP &amp; VALIDATION", kicker_style))
    story.append(Paragraph("Monthly Trends &amp; 30 / 60 / 90-Day Implementation Plan", h1_style))
    story.append(Spacer(1, 0.08 * inch))
    story.append(Image(str(CHARTS / "05_monthly_trend.png"), width=8.6 * inch, height=4.16 * inch))
    story.append(Spacer(1, 0.05 * inch))
    story.append(Paragraph(
        "<i>Note: June revenue reflects right-censoring (simulated cohorts enter Jan 1–Jun 15, leaving fewer multi-week journeys closing before Jun 30).</i>",
        muted_style,
    ))
    story.append(Spacer(1, 0.1 * inch))
    plan_tbl = Table(
        [
            [Paragraph("DAYS 1–30: REALLOCATE", kpi_label), Paragraph("DAYS 31–60: TEST &amp; OPTIMIZE", kpi_label), Paragraph("DAYS 61–90: CALIBRATE &amp; SCALE", kpi_label)],
            [Paragraph("• Shift $15k from Display Ads to Paid Search (+$7.5k), Email (+$5k), Organic (+$4.5k).<br/>• Standardize UTMs &amp; server-side conversion tracking.", body_style),
             Paragraph("• Run geo-holdout / A/B incrementality tests on trimmed Display &amp; scaled Email.<br/>• Retarget Social Media first-touch visitors (4.64x FT ROAS).", body_style),
             Paragraph("• Recalibrate the <b>Markov Chain</b> model on live CRM logs &amp; validate via <b>Shapley Value</b>.<br/>• Track ROAS vs. <b>4.01x–4.32x</b> target range.", body_style)],
        ],
        colWidths=[3.15 * inch] * 3,
    )
    plan_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(plan_tbl)

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f"Wrote Executive Deck PDF: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
