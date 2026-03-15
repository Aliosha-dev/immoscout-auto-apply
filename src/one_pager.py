import logging
import os
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    HRFlowable,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from .config import UserProfile
from .telegram_listener import Listing

logger = logging.getLogger(__name__)

PRIMARY_COLOR = HexColor("#2C3E50")
ACCENT_COLOR = HexColor("#3498DB")
LIGHT_BG = HexColor("#F8F9FA")
WHITE = HexColor("#FFFFFF")

OUTPUT_DIR = Path(__file__).parent.parent / "output"


def _get_styles() -> dict:
    """Build custom paragraph styles for the one-pager."""
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "OnePagerTitle",
            parent=base["Title"],
            fontSize=22,
            textColor=PRIMARY_COLOR,
            spaceAfter=2 * mm,
            alignment=TA_CENTER,
        ),
        "subtitle": ParagraphStyle(
            "OnePagerSubtitle",
            parent=base["Normal"],
            fontSize=12,
            textColor=ACCENT_COLOR,
            alignment=TA_CENTER,
            spaceAfter=4 * mm,
        ),
        "section_header": ParagraphStyle(
            "SectionHeader",
            parent=base["Heading2"],
            fontSize=13,
            textColor=PRIMARY_COLOR,
            spaceBefore=6 * mm,
            spaceAfter=3 * mm,
            borderPadding=(0, 0, 2, 0),
        ),
        "body": ParagraphStyle(
            "OnePagerBody",
            parent=base["Normal"],
            fontSize=10,
            leading=14,
            textColor=HexColor("#333333"),
        ),
        "footer": ParagraphStyle(
            "OnePagerFooter",
            parent=base["Normal"],
            fontSize=9,
            textColor=HexColor("#666666"),
            alignment=TA_CENTER,
        ),
    }


def generate_one_pager(
    listing: Listing,
    profile: UserProfile,
    listing_message: str,
    photo_path: str | None = None,
) -> str:
    """Generate a personalized one-pager PDF for the given listing.

    Returns the path to the generated PDF.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = str(OUTPUT_DIR / f"{listing.expose_id}_one_pager.pdf")

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    styles = _get_styles()
    elements: list = []

    # --- Header ---
    elements.append(Paragraph(profile.name, styles["title"]))
    elements.append(Paragraph(profile.profession, styles["subtitle"]))
    elements.append(
        HRFlowable(
            width="100%", thickness=1, color=ACCENT_COLOR, spaceAfter=4 * mm
        )
    )

    # --- Photo + About Me side by side ---
    about_text = (
        f"<b>Name:</b> {profile.name}<br/>"
        f"<b>Beruf:</b> {profile.profession}<br/>"
        f"<b>Einkommen:</b> {profile.income_range}<br/>"
        f"<b>Telefon:</b> {profile.phone}<br/>"
        f"<b>E-Mail:</b> {profile.email}"
    )

    photo_cell: Image | Paragraph
    if photo_path and os.path.exists(photo_path):
        photo_cell = Image(photo_path, width=3.5 * cm, height=4.5 * cm)
    else:
        photo_cell = Paragraph(
            '<font color="#999999">[Foto]</font>', styles["body"]
        )

    about_paragraph = Paragraph(about_text, styles["body"])

    header_table = Table(
        [[photo_cell, about_paragraph]],
        colWidths=[4 * cm, 13 * cm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (1, 0), (1, 0), 8 * mm),
            ]
        )
    )
    elements.append(header_table)

    # --- About Me section ---
    elements.append(Paragraph("Über mich", styles["section_header"]))
    elements.append(Paragraph(profile.intro, styles["body"]))

    # --- Why this apartment ---
    elements.append(
        Paragraph("Warum diese Wohnung?", styles["section_header"])
    )

    # Extract features from listing title for the "why" section
    features = _extract_features(listing.title)
    why_text = (
        f"Ich interessiere mich sehr für die Wohnung in "
        f"<b>{listing.location}</b> ({listing.size:.0f}m², "
        f"{listing.price:.0f}€)."
    )
    if features:
        why_text += f" Besonders ansprechend finde ich: {', '.join(features)}."

    elements.append(Paragraph(why_text, styles["body"]))

    # --- Listing reference ---
    elements.append(Paragraph("Inserat-Referenz", styles["section_header"]))

    listing_info = Table(
        [
            ["Adresse:", listing.location],
            ["Miete:", f"{listing.price:.0f} €"],
            ["Größe:", f"{listing.size:.0f} m²"],
            ["Zimmer:", str(listing.rooms) if listing.rooms else "k.A."],
            ["ImmoScout ID:", listing.expose_id],
        ],
        colWidths=[4 * cm, 13 * cm],
    )
    listing_info.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("TEXTCOLOR", (0, 0), (0, -1), PRIMARY_COLOR),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#DDDDDD")),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, HexColor("#EEEEEE")),
                ("LEFTPADDING", (0, 0), (-1, -1), 4 * mm),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4 * mm),
            ]
        )
    )
    elements.append(listing_info)

    # --- Footer ---
    elements.append(Spacer(1, 1 * cm))
    elements.append(
        HRFlowable(
            width="100%", thickness=0.5, color=HexColor("#CCCCCC"), spaceAfter=3 * mm
        )
    )
    elements.append(
        Paragraph(
            f"{profile.name} | {profile.phone} | {profile.email}",
            styles["footer"],
        )
    )

    doc.build(elements)
    logger.info("Generated one-pager: %s", output_path)
    return output_path


def _extract_features(title: str) -> list[str]:
    """Extract apartment features mentioned in the listing title."""
    feature_keywords = {
        "MÖBLIERT": "möblierte Wohnung",
        "BALKON": "Balkon",
        "TERRASSE": "Terrasse",
        "GARTEN": "Garten",
        "TIEFGARAGE": "Tiefgaragenstellplatz",
        "STELLPLATZ": "Stellplatz",
        "EBK": "Einbauküche",
        "EINBAUKÜCHE": "Einbauküche",
        "AUFZUG": "Aufzug",
        "RUHIGE LAGE": "ruhige Lage",
        "ERSTBEZUG": "Erstbezug",
        "NEUBAU": "Neubau",
        "ALTBAU": "Altbau",
        "PARKETT": "Parkett",
        "FUSSBODENHEIZUNG": "Fußbodenheizung",
    }
    upper_title = title.upper()
    return [
        label
        for keyword, label in feature_keywords.items()
        if keyword in upper_title
    ]
