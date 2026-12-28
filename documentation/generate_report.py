"""
Generates the RVCE AIML Experiential Learning (IS353IA) Report for ArgiCast AI
in DOCX format (documentation/ArgiCast_AI_AIML_EL_Report.docx), adhering strictly
to the RVCE sample format and all user-specified academic constraints.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Sequence

import docx
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(r"c:\Users\Arya Shetty\Desktop\AIML Lab EL Project\ArgiCast-AI")
DOC_DIR = ROOT / "documentation"
EVAL_DIR = ROOT / "models" / "weather" / "evaluation"
OUT_DOCX = DOC_DIR / "ArgiCast_AI_AIML_EL_Report.docx"

REPORT_TITLE = (
    "ArgiCast AI: An Integrated Multi-Module Machine Learning Framework for "
    "Karnataka Agricultural Weather, Crop Yield, and Wholesale Price Forecasting"
)
SHORT_HEADER = "ArgiCast AI: Integrated Agricultural Forecasting Framework for Karnataka"


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table, color: str = "CBD5E1") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_bottom_border(paragraph, color: str = "1E293B", sz: str = "6") -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/></w:pBdr>'
    )
    pPr.append(pBdr)


def add_top_border(paragraph, color: str = "1E293B", sz: str = "6") -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:top w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/></w:pBdr>'
    )
    pPr.append(pBdr)


def add_page_number_field(run) -> None:
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def style_run(run, size: float = 12, bold: bool = False, italic: bool = False, color=None, highlight=None):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    if highlight is not None:
        run.font.highlight_color = highlight
    return run


def add_body_p(doc: Document, text: str, space_after: float = 6, bold_prefix: str | None = None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        style_run(p.add_run(bold_prefix), size=12, bold=True)
    style_run(p.add_run(text), size=12)
    return p


def add_bullet(doc: Document, text: str, bold_prefix: str | None = None):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        style_run(p.add_run(bold_prefix), size=12, bold=True)
    style_run(p.add_run(text), size=12)
    return p


def add_chapter_heading(doc: Document, num: int, title: str, preamble: str):
    """Adds CHAPTER N, uppercase title, and mandatory preamble starting with 'The'."""
    assert preamble.startswith("The "), f"Chapter {num} preamble must start with 'The': {preamble[:40]}"
    p_num = doc.add_paragraph()
    p_num.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_num.paragraph_format.space_before = Pt(4)
    p_num.paragraph_format.space_after = Pt(4)
    style_run(p_num.add_run(f"CHAPTER {num}"), size=14, bold=True)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_title.paragraph_format.space_before = Pt(2)
    p_title.paragraph_format.space_after = Pt(8)
    style_run(p_title.add_run(title.upper()), size=13, bold=True)

    # Mandatory chapter preamble starting with "The"
    add_body_p(doc, preamble, space_after=8)


def add_sec_heading(doc: Document, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    style_run(p.add_run(text), size=12, bold=True)
    return p


def add_styled_table(doc: Document, headers: Sequence[str], rows: Sequence[Sequence[str]], caption: str | None = None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)

    # Header row
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        set_cell_shading(hdr_cells[i], "E2E8F0")
        hdr_cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        style_run(p.add_run(str(h)), size=10, bold=True)

    # Data rows
    for r_idx, row in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            set_cell_shading(cells[c_idx], bg)
            cells[c_idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(2.5)
            style_run(p.add_run(str(val)), size=9.5, bold=(str(val).startswith("**")))

    if caption:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_before = Pt(4)
        pc.paragraph_format.space_after = Pt(8)
        style_run(pc.add_run(caption), size=10, italic=True)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.1):
    if not img_path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(str(img_path), width=Inches(width_in))

    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(8)
    style_run(pc.add_run(caption), size=10, italic=True)


def build_report() -> None:
    doc = Document()

    # Configure Section 0 (Front Matter — no numbered header/footer)
    sec0 = doc.sections[0]
    sec0.top_margin = Inches(0.95)
    sec0.bottom_margin = Inches(0.9)
    sec0.left_margin = Inches(1.0)
    sec0.right_margin = Inches(1.0)

    # Set default font
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # =========================================================================
    # PAGE 1: TITLE PAGE (Matching RVCE Sample PDF)
    # =========================================================================
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("RV College of Engineering®"), size=16, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    style_run(
        p.add_run("Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India"),
        size=10,
        color=(71, 85, 105),
    )

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    style_run(p.add_run("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING"), size=13, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(16)
    style_run(p.add_run(REPORT_TITLE), size=16, bold=True, color=(185, 28, 28))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    style_run(p.add_run("Artificial Intelligence and Machine Learning – IS353IA"), size=13, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    style_run(p.add_run("Experiential Learning (Lab)"), size=13, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    style_run(p.add_run("REPORT"), size=13, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    style_run(p.add_run("Submitted by"), size=12, italic=True)

    # Team table with yellow highlight for editable USN placeholders
    team_tbl = doc.add_table(rows=3, cols=2)
    team_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    members = [
        ("Arya Shetty", "[1RV23CSXXX]"),
        ("Anuranjan", "[1RV23CSXXX]"),
        ("Chethan Suhas S", "[1RV23CSXXX]"),
    ]
    for idx, (name, usn) in enumerate(members):
        c0, c1 = team_tbl.rows[idx].cells
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_run(p0.add_run(name), size=12, bold=True, color=(153, 27, 27), highlight=WD_COLOR_INDEX.YELLOW)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_run(p1.add_run(usn), size=12, bold=True, color=(153, 27, 27), highlight=WD_COLOR_INDEX.YELLOW)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(4)
    style_run(p.add_run("Under the guidance of"), size=12, italic=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("[Guide Name]"), size=12, bold=True, highlight=WD_COLOR_INDEX.YELLOW)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("Assistant Professor"), size=11)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(24)
    style_run(p.add_run("Department of CSE"), size=11)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    style_run(p.add_run("In partial fulfilment for the award of degree of"), size=11, italic=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("Bachelor of Engineering"), size=13, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("in"), size=11)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    style_run(p.add_run("Department of Computer Science and Engineering"), size=13, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_run(p.add_run("2025-2026"), size=12, bold=True)

    # =========================================================================
    # PAGE 2: CERTIFICATE
    # =========================================================================
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_run(p.add_run("RV College of Engineering®"), size=16, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(16)
    style_run(p.add_run("Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India"), size=10)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    style_run(p.add_run("CERTIFICATE"), size=14, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    style_run(p.add_run("Certified that the project work titled "), size=12)
    style_run(p.add_run(REPORT_TITLE), size=12, bold=True, italic=True)
    style_run(p.add_run(" is carried out by "), size=12)
    style_run(p.add_run("Arya Shetty ([1RV23CSXXX]), Anuranjan ([1RV23CSXXX]) and Chethan Suhas S ([1RV23CSXXX])"), size=12, bold=True)
    style_run(
        p.add_run(
            " who are bonafide students of RV College of Engineering, Bengaluru, in partial fulfilment "
            "for the award of degree of "
        ),
        size=12,
    )
    style_run(p.add_run("Bachelor of Engineering in Computer Science and Engineering (CSE)"), size=12, bold=True)
    style_run(p.add_run(" of the "), size=12)
    style_run(p.add_run("Visvesvaraya Technological University"), size=12, bold=True)
    style_run(
        p.add_run(
            ", Belagavi during the academic year 2025-2026. It is certified that all corrections/suggestions "
            "indicated for the Internal Assessment have been incorporated in the report deposited in the "
            "departmental library. The report has been approved as it satisfies the academic requirements in "
            "respect of experiential learning work prescribed by the institution for the said degree."
        ),
        size=12,
    )

    doc.add_paragraph().paragraph_format.space_after = Pt(36)
    sig_tbl = doc.add_table(rows=2, cols=2)
    sig_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_run(sig_tbl.rows[0].cells[0].paragraphs[0].add_run("Signature of Guide"), size=11, bold=True)
    p_hod = sig_tbl.rows[0].cells[1].paragraphs[0]
    p_hod.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    style_run(p_hod.add_run("Signature of Head of the Department / Program Coordinator"), size=11, bold=True)
    style_run(sig_tbl.rows[1].cells[0].paragraphs[0].add_run("Guide Name: [Guide Name]"), size=11, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(36)
    p.paragraph_format.space_after = Pt(10)
    style_run(p.add_run("External Viva"), size=12, bold=True)

    viva_tbl = doc.add_table(rows=3, cols=2)
    viva_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_run(viva_tbl.rows[0].cells[0].paragraphs[0].add_run("Name of Examiners"), size=11, bold=True)
    p_sd = viva_tbl.rows[0].cells[1].paragraphs[0]
    p_sd.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    style_run(p_sd.add_run("Signature with Date"), size=11, bold=True)
    style_run(viva_tbl.rows[1].cells[0].paragraphs[0].add_run("1."), size=11, bold=True)
    style_run(viva_tbl.rows[2].cells[0].paragraphs[0].add_run("2."), size=11, bold=True)

    # =========================================================================
    # PAGE 3: DECLARATION
    # =========================================================================
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_run(p.add_run("RV College of Engineering®"), size=16, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(16)
    style_run(p.add_run("Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India"), size=10)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    style_run(p.add_run("DECLARATION"), size=14, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    style_run(p.add_run("We, "), size=12)
    style_run(p.add_run("Arya Shetty, Anuranjan, Chethan Suhas S"), size=12, bold=True)
    style_run(
        p.add_run(
            ", students of Fifth semester B.E., Department of Computer Science and Engineering, "
            "RV College of Engineering, Bengaluru, hereby declare that Experiential Learning (Lab) titled "
        ),
        size=12,
    )
    style_run(p.add_run(REPORT_TITLE), size=12, bold=True, italic=True)
    style_run(
        p.add_run(
            " has been carried out by us and submitted in partial fulfilment for the award of degree of "
        ),
        size=12,
    )
    style_run(p.add_run("Bachelor of Engineering in Computer Science and Engineering (CSE)"), size=12, bold=True)
    style_run(p.add_run(" during the academic year 2025-26."), size=12)

    add_body_p(
        doc,
        "We also declare that any Intellectual Property Rights generated out of this project carried out at RVCE "
        "will be the property of RV College of Engineering®, Bengaluru and we will be one of the authors of the same.",
        space_after=18,
    )

    add_body_p(doc, "Place: Bengaluru", space_after=4)
    add_body_p(doc, "Date:", space_after=16)

    decl_tbl = doc.add_table(rows=4, cols=2)
    decl_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_run(decl_tbl.rows[0].cells[0].paragraphs[0].add_run("Name"), size=11, bold=True)
    p_ds = decl_tbl.rows[0].cells[1].paragraphs[0]
    p_ds.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    style_run(p_ds.add_run("Signature"), size=11, bold=True)
    for i, (nm, usn) in enumerate(members, start=1):
        style_run(decl_tbl.rows[i].cells[0].paragraphs[0].add_run(f"{i}. {nm} ({usn})"), size=11)

    # =========================================================================
    # PAGE 4: ABSTRACT
    # =========================================================================
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    style_run(p.add_run("ABSTRACT"), size=14, bold=True)

    add_body_p(
        doc,
        "Agricultural decision-making in Karnataka faces persistent uncertainty driven by monsoon rainfall variability, "
        "regional temperature extremes, interannual crop yield fluctuations, and volatile wholesale commodity markets. "
        "Existing agricultural advisory tools frequently treat meteorology, agronomy, and market pricing in isolation or "
        "rely on static historical averages that fail to capture multi-scale temporal patterns. ArgiCast AI addresses "
        "this gap by developing an integrated, reproducible machine-learning forecasting platform tailored to Karnataka "
        "across three interconnected agricultural domains: monthly state-wide weather, district-level seasonal crop "
        "yield, and APMC-level wholesale modal commodity prices.",
        space_after=10,
    )
    add_body_p(
        doc,
        "The proposed methodology adopts a dual-mode engineering design grounded in strict chronological validation "
        "and zero data leakage. Under Architecture B, three independent modules are preprocessed, tuned, and evaluated "
        "separately on held-out future periods: (i) three XGBoost models forecasting Karnataka monthly rainfall, "
        "maximum temperature, and minimum temperature from polygon-masked IMD NetCDF4 grids (1990–2025) and NOAA ENSO "
        "indices; (ii) a Track A Hybrid XGBoost system combining a multi-crop model with 39 crop-specific models across "
        "31 districts and 58 crops (1997–2022); and (iii) a Phase 1 Random Forest model predicting one-month-ahead "
        "wholesale modal price changes across 7 commodities and 92 active Karnataka APMCs (2021–2026). Building on these "
        "serialized artifacts without retraining, an operational Option C pipeline integrates live Open-Meteo weather "
        "and NOAA climate indices to generate dual-horizon six-month price outlooks at both cultivation and post-harvest "
        "stages through a FastAPI backend and Next.js + Tailwind CSS dashboard.",
        space_after=10,
    )
    add_body_p(
        doc,
        "Untouched chronological test evaluations demonstrate strong predictive capability and transparent benchmark "
        "comparisons. In the Weather module, XGBoost achieves test RMSE of 55.54 mm/month for rainfall (R² = 0.700), "
        "0.88 °C for maximum temperature (R² = 0.873), and 0.69 °C for minimum temperature (R² = 0.891), substantially "
        "outperforming persistence baselines across all targets. In the Yield module, Hybrid XGBoost attains test MAE "
        "of 0.8585 t/ha and RMSE of 2.4322 t/ha (R² = 0.9636), while in the Price module, Phase 1 Random Forest achieves "
        "test MAE of ₹239.87/quintal and RMSE of ₹387.99/quintal (R² = 0.9635), outperforming persistence on RMSE and R² "
        "while honestly documenting where persistence and climatology remain competitive.",
        space_after=10,
    )
    add_body_p(
        doc,
        "In conclusion, ArgiCast AI establishes a scientifically defensible, end-to-end full-stack machine-learning "
        "prototype for regional agricultural intelligence. By preserving independent academic evaluation alongside an "
        "operational live-API dual-horizon forecasting interface, the platform provides transparent, actionable insights "
        "for agricultural planning while establishing a clear roadmap for direct multi-horizon models and expanded "
        "commodity coverage in future work.",
        space_after=6,
    )

    # =========================================================================
    # PAGE 5: TABLE OF CONTENTS
    # =========================================================================
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    style_run(p.add_run("TABLE OF CONTENTS"), size=14, bold=True)

    toc_entries = [
        ("Abstract", True),
        ("Chapter 1: Introduction", True),
        ("    1.1 Overview and Problem Statement", False),
        ("    1.2 Significance of the Problem", False),
        ("    1.3 Literature Survey", False),
        ("    1.4 Research Gaps", False),
        ("    1.5 Objectives of the Proposed Solution", False),
        ("Chapter 2: Solution Design", True),
        ("    2.1 Overall System Design and Architecture", False),
        ("    2.2 Data Structures and Operations Used", False),
        ("    2.3 Flow Chart of the Proposed System", False),
        ("    2.4 Description of the Flow Chart", False),
        ("Chapter 3: Implementation Details", True),
        ("    3.1 Dataset Collection and Metadata", False),
        ("    3.2 Data Preprocessing and Feature Engineering Techniques", False),
        ("    3.3 Machine Learning Models Used and Training Strategy", False),
        ("    3.4 Post-Processing, Hybrid Routing, and Price Reconstruction", False),
        ("    3.5 Modular System Architecture, Code Organization, and Best Practices", False),
        ("Chapter 4: Results and Discussion", True),
        ("    4.1 Execution Outcomes and Validation of Results", False),
        ("    4.2 Handling of Special and Edge Cases", False),
        ("    4.3 Comparative Assessment with Existing Approaches and Baselines", False),
        ("    4.4 Discussion and Scope for Improvements", False),
        ("Chapter 5: Conclusion and Future Scope", True),
        ("    5.1 Summary of Key Findings", False),
        ("    5.2 Real-World Applicability and Relevance", False),
        ("    5.3 Future Enhancements and Innovations", False),
        ("References", True),
    ]
    for label, is_bold in toc_entries:
        pt = doc.add_paragraph()
        pt.paragraph_format.space_before = Pt(3 if is_bold else 1)
        pt.paragraph_format.space_after = Pt(2)
        style_run(pt.add_run(label), size=11.5 if is_bold else 11, bold=is_bold)

    # =========================================================================
    # SECTION 1: MAIN BODY (CHAPTERS 1–5 + REFERENCES) WITH HEADER & FOOTER
    # =========================================================================
    sec1 = doc.add_section(docx.enum.section.WD_SECTION.NEW_PAGE)
    sec1.top_margin = Inches(0.95)
    sec1.bottom_margin = Inches(0.9)
    sec1.left_margin = Inches(1.0)
    sec1.right_margin = Inches(1.0)
    sec1.header.is_linked_to_previous = False
    sec1.footer.is_linked_to_previous = False

    # Restart page numbering at 1 for Chapter 1
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:start"), "1")
    sec1._sectPr.append(pgNumType)

    # Header (red centered short title + bottom rule, matching sample PDF)
    hp = sec1.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_run(hp.add_run(SHORT_HEADER), size=9.5, color=(185, 28, 28))
    add_bottom_border(hp, color="334155", sz="6")

    # Footer (Dept of Computer Science | 2025-26 | Page N + top rule)
    fp = sec1.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_top_border(fp, color="334155", sz="6")
    style_run(fp.add_run("Dept of Computer Science\t\t2025-26\t\t"), size=9.5)
    pg_run = fp.add_run()
    style_run(pg_run, size=9.5)
    add_page_number_field(pg_run)

    # =========================================================================
    # CHAPTER 1: INTRODUCTION
    # =========================================================================
    add_chapter_heading(
        doc,
        1,
        "Introduction",
        "The agricultural economy of Karnataka is deeply sensitive to monsoon rainfall fluctuations, seasonal thermal "
        "anomalies, district-level yield variability, and wholesale market price volatility. This chapter introduces "
        "the problem definition, highlights its practical significance, synthesizes relevant machine-learning "
        "literature, identifies key research gaps, and states the core objectives of the ArgiCast AI platform.",
    )

    add_sec_heading(doc, "1.1 Overview and Problem Statement")
    add_body_p(
        doc,
        "Agriculture employs a major share of Karnataka's population across diverse agro-climatic zones ranging from "
        "high-rainfall coastal and Malnad tracts to semi-arid northern interior plateaus. Farmers, agricultural "
        "extension officers, and market planners continuously face three coupled operational questions: (1) What "
        "monthly rainfall and temperature conditions are expected next month across Karnataka? (2) What crop yield "
        "(in tonnes per hectare) can be expected for a given district, crop, and agricultural season? and (3) What "
        "wholesale modal price (in ₹/quintal) is likely to prevail across Karnataka Agricultural Produce Market "
        "Committees (APMCs) over upcoming months?",
    )
    add_body_p(
        doc,
        "Formally, the problem addressed by ArgiCast AI is to design, train, chronologically validate, and deploy a "
        "reproducible multi-module machine-learning system that solves three supervised time-series regression tasks "
        "without future data leakage: (a) one-month-ahead Karnataka monthly weather forecasting (rainfall, maximum "
        "temperature, minimum temperature) from IMD gridded meteorological records and NOAA ENSO indices; (b) seasonal "
        "district-level crop yield prediction across 31 districts and 58 crops from historical yield continuity and "
        "growing-season weather; and (c) one-month-ahead and recursive six-month wholesale modal price forecasting "
        "across 7 major commodities and 92 active Karnataka APMCs using price lags, arrivals, weather, climate indices, "
        "and yield indicators.",
        bold_prefix="Problem Definition: ",
    )

    add_sec_heading(doc, "1.2 Significance of the Problem")
    add_body_p(
        doc,
        "Unanticipated monsoon deficits, heatwaves during grain filling, or post-harvest price gluts directly threaten "
        "farm incomes and regional food supply stability. Reliable weather outlooks inform sowing windows and "
        "irrigation scheduling; accurate pre-harvest yield estimates guide procurement, storage, and credit planning; "
        "and transparent wholesale price outlooks help farmers decide between immediate post-harvest sale and "
        "short-term storage. Equally important from an AIML engineering perspective, agricultural datasets suffer from "
        "strong seasonality, incompatible spatial resolutions (0.25° vs 1.0° vs district vs APMC), and non-overlapping "
        "temporal windows. Solving these engineering challenges cleanly with rigorous anti-leakage evaluation "
        "demonstrates practical, trustworthy machine learning.",
    )

    add_sec_heading(doc, "1.3 Literature Survey")
    add_body_p(
        doc,
        "Machine learning has been widely adopted across hydro-meteorological forecasting, crop yield modelling, and "
        "agricultural price prediction. In meteorological forecasting, Pai et al. [1] established the high-resolution "
        "0.25° × 0.25° IMD daily gridded rainfall dataset for India, while Srivastava et al. [2] developed the 1° × 1° "
        "gridded temperature product. Large-scale ocean-atmosphere teleconnections such as the El Niño–Southern "
        "Oscillation (ENSO) and Indian Ocean Dipole (IOD), quantified via NOAA's Oceanic Niño Index (ONI) and "
        "Multivariate ENSO Index (MEI.v2) [3], are well documented modulators of Indian monsoon variability [4]. "
        "Tree-based ensembles—Random Forest (Breiman [5]) and Gradient Boosted Decision Trees such as XGBoost (Chen "
        "and Guestrin [6])—alongside Support Vector Regression (Drucker et al. [7]) have consistently outperformed "
        "simple linear models on tabular meteorological and agronomic datasets.",
    )
    add_body_p(
        doc,
        "In crop yield forecasting, Shahhosseini et al. [8] and Jeong et al. [9] showed that Random Forest and "
        "gradient-boosted ensembles effectively capture nonlinear interactions between growing-season rainfall, heat "
        "stress, and historical yield baselines while remaining robust on moderate sample sizes. In agricultural "
        "commodity price forecasting, classical statistical time-series models such as SARIMAX (Box et al. [10]) "
        "struggle to scale across hundreds of intermittent wholesale markets with exogenous drivers, whereas global "
        "tree-based tabular models trained on price differences (ΔP) generalize across markets and commodities with "
        "substantially lower computational cost [11]. Finally, modern full-stack ML deployment patterns leverage "
        "FastAPI [12] and React/Next.js to decouple serialized Python inference pipelines from responsive decision-support UIs.",
    )

    add_sec_heading(doc, "1.4 Research Gaps")
    add_bullet(
        doc,
        "Most academic agricultural ML studies evaluate weather, crop yield, or market price in isolated notebooks "
        "without reconciling incompatible spatial grids (0.25° rainfall vs 1.0° temperature vs district vs APMC) or "
        "exposing real serialized artifacts through a unified web platform.",
        bold_prefix="Fragmented Single-Domain Pipelines: ",
    )
    add_bullet(
        doc,
        "Available Karnataka datasets span non-overlapping periods—IMD weather (1990–2025), DES crop yields "
        "(1997–2022), and AGMARKNET prices (2021–2026)—leaving only a ~2-year common overlap (2021–2022), which "
        "prevents naive joint end-to-end training.",
        bold_prefix="Temporal Non-Overlap Across Domains: ",
    )
    add_bullet(
        doc,
        "Many published agricultural ML prototypes use random train-test splits, contemporaneous target-month weather "
        "features, or current-year area/production inputs (causing severe target leakage) and omit strong Persistence "
        "or Seasonal Climatology baselines.",
        bold_prefix="Data Leakage and Weak Benchmarking: ",
    )
    add_bullet(
        doc,
        "Existing price forecasters rarely distinguish between early cultivation-stage price outlooks and updated "
        "post-harvest market outlooks, nor do they empirically quantify recursive multi-month error accumulation.",
        bold_prefix="Lack of Dual-Horizon Operational Outlooks: ",
    )

    add_sec_heading(doc, "1.5 Objectives of the Proposed Solution")
    add_body_p(doc, "The primary objectives of the ArgiCast AI project are:", space_after=4)
    # EXACTLY 4 generalised objectives, ALL starting with "To"
    objectives = [
        "To design and preprocess a unified, leakage-free multi-source agricultural and meteorological data pipeline covering Karnataka weather, climate indices, crop yields, and wholesale markets.",
        "To develop, tune, and chronologically evaluate independent machine-learning forecasting models for monthly weather, seasonal crop yield, and wholesale commodity prices against strong statistical baselines.",
        "To integrate the serialized models into a modular full-stack web architecture supporting both independent module evaluation and an operational live-API dual-horizon forecasting workflow.",
        "To validate end-to-end system reliability, generalization performance, and practical decision-support utility while transparently documenting model limitations and forecast uncertainty.",
    ]
    for obj in objectives:
        add_bullet(doc, obj)

    # =========================================================================
    # CHAPTER 2: SOLUTION DESIGN
    # =========================================================================
    doc.add_page_break()
    add_chapter_heading(
        doc,
        2,
        "Solution Design",
        "The architectural design of ArgiCast AI establishes a clear separation between offline scientific model "
        "evaluation and online decision-support delivery. This chapter describes the overall layered architecture, "
        "core data structures and operations, the end-to-end system flowchart, and the operational workflow across "
        "both independent and integrated forecasting modes.",
    )

    add_sec_heading(doc, "2.1 Overall System Design and Architecture")
    add_body_p(
        doc,
        "ArgiCast AI is engineered around a four-layer client–server architecture combining two complementary "
        "operational paradigms. First, Architecture B (Three Independent Parallel ML Modules) governs offline "
        "training, chronological validation, and the standalone /weather, /yield, and /price modules. Under "
        "Architecture B, Weather predictions are never fed into Yield during training, and Yield predictions are "
        "never fed into Price, eliminating cross-module error propagation and preserving unbiased held-out metrics.",
    )
    add_body_p(
        doc,
        "Second, to bridge the 2022–2026 dataset coverage gap for practical decision support without retraining any "
        "model, ArgiCast AI adds an operational Option C Integrated Dual-Horizon Pipeline (/integrated). This "
        "orchestrator stitches live Open-Meteo Karnataka weather and NOAA PSL climate indices onto the historical "
        "record and executes Weather → Yield → Recursive 6-Month Wholesale Price at two agricultural lifecycle "
        "checkpoints: Forecast A (Cultivation-Stage Outlook) and Forecast B (Post-Harvest Market Outlook).",
    )

    add_figure(
        doc,
        DOC_DIR / "fig2_1_system_architecture.png",
        "Figure 2.1: Layered Architecture of ArgiCast AI (Architecture B Independent Modules + Option C Dual-Horizon Pipeline)",
        width_in=6.2,
    )

    add_sec_heading(doc, "2.2 Data Structures and Operations Used")
    add_bullet(
        doc,
        "3D spatiotemporal arrays (time × lat × lon) loaded via xarray and netCDF4 from named HDF5/NetCDF4 subgroups "
        "(rain, tmax, tmin), paired with GeoPandas/Shapely vector polygons (EPSG:4326) for strict point-in-polygon "
        "Karnataka masking and cos(lat) area-weighted spatial averaging.",
        bold_prefix="Gridded Meteorological Tensors and Spatial Polygons: ",
    )
    add_bullet(
        doc,
        "Strictly time-sorted tabular matrices constructed in Pandas with deterministic shift/rolling operations, "
        "cyclical trigonometric encodings, one-hot categorical matrices aligned via reindex(), and smoothed "
        "out-of-fold-free target encoding dictionaries fitted strictly on training splits.",
        bold_prefix="Chronological Feature DataFrames and Encoders: ",
    )
    add_bullet(
        doc,
        "Serialized pickle (.pkl) and joblib (.joblib) bundles storing fitted models, preprocessors, exact feature "
        "column lists, and hybrid crop-routing hash maps, loaded once during FastAPI lifespan startup.",
        bold_prefix="Serialized Model Bundles and Routing Maps: ",
    )
    add_bullet(
        doc,
        "Strongly typed Pydantic v2 request/response schemas in FastAPI, mirrored by TypeScript interfaces in Next.js, "
        "plus in-memory TTL caches (6 hours for Open-Meteo, 24 hours for NOAA PSL) with graceful local CSV fallback.",
        bold_prefix="Typed API Schemas and Live-Data TTL Caches: ",
    )

    add_sec_heading(doc, "2.3 Flow Chart of the Proposed System")
    add_body_p(
        doc,
        "The end-to-end data ingestion, preprocessing, feature engineering, chronological modelling, post-processing, "
        "and full-stack serving workflow of ArgiCast AI is illustrated in Figure 2.2.",
    )
    add_figure(
        doc,
        DOC_DIR / "fig2_2_flowchart.png",
        "Figure 2.2: End-to-End Data, Modelling, Post-Processing, and Inference Flowchart of ArgiCast AI",
        width_in=6.2,
    )

    add_sec_heading(doc, "2.4 Description of the Flow Chart")
    add_body_p(
        doc,
        "Execution progresses through seven deterministic stages. Stage 1 ingests untouched raw datasets (IMD NetCDF4 "
        "grids, India States shapefile, NOAA ENSO/IOD CSVs, Karnataka DES agricultural Excel reports, and 496 "
        "AGMARKNET CSVs) alongside live Open-Meteo and NOAA PSL feeds. Stage 2 performs spatial polygon masking, "
        "unit standardization, sentinel missing-value cleaning, and daily-to-monthly/seasonal temporal aggregation. "
        "Stage 3 constructs strictly leakage-free lagged features, rolling statistics, seasonal anomalies, and "
        "cyclical month encodings. Stage 4 splits every dataset chronologically (never randomly shuffled), trains "
        "candidate ML algorithms with time-aware validation, and selects the best model per module against "
        "Persistence and Climatology baselines.",
    )
    add_body_p(
        doc,
        "Stage 5 applies domain-specific post-processing: physical non-negativity clipping for rainfall and yield, "
        "validation-based hybrid routing between common and crop-specific yield models, delta-to-level price "
        "reconstruction, and scenario-based recursive 6-month price forecasting. Stage 6 serializes all artifacts and "
        "exposes validated REST endpoints via FastAPI. Finally, Stage 7 renders real API predictions, baseline "
        "comparisons, interactive Recharts visualizations, and explicit data-provenance badges in the Next.js dashboard.",
    )

    # =========================================================================
    # CHAPTER 3: IMPLEMENTATION DETAILS (EXPLICITLY COVERING CONSTRAINT [2])
    # =========================================================================
    doc.add_page_break()
    add_chapter_heading(
        doc,
        3,
        "Implementation Details",
        "The implementation of ArgiCast AI translates the architectural design into reproducible Python machine-learning "
        "pipelines, verified model artifacts, a FastAPI backend, and a Next.js frontend. In accordance with rigorous "
        "ML engineering standards, this chapter documents every dataset source and its metadata, the exact "
        "preprocessing and feature engineering techniques, all candidate and selected models, post-processing logic, "
        "and software modularity practices.",
    )

    add_sec_heading(doc, "3.1 Dataset Collection and Metadata")
    add_body_p(
        doc,
        "All raw datasets were collected from authoritative Indian meteorological, agricultural, market, and global "
        "climate agencies and preserved read-only inside datasets/raw/. Table 3.1 summarizes the provenance, format, "
        "spatial/temporal resolution, date coverage, size, and key variables of every dataset used across the three "
        "modules and the live Option C pipeline.",
    )

    add_styled_table(
        doc,
        ["Dataset", "Source / Agency", "Format & Resolution", "Time Coverage", "Volume & Key Variables"],
        [
            [
                "IMD Daily Rainfall",
                "India Meteorological Dept. (IMDWeb Pune, imdpune.gov.in)",
                "NetCDF4 (group='rain'), 0.25° × 0.25°, EPSG:4326",
                "1990-01-01 to 2025-12-31 (13,149 days)",
                "58.09 MB; 29×19 grid (253 cells inside Karnataka); rain (mm/day)",
            ],
            [
                "IMD Daily Max & Min Temp",
                "India Meteorological Dept. (IMDWeb Pune, imdpune.gov.in)",
                "NetCDF4 (groups 'tmax', 'tmin'), 1.0° × 1.0°, EPSG:4326",
                "1990-01-01 to 2025-12-31 (13,149 days)",
                "4.33 MB each; 8×5 grid (17 cells inside Karnataka); tmax, tmin (°C)",
            ],
            [
                "Karnataka State Boundary",
                "India States Shapefile (States.shp, filtered ST_NM=='Karnataka')",
                "ESRI Shapefile / GeoJSON (EPSG:4326)",
                "Static administrative boundary",
                "1 state polygon (lon 74.09–78.59°E, lat 11.59–18.46°N)",
            ],
            [
                "NOAA Climate Indices (ONI, MEI.v2, RONI, DMI)",
                "NOAA Physical Sciences Lab (psl.noaa.gov/data/timeseries/month/)",
                "Monthly CSV / PSL fixed-width text tables",
                "ONI 1950–2026; MEI.v2 1979–2026; DMI 1995–2026",
                "432/432 valid months (1990–2025) for ONI, MEI.v2, RONI; sentinel <= -9.9",
            ],
            [
                "Karnataka Crop Yield Reports",
                "Directorate of Economics & Statistics (DES) horizontal Excel reports",
                "4 Excel (.xlsx) files (Kharif, Rabi, Summer, Whole Year)",
                "1997–98 to 2022–23 (26 agricultural years)",
                "31 districts, 58 eligible crops; 31,547 clean rows; Area (ha), Yield (t/ha)",
            ],
            [
                "AGMARKNET Wholesale Markets",
                "AGMARKNET Karnataka APMC Portal (496 exported CSVs)",
                "Daily CSV aggregated to monthly market series",
                "2021-01-01 to 2026-11-30 (Target: 2021-02..2026-01)",
                "123,069 daily rows → 7,654 monthly rows; 7 commodities, 92 active APMCs; Modal Price (₹/q), Arrivals (MT)",
            ],
            [
                "Open-Meteo Live Weather",
                "Open-Meteo Archive API (archive-api.open-meteo.com)",
                "Daily JSON (~0.1° ERA5-Land) across 6 Karnataka regions",
                "2026-01-01 to present (operational live stitch)",
                "precipitation_sum (mm), temperature_2m_max (°C), temperature_2m_min (°C)",
            ],
        ],
        caption="Table 3.1: Consolidated Dataset Collection Sources and Metadata Inventory",
    )

    add_sec_heading(doc, "3.2 Data Preprocessing and Feature Engineering Techniques")
    add_body_p(
        doc,
        "Each module applies domain-specific preprocessing engineered strictly to prevent data leakage and preserve "
        "physical validity:",
    )
    add_bullet(
        doc,
        "Inspection revealed that IMDWeb NetCDF4 files store variables inside named HDF5 subgroups (group='rain', "
        "'tmax', 'tmin') and retain valid neighboring-state border cells outside Karnataka. Strict point-in-polygon "
        "masking against Karnataka's boundary excluded 69 outside rainfall cells (retaining 253) and 13 outside "
        "temperature cells (retaining 17), confirming 0.0000% temporal missingness inside Karnataka. Latitude-adjusted "
        "cosine area weights (cos(lat)) were applied to aggregate daily grids to Karnataka-wide series, then "
        "aggregated monthly (sum for rainfall in mm/month; mean for max/min temp in °C) and merged with NOAA ONI and "
        "MEI.v2 (432 complete months). Twenty-four strictly lagged features were engineered (target-month sin/cos, "
        "weather lags 1, 2, 3, 12, diurnal range lag 1, 3-month trailing means, and lagged ONI/MEI.v2), dropping the "
        "initial 12 warm-up months to yield 420 usable samples (1991-01 to 2025-12).",
        bold_prefix="Weather Module Preprocessing & Features (preprocessing.py, features.py): ",
    )
    add_bullet(
        doc,
        "Four seasonal Excel files were cleaned by stripping numeric district prefixes (e.g., '1. Bagalkot' → "
        "'Bagalkot'), parsing crop years ('1997 - 1998' → start_year=1997), and filtering strictly to crops measured "
        "in Tonnes/Hectare (excluding Coconut [Nuts/ha], Cotton(lint), and Mesta [Bales/ha]). Daily IMD grids were "
        "aggregated to exact growing seasons (Kharif JJAS, Rabi ONDJF, Summer MAM, Whole Year Jun–May), and climate "
        "anomalies were computed strictly against the 1997–2016 training climatology. Current-year production and area "
        "were excluded to prevent mathematical target leakage (Yield = Production/Area). Seventeen numeric features "
        "(9 strictly prior-year yield/area lags and expanding statistics + 8 seasonal weather features) plus one-hot "
        "categoricals (crop, district, season = 105 common features) were constructed across 31,547 rows.",
        bold_prefix="Crop Yield Module Preprocessing & Features (preprocess_yield.py, build_features.py): ",
    )
    add_bullet(
        doc,
        "496 raw AGMARKNET CSVs (123,069 daily records) were cleaned, deduplicated, and aggregated to monthly modal "
        "prices and arrivals across 7 commodities and 199 raw APMCs (92 active continuous APMCs, 7,654 integrated "
        "rows). Lag warm-up NaNs were imputed strictly using training-set medians, and market_name was encoded using "
        "smoothed target encoding (m=10) fitted solely on training data. Fifty-two Phase 1 features were built: 12 "
        "price lags/rolling stats/spread, 3 arrivals features, 3 calendar features, 9 monthly IMD weather features, "
        "6 ENSO/IOD features (ONI, RONI, DMI, intensity, lags), 3 yield/production features, market_target_enc, and "
        "one-hot categoricals. Rather than predicting absolute price levels across disparate commodity scales "
        "(₹2,100–₹7,700/q), the target was formulated as one-month price change ΔP(t+1) = P(t+1) − P(t).",
        bold_prefix="Wholesale Price Module Preprocessing & Features (common.py): ",
    )
    add_bullet(
        doc,
        "To connect Yield and Price in Option C without retraining, a canonical mapping utility (mappings.py) aligns "
        "the 7 overlapping commodities (e.g., 'Red gram/Arhar/Tur(whole)' ↔ 'Arhar/Tur', 'Mustard' ↔ 'Rapeseed &Mustard') "
        "and normalizes 9 Karnataka district spelling variations (e.g., 'Mysuru' ↔ 'Mysore', 'Ballari' ↔ 'Bellary', "
        "'Kalaburagi' ↔ 'Gulbarga').",
        bold_prefix="Cross-Module Canonical Normalization: ",
    )

    add_sec_heading(doc, "3.3 Machine Learning Models Used and Training Strategy")
    add_body_p(
        doc,
        "All three modules enforced strict chronological splitting (zero random shuffling) and compared tree ensembles "
        "against non-tree/statistical alternatives and transparent baselines:",
    )
    add_styled_table(
        doc,
        ["Module", "Chronological Split", "Candidate Models Evaluated", "Selected Model & Key Hyperparameters"],
        [
            [
                "Weather (3 targets)",
                "Train: 1991-01..2015-06 (294)\nVal: 2015-07..2020-09 (63)\nTest: 2020-10..2025-12 (63)",
                "Random Forest, XGBoost, RBF SVR (with StandardScaler in Pipeline), Persistence, Monthly Climatology",
                "XGBoost (selected on Val RMSE via 5-fold TimeSeriesSplit): n_estimators=100, max_depth=3, lr=0.03 (rain) / 0.07 (temps), colsample=0.8",
            ],
            [
                "Yield (Track A — Deployed)",
                "Train: <=2016 (22,474)\nVal: 2017–2019 (4,089)\nTest: 2020–2022 (4,984)",
                "Common XGBoost, Crop-Specific XGBoost (39 crops), Hybrid XGBoost, Persistence, District Median",
                "Hybrid XGBoost: validation-based router selecting Crop-Specific XGBoost for 17 crops and Common XGBoost for 23 crops",
            ],
            [
                "Yield (Track B — Maize Study)",
                "Train: 1999–2013 (314)\nVal: 2015–2018 (84)\nTest: 2020–2022 (63)",
                "Ridge Regression, Random Forest, XGBoost (+ rainfall-timing & soil pH/OC/P ablations)",
                "XGBoost (lowest Val MAE 1.037 t/ha); Ridge achieved lowest Test MAE (0.597 t/ha); preserved as comparative study",
            ],
            [
                "Price (Phase 1 & Phase 2)",
                "Train: <=2024-06\nVal: 2024-07..2025-03\nTest: 2025-04..2026-01 (1,696)",
                "Phase 1: RF, XGBoost, SARIMAX (7 rep. series), Persistence; Phase 2: ExtraTrees, RF, XGBoost (35 features)",
                "Phase 1 Random Forest (52 features, ΔP target): n_estimators=400, max_depth=8, min_samples_split=10, min_samples_leaf=5, max_features='sqrt'",
            ],
        ],
        caption="Table 3.2: Machine Learning Algorithms, Chronological Splits, and Selected Configurations",
    )

    add_sec_heading(doc, "3.4 Post-Processing, Hybrid Routing, and Price Reconstruction")
    add_body_p(
        doc,
        "Raw model outputs undergo domain-grounded post-processing prior to evaluation and API serialization:",
    )
    add_bullet(
        doc,
        "Predicted monthly rainfall and crop yields are clipped at zero (max(0.0, ŷ)) to enforce physical non-negativity "
        "in dry winter months or low-yield drought years.",
        bold_prefix="Physical Non-Negativity Clipping: ",
    )
    add_bullet(
        doc,
        "In the Yield service, hybrid_router.joblib inspects the requested crop at inference time and dynamically "
        "routes eligible crops to their specialized XGBoost estimator while routing remaining crops to the common "
        "multi-crop estimator, returning the exact routing decision in the API response.",
        bold_prefix="Validation-Based Hybrid Routing: ",
    )
    add_bullet(
        doc,
        "In the Price service, the Phase 1 Random Forest outputs predicted monthly change ΔP̂(t+1), which is "
        "reconstructed into wholesale modal price P̂(t+1) = max(0, P(t) + ΔP̂(t+1)). Empirical 10th–90th percentile "
        "test residuals (−₹332.77 to +₹407.25/q) are documented as uncalibrated indicative error bands.",
        bold_prefix="Delta-to-Level Price Reconstruction: ",
    )
    add_bullet(
        doc,
        "In Option C (integrated_service.py), six-month forecasts update price lags recursively while computing future "
        "arrivals strictly from explicitly labelled scenarios (Seasonal Normal, Low Supply −20%, High Supply +20%) "
        "and tagging every stage with data-provenance metadata (Historical Observed, Live API, ML Predicted, Scenario).",
        bold_prefix="Option C Recursive Rollout and Provenance Tagging: ",
    )

    add_sec_heading(doc, "3.5 Modular System Architecture, Code Organization, and Best Practices")
    add_body_p(
        doc,
        "The repository separates offline ML pipelines (models/{weather,yield,price}/{src,artifacts,evaluation}), "
        "backend REST services (backend/{main.py,config.py,routes/,services/,schemas/,utils/,tests/}), and the "
        "Next.js 15 TypeScript + Tailwind CSS frontend (frontend/{app/,components/,lib/,types/}). All serialized "
        "artifacts are loaded once at FastAPI startup; CORS origins and API base URLs are externalized via environment "
        "variables (ALLOWED_ORIGINS, NEXT_PUBLIC_API_BASE_URL); and production deployment configurations are provided "
        "for Render (render.yaml) and Vercel (frontend/vercel.json).",
    )

    # =========================================================================
    # CHAPTER 4: RESULTS AND DISCUSSION
    # =========================================================================
    doc.add_page_break()
    add_chapter_heading(
        doc,
        4,
        "Results and Discussion",
        "The empirical evaluation of ArgiCast AI examines out-of-sample generalization across all three independent "
        "forecasting modules, assesses the empirical behavior of six-month recursive price forecasting, and validates "
        "end-to-end full-stack execution. This chapter presents the quantitative metrics, edge-case handling, "
        "comparative baseline analysis, and honest scope for future improvement.",
    )

    add_sec_heading(doc, "4.1 Execution Outcomes and Validation of Results")
    add_body_p(
        doc,
        "Table 4.1 consolidates the untouched chronological test-set metrics for all three primary deployed models "
        "alongside their respective baselines. Figures 4.1 and 4.2 present the Weather module's validation model "
        "comparison and untouched test-set actual-versus-predicted trajectories (2020-10 to 2025-12).",
    )

    add_styled_table(
        doc,
        ["Module & Target", "Selected ML Model", "Test MAE", "Test RMSE", "Test R²", "Baseline Test Comparison"],
        [
            ["Weather — Rainfall (mm/mo)", "XGBoost", "37.80", "55.54", "0.700", "Persistence RMSE: 92.91 | Climatology RMSE: 52.35"],
            ["Weather — Max Temp (°C)", "XGBoost", "0.62", "0.88", "0.873", "Persistence RMSE: 1.82 | Climatology RMSE: 0.84"],
            ["Weather — Min Temp (°C)", "XGBoost", "0.50", "0.69", "0.891", "Persistence RMSE: 1.49 | Climatology RMSE: 0.83"],
            ["Crop Yield — Track A (t/ha)", "Hybrid XGBoost", "0.8585", "2.4322", "0.9636", "Persistence MAE: 0.7808, RMSE: 2.4230, R²: 0.9639"],
            ["Wholesale Price — Full Test (₹/q)", "Phase 1 Random Forest", "239.87", "387.99", "0.9635", "Persistence MAE: 236.74, RMSE: 390.83, R²: 0.9630"],
        ],
        caption="Table 4.1: Untouched Chronological Test-Set Performance Across All Deployed Modules",
    )

    add_figure(
        doc,
        EVAL_DIR / "eval_model_comparison.png",
        "Figure 4.1: Weather Module Validation RMSE Comparison (Baselines vs Random Forest, XGBoost, and SVR)",
        width_in=6.1,
    )
    add_figure(
        doc,
        EVAL_DIR / "eval_actual_vs_predicted.png",
        "Figure 4.2: Weather Module Untouched Test Set Actual vs Predicted Trajectories (2020-10 to 2025-12)",
        width_in=6.1,
    )

    add_body_p(
        doc,
        "In addition, two supplementary comparative experiments were documented: (1) In the Yield Track B Kharif "
        "Maize study (21 districts, 461 rows), XGBoost achieved the lowest validation MAE (1.037 t/ha vs Ridge 1.064 "
        "and RF 1.074), while Ridge achieved the lowest test MAE (0.597 t/ha vs XGBoost 0.678 and RF 0.751); splitting "
        "monsoon rainfall into Jun–Jul vs Aug–Sep plus longest dry spell improved XGBoost test MAE from 0.703 to "
        "0.678 t/ha. (2) In the Price representative 7-series benchmark, per-series SARIMAX achieved MAE ₹409.26/q "
        "(37.43 s) versus tuned Random Forest MAE ₹354.49/q (0.60 s), justifying the choice of global tree ensembles.",
    )
    add_body_p(
        doc,
        "To validate Option C recursive six-month wholesale price forecasting without retraining, a strict leakage-free "
        "recursive backtest was executed across 139 continuous test series (2025-04 to 2025-09). As shown in Table 4.2, "
        "Phase 1 Random Forest beats Persistence at h=+1 month (MAE ₹173.52 vs ₹177.48/q), remains stable without "
        "divergence, and exhibits expected recursive error growth to MAE ₹535.24/q by h=+6 months.",
    )

    add_styled_table(
        doc,
        ["Horizon Step", "Recursive RF MAE (₹/q)", "Recursive RF RMSE (₹/q)", "Frozen Persistence MAE (₹/q)", "Frozen Persistence RMSE (₹/q)"],
        [
            ["h = +1 month", "173.52", "253.29", "177.48", "256.90"],
            ["h = +2 months", "294.55", "495.26", "281.72", "489.82"],
            ["h = +3 months", "373.14", "583.80", "346.74", "569.47"],
            ["h = +4 months", "408.61", "669.95", "411.82", "671.34"],
            ["h = +5 months", "466.72", "834.38", "471.92", "847.45"],
            ["h = +6 months", "535.24", "786.76", "477.52", "769.39"],
        ],
        caption="Table 4.2: Empirical Recursive Six-Month Price Backtest Across 139 Consecutive Test Series",
    )

    add_body_p(
        doc,
        "Automated full-stack integration tests verified all 6 Next.js routes (/, /integrated, /weather, /yield, "
        "/price, /about) returning HTTP 200, live CORS negotiation, exact numerical parity between direct Python "
        "services and FastAPI HTTP responses, and live Open-Meteo + NOAA PSL ingestion (Forecast A Maize Davangere "
        "Kharif 2025: predicted yield 3.3102 t/ha, h+1 price ₹2,221.10/q; Forecast B Post-Harvest: updated yield "
        "3.3860 t/ha, h+1 price ₹1,843.03/q).",
    )

    add_sec_heading(doc, "4.2 Handling of Special and Edge Cases")
    add_bullet(
        doc,
        "Requests specifying out-of-coverage dates (e.g., Weather beyond 2026-01), non-existent districts, or crops "
        "absent from the 7-commodity Price catalog (such as Ragi in /api/integrated/*) are rejected deterministically "
        "with HTTP 422 and actionable error messages rather than silently fabricating features.",
        bold_prefix="Unsupported Scope and Invalid Input Rejection: ",
    )
    add_bullet(
        doc,
        "When external endpoints return HTTP 404 or timeout (as observed for NOAA roni.data and dmi.had.long.data), "
        "LiveClimateClient automatically falls back to local verified CSVs and surfaces partial_live / cached_fallback "
        "badges in the UI.",
        bold_prefix="Graceful Live-API Fallback: ",
    )
    add_bullet(
        doc,
        "Nine Karnataka district spelling differences between DES Yield and AGMARKNET Price datasets are transparently "
        "reconciled via PRICE_TO_YIELD_DISTRICT without modifying raw data files.",
        bold_prefix="District and Crop Schema Reconciliation: ",
    )

    add_sec_heading(doc, "4.3 Comparative Assessment with Existing Approaches and Baselines")
    add_body_p(
        doc,
        "Evaluating against strong domain baselines yields critical scientific insights that are often obscured in "
        "agricultural ML papers. For Weather, XGBoost reduces RMSE by 40%–54% relative to Persistence across all three "
        "targets and beats Monthly Climatology on minimum temperature (0.69 vs 0.83 °C), while extreme recent monsoon "
        "anomalies allow Climatology (52.35 mm) to edge out XGBoost (55.54 mm) on test rainfall. For Crop Yield, "
        "Hybrid XGBoost outperforms Common XGBoost, Crop-Specific XGBoost, and District Median, though previous-year "
        "Persistence (MAE 0.7808 t/ha) remains slightly ahead on aggregate test metrics due to strong multi-year crop "
        "continuity. For Wholesale Price, Phase 1 Random Forest outperforms Phase 2 ExtraTrees/RF/XGBoost and SARIMAX "
        "while beating Persistence on RMSE (₹387.99 vs ₹390.83/q) and R² (0.9635 vs 0.9630). Reporting these baseline "
        "comparisons openly ensures scientific integrity.",
    )

    add_sec_heading(doc, "4.4 Discussion and Scope for Improvements")
    add_body_p(
        doc,
        "Four main limitations guide future refinement: (1) state-wide monthly weather aggregation smooths sharp "
        "sub-regional contrasts between Coastal/Malnad and North Interior Karnataka; (2) official DES yield records "
        "lag by 3–4 years (ending in 2022–23); (3) yield features contribute only ~3.6% of Phase 1 Random Forest "
        "importance compared to ~59% from short-term price lags; and (4) recursive 6-month price forecasting triples "
        "MAE relative to 1-month forecasting, motivating direct multi-horizon models (h = 1..6) in future iterations.",
    )

    # =========================================================================
    # CHAPTER 5: CONCLUSION AND FUTURE SCOPE
    # =========================================================================
    doc.add_page_break()
    add_chapter_heading(
        doc,
        5,
        "Conclusion and Future Scope",
        "The development and validation of ArgiCast AI confirm that rigorous, leakage-free machine-learning pipelines "
        "across meteorology, agronomy, and wholesale markets can be unified into an accessible regional "
        "decision-support platform. This chapter summarizes the key project findings, discusses real-world "
        "applicability, and outlines concrete directions for future research and engineering.",
    )

    add_sec_heading(doc, "5.1 Summary of Key Findings")
    add_body_p(
        doc,
        "ArgiCast AI successfully delivered three independently trained, chronologically validated ML modules—Weather "
        "XGBoost (3 targets), Yield Track A Hybrid XGBoost (31 districts, 58 crops), and Price Phase 1 Random Forest "
        "(7 commodities, 92 APMCs)—integrated behind a FastAPI backend and Next.js + Tailwind CSS dashboard. In "
        "addition, the operational Option C pipeline connected live Open-Meteo weather and NOAA PSL climate indices "
        "to provide dual-horizon six-month price outlooks (Cultivation-Stage Forecast A and Post-Harvest Forecast B) "
        "with explicit data-provenance badges and empirical uncertainty disclosures.",
    )

    add_sec_heading(doc, "5.2 Real-World Applicability and Relevance")
    add_body_p(
        doc,
        "The modular client–server architecture makes ArgiCast AI directly adaptable for Karnataka agricultural "
        "extension portals, Farmer Producer Organizations (FPOs), and district-level market advisory dashboards. By "
        "automatically retrieving historical lag features on the backend—requiring users to select only intuitive "
        "parameters such as District, Crop, Season, APMC, and Month—the platform eliminates technical barriers for "
        "non-specialist stakeholders while preserving full auditability via baseline comparisons.",
    )

    add_sec_heading(doc, "5.3 Future Enhancements and Innovations")
    add_bullet(
        doc,
        "Train dedicated direct forecasting models for each horizon h ∈ {1, 2, 3, 4, 5, 6} with quantile regression "
        "to reduce recursive error accumulation and provide calibrated prediction intervals.",
        bold_prefix="Direct Multi-Horizon Price Models and Uncertainty Quantification: ",
    )
    add_bullet(
        doc,
        "Collect AGMARKNET wholesale price histories for additional Karnataka staple crops—especially Ragi, Paddy/Rice, "
        "Onion, and Groundnut—and integrate automated live e-NAM/AGMARKNET price feeds.",
        bold_prefix="Expanded Commodity Coverage and Live Market Feeds: ",
    )
    add_bullet(
        doc,
        "Disaggregate the Weather module from Karnataka state-wide averages to agro-climatic zones or district-level "
        "grids, and incorporate satellite vegetation indices (NDVI/EVI) and soil moisture for improved yield sensitivity.",
        bold_prefix="District-Level Weather and Remote Sensing Integration: ",
    )
    add_bullet(
        doc,
        "Incorporate Kannada and regional-language UI localization, SMS/WhatsApp advisory alerts, and scheduled "
        "automated retraining pipelines as new IMD, DES, and AGMARKNET records are released.",
        bold_prefix="Multilingual Farmer Accessibility and MLOps Automation: ",
    )

    # =========================================================================
    # REFERENCES
    # =========================================================================
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    style_run(p.add_run("REFERENCES"), size=14, bold=True)

    refs = [
        '[1] D. S. Pai, L. Sridhar, M. Rajeevan, O. P. Sreejith, N. S. Satbhai, and B. Mukhopadhyay, "Development of a new high spatial resolution (0.25° × 0.25°) long period (1901–2010) daily gridded rainfall data set over India and its comparison with existing data sets over the region," Mausam, vol. 65, no. 1, pp. 1–18, 2014.',
        '[2] A. K. Srivastava, M. Rajeevan, and S. R. Kshirsagar, "Development of a high resolution daily gridded temperature data set (1969–2005) for the Indian region," Atmospheric Science Letters, vol. 10, no. 4, pp. 249–254, 2009.',
        '[3] NOAA Physical Sciences Laboratory, "Monthly Atmospheric and Ocean Time Series: ONI, MEI.v2, RONI, and DMI," National Oceanic and Atmospheric Administration, 2026. [Online]. Available: https://psl.noaa.gov/data/timeseries/month/',
        '[4] S. Gadgil, P. N. Vinayachandran, P. A. Francis, and S. Gadgil, "Extremes of the Indian summer monsoon rainfall, ENSO and equatorial Indian Ocean oscillation," Geophysical Research Letters, vol. 31, no. 12, 2004.',
        '[5] L. Breiman, "Random Forests," Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.',
        '[6] T. Chen and C. Guestrin, "XGBoost: A Scalable Tree Boosting System," in Proc. 22nd ACM SIGKDD Int. Conf. on Knowledge Discovery and Data Mining, pp. 785–794, 2016.',
        '[7] H. Drucker, C. J. C. Burges, L. Kaufman, A. Smola, and V. Vapnik, "Support Vector Regression Machines," in Advances in Neural Information Processing Systems (NeurIPS), vol. 9, pp. 155–161, 1997.',
        '[8] M. Shahhosseini, G. Hu, and S. V. Archontoulis, "Forecasting Corn Yield with Machine Learning Ensembles," Frontiers in Plant Science, vol. 11, p. 1120, 2020.',
        '[9] J. H. Jeong et al., "Random Forests for Global and Regional Crop Yield Predictions," PLOS ONE, vol. 11, no. 6, e0156571, 2016.',
        '[10] G. E. P. Box, G. M. Jenkins, G. C. Reinsel, and G. M. Ljung, Time Series Analysis: Forecasting and Control, 5th ed. Hoboken, NJ: Wiley, 2015.',
        '[11] Directorate of Marketing & Inspection (DMI), "AGMARKNET: Agricultural Marketing Information Network," Ministry of Agriculture & Farmers Welfare, Government of India, 2026.',
        '[12] Open-Meteo, "Open-Meteo Free Weather and Historical Reanalysis API," 2026. [Online]. Available: https://open-meteo.com/',
    ]
    for r in refs:
        pr = doc.add_paragraph()
        pr.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pr.paragraph_format.line_spacing = 1.3
        pr.paragraph_format.space_after = Pt(6)
        pr.paragraph_format.left_indent = Inches(0.35)
        pr.paragraph_format.first_line_indent = Inches(-0.35)
        style_run(pr.add_run(r), size=11)

    DOC_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    print(f"Successfully generated DOCX report: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_report()
