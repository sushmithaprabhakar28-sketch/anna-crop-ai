import io
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
    HRFlowable,
)
from config import Config

FOREST = colors.HexColor("#123524")
LEAF = colors.HexColor("#2E7D4F")
CREAM = colors.HexColor("#F7F4EC")
BORDER = colors.HexColor("#DCE3DA")
TEXT_DARK = colors.HexColor("#18251E")
TEXT_MUTED = colors.HexColor("#54665C")
AMBER = colors.HexColor("#B4690E")


def generate_scan_pdf(scan: dict) -> io.BytesIO:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title=f"ANNA Crop Health Report #{scan['id']}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AnnaTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=colors.white,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "AnnaSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=colors.HexColor("#D7E8DD"),
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=FOREST,
        spaceBefore=12,
        spaceAfter=5,
    )
    body = ParagraphStyle(
        "AnnaBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14.5,
        textColor=TEXT_DARK,
        spaceAfter=6,
    )
    muted = ParagraphStyle(
        "AnnaMuted",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=12,
        textColor=TEXT_MUTED,
    )

    story = []

    # Header banner
    banner_table = Table(
        [[
            Paragraph("ANNA — Crop Health Diagnostic Report", title_style),
        ], [
            Paragraph(f"{Config.APP_TAGLINE}  •  Report ID: #ANNA-{scan['id']:04d}", subtitle_style),
        ]],
        colWidths=[17.4 * cm],
    )
    banner_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), FOREST),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("TOPPADDING", (0, 0), (0, 0), 14),
        ("BOTTOMPADDING", (0, 1), (0, 1), 14),
    ]))
    story.append(banner_table)
    story.append(Spacer(1, 0.45 * cm))

    # Confidence / Mode summary text
    is_demo = scan.get("prediction_mode") != "ml_model"
    conf = scan.get("confidence")
    conf_text = f"{conf * 100:.1f}%" if conf is not None else "Not generated (Demo Mode — model unavailable)"
    mode_text = "Trained ML Model Inference" if not is_demo else "Informative Demo Mode (No ML Model Loaded)"

    # Optional image preview
    img_url = scan.get("image_path") or ""
    img_cell = Paragraph("<i>Leaf image unavailable</i>", muted)
    if img_url.startswith("/static/"):
        disk_path = Config.BASE_DIR.joinpath(*img_url.lstrip("/").split("/"))
        if disk_path.exists():
            try:
                rl_img = RLImage(str(disk_path), width=6.2 * cm, height=4.8 * cm, kind="proportional")
                img_cell = rl_img
            except Exception:
                pass

    meta_rows = [
        [Paragraph("<b>Crop</b>", body), Paragraph(str(scan.get("crop_name") or "Unspecified"), body)],
        [Paragraph("<b>Finding</b>", body), Paragraph(str(scan.get("disease_name") or "Awaiting Model"), body)],
        [Paragraph("<b>Confidence</b>", body), Paragraph(conf_text, body)],
        [Paragraph("<b>Analysis Mode</b>", body), Paragraph(mode_text, body)],
        [Paragraph("<b>Recorded At</b>", body), Paragraph(str(scan.get("created_at") or ""), body)],
    ]
    meta_table = Table(meta_rows, colWidths=[3.3 * cm, 7.2 * cm])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CREAM),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    top_grid = Table([[img_cell, meta_table]], colWidths=[6.6 * cm, 10.8 * cm])
    top_grid.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(top_grid)

    if is_demo or scan.get("low_confidence_warning"):
        story.append(Spacer(1, 0.35 * cm))
        notice = Table(
            [[Paragraph(f"<b>Advisory:</b> {scan.get('status_message', '')}", body)]],
            colWidths=[17.4 * cm],
        )
        notice.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF6E7")),
            ("BOX", (0, 0), (-1, -1), 0.8, AMBER),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.append(notice)

    # CV image quality metrics
    metrics = {}
    try:
        metrics = json.loads(scan.get("image_metrics_json") or "{}")
    except json.JSONDecodeError:
        metrics = {}

    if metrics:
        story.append(Paragraph("Image Quality & Foliar Diagnostics (OpenCV / Pillow)", section_heading))
        metric_rows = [[
            Paragraph("<b>Resolution</b>", body),
            Paragraph("<b>Quality Check</b>", body),
            Paragraph("<b>Brightness</b>", body),
            Paragraph("<b>Green Coverage</b>", body),
            Paragraph("<b>Brown / Yellow</b>", body),
        ], [
            Paragraph(f"{metrics.get('width', '—')} × {metrics.get('height', '—')}", body),
            Paragraph(str(metrics.get("quality_status", "—")), body),
            Paragraph(f"{metrics.get('brightness_pct', '—')}%", body),
            Paragraph(f"{metrics.get('green_coverage_pct', 'N/A')}%" if metrics.get("green_coverage_pct") is not None else "N/A", body),
            Paragraph(
                f"{metrics.get('necrotic_brown_pct', 'N/A')}% / {metrics.get('chlorotic_yellow_pct', 'N/A')}%"
                if metrics.get("necrotic_brown_pct") is not None else "N/A",
                body,
            ),
        ]]
        mt = Table(metric_rows, colWidths=[3.48 * cm] * 5)
        mt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E7EFE9")),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(mt)
        if metrics.get("quality_note"):
            story.append(Spacer(1, 0.15 * cm))
            story.append(Paragraph(metrics["quality_note"], muted))

    # Agronomic report sections
    sections = [
        ("Symptoms", scan.get("symptoms")),
        ("Possible Causes", scan.get("causes")),
        ("Management Recommendations", scan.get("management")),
        ("Prevention Instructions", scan.get("prevention")),
        ("Field Notes", scan.get("notes")),
    ]
    for title, text in sections:
        if text and str(text).strip():
            story.append(Paragraph(title, section_heading))
            story.append(Paragraph(str(text).replace("\n", "<br/>"), body))

    story.append(Spacer(1, 0.5 * cm))
    story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(
        "Disclaimer: ANNA is an AI-assisted agricultural decision-support tool. Always verify "
        "critical chemical interventions with a certified agronomist or local Krishi Vigyan Kendra (KVK).",
        muted,
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer
