"""
Generate a detailed preparation PDF covering:
  1. Exposure-Bias Correction
  2. Inverse Propensity Weighting (IPW)
  3. Ablation Studies
  4. Comparative Analysis (Model Bake-Off)

All explained in the context of the Tow&Order project.
"""
import os, sys
from pathlib import Path
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, KeepTogether,
)

# ── colours ──────────────────────────────────────────────────────────
NAVY      = colors.HexColor("#0B1222")
INDIGO    = colors.HexColor("#6366F1")
TEAL      = colors.HexColor("#14B8A6")
SLATE     = colors.HexColor("#64748B")
LIGHT_BG  = colors.HexColor("#F1F5F9")
WHITE     = colors.white
RED_SOFT  = colors.HexColor("#EF4444")
GREEN_OK  = colors.HexColor("#22C55E")
AMBER     = colors.HexColor("#F59E0B")
DARK_ROW  = colors.HexColor("#E2E8F0")

OUT_PATH = Path(__file__).resolve().parents[1] / "TowAndOrder_Exposure_Bias_Prep_Guide.pdf"

# ── styles ───────────────────────────────────────────────────────────
base = getSampleStyleSheet()

sTitle = ParagraphStyle("sTitle", parent=base["Title"],
    fontSize=22, leading=28, textColor=NAVY, spaceAfter=4*mm,
    alignment=TA_CENTER)
sSubtitle = ParagraphStyle("sSubtitle", parent=base["Normal"],
    fontSize=11, leading=14, textColor=SLATE, alignment=TA_CENTER,
    spaceAfter=10*mm)
sH1 = ParagraphStyle("sH1", parent=base["Heading1"],
    fontSize=16, leading=20, textColor=INDIGO, spaceBefore=8*mm,
    spaceAfter=4*mm, borderWidth=0, borderPadding=0)
sH2 = ParagraphStyle("sH2", parent=base["Heading2"],
    fontSize=13, leading=17, textColor=NAVY, spaceBefore=5*mm,
    spaceAfter=3*mm)
sH3 = ParagraphStyle("sH3", parent=base["Heading3"],
    fontSize=11, leading=14, textColor=SLATE, spaceBefore=3*mm,
    spaceAfter=2*mm)
sBody = ParagraphStyle("sBody", parent=base["Normal"],
    fontSize=10, leading=14, textColor=NAVY, alignment=TA_JUSTIFY,
    spaceAfter=3*mm)
sBodyBold = ParagraphStyle("sBodyBold", parent=sBody, fontName="Helvetica-Bold")
sBullet = ParagraphStyle("sBullet", parent=sBody, leftIndent=12*mm,
    bulletIndent=6*mm, spaceAfter=1.5*mm)
sFormula = ParagraphStyle("sFormula", parent=sBody, fontName="Courier",
    fontSize=9.5, leading=13, alignment=TA_CENTER, spaceBefore=3*mm,
    spaceAfter=3*mm, backColor=LIGHT_BG, borderPadding=4*mm)
sCaption = ParagraphStyle("sCaption", parent=sBody, fontSize=8.5,
    textColor=SLATE, alignment=TA_CENTER, spaceAfter=4*mm)
sCallout = ParagraphStyle("sCallout", parent=sBody, fontSize=10,
    leading=14, backColor=LIGHT_BG, borderPadding=4*mm,
    spaceBefore=3*mm, spaceAfter=4*mm, leftIndent=4*mm, rightIndent=4*mm)
sFooter = ParagraphStyle("sFooter", parent=sBody, fontSize=7.5,
    textColor=SLATE, alignment=TA_CENTER)

# ── helpers ──────────────────────────────────────────────────────────
def p(text, style=sBody):
    return Paragraph(text, style)

def spacer(h=3*mm):
    return Spacer(1, h)

def heading1(text):
    return p(text, sH1)

def heading2(text):
    return p(text, sH2)

def heading3(text):
    return p(text, sH3)

def bullet_list(items, style=sBullet):
    return [p(f"• {item}", style) for item in items]

def make_table(data, col_widths=None, header=True):
    """Return a styled Table flowable."""
    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), INDIGO),
        ("TEXTCOLOR",  (0, 0), (-1, 0), WHITE),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 8.5),
        ("LEADING",    (0, 0), (-1, -1), 12),
        ("ALIGN",      (0, 0), (-1, -1), "LEFT"),
        ("VALIGN",     (0, 0), (-1, -1), "TOP"),
        ("GRID",       (0, 0), (-1, -1), 0.4, SLATE),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING",   (0, 0), (-1, -1), 4),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
    ]
    # alternate row shading
    for i in range(1, len(data)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), DARK_ROW))
    t.setStyle(TableStyle(cmds))
    return t

# ── build document ───────────────────────────────────────────────────
def build():
    doc = SimpleDocTemplate(
        str(OUT_PATH), pagesize=A4,
        leftMargin=18*mm, rightMargin=18*mm,
        topMargin=15*mm, bottomMargin=15*mm,
        title="Tow&Order — Exposure-Bias Correction Prep Guide",
        author="Tow&Order Team",
    )
    story = []

    # ═══════════════════════  COVER  ═══════════════════════════════════
    story.append(spacer(25*mm))
    story.append(p("Tow&Order", sTitle))
    story.append(p("Exposure-Bias Correction Experiments<br/>"
                    "IPW · Ablations · Comparative Analysis<br/><br/>"
                    "<font size=9 color='#64748B'>Comprehensive Preparation Guide</font>", sSubtitle))
    story.append(spacer(10*mm))
    story.append(p(f"Prepared: {date.today().strftime('%d %B %Y')}", sSubtitle))
    story.append(PageBreak())

    # ═══════════════════════  TABLE OF CONTENTS  ═══════════════════════
    story.append(heading1("Table of Contents"))
    toc_items = [
        "1. The Core Problem — Exposure Bias (Selection Bias)",
        "2. Inverse Propensity Weighting (IPW) — The Horvitz–Thompson Fix",
        "3. The External Congestion Prior — Anchoring Without Ticket Data",
        "4. Blind-Spot Divergence — The Deploy-Here Score",
        "5. Ablation Studies — Proving Every Component Matters",
        "6. Comparative Analysis — The Model Bake-Off",
        "7. Why These Techniques Over Alternatives",
        "8. Quick-Reference Summary Table",
    ]
    for item in toc_items:
        story.append(p(item, sBullet))
    story.append(PageBreak())

    # ═══════════════════════  SECTION 1  ═══════════════════════════════
    story.append(heading1("1. The Core Problem — Exposure Bias (Selection Bias)"))

    story.append(heading2("1.1 What Is Exposure Bias?"))
    story.append(p(
        "Exposure bias (also called <b>selection bias</b> or <b>observation bias</b>) occurs when "
        "your dataset only records events where an observer was present to look for them, rather "
        "than where events actually happened. The data tells you about the <i>observer's behaviour</i>, "
        "not about the phenomenon you care about."
    ))

    story.append(heading2("1.2 The Tow&Order Context"))
    story.append(p(
        "The Bengaluru parking-violation dataset contains <b>298,445 real e-challan records</b> from "
        "November 2023 to April 2024. A ticket is only created when a police officer with an "
        "enforcement handheld device is physically present and chooses to issue it."
    ))
    story.append(p(
        "<b>The critical discovery:</b> After converting timestamps from UTC to IST, enforcement "
        "device activity peaks at <b>11:00 AM</b> and collapses to <b>~2.2% of the daytime peak</b> "
        "between <b>IST 15:00–24:00</b> — exactly when commercial-area congestion peaks."
    ))

    story.append(heading2("1.3 The Dangerous Feedback Loop"))
    story.append(p(
        "If a machine learning model trains directly on raw ticket counts, it learns:"
    ))
    story.append(p(
        '"Few tickets at 7:00 PM"  →  "No violations at 7:00 PM"  →  "Don\'t send patrols at 7:00 PM"',
        sFormula
    ))
    story.append(p(
        "This is an <b>endogeneity loop</b>: the model's output reinforces the bias in its own "
        "training data. Evening rush-hour corridors look 'safe' — not because violations stopped, "
        "but because <b>enforcement stopped</b>. Tow&Order's de-biasing engine breaks this loop."
    ))

    # ═══════════════════════  SECTION 2  ═══════════════════════════════
    story.append(PageBreak())
    story.append(heading1("2. Inverse Propensity Weighting (IPW)"))

    story.append(heading2("2.1 What IPW Is (In General)"))
    story.append(p(
        "<b>Inverse Propensity Weighting</b> is a foundational technique from causal inference "
        "and survey statistics, originally formalised as the <b>Horvitz–Thompson estimator</b> (1952). "
        "It corrects for unequal observation probabilities by re-weighting each observed data point "
        "by the inverse of its probability of being observed."
    ))
    story.append(p(
        "<b>Intuition:</b> If you are conducting a wildlife census and your camera trap only "
        "covers 10% of the forest, every animal photograph represents roughly 10 real animals. "
        "IPW formalises this principle mathematically."
    ))

    story.append(heading2("2.2 How IPW Works in Tow&Order — Step by Step"))

    story.append(heading3("Step 1: Estimate the Exposure (Propensity Score)"))
    story.append(p(
        "For every hour h ∈ [0, 23], we estimate the probability that a violation "
        "gets observed, called the <b>exposure</b> e(h):"
    ))
    story.append(p(
        "e(h) = Distinct Active Devices(h) / max(Distinct Active Devices)",
        sFormula
    ))
    story.append(p(
        "At 11:00 AM (peak enforcement): e(11) = 1.0 (100% relative exposure).<br/>"
        "At 7:00 PM (evening blind-spot): e(19) ≈ 0.05 (5% relative exposure)."
    ))

    story.append(heading3("Step 2: Invert the Exposure to Get the Weight"))
    story.append(p(
        "IPW(h) = min( 1 / max(e(h), floor) , cap )",
        sFormula
    ))
    story.append(p(
        "At 11:00 AM: Weight = 1/1.0 = <b>1.0×</b> (normal).<br/>"
        "At 7:00 PM: Weight = 1/0.05 = <b>20×</b> (each ticket represents many unobserved violations).<br/>"
        "Safety bounds: an <b>EXPOSURE_FLOOR</b> prevents division by zero; an <b>IPW_WEIGHT_CAP</b> "
        "(e.g. 12×) prevents a single outlier ticket from distorting everything."
    ))

    story.append(heading3("Step 3: Compute Latent Demand"))
    story.append(p(
        "Latent Demand = Σ (Ticket × IPW(hour))",
        sFormula
    ))
    story.append(p(
        "This transforms 'tickets written by police' into an estimate of 'actual violations "
        "committed by drivers', correcting up to <b>2.8×</b> in dark hours."
    ))

    story.append(heading2("2.3 The Limitation of IPW Alone"))
    story.append(p(
        "If a street had <b>zero</b> police presence and <b>0 tickets</b> were logged: "
        "0 × any_weight = 0. IPW cannot fix a complete absence of data. That is why Tow&Order "
        "adds the External Congestion Prior (Section 3).",
        sCallout
    ))

    story.append(heading2("2.4 Why IPW Over Other Techniques"))
    tbl = [
        [p("<b>Alternative</b>", sBodyBold), p("<b>Why IPW is Preferred</b>", sBodyBold)],
        ["Discard evening data entirely",
         "Loses real signal; wastes genuine evening tickets."],
        ["Synthetic data augmentation (SMOTE etc.)",
         "Fabricates fake data points; no causal grounding. IPW uses the actual observations."],
        ["Simple time-of-day feature in the model",
         "The model still trains on biased labels. A feature cannot fix a label that is structurally wrong."],
        ["Propensity Score Matching",
         "Requires a treated/control framework; ticket issuance is not a binary treatment."],
        ["Full causal model (IV / RDD)",
         "Needs an instrument or discontinuity; not available in this dataset."],
    ]
    story.append(make_table(tbl, col_widths=[55*mm, 115*mm]))
    story.append(spacer(3*mm))

    # ═══════════════════════  SECTION 3  ═══════════════════════════════
    story.append(PageBreak())
    story.append(heading1("3. The External Congestion Prior"))

    story.append(heading2("3.1 What It Is"))
    story.append(p(
        "The <b>External Congestion Prior</b> provides knowledge about traffic importance that is "
        "completely independent of police ticket records. It answers: <i>'Regardless of whether "
        "an officer visited, how critical is this road and how bad is traffic right now?'</i>"
    ))
    story.append(p(
        "The word <b>'Prior'</b> comes from Bayesian statistics — it means knowledge you already "
        "have <i>before</i> looking at any new data."
    ))

    story.append(heading2("3.2 The Two Components"))
    story.append(heading3("Component A: Road Hierarchy Weight (Spatial — Where?)"))
    story.append(p(
        "Extracted from OpenStreetMap (OSM) functional road classifications and location tags. "
        "A major arterial, ring road, or junction gets a high weight (up to 1.0). A quiet "
        "residential dead-end gets a low weight (~0.2). <b>This is a static property of the "
        "physical road — it does not change with time or police activity.</b>"
    ))

    story.append(heading3("Component B: Synthetic Rush-Hour Curve (Temporal — When?)"))
    story.append(p(
        "A canonical bimodal congestion curve peaking around 9:00 AM and 6:30 PM, based on "
        "standard traffic engineering knowledge. <b>This curve is not derived from ticket "
        "timestamps</b> — it comes from the universal commuter pattern."
    ))

    story.append(p(
        "Congestion Prior(cell, h) = Road Hierarchy Weight(cell) × Synthetic Rush-Hour(h)",
        sFormula
    ))

    story.append(heading2("3.3 Why an External Prior Is Necessary"))
    story.append(p(
        "The Prior solves IPW's zero-times-anything problem. If a critical junction had exactly "
        "0 tickets between 5 PM and 10 PM (because no officer was deployed there), IPW gives it "
        "a score of 0. The Prior ensures that junction still gets flagged based on its road class "
        "and rush-hour timing — both of which are independent of ticket data."
    ))
    story.append(p(
        "<b>Key design principle:</b> Both the road hierarchy and the rush-hour curve are "
        "<b>decoupled from ticket timing</b>. The enforcement feedback loop cannot 'learn them "
        "down to zero' because they were never derived from tickets in the first place.",
        sCallout
    ))

    # ═══════════════════════  SECTION 4  ═══════════════════════════════
    story.append(PageBreak())
    story.append(heading1("4. Blind-Spot Divergence — The Deploy-Here Score"))

    story.append(heading2("4.1 The Divergence Formula"))
    story.append(p(
        "The Divergence measures the gap between what traffic engineering predicts "
        "and what police records actually show:"
    ))
    story.append(p(
        "Divergence = Normalize(Congestion Prior) − Normalize(Observed Evening Ticket Share)",
        sFormula
    ))

    story.append(heading2("4.2 Interpreting the Score"))
    tbl2 = [
        [p("<b>Scenario</b>", sBodyBold), p("<b>Prior</b>", sBodyBold),
         p("<b>Tickets</b>", sBodyBold), p("<b>Divergence</b>", sBodyBold),
         p("<b>Action</b>", sBodyBold)],
        ["Quiet alley at 7 PM", "LOW", "LOW", "≈ 0", "No action needed"],
        ["Commercial market at 11 AM", "MEDIUM", "HIGH", "LOW / Negative",
         "Already covered by police"],
        ["Arterial junction at 7 PM", "VERY HIGH", "NEAR ZERO", "VERY HIGH",
         "BLIND-SPOT — Deploy here!"],
    ]
    story.append(make_table(tbl2, col_widths=[38*mm, 22*mm, 22*mm, 28*mm, 55*mm]))
    story.append(spacer(3*mm))

    story.append(heading2("4.3 The Final Blind-Spot Risk Index"))
    story.append(p(
        "blindspot_risk = 100 × Normalize(Latent Demand × (0.5 + 0.5 × Normalize(Divergence)))",
        sFormula
    ))
    story.append(p(
        "This index ranges from 0–100 and <b>mathematically forces deployment recommendations "
        "towards cells where data is missing but congestion is maxed out</b>. It reorders "
        "priorities: e.g. HAL Old Airport Road (high congestion, low enforcement) rises; "
        "a high-PCIS but well-enforced station drops."
    ))

    # ═══════════════════════  SECTION 5  ═══════════════════════════════
    story.append(PageBreak())
    story.append(heading1("5. Ablation Studies — Proving Every Component Matters"))

    story.append(heading2("5.1 What Is an Ablation Study?"))
    story.append(p(
        "The word <b>ablation</b> comes from surgery — it means surgically removing one specific "
        "part of a system to see how the rest functions without it. In machine learning, an "
        "ablation study systematically <b>removes or disables individual components</b> of your "
        "system one at a time to measure how much each piece actually contributes to performance."
    ))
    story.append(p(
        "<b>Purpose:</b> Without ablation, you cannot distinguish between a component that is "
        "genuinely solving a problem and one that is adding complexity without benefit (or even "
        "hurting performance through overfitting)."
    ))

    story.append(heading2("5.2 Ablation A — De-Biasing Engine Components"))
    story.append(p(
        "The full Tow&Order de-biasing system has two main engines: IPW and the Prior. "
        "To prove both are strictly necessary, we test four configurations:"
    ))
    tbl3 = [
        [p("<b>Variant</b>", sBodyBold), p("<b>IPW</b>", sBodyBold),
         p("<b>Prior</b>", sBodyBold), p("<b>What Happens</b>", sBodyBold),
         p("<b>Verdict</b>", sBodyBold)],
        ["1. Raw Data\n(Fully Ablated)", "OFF", "OFF",
         "Recommends patrolling residential markets at 11 AM. "
         "Completely ignores evening rush hour.", "FAILS — trapped in feedback loop"],
        ["2. IPW Only\n(Prior Ablated)", "ON", "OFF",
         "Evening tickets get re-inflated. But corridors with zero "
         "evening tickets remain at 0 (0 × weight = 0).", "INCOMPLETE — misses total blind-spots"],
        ["3. Prior Only\n(IPW Ablated)", "OFF", "ON",
         "Flags major highways by road class, but has no connection "
         "to actual parking violation patterns.", "INCOMPLETE — no data grounding"],
        ["4. Full System\n(No Ablation)", "ON", "ON",
         "Uses Divergence between Prior and observed tickets × Latent "
         "Demand. Correctly surfaces evening corridors.", "WINNER — solves blind-spot"],
    ]
    story.append(make_table(tbl3, col_widths=[28*mm, 12*mm, 12*mm, 72*mm, 42*mm]))
    story.append(spacer(3*mm))
    story.append(p(
        "<b>Conclusion:</b> IPW alone is insufficient. Prior alone is insufficient. "
        "Both are required: IPW corrects the volume; the Prior anchors the geography.",
        sCallout
    ))

    story.append(heading2("5.3 Ablation B — Feature Engineering (Forecasting Model)"))
    story.append(p(
        "When predicting daily violations per police station, we started with base lag features "
        "and tested adding more via forward-selection ablation:"
    ))
    tbl4 = [
        [p("<b>Feature Tested</b>", sBodyBold), p("<b>Description</b>", sBodyBold),
         p("<b>CV Result</b>", sBodyBold), p("<b>Decision</b>", sBodyBold)],
        ["Base features", "lag1, lag7, lag14, roll3, roll7, roll14,\nroll28, dow, is_weekend, month, is_holiday",
         "Baseline MAE", "Kept (foundation)"],
        ["ewma7", "7-day exponential weighted moving average",
         "Error INCREASED on validation", "ABLATED (removed)"],
        ["samedow_mean", "Historical average for\nstation × day-of-week",
         "Error DECREASED significantly", "KEPT"],
        ["days_to_holiday", "Calendar distance to nearest\nIndian public holiday",
         "Improved festival-week accuracy", "KEPT"],
        ["roll_std7", "7-day rolling standard deviation",
         "Marginal gain, unstable", "ABLATED (removed)"],
    ]
    story.append(make_table(tbl4, col_widths=[30*mm, 50*mm, 45*mm, 40*mm]))
    story.append(spacer(2*mm))
    story.append(p(
        "<b>Key lesson:</b> On a 150-day dataset, adding too many rolling statistics causes "
        "overfitting. The ablation proved that parsimony (keeping only what improves cross-validation) "
        "beats complexity."
    ))

    story.append(heading2("5.4 Ablation C — Conformal Prediction Bands"))
    tbl5 = [
        [p("<b>Variant</b>", sBodyBold), p("<b>Method</b>", sBodyBold),
         p("<b>Coverage</b>", sBodyBold), p("<b>Problem</b>", sBodyBold)],
        ["Global Band", "Single ±δ for all stations", "~71%",
         "Under-covers volatile high-volume stations;\nover-covers quiet ones"],
        ["Mondrian (Tiered)", "Separate ±δ per volume tier:\nhigh ±8.9, mid ±1.9, low ±0.4",
         "~80%", "None — calibrated and honest"],
    ]
    story.append(make_table(tbl5, col_widths=[30*mm, 55*mm, 25*mm, 55*mm]))
    story.append(spacer(2*mm))

    # ═══════════════════════  SECTION 6  ═══════════════════════════════
    story.append(PageBreak())
    story.append(heading1("6. Comparative Analysis — The Model Bake-Off"))

    story.append(heading2("6.1 What It Is"))
    story.append(p(
        "A <b>comparative analysis</b> (or model bake-off) evaluates multiple competing algorithms "
        "on the exact same cross-validation splits using standardised, honest metrics. It prevents "
        "the team from asserting 'LightGBM is best' without empirical proof."
    ))

    story.append(heading2("6.2 Evaluation Protocol: Rolling-Origin Cross-Validation"))
    story.append(p(
        "Standard random train/test splits are invalid for time-series data because they leak "
        "future information into the past. Tow&Order uses <b>Rolling-Origin CV</b> with 5 folds:"
    ))
    story.append(p(
        "Fold 1: Train on Days 1–100  →  Predict Days 101–107\n"
        "Fold 2: Train on Days 1–107  →  Predict Days 108–114\n"
        "Fold 3: Train on Days 1–114  →  Predict Days 115–121\n"
        "... and so on (5 folds, each predicting a 7-day window)",
        sFormula
    ))
    story.append(p(
        "Every model is tested on 5 separate future weeks it has never seen before. "
        "No data leakage, no look-ahead bias."
    ))

    story.append(heading2("6.3 The Scoring Metrics"))
    tbl6 = [
        [p("<b>Metric</b>", sBodyBold), p("<b>What It Measures</b>", sBodyBold),
         p("<b>Why It's Used</b>", sBodyBold)],
        ["MAE\n(Mean Absolute Error)",
         "Average number of tickets the\nprediction was off by",
         "Simple, interpretable, robust to outliers\n(unlike MSE/RMSE)"],
        ["MASE\n(Mean Absolute Scaled Error)",
         "Model error relative to a naive\nseasonal baseline (lag-7)",
         "Scale-free comparison: < 1.0 means the model\ngenuinely beats naive persistence"],
        ["WAPE\n(Weighted Absolute % Error)",
         "City-wide percentage error,\nweighted by station volume",
         "Ensures large stations (Cubbon Park)\ncount more than tiny rural outposts"],
    ]
    story.append(make_table(tbl6, col_widths=[32*mm, 60*mm, 72*mm]))
    story.append(spacer(3*mm))

    story.append(heading2("6.4 The Contestants"))

    story.append(heading3("Group 1 — Naive Baselines (Sanity Checks)"))
    story.append(p(
        "<b>Seasonal-Naive (lag7):</b> 'Whatever happened last week on this day will happen again.'<br/>"
        "<b>7-Day Moving Average (MA-7):</b> Rolling average of the last 7 days.<br/>"
        "<b>Climatology (Station × Day-of-Week):</b> Long-run historical average for each station-weekday pair."
    ))

    story.append(heading3("Group 2 — Linear Model"))
    story.append(p(
        "<b>Ridge Regression:</b> L2-regularised linear model with standard scaling. "
        "Tests whether a simple linear combination of features suffices."
    ))

    story.append(heading3("Group 3 — LightGBM Variants (Different Loss Functions)"))
    tbl7 = [
        [p("<b>Variant</b>", sBodyBold), p("<b>Loss / Transform</b>", sBodyBold),
         p("<b>Why Test It</b>", sBodyBold)],
        ["LGBM L2 (Standard)", "Mean Squared Error",
         "Default; treats counts as continuous numbers"],
        ["LGBM Poisson", "Poisson deviance loss",
         "Tailored for discrete non-negative count data (0, 1, 2, …)"],
        ["LGBM Tweedie", "Tweedie deviance loss",
         "Handles zero-inflated continuous counts\n(lots of zeros + occasional spikes)"],
        ["LGBM log(1+y)", "L2 on log-transformed target;\nexponentiate predictions back",
         "Compresses extreme spikes so a 300-ticket\nblitz doesn't ruin the model"],
    ]
    story.append(make_table(tbl7, col_widths=[35*mm, 45*mm, 85*mm]))
    story.append(spacer(2*mm))

    story.append(heading3("Group 4 — Ensemble"))
    story.append(p(
        "<b>Blend (LightGBM log1p + MA-7):</b> 50% LightGBM prediction + 50% Moving Average. "
        "Combines ML's pattern detection with the stable anchor of a trailing average."
    ))

    story.append(heading2("6.5 The Results — Final Leaderboard"))
    tbl8 = [
        [p("<b>Model</b>", sBodyBold), p("<b>MAE ↓</b>", sBodyBold),
         p("<b>MASE</b>", sBodyBold), p("<b>Notes</b>", sBodyBold)],
        ["Seasonal-Naive (lag7)", "22.65", "1.00", "Baseline reference"],
        ["Climatology (stn × dow)", "19.37", "0.85", "Traditional statistical baseline"],
        ["Ridge Regression", "18.89", "0.83", "Linear model; surprisingly decent"],
        ["LightGBM L2 (standard)", "17.58", "0.77", "Overfit on initial runs"],
        ["7-Day Moving Average (MA-7)", "17.04", "0.75", "Surprisingly beat initial LightGBM!"],
        ["LightGBM Poisson", "16.98", "0.75", "Count-aware; improved over L2"],
        ["LightGBM log(1+y) (tuned)", "16.83", "0.74", "Best single ML model"],
        ["Blend (LGBM + MA-7)", "16.54", "0.73", "OVERALL CHAMPION\n(~14% better than climatology)"],
    ]
    story.append(make_table(tbl8, col_widths=[48*mm, 18*mm, 18*mm, 80*mm]))
    story.append(spacer(3*mm))

    story.append(heading2("6.6 The Critical Discovery"))
    story.append(p(
        "When the bake-off was first run, the <b>plain 7-Day Moving Average (MAE 17.04) "
        "initially beat raw LightGBM L2 (MAE 17.58)</b>. This is the entire point of "
        "comparative analysis — without it, the team would have shipped a model that was "
        "objectively worse than a spreadsheet formula.",
        sCallout
    ))
    story.append(p(
        "Because the bake-off caught this, the model was improved: switched to count-aware loss, "
        "tuned with Optuna, and ensembled with MA-7 → final MAE of <b>16.54</b> "
        "(MASE 0.73, beating seasonal persistence by 27%)."
    ))

    # ═══════════════════════  SECTION 7  ═══════════════════════════════
    story.append(PageBreak())
    story.append(heading1("7. Why These Techniques Over Alternatives"))

    story.append(heading2("7.1 Why IPW Over Other Bias-Correction Methods"))
    story.append(p(
        "<b>1. Theoretically grounded:</b> Horvitz–Thompson is a 70-year-old, mathematically "
        "proven estimator from survey statistics. It has known convergence properties.<br/><br/>"
        "<b>2. Requires minimal assumptions:</b> You only need an estimate of the observation "
        "probability (exposure). No need for instruments, discontinuities, or randomised "
        "experiments.<br/><br/>"
        "<b>3. Uses real data:</b> Unlike synthetic data augmentation (SMOTE, GAN-based), IPW "
        "re-weights actual observations. No fake data points are fabricated.<br/><br/>"
        "<b>4. Interpretable:</b> A weight of 2.8× at 7 PM means 'each evening ticket "
        "represents 2.8 unobserved violations.' Easy to explain to police officers and judges."
    ))

    story.append(heading2("7.2 Why an External Prior Over Other Approaches"))
    story.append(p(
        "<b>1. Breaks the feedback loop:</b> Any correction derived from ticket data can be "
        "'trained away' by the missing-label loop. The road hierarchy and rush-hour curve "
        "are ticket-independent, so the loop cannot suppress them.<br/><br/>"
        "<b>2. Offline-safe:</b> No live API calls (Google Maps, TomTom) needed. The OSM-style "
        "road classification and canonical congestion profile work without network access — "
        "critical for a hackathon demo and secure deployment.<br/><br/>"
        "<b>3. Domain-grounded:</b> Every traffic engineer agrees that an arterial junction "
        "at 6:30 PM carries more congestion risk than a residential lane at 3 AM. The Prior "
        "encodes this consensus knowledge."
    ))

    story.append(heading2("7.3 Why Ablation Studies"))
    story.append(p(
        "<b>1. Scientific credibility:</b> Claims without evidence are assertions. "
        "Ablations provide cause-and-effect proof that each component contributes.<br/><br/>"
        "<b>2. Prevents over-engineering:</b> The feature ablation discovered that ewma7 was "
        "hurting the model — without ablation, it would have shipped as dead weight.<br/><br/>"
        "<b>3. Addresses judge/reviewer questions preemptively:</b> 'How do you know your "
        "de-biasing actually helps?' has a table of four ablated variants as the answer."
    ))

    story.append(heading2("7.4 Why Rolling-Origin CV Over Random Splits"))
    story.append(p(
        "<b>1. Respects temporal ordering:</b> You never train on data from the future.<br/><br/>"
        "<b>2. Tests generalisation to unseen time periods:</b> Each fold predicts a fresh "
        "future week, simulating real deployment conditions.<br/><br/>"
        "<b>3. Detects overfitting honestly:</b> A model that memorises training noise will "
        "fail on each new fold. Random splits mask this failure because future data leaks "
        "into training."
    ))

    story.append(heading2("7.5 Why LightGBM Over Deep Learning"))
    tbl9 = [
        [p("<b>Factor</b>", sBodyBold), p("<b>LightGBM</b>", sBodyBold),
         p("<b>Deep Learning (N-BEATS / TFT)</b>", sBodyBold)],
        ["Data volume needed", "Works well on 54 stations × 150 days",
         "Needs multi-year, multi-thousand\nseries to avoid overfitting"],
        ["Training time", "Seconds to minutes", "Hours (GPU required)"],
        ["Interpretability", "Feature importance, SHAP values",
         "Black box; requires post-hoc tools"],
        ["Tabular data performance", "State-of-the-art (proven\nin competitions)",
         "Typically worse on small tabular data\n(known ML research finding)"],
        ["Deployment", "No GPU needed; < 1 MB model", "GPU inference or ONNX export"],
    ]
    story.append(make_table(tbl9, col_widths=[35*mm, 65*mm, 65*mm]))

    # ═══════════════════════  SECTION 8  ═══════════════════════════════
    story.append(PageBreak())
    story.append(heading1("8. Quick-Reference Summary Table"))

    tbl_final = [
        [p("<b>Concept</b>", sBodyBold),
         p("<b>What It Is</b>", sBodyBold),
         p("<b>What It Targets</b>", sBodyBold),
         p("<b>Why Used Over Alternatives</b>", sBodyBold)],
        ["Exposure Bias\n(Selection Bias)",
         "Data only records events\nwhere an observer was present",
         "The systemic under-reporting\nof evening violations",
         "Fundamental problem definition;\nignoring it makes all\ndownstream analysis wrong"],
        ["IPW\n(Horvitz–Thompson)",
         "Re-weight each ticket by\n1 / Exposure(hour)",
         "Volume correction:\nhow many violations actually\nhappened behind the scenes",
         "Theoretically proven;\nuses real data;\ninterpretable weights"],
        ["External Prior\n(Road × Rush-Hour)",
         "Road hierarchy × synthetic\ncongestion curve",
         "Geography anchor:\nwhich roads matter most,\nindependent of tickets",
         "Breaks feedback loop;\noffline-safe;\ndomain-grounded"],
        ["Blind-Spot\nDivergence",
         "Gap between predicted\ncongestion and observed\nevening tickets",
         "The deploy-here score:\nhigh congestion +\nmissing data = blind-spot",
         "Forces recommendations into\nareas where data is absent\nbut need is greatest"],
        ["Ablation Studies",
         "Remove components\none at a time;\nmeasure performance change",
         "Proving each part\n(IPW, Prior, features)\nactually contributes",
         "Scientific credibility;\nprevents over-engineering;\naddresses reviewer skepticism"],
        ["Comparative\nAnalysis\n(Model Bake-Off)",
         "Benchmark multiple\nalgorithms on same\nCV splits and metrics",
         "Proving the final model\nbeats naive baselines\nand simple averages",
         "Honesty over assertion;\ncaught initial MA-7 > LGBM;\ndrove principled improvements"],
        ["Rolling-Origin\nCross-Validation",
         "Train on past, test on\nfuture; expand window\neach fold",
         "Time-series evaluation\nwithout data leakage",
         "Respects temporal ordering;\nsimulates real deployment;\ndetects overfitting"],
        ["LightGBM\n(Gradient Boosting)",
         "Fast tree-based ensemble;\nhistogram splits;\nleaf-wise growth",
         "7-day ahead daily violation\nforecast per police station",
         "Best on small tabular data;\nfast; interpretable;\nno GPU needed"],
        ["Mondrian\nConformal Prediction",
         "Distribution-free prediction\nintervals calibrated per\nvolume tier",
         "Honest uncertainty bands\nfor staffing decisions",
         "No distributional assumptions;\nper-tier calibration;\n~80% coverage vs ~71% global"],
    ]
    story.append(make_table(tbl_final, col_widths=[30*mm, 42*mm, 42*mm, 52*mm]))
    story.append(spacer(5*mm))

    story.append(p(
        "<b>Key takeaway for presentations:</b> Every technique in Tow&Order was chosen because "
        "(a) it solves a specific, documented problem, (b) it was tested against alternatives via "
        "ablation and comparative analysis, and (c) it is interpretable enough to explain to "
        "non-technical stakeholders (police officers, city planners, hackathon judges).",
        sCallout
    ))

    # ── footer ───────────────────────────────────────────────────────
    story.append(spacer(10*mm))
    story.append(p("— End of Document —", sFooter))
    story.append(p(
        f"Tow&Order Exposure-Bias Correction Prep Guide · Generated {date.today().strftime('%d %B %Y')} · "
        "Code: tow_and_order/models/debias.py · scripts/model_experiments.py · tow_and_order/models/train_forecast.py",
        sFooter
    ))

    doc.build(story)
    print(f"\n✅  PDF generated: {OUT_PATH}  ({OUT_PATH.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    build()
