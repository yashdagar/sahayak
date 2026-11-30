from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from fpdf import FPDF

Lang = Literal["hi", "en"]

FONTS = Path(__file__).with_name("fonts")
FILES = {
    "hi": ("NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Bold.ttf"),
    "en": ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf"),
}
WORDS: dict[str, dict[str, str]] = {
    "hi": {
        "notice": "डेमो दस्तावेज़। यह एक नकल है, किसी सरकारी कार्यालय ने जारी नहीं किया।",
        "reference": "संदर्भ संख्या",
        "date": "तारीख",
        "issued": "जारी होने की तारीख",
        "why": "कारण",
        "page": "पृष्ठ",
        "sent": "भेजी गई जानकारी",
        "details": "विवरण",
        "filled": "भरी हुई जानकारी",
        "missing": "अभी बाकी",
        "nothing": "कुछ नहीं",
        "bring": "साथ ले जाने के कागज़",
        "where": "कहाँ मिलेगा",
        "field": "जानकारी",
        "value": "विवरण",
        "receipt": "आवेदन की रसीद",
        "certificate": "प्रमाण पत्र",
        "printable": "छपने वाला फ़ॉर्म",
        "letter": "शिकायत का पत्र",
        "submitted": "भेजा गया",
        "approved": "स्वीकृत",
        "office": "दफ़्तर ले जाएँ",
        "draft": "मसौदा",
        "signature": "आवेदक के हस्ताक्षर",
    },
    "en": {
        "notice": "Demo document. This is a simulation, not issued by any government office.",
        "reference": "Reference number",
        "date": "Date",
        "issued": "Issued on",
        "why": "Reason",
        "page": "Page",
        "sent": "What was sent",
        "details": "Details",
        "filled": "Filled in",
        "missing": "Still missing",
        "nothing": "Nothing",
        "bring": "Papers to bring",
        "where": "Where to get it",
        "field": "Item",
        "value": "Detail",
        "receipt": "Application receipt",
        "certificate": "Certificate",
        "printable": "Printable form",
        "letter": "Complaint letter",
        "submitted": "SUBMITTED",
        "approved": "APPROVED",
        "office": "TAKE TO OFFICE",
        "draft": "DRAFT",
        "signature": "Applicant signature",
    },
}

INK = (22, 22, 26)
MUTED = (94, 93, 99)
RULE = (201, 198, 191)
HEAD = (242, 241, 238)
GREEN = (31, 122, 77)
GREEN_SOFT = (230, 244, 236)
MARGIN = 18
FRAME = 8


class Sheet(FPDF):
    lang: Lang = "en"

    def header(self) -> None:
        self.set_draw_color(*INK)
        self.set_line_width(0.6)
        self.rect(FRAME, FRAME, self.w - 2 * FRAME, self.h - 2 * FRAME)
        self.set_line_width(0.2)
        self.rect(FRAME + 1.4, FRAME + 1.4, self.w - 2 * FRAME - 2.8, self.h - 2 * FRAME - 2.8)
        self.set_y(MARGIN)

    def footer(self) -> None:
        words = WORDS[self.lang]
        self.set_y(-23)
        self.set_draw_color(*RULE)
        self.set_line_width(0.2)
        self.line(MARGIN, self.get_y(), self.w - MARGIN, self.get_y())
        self.ln(1.5)
        _text(self, 7.5, MUTED)
        self.set_x(MARGIN)
        self.cell(0, 4.5, words["notice"], align="C", new_x="LMARGIN", new_y="NEXT")
        self.cell(0, 4.5, f"{words['page']} {self.page_no()}", align="C")


def _page(lang: Lang) -> Sheet:
    pdf = Sheet(unit="mm", format="A4")
    pdf.lang = lang
    regular, bold = FILES[lang]
    pdf.add_font("body", "", str(FONTS / regular))
    pdf.add_font("body", "B", str(FONTS / bold))
    pdf.set_text_shaping(True)
    pdf.set_margins(MARGIN, MARGIN, MARGIN)
    pdf.set_auto_page_break(auto=True, margin=28)
    pdf.add_page()
    return pdf


def _text(pdf: FPDF, size: float, color: tuple[int, int, int] = INK, *, bold: bool = False) -> None:
    pdf.set_font("body", "B" if bold else "", size=size)
    pdf.set_text_color(*color)


def _width(pdf: FPDF) -> float:
    return pdf.w - 2 * MARGIN


def _banner(pdf: FPDF, title: str, tag: str) -> None:
    width = _width(pdf)
    top = pdf.get_y()
    _text(pdf, 8.5, MUTED, bold=True)
    pdf.cell(width / 2, 5, "SAHAYAK  |  सहायक" if pdf.lang == "hi" else "SAHAYAK")
    _text(pdf, 8, GREEN, bold=True)
    chip = pdf.get_string_width(tag) + 8
    left = MARGIN + width - chip
    pdf.set_draw_color(*GREEN)
    pdf.set_fill_color(*GREEN_SOFT)
    pdf.set_line_width(0.25)
    pdf.rect(left, top - 0.5, chip, 6.5, style="DF", round_corners=True, corner_radius=1.5)
    pdf.set_xy(left, top)
    pdf.cell(chip, 5.5, tag, align="C")
    pdf.set_xy(MARGIN, top + 9)
    _text(pdf, 22, INK, bold=True)
    pdf.cell(width, 11, title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.7)
    pdf.line(MARGIN, pdf.get_y(), MARGIN + width, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.line(MARGIN, pdf.get_y() + 1.2, MARGIN + width, pdf.get_y() + 1.2)
    pdf.ln(7)


def _scheme(pdf: FPDF, snapshot: dict[str, Any]) -> None:
    _text(pdf, 14, INK, bold=True)
    pdf.multi_cell(0, 7.5, snapshot[f"title_{pdf.lang}"], new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)


def _facts(pdf: FPDF, rows: list[tuple[str, str]]) -> None:
    width = _width(pdf)
    cell = width / len(rows)
    top = pdf.get_y()
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.3)
    pdf.rect(MARGIN, top, width, 17)
    for index, (label, value) in enumerate(rows):
        left = MARGIN + cell * index
        if index:
            pdf.line(left, top, left, top + 17)
        pdf.set_xy(left + 4, top + 2.5)
        _text(pdf, 8, MUTED)
        pdf.cell(cell - 8, 4.5, label)
        pdf.set_xy(left + 4, top + 8)
        _text(pdf, 12, INK, bold=True)
        pdf.cell(cell - 8, 7, value)
    pdf.set_y(top + 17 + 7)


def _heading(pdf: FPDF, text: str) -> None:
    if pdf.get_y() > pdf.h - 55:
        pdf.add_page()
    _text(pdf, 12, INK, bold=True)
    pdf.cell(0, 8, text.upper() if pdf.lang == "en" else text, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def _table(pdf: FPDF, fields: list[dict[str, Any]]) -> None:
    width = _width(pdf)
    left = width * 0.5
    words = WORDS[pdf.lang]
    pdf.set_draw_color(*RULE)
    pdf.set_line_width(0.25)

    def head() -> None:
        top = pdf.get_y()
        pdf.set_fill_color(*HEAD)
        pdf.rect(MARGIN, top, width, 8, style="DF")
        pdf.set_xy(MARGIN + 3, top + 1.2)
        _text(pdf, 8.5, MUTED, bold=True)
        pdf.cell(left, 5.5, words["field"])
        pdf.cell(width - left - 6, 5.5, words["value"])
        pdf.set_y(top + 8)

    head()
    for field in fields:
        if pdf.get_y() > pdf.h - 38:
            pdf.add_page()
            head()
        top = pdf.get_y()
        pdf.rect(MARGIN, top, width, 9)
        pdf.line(MARGIN + left, top, MARGIN + left, top + 9)
        pdf.set_xy(MARGIN + 3, top + 1.5)
        _text(pdf, 10, MUTED)
        pdf.cell(left - 6, 6, field[f"label_{pdf.lang}"])
        pdf.set_x(MARGIN + left + 3)
        _text(pdf, 10.5, INK, bold=True)
        pdf.cell(width - left - 6, 6, str(field["value"]))
        pdf.set_y(top + 9)
    pdf.ln(7)


def _checklist(pdf: FPDF, items: list[tuple[bool, str, str]]) -> None:
    for boxed, text, hint in items:
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()
        top = pdf.get_y()
        pdf.set_draw_color(*INK)
        pdf.set_line_width(0.3)
        if boxed:
            pdf.rect(MARGIN + 1, top + 2, 4.2, 4.2)
        pdf.set_xy(MARGIN + 9, top)
        _text(pdf, 10.5, INK)
        pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
        if hint:
            pdf.set_x(MARGIN + 9)
            _text(pdf, 8.5, MUTED)
            pdf.cell(0, 5, hint, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5)
    pdf.ln(3)


def _signature(pdf: FPDF) -> None:
    if pdf.get_y() > pdf.h - 55:
        pdf.add_page()
    pdf.ln(10)
    top = pdf.get_y()
    right = MARGIN + _width(pdf)
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.3)
    pdf.line(right - 62, top + 12, right, top + 12)
    pdf.set_xy(right - 62, top + 13)
    _text(pdf, 8.5, MUTED)
    pdf.cell(62, 5, WORDS[pdf.lang]["signature"], align="C")


def _filled(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in snapshot["fields"] if f["filled"]]


def acknowledgement(snapshot: dict[str, Any], submitted_at: datetime, lang: Lang = "hi") -> bytes:
    pdf = _page(lang)
    words = WORDS[lang]
    _banner(pdf, words["receipt"], words["submitted"])
    _scheme(pdf, snapshot)
    _facts(
        pdf,
        [
            (words["reference"], str(snapshot["reference"])),
            (words["date"], f"{submitted_at:%d-%m-%Y}"),
        ],
    )
    _heading(pdf, words["sent"])
    _table(pdf, _filled(snapshot))
    return bytes(pdf.output())


def certificate(snapshot: dict[str, Any], issued_at: datetime, lang: Lang = "hi") -> bytes:
    pdf = _page(lang)
    words = WORDS[lang]
    _banner(pdf, words["certificate"], words["approved"])
    _scheme(pdf, snapshot)
    _facts(
        pdf,
        [
            (words["reference"], str(snapshot["reference"])),
            (words["issued"], f"{issued_at:%d-%m-%Y}"),
        ],
    )
    _heading(pdf, words["details"])
    _table(pdf, _filled(snapshot))
    return bytes(pdf.output())


def printable(
    snapshot: dict[str, Any],
    documents: list[tuple[str, str, bool, str, str]],
    reason: tuple[str, str],
    printed_on: datetime,
    lang: Lang = "hi",
) -> bytes:
    pdf = _page(lang)
    words = WORDS[lang]
    pick = 0 if lang == "hi" else 1
    _banner(pdf, words["printable"], words["office"])
    _scheme(pdf, snapshot)
    _facts(pdf, [(words["date"], f"{printed_on:%d-%m-%Y}"), (words["why"], reason[pick])])
    _heading(pdf, words["filled"])
    _table(pdf, _filled(snapshot))
    _heading(pdf, words["missing"])
    missing = [f for f in snapshot["fields"] if not f["filled"] and not f["at_portal"]]
    if missing:
        _checklist(pdf, [(True, f[f"label_{lang}"], "") for f in missing])
    else:
        _checklist(pdf, [(False, words["nothing"], "")])
    _heading(pdf, words["bring"])
    _checklist(
        pdf,
        [
            (
                required,
                (label_hi, label_en)[pick],
                f"{words['where']}: {(where_hi, where_en)[pick]}" if where_hi else "",
            )
            for label_hi, label_en, required, where_hi, where_en in documents
        ],
    )
    _signature(pdf)
    return bytes(pdf.output())


def grievance(
    letter_hi: str, letter_en: str, reference: str, drafted_on: datetime, lang: Lang = "hi"
) -> bytes:
    pdf = _page(lang)
    words = WORDS[lang]
    _banner(pdf, words["letter"], words["draft"])
    _facts(pdf, [(words["reference"], reference), (words["date"], f"{drafted_on:%d-%m-%Y}")])
    _text(pdf, 11.5)
    pdf.multi_cell(0, 6.8, letter_hi if lang == "hi" else letter_en, new_x="LMARGIN", new_y="NEXT")
    _signature(pdf)
    return bytes(pdf.output())
