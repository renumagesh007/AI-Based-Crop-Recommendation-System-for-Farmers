"""
PDF Report Generation Service (ReportLab)
Generates downloadable PDF reports for:
1. Soil Analysis Report
2. Crop Recommendation Report
3. Fertilizer Recommendation Report
4. Crop Comparison Report
5. Recommendation History Report
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
import json
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


GREEN_PRIMARY = colors.HexColor("#1b5e20")
GREEN_LIGHT = colors.HexColor("#e8f5e9")
BORDER_GRAY = colors.HexColor("#cfd8dc")


def _build_pdf_document(title: str, subtitle: str, farmer_name: str, sections: list) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AgriTitle", parent=styles["Heading1"], fontSize=17, textColor=GREEN_PRIMARY, spaceAfter=4
    )
    sub_style = ParagraphStyle(
        "AgriSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#455a64"), spaceAfter=12
    )
    h2_style = ParagraphStyle(
        "AgriH2", parent=styles["Heading2"], fontSize=12, textColor=GREEN_PRIMARY, spaceBefore=10, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "AgriBody", parent=styles["Normal"], fontSize=9.5, leading=13, spaceAfter=6
    )

    elements = [
        Paragraph("AI-Based Smart Agriculture & Crop Recommendation System", sub_style),
        Paragraph(title, title_style),
        Paragraph(
            f"Farmer: <b>{farmer_name}</b> | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | {subtitle}",
            sub_style,
        ),
        Spacer(1, 4),
    ]

    for sec in sections:
        if sec.get("heading"):
            elements.append(Paragraph(sec["heading"], h2_style))
        if sec.get("text"):
            elements.append(Paragraph(sec["text"], body_style))
        if sec.get("table"):
            table = Table(sec["table"], repeatRows=1, hAlign="LEFT")
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), GREEN_PRIMARY),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GREEN_LIGHT]),
                        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            elements.append(table)
            elements.append(Spacer(1, 8))

    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_soil_pdf(farmer_name: str, records: list) -> BytesIO:
    rows = [["Date", "Soil Type", "N", "P", "K", "pH", "Score", "Status"]]
    for r in records[:20]:
        rows.append([
            r.recorded_at.strftime("%Y-%m-%d"),
            r.soil_type,
            f"{r.nitrogen:.1f}",
            f"{r.phosphorus:.1f}",
            f"{r.potassium:.1f}",
            f"{r.ph:.2f}",
            f"{r.soil_health_score or 0:.1f}",
            r.health_status or "-",
        ])
    latest_note = records[0].suitability_notes if records else "No soil records found yet."
    return _build_pdf_document(
        "Soil Analysis Report",
        "NPK, pH, and Soil Suitability Assessment",
        farmer_name,
        [
            {"heading": "Recent Soil Test Records", "table": rows if len(rows) > 1 else None, "text": None if len(rows) > 1 else "No records available."},
            {"heading": "Latest Suitability Insights", "text": latest_note},
        ],
    )


def generate_crop_recommendation_pdf(farmer_name: str, records: list) -> BytesIO:
    rows = [["Date", "Predicted Crop", "Confidence", "N-P-K", "Temp/Hum", "pH", "Rain (mm)"]]
    for r in records[:20]:
        rows.append([
            r.created_at.strftime("%Y-%m-%d"),
            r.predicted_crop.title(),
            f"{r.confidence_score:.1f}%",
            f"{r.nitrogen:.0f}-{r.phosphorus:.0f}-{r.potassium:.0f}",
            f"{r.temperature:.1f}°C / {r.humidity:.0f}%",
            f"{r.ph:.2f}",
            f"{r.rainfall:.1f}",
        ])
    top_text = "No AI crop recommendations recorded yet."
    if records and records[0].top_predictions_json:
        try:
            tops = json.loads(records[0].top_predictions_json)
            top_text = " | ".join(f"{t['crop'].title()} ({t['confidence']}%)" for t in tops)
        except Exception:
            pass
    return _build_pdf_document(
        "AI Crop Recommendation Report",
        "Random Forest Machine Learning Crop Suggestions",
        farmer_name,
        [
            {"heading": "Recommendation Records", "table": rows if len(rows) > 1 else None, "text": None if len(rows) > 1 else top_text},
            {"heading": "Latest Top Candidate Crops", "text": top_text},
        ],
    )


def generate_fertilizer_pdf(farmer_name: str, records: list) -> BytesIO:
    rows = [["Date", "Crop", "NPK & pH", "Deficiencies", "Suggested Options"]]
    for r in records[:20]:
        rows.append([
            r.created_at.strftime("%Y-%m-%d"),
            (r.crop_name or "General").title(),
            f"N:{r.nitrogen:.0f} P:{r.phosphorus:.0f} K:{r.potassium:.0f} pH:{r.ph:.1f}",
            r.deficiencies_detected,
            r.recommended_fertilizers[:90] + ("..." if len(r.recommended_fertilizers) > 90 else ""),
        ])
    latest_exp = records[0].explanation if records else "No fertilizer records available."
    return _build_pdf_document(
        "Fertilizer Recommendation Report",
        "Rule-Based Nutrient Deficiency Guidance",
        farmer_name,
        [
            {"heading": "Fertilizer Guidance History", "table": rows if len(rows) > 1 else None, "text": None if len(rows) > 1 else latest_exp},
            {"heading": "Latest Agronomic Explanation", "text": latest_exp},
            {"heading": "Disclaimer", "text": "Guidance is educational and rule-based; confirm exact field dosages with a local soil lab or KVK agronomist."},
        ],
    )


def generate_crop_comparison_pdf(farmer_name: str, crops: list) -> BytesIO:
    rows = [["Crop", "Category", "Soil Types", "pH", "Temp (°C)", "Rain (mm)", "Water", "Days", "Est. Cost (INR/ha)"]]
    for c in crops:
        rows.append([
            c.crop_name.title(),
            c.category,
            c.ideal_soil_types[:26],
            f"{c.ideal_ph_min}-{c.ideal_ph_max}",
            f"{c.ideal_temp_min}-{c.ideal_temp_max}",
            f"{c.ideal_rainfall_min:.0f}-{c.ideal_rainfall_max:.0f}",
            c.water_requirement_level,
            str(c.growing_duration_days),
            f"Rs. {c.estimated_cost_per_hectare_inr or 0:,}",
        ])
    return _build_pdf_document(
        "Crop Comparison Report",
        "Multi-Crop Suitability, Duration & Estimated Cultivation Cost",
        farmer_name,
        [
            {"heading": "Compared Crops Matrix", "table": rows if len(rows) > 1 else None, "text": None if len(rows) > 1 else "No crops selected."},
            {"heading": "Cost Note", "text": "Estimated cultivation costs are indicative baseline figures per hectare and vary by region, labor, and input prices."},
        ],
    )


def generate_history_pdf(farmer_name: str, history_items: list) -> BytesIO:
    rows = [["Date", "Module", "Summary", "Inputs", "Output"]]
    for h in history_items[:35]:
        rows.append([
            h.created_at.strftime("%Y-%m-%d %H:%M"),
            h.module_name,
            h.summary_title,
            (h.input_summary or "-")[:60],
            (h.output_summary or "-")[:80],
        ])
    return _build_pdf_document(
        "Recommendation History Report",
        "Unified Activity & AI Decision Log",
        farmer_name,
        [
            {"heading": "Historical Activity Log", "table": rows if len(rows) > 1 else None, "text": None if len(rows) > 1 else "No history logged yet."}
        ],
    )
