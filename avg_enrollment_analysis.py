"""
Average Enrollment Analysis for Arizona School Districts
=========================================================
Computes avg_enrollment per district across all available years,
adds it to the master dataset, and produces a PDF report with
descriptive statistics and above/below mean & median breakdowns.
"""

import pandas as pd
import numpy as np
from scipy import stats
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# ── 1. Load data ─────────────────────────────────────────────────────────────
df = pd.read_csv("az_school_board_master.csv", low_memory=False)

# ── 2. Compute average enrollment per district (using ctds_id) ───────────────
# Use ctds_id for consistent district matching across years since district
# names on ballots vary by year. Fall back to school_district for rows
# without ctds_id.

# Get one enrollment value per district-year (same for all candidates in a race)
enrollment_rows = df.dropna(subset=["total_enrollment"]).copy()

# For rows WITH ctds_id: group by ctds_id + year
has_ctds = enrollment_rows.dropna(subset=["ctds_id"])
dy_ctds = (
    has_ctds.groupby(["ctds_id", "year"])
    .agg(
        total_enrollment=("total_enrollment", "first"),
        school_district=("school_district", "first"),
    )
    .reset_index()
)

# Compute average enrollment per ctds_id across all available years
avg_by_ctds = (
    dy_ctds.groupby("ctds_id")["total_enrollment"]
    .mean()
    .reset_index()
    .rename(columns={"total_enrollment": "avg_enrollment"})
)

# Get a canonical district name for each ctds_id (use the most recent year's name)
latest_names = (
    dy_ctds.sort_values("year", ascending=False)
    .groupby("ctds_id")
    .first()
    .reset_index()[["ctds_id", "school_district"]]
    .rename(columns={"school_district": "canonical_district_name"})
)
avg_by_ctds = avg_by_ctds.merge(latest_names, on="ctds_id", how="left")

# Count years with data per district
years_per_district = (
    dy_ctds.groupby("ctds_id")["year"]
    .nunique()
    .reset_index()
    .rename(columns={"year": "years_with_enrollment_data"})
)
avg_by_ctds = avg_by_ctds.merge(years_per_district, on="ctds_id", how="left")

# Round avg_enrollment
avg_by_ctds["avg_enrollment"] = avg_by_ctds["avg_enrollment"].round(1)

print(f"Districts with avg_enrollment computed: {len(avg_by_ctds)}")
print(f"Years covered: {sorted(dy_ctds['year'].unique())}")

# ── 3. Merge avg_enrollment back into the master dataset ─────────────────────
df = df.merge(
    avg_by_ctds[["ctds_id", "avg_enrollment"]],
    on="ctds_id",
    how="left",
)

# Save updated master CSV
df.to_csv("az_school_board_master.csv", index=False)
print(f"Updated az_school_board_master.csv with avg_enrollment column ({df['avg_enrollment'].notna().sum()} non-null values)")

# ── 4. Descriptive statistics for avg_enrollment ─────────────────────────────
# Work with the district-level data (one row per district)
district_data = avg_by_ctds.dropna(subset=["avg_enrollment"]).copy()
district_data = district_data.sort_values("avg_enrollment", ascending=False)

enroll = district_data["avg_enrollment"]

desc_stats = {
    "N (districts)": int(len(enroll)),
    "Mean": round(enroll.mean(), 1),
    "Median": round(enroll.median(), 1),
    "Std Dev": round(enroll.std(), 1),
    "Variance": round(enroll.var(), 1),
    "Min": round(enroll.min(), 1),
    "Max": round(enroll.max(), 1),
    "Range": round(enroll.max() - enroll.min(), 1),
    "25th Percentile (Q1)": round(enroll.quantile(0.25), 1),
    "75th Percentile (Q3)": round(enroll.quantile(0.75), 1),
    "IQR": round(enroll.quantile(0.75) - enroll.quantile(0.25), 1),
    "Skewness": round(enroll.skew(), 3),
    "Kurtosis": round(enroll.kurtosis(), 3),
}

mean_val = desc_stats["Mean"]
median_val = desc_stats["Median"]

above_mean = district_data[district_data["avg_enrollment"] > mean_val].sort_values(
    "avg_enrollment", ascending=False
)
below_mean = district_data[district_data["avg_enrollment"] <= mean_val].sort_values(
    "avg_enrollment", ascending=False
)
above_median = district_data[district_data["avg_enrollment"] > median_val].sort_values(
    "avg_enrollment", ascending=False
)
below_median = district_data[district_data["avg_enrollment"] <= median_val].sort_values(
    "avg_enrollment", ascending=False
)

print(f"\nDescriptive Statistics:")
for k, v in desc_stats.items():
    print(f"  {k}: {v}")
print(f"\nAbove mean ({mean_val}): {len(above_mean)} districts")
print(f"At or below mean: {len(below_mean)} districts")
print(f"Above median ({median_val}): {len(above_median)} districts")
print(f"At or below median: {len(below_median)} districts")


# ── 5. Generate PDF Report ───────────────────────────────────────────────────
def build_pdf(filename):
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=16,
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=14,
        spaceAfter=6,
    )
    subheading_style = ParagraphStyle(
        "CustomSubheading",
        parent=styles["Heading3"],
        fontSize=11,
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["Normal"],
        fontSize=9,
        spaceAfter=4,
    )
    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontSize=8,
        spaceAfter=2,
    )

    elements = []

    # Title
    elements.append(Paragraph("Average Enrollment Analysis", title_style))
    elements.append(Paragraph("Arizona School Districts", title_style))
    elements.append(Spacer(1, 8))
    elements.append(
        Paragraph(
            f"Analysis of average enrollment across {len(enroll)} school districts "
            f"using data from election years {int(dy_ctds['year'].min())}–{int(dy_ctds['year'].max())}. "
            f"Average enrollment is computed per district across all available years with enrollment data.",
            body_style,
        )
    )
    elements.append(Spacer(1, 6))

    # ── Descriptive Statistics Table ──
    elements.append(Paragraph("Descriptive Statistics for Average Enrollment", heading_style))

    stat_table_data = [["Statistic", "Value"]]
    for k, v in desc_stats.items():
        stat_table_data.append([k, f"{v:,.1f}" if isinstance(v, float) else str(v)])

    stat_table = Table(stat_table_data, colWidths=[3 * inch, 2.5 * inch])
    stat_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("FONTSIZE", (0, 1), (-1, -1), 9),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#ecf0f1")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(stat_table)
    elements.append(Spacer(1, 12))

    # Key findings
    elements.append(Paragraph("Key Findings", heading_style))
    elements.append(
        Paragraph(
            f"<b>Mean average enrollment: {mean_val:,.1f}</b> — "
            f"{len(above_mean)} districts fall above the mean; "
            f"{len(below_mean)} districts fall at or below the mean.",
            body_style,
        )
    )
    elements.append(
        Paragraph(
            f"<b>Median average enrollment: {median_val:,.1f}</b> — "
            f"{len(above_median)} districts fall above the median; "
            f"{len(below_median)} districts fall at or below the median.",
            body_style,
        )
    )
    elements.append(
        Paragraph(
            f"The mean ({mean_val:,.1f}) is substantially higher than the median ({median_val:,.1f}), "
            f"indicating a right-skewed distribution (skewness = {desc_stats['Skewness']:.3f}). "
            f"A small number of very large districts pull the mean upward.",
            body_style,
        )
    )

    # ── Helper to build a district list table ──
    def make_district_table(df_subset, title, ref_label, ref_value):
        elements.append(Paragraph(title, subheading_style))
        elements.append(
            Paragraph(
                f"{len(df_subset)} districts ({ref_label} = {ref_value:,.1f})",
                small_style,
            )
        )

        tdata = [["#", "School District", "Avg Enrollment", "Years w/ Data"]]
        for i, (_, row) in enumerate(df_subset.iterrows(), 1):
            tdata.append(
                [
                    str(i),
                    str(row["canonical_district_name"]),
                    f"{row['avg_enrollment']:,.1f}",
                    str(int(row["years_with_enrollment_data"])),
                ]
            )

        col_widths = [0.4 * inch, 3.6 * inch, 1.3 * inch, 1.0 * inch]
        t = Table(tdata, colWidths=col_widths, repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8),
                    ("FONTSIZE", (0, 1), (-1, -1), 7.5),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("ALIGN", (2, 0), (3, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f9fa")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(t)

    # ── District Lists ──
    elements.append(PageBreak())
    elements.append(Paragraph("Districts Above and Below the Mean", heading_style))
    make_district_table(above_mean, "Districts Above the Mean", "mean", mean_val)
    elements.append(Spacer(1, 10))
    make_district_table(below_mean, "Districts At or Below the Mean", "mean", mean_val)

    elements.append(PageBreak())
    elements.append(Paragraph("Districts Above and Below the Median", heading_style))
    make_district_table(above_median, "Districts Above the Median", "median", median_val)
    elements.append(Spacer(1, 10))
    make_district_table(below_median, "Districts At or Below the Median", "median", median_val)

    doc.build(elements)
    print(f"\nPDF saved: {filename}")


build_pdf("avg_enrollment_descriptive_statistics.pdf")
print("Done.")
