from datetime import datetime
from pathlib import Path
from typing import Any

from fpdf import FPDF

FONT = Path(__file__).with_name("fonts") / "GotuDevanagari-Regular.ttf"
NOTICE_EN = "Demo document. This is a simulation, not issued by any government office."
NOTICE_HI = "डेमो दस्तावेज़। यह एक नकल है, किसी सरकारी कार्यालय ने जारी नहीं किया।"

INK = (11, 11, 12)
WHITE = (255, 255, 255)
MUTED = (94, 93, 99)
SOFT = (242, 241, 238)
RULE = (228, 226, 221)
GREEN = (31, 122, 77)
GREEN_SOFT = (230, 244, 236)
AMBER_SOFT = (251, 235, 211)
MARGIN = 16


class Sheet(FPDF):
    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("deva", size=8)
        self.set_text_color(*MUTED)
        self.cell(0, 5, f"{NOTICE_HI}  {NOTICE_EN}", align="C")
        self.set_y(-9)
        self.cell(0, 4, f"{self.page_no()}", align="C")


def _page() -> Sheet:
    pdf = Sheet(unit="mm", format="A4")
    pdf.add_font("deva", "", str(FONT))
    pdf.set_text_shaping(True)
    pdf.set_margins(MARGIN, MARGIN, MARGIN)
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.add_page()
    return pdf


def _text(pdf: FPDF, size: float, color: tuple[int, int, int] = INK) -> None:
    pdf.set_font("deva", size=size)
    pdf.set_text_color(*color)


def _banner(pdf: FPDF, title_hi: str, title_en: str, tag: str) -> None:
    width = pdf.w - 2 * MARGIN
    top = pdf.get_y()
    pdf.set_fill_color(*INK)
    pdf.rect(MARGIN, top, width, 34, style="F")
    pdf.set_xy(MARGIN + 8, top + 6)
    _text(pdf, 9, (200, 198, 192))
    pdf.cell(width - 16, 5, "SAHAYAK  |  सहायक", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(MARGIN + 8)
    _text(pdf, 19, WHITE)
    pdf.cell(width - 16, 10, title_hi, new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(MARGIN + 8)
    _text(pdf, 10, (200, 198, 192))
    pdf.cell(width - 16, 6, title_en)
    _chip(pdf, tag, MARGIN + width - 8, top + 7)
    pdf.set_y(top + 34 + 8)


def _chip(pdf: FPDF, text: str, right: float, top: float) -> None:
    _text(pdf, 8, GREEN)
    width = pdf.get_string_width(text) + 8
    pdf.set_fill_color(*GREEN_SOFT)
    pdf.rect(right - width, top, width, 6.5, style="F", round_corners=True, corner_radius=3)
    pdf.set_xy(right - width, top + 0.5)
    pdf.cell(width, 5.5, text, align="C")


def _scheme(pdf: FPDF, snapshot: dict[str, Any]) -> None:
    _text(pdf, 15)
    pdf.cell(0, 8, snapshot["title_hi"], new_x="LMARGIN", new_y="NEXT")
    _text(pdf, 10, MUTED)
    pdf.cell(0, 6, snapshot["title_en"], new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)


def _facts(pdf: FPDF, rows: list[tuple[str, str, str]]) -> None:
    width = pdf.w - 2 * MARGIN
    top = pdf.get_y()
    pdf.set_fill_color(*SOFT)
    pdf.rect(MARGIN, top, width, 8 + 14 * len(rows), style="F", round_corners=True)
    pdf.set_y(top + 4)
    for label_hi, label_en, value in rows:
        pdf.set_x(MARGIN + 6)
        _text(pdf, 8.5, MUTED)
        pdf.cell(width / 2 - 6, 5, f"{label_hi} / {label_en}")
        pdf.ln(6)
        pdf.set_x(MARGIN + 6)
        _text(pdf, 13)
        pdf.cell(width - 12, 7, value)
        pdf.ln(8)
    pdf.set_y(top + 8 + 14 * len(rows) + 6)


def _heading(pdf: FPDF, hi: str, en: str) -> None:
    pdf.ln(2)
    _text(pdf, 12)
    pdf.cell(0, 8, f"{hi} / {en}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.5)
    pdf.line(MARGIN, pdf.get_y(), MARGIN + 18, pdf.get_y())
    pdf.ln(4)


def _table(pdf: FPDF, fields: list[dict[str, Any]]) -> None:
    width = pdf.w - 2 * MARGIN
    left = width * 0.55
    for index, field in enumerate(fields):
        top = pdf.get_y()
        if top > pdf.h - 36:
            pdf.add_page()
            top = pdf.get_y()
        if index % 2 == 0:
            pdf.set_fill_color(*SOFT)
            pdf.rect(MARGIN, top, width, 9, style="F")
        pdf.set_xy(MARGIN + 3, top + 1)
        _text(pdf, 9.5, MUTED)
        pdf.cell(left - 3, 7, f"{field['label_hi']} / {field['label_en']}")
        _text(pdf, 11)
        pdf.cell(width - left - 3, 7, str(field["value"]), align="R")
        pdf.set_y(top + 9)
    pdf.ln(3)


def _checklist(pdf: FPDF, items: list[tuple[str, str, str]]) -> None:
    for mark, text, hint in items:
        top = pdf.get_y()
        if top > pdf.h - 36:
            pdf.add_page()
            top = pdf.get_y()
        pdf.set_draw_color(*INK)
        pdf.set_line_width(0.3)
        if mark:
            pdf.rect(MARGIN + 1, top + 2, 4, 4, style="D")
        pdf.set_xy(MARGIN + 8, top)
        _text(pdf, 11)
        pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
        if hint:
            pdf.set_x(MARGIN + 8)
            _text(pdf, 9, MUTED)
            pdf.cell(0, 6, hint, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5)
    pdf.ln(2)


def _filled(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in snapshot["fields"] if f["filled"]]


def acknowledgement(snapshot: dict[str, Any], submitted_at: datetime) -> bytes:
    pdf = _page()
    _banner(pdf, "आवेदन की रसीद", "Application receipt", "SUBMITTED")
    _scheme(pdf, snapshot)
    _facts(
        pdf,
        [
            ("संदर्भ संख्या", "Reference", str(snapshot["reference"])),
            ("तारीख", "Date", f"{submitted_at:%d-%m-%Y}"),
        ],
    )
    _heading(pdf, "भेजी गई जानकारी", "What was sent")
    _table(pdf, _filled(snapshot))
    return bytes(pdf.output())


def certificate(snapshot: dict[str, Any], issued_at: datetime) -> bytes:
    pdf = _page()
    _banner(pdf, "प्रमाण पत्र", "Certificate", "APPROVED")
    _scheme(pdf, snapshot)
    _facts(
        pdf,
        [
            ("संदर्भ संख्या", "Reference", str(snapshot["reference"])),
            ("जारी होने की तारीख", "Issued on", f"{issued_at:%d-%m-%Y}"),
        ],
    )
    _heading(pdf, "विवरण", "Details")
    _table(pdf, _filled(snapshot))
    return bytes(pdf.output())


def printable(
    snapshot: dict[str, Any],
    documents: list[tuple[str, str, bool, str, str]],
    reason: tuple[str, str],
    printed_on: datetime,
) -> bytes:
    pdf = _page()
    _banner(pdf, "छपने वाला फ़ॉर्म", "Printable form", "TAKE TO OFFICE")
    _scheme(pdf, snapshot)
    _facts(
        pdf,
        [
            ("तारीख", "Date", f"{printed_on:%d-%m-%Y}"),
            ("कारण", "Why", f"{reason[0]} / {reason[1]}"),
        ],
    )
    _heading(pdf, "भरी हुई जानकारी", "Filled in")
    _table(pdf, _filled(snapshot))
    _heading(pdf, "अभी बाकी", "Still missing")
    missing = [f for f in snapshot["fields"] if not f["filled"] and not f["at_portal"]]
    if missing:
        _checklist(pdf, [("x", f"{f['label_hi']} / {f['label_en']}", "") for f in missing])
    else:
        _checklist(pdf, [("", "कुछ नहीं / Nothing", "")])
    _heading(pdf, "साथ ले जाने के कागज़", "Papers to bring")
    _checklist(
        pdf,
        [
            (
                "x" if required else "",
                f"{label_hi} / {label_en}",
                f"कहाँ मिलेगा: {where_hi} / Where: {where_en}" if where_hi else "",
            )
            for label_hi, label_en, required, where_hi, where_en in documents
        ],
    )
    return bytes(pdf.output())


def grievance(letter_hi: str, letter_en: str, reference: str, drafted_on: datetime) -> bytes:
    pdf = _page()
    _banner(pdf, "शिकायत का पत्र", "Complaint letter", "DRAFT")
    _facts(
        pdf,
        [
            ("संदर्भ", "Reference", reference),
            ("तारीख", "Date", f"{drafted_on:%d-%m-%Y}"),
        ],
    )
    for letter in (letter_hi, letter_en):
        _text(pdf, 11.5)
        pdf.multi_cell(0, 6.5, letter, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
        pdf.set_draw_color(*RULE)
        pdf.line(MARGIN, pdf.get_y(), pdf.w - MARGIN, pdf.get_y())
        pdf.ln(5)
    return bytes(pdf.output())
