"""
2024-2025 Enrollment Median Analysis for Arizona School Districts
==================================================================
Uses ADE October 1 FY2025 enrollment data for all Arizona LEAs.
Produces a PDF with descriptive statistics and lists districts
above/below the median.
"""

import pandas as pd
import numpy as np
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# ── 1. Load FY2025 enrollment data ──────────────────────────────────────────
df = pd.read_excel(
    "/tmp/az_enroll/Oct1EnrollmentFY2025.xlsx",
    sheet_name="LEA by Grade",
)

# Remove statewide total row
districts = df[df["LEA Entity ID"] != "Arizona"].copy()
districts["Total"] = pd.to_numeric(districts["Total"], errors="coerce")
districts = districts.dropna(subset=["Total"])
districts = districts[districts["Total"] > 0]  # exclude zero-enrollment LEAs
districts = districts.rename(
    columns={"LEA Name": "school_district", "LEA Entity ID": "lea_entity_id", "Total": "enrollment_2025"}
)
districts = districts.sort_values("enrollment_2025", ascending=False).reset_index(drop=True)

enroll = districts["enrollment_2025"]

print(f"LEAs with 2024-2025 enrollment: {len(districts)}")

# ── 2. Descriptive statistics ────────────────────────────────────────────────
desc_stats = {
    "N (districts/LEAs)": int(len(enroll)),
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

median_val = desc_stats["Median"]

above_median = districts[districts["enrollment_2025"] > median_val].sort_values(
    "enrollment_2025", ascending=False
)
below_median = districts[districts["enrollment_2025"] <= median_val].sort_values(
    "enrollment_2025", ascending=False
)

print(f"\nDescriptive Statistics (2024-2025):")
for k, v in desc_stats.items():
    print(f"  {k}: {v}")
print(f"\nAbove median ({median_val}): {len(above_median)} districts")
print(f"At or below median: {len(below_median)} districts")

# ── 3. Generate PDF ──────────────────────────────────────────────────────────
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
        "CustomTitle", parent=styles["Title"], fontSize=16, spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "CustomHeading", parent=styles["Heading2"], fontSize=13, spaceBefore=14, spaceAfter=6,
    )
    subheading_style = ParagraphStyle(
        "CustomSubheading", parent=styles["Heading3"], fontSize=11, spaceBefore=10, spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "CustomBody", parent=styles["Normal"], fontSize=9, spaceAfter=4,
    )
    small_style = ParagraphStyle(
        "Small", parent=styles["Normal"], fontSize=8, spaceAfter=2,
    )

    elements = []

    # Title
    elements.append(Paragraph("2024–2025 Enrollment Analysis", title_style))
    elements.append(Paragraph("Arizona School Districts &amp; LEAs", title_style))
    elements.append(Spacer(1, 8))
    elements.append(
        Paragraph(
            f"Analysis of 2024–2025 school year enrollment (ADE October 1, 2024 count) across "
            f"{len(enroll)} Arizona LEAs (school districts and charter holders) with enrollment greater than zero.",
            body_style,
        )
    )
    elements.append(Spacer(1, 6))

    # Descriptive Statistics Table
    elements.append(Paragraph("Descriptive Statistics for 2024–2025 Enrollment", heading_style))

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

    # Key findings - median only
    elements.append(Paragraph("Key Findings", heading_style))
    elements.append(
        Paragraph(
            f"<b>Median 2024–2025 enrollment: {median_val:,.1f}</b> — "
            f"{len(above_median)} LEAs fall above the median; "
            f"{len(below_median)} LEAs fall at or below the median.",
            body_style,
        )
    )
    elements.append(Spacer(1, 6))

    # District list helper
    def make_district_table(df_subset, title, ref_value):
        elements.append(Paragraph(title, subheading_style))
        elements.append(
            Paragraph(
                f"{len(df_subset)} LEAs (median = {ref_value:,.1f})",
                small_style,
            )
        )

        tdata = [["#", "School District / LEA", "LEA Entity ID", "Enrollment"]]
        for i, (_, row) in enumerate(df_subset.iterrows(), 1):
            tdata.append(
                [
                    str(i),
                    str(row["school_district"]),
                    str(row["lea_entity_id"]),
                    f"{row['enrollment_2025']:,.0f}",
                ]
            )

        col_widths = [0.4 * inch, 3.4 * inch, 1.1 * inch, 1.1 * inch]
        t = Table(tdata, colWidths=col_widths, repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8),
                    ("FONTSIZE", (0, 1), (-1, -1), 7),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("ALIGN", (2, 0), (3, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f9fa")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        elements.append(t)

    # District lists - median only
    elements.append(PageBreak())
    elements.append(Paragraph("Districts Above and Below the Median", heading_style))
    make_district_table(above_median, "LEAs Above the Median", median_val)

    elements.append(PageBreak())
    make_district_table(below_median, "LEAs At or Below the Median", median_val)

    doc.build(elements)
    print(f"\nPDF saved: {filename}")


build_pdf("enrollment_2024_median_analysis.pdf")
print("Done.")
