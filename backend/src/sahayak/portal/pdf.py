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
        "missing": "अभी बाकी",
        "bring": "साथ ले जाने के कागज़",
        "where": "कहाँ मिलेगा",
        "receipt": "आवेदन की रसीद",
        "certificate": "प्रमाण पत्र",
        "printable": "छपने वाला फ़ॉर्म",
        "letter": "शिकायत का पत्र",
        "submitted": "भेजा गया",
        "approved": "स्वीकृत",
        "office": "दफ़्तर ले जाएँ",
        "draft": "मसौदा",
        "signature": "आवेदक के हस्ताक्षर",
        "tagline": "सरकारी योजनाओं के लिए आवाज़ से मदद",
        "status": "स्थिति",
        "declaration": "घोषणा",
        "decl_receipt": "यह रसीद बताती है कि आपका आवेदन भेजा जा चुका है। आगे की जानकारी के लिए इसे संभालकर रखें।",
        "decl_form": "मैं घोषणा करता/करती हूँ कि ऊपर दी गई जानकारी मेरी जानकारी में सही है।",
        "decl_cert": "यह प्रमाण पत्र ऊपर दिए गए संदर्भ संख्या के आवेदन के लिए जारी किया गया है।",
        "officeuse": "केवल कार्यालय के उपयोग के लिए",
        "received": "प्राप्त करने की तारीख",
        "checked": "जाँच करने वाला",
        "remarks": "टिप्पणी",
        "s_applicant": "आवेदक का विवरण",
        "s_family": "परिवार का विवरण",
        "s_address": "पता",
        "s_bank": "बैंक विवरण",
        "s_land": "ज़मीन का विवरण",
        "s_contact": "संपर्क",
        "s_other": "अन्य जानकारी",
    },
    "en": {
        "notice": "Demo document. This is a simulation, not issued by any government office.",
        "reference": "Reference number",
        "date": "Date",
        "issued": "Issued on",
        "why": "Reason",
        "page": "Page",
        "missing": "Still missing",
        "bring": "Papers to bring",
        "where": "Where to get it",
        "receipt": "Application receipt",
        "certificate": "Certificate",
        "printable": "Printable form",
        "letter": "Complaint letter",
        "submitted": "SUBMITTED",
        "approved": "APPROVED",
        "office": "TAKE TO OFFICE",
        "draft": "DRAFT",
        "signature": "Applicant signature",
        "tagline": "Voice help for government schemes",
        "status": "Status",
        "declaration": "Declaration",
        "decl_receipt": "This receipt confirms that your application has been sent. Keep it for follow up.",
        "decl_form": "I declare that the information given above is true to the best of my knowledge.",
        "decl_cert": "This certificate is issued for the application with the reference number above.",
        "officeuse": "For office use only",
        "received": "Date received",
        "checked": "Checked by",
        "remarks": "Remarks",
        "s_applicant": "Applicant details",
        "s_family": "Family details",
        "s_address": "Address",
        "s_bank": "Bank details",
        "s_land": "Land details",
        "s_contact": "Contact",
        "s_other": "Other details",
    },
}

INK = (22, 22, 26)
MUTED = (94, 93, 99)
RULE = (150, 148, 142)
BAR = (236, 235, 231)
MARGIN = 16
FRAME = 8
BOX = 12.5


class Sheet(FPDF):
    lang: Lang = "en"

    def header(self) -> None:
        self.set_draw_color(*INK)
        self.set_line_width(0.5)
        self.rect(FRAME, FRAME, self.w - 2 * FRAME, self.h - 2 * FRAME)
        self.set_y(MARGIN)

    def footer(self) -> None:
        words = WORDS[self.lang]
        self.set_y(-21)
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
    pdf.set_auto_page_break(auto=True, margin=26)
    pdf.add_page()
    return pdf


def _text(pdf: FPDF, size: float, color: tuple[int, int, int] = INK, *, bold: bool = False) -> None:
    pdf.set_font("body", "B" if bold else "", size=size)
    pdf.set_text_color(*color)


def _width(pdf: FPDF) -> float:
    return pdf.w - 2 * MARGIN


def _fit(pdf: FPDF, text: str, width: float, size: float, *, bold: bool = True) -> str:
    _text(pdf, size, INK, bold=bold)
    while size > 7.5 and pdf.get_string_width(text) > width:
        size -= 0.5
        _text(pdf, size, INK, bold=bold)
    if pdf.get_string_width(text) <= width:
        return text
    while text and pdf.get_string_width(text + "...") > width:
        text = text[:-1]
    return text + "..."


def _cell(pdf: FPDF, left: float, top: float, width: float, label: str, value: str) -> None:
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.25)
    pdf.rect(left, top, width, BOX)
    pdf.set_xy(left + 2.5, top + 1.2)
    _text(pdf, 7.5, MUTED)
    pdf.cell(width - 5, 4, label)
    shown = _fit(pdf, value, width - 5, 10.5)
    pdf.set_xy(left + 2.5, top + 5.6)
    pdf.cell(width - 5, 6, shown)


def _grid(pdf: FPDF, cells: list[tuple[str, str]], columns: int = 2) -> None:
    width = _width(pdf)
    cell = width / columns
    for start in range(0, len(cells), columns):
        row = cells[start : start + columns]
        if pdf.get_y() > pdf.h - 26 - BOX:
            pdf.add_page()
        top = pdf.get_y()
        for index in range(columns):
            label, value = row[index] if index < len(row) else ("", "")
            _cell(pdf, MARGIN + cell * index, top, cell, label, value)
        pdf.set_y(top + BOX)


def _bar(pdf: FPDF, text: str) -> None:
    if pdf.get_y() > pdf.h - 26 - BOX * 2 - 8:
        pdf.add_page()
    pdf.ln(5)
    top = pdf.get_y()
    pdf.set_fill_color(*BAR)
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.25)
    pdf.rect(MARGIN, top, _width(pdf), 7.5, style="DF")
    pdf.set_xy(MARGIN + 2.5, top + 0.8)
    _text(pdf, 9.5, INK, bold=True)
    pdf.cell(_width(pdf) - 5, 6, text.upper() if pdf.lang == "en" else text)
    pdf.set_y(top + 7.5)


def _title(pdf: FPDF, title: str, tag: str, scheme: str | None) -> None:
    width = _width(pdf)
    top = pdf.get_y()
    _text(pdf, 12, INK, bold=True)
    pdf.cell(width / 2, 6, "SAHAYAK")
    _text(pdf, 7.5, MUTED)
    pdf.set_xy(MARGIN, top + 6)
    pdf.cell(width / 2, 4, WORDS[pdf.lang]["tagline"])
    _text(pdf, 8.5, INK, bold=True)
    chip = pdf.get_string_width(tag) + 9
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.4)
    pdf.rect(MARGIN + width - chip, top, chip, 8)
    pdf.set_xy(MARGIN + width - chip, top + 1.2)
    pdf.cell(chip, 5.5, tag, align="C")
    pdf.set_y(top + 15)
    _text(pdf, 17, INK, bold=True)
    pdf.cell(width, 9, title, align="C", new_x="LMARGIN", new_y="NEXT")
    if scheme:
        _text(pdf, 10.5, MUTED)
        pdf.cell(width, 6, scheme, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_line_width(0.4)
    pdf.set_draw_color(*INK)
    pdf.line(MARGIN, pdf.get_y(), MARGIN + width, pdf.get_y())
    pdf.ln(1)


def _sections(pdf: FPDF, fields: list[dict[str, Any]]) -> None:
    words = WORDS[pdf.lang]
    order: list[str] = []
    for field in fields:
        if field["section"] not in order:
            order.append(field["section"])
    for number, section in enumerate(order, 1):
        _bar(pdf, f"{number}. {words.get('s_' + section, words['s_other'])}")
        _grid(
            pdf,
            [(f[f"label_{pdf.lang}"], str(f["value"])) for f in fields if f["section"] == section],
        )


def _checklist(pdf: FPDF, items: list[tuple[bool, str, str]]) -> None:
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.25)
    for boxed, text, hint in items:
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()
        top = pdf.get_y()
        height = 11 if hint else 8
        pdf.rect(MARGIN, top, _width(pdf), height)
        if boxed:
            pdf.rect(MARGIN + 2.5, top + height / 2 - 2, 4, 4)
        pdf.set_xy(MARGIN + 10, top + 0.8)
        _text(pdf, 10, INK)
        pdf.cell(_width(pdf) - 12, 6, text)
        if hint:
            pdf.set_xy(MARGIN + 10, top + 6)
            _text(pdf, 8, MUTED)
            pdf.cell(_width(pdf) - 12, 4, hint)
        pdf.set_y(top + height)


def _signature(pdf: FPDF, *, both: bool) -> None:
    words = WORDS[pdf.lang]
    top = pdf.get_y()
    half = _width(pdf) / 2
    labels = [words["signature"], words["date"]] if both else [words["signature"]]
    start = MARGIN if both else MARGIN + half
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.25)
    for index, label in enumerate(labels):
        pdf.rect(start + half * index, top, half, 20)
        pdf.set_xy(start + half * index + 2.5, top + 14.5)
        _text(pdf, 7.5, MUTED)
        pdf.cell(half - 5, 4, label)
    pdf.set_y(top + 20)


def _closing(pdf: FPDF, declaration: str, *, office: bool, sign: bool) -> None:
    words = WORDS[pdf.lang]
    if pdf.get_y() > pdf.h - 90:
        pdf.add_page()
    _bar(pdf, words["declaration"])
    top = pdf.get_y()
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.25)
    pdf.rect(MARGIN, top, _width(pdf), 14)
    pdf.set_xy(MARGIN + 3, top + 2)
    _text(pdf, 9.5, INK)
    pdf.multi_cell(_width(pdf) - 6, 5, declaration, new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(top + 14)
    if sign:
        _signature(pdf, both=True)
    if office:
        _bar(pdf, words["officeuse"])
        _grid(
            pdf,
            [(words["received"], ""), (words["checked"], ""), (words["remarks"], "")],
            columns=3,
        )


def _filled(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in snapshot["fields"] if f["filled"]]


def _summary(pdf: FPDF, cells: list[tuple[str, str]]) -> None:
    pdf.ln(3)
    _grid(pdf, cells, columns=len(cells))


def acknowledgement(snapshot: dict[str, Any], submitted_at: datetime, lang: Lang = "hi") -> bytes:
    pdf = _page(lang)
    words = WORDS[lang]
    _title(pdf, words["receipt"], words["submitted"], snapshot[f"title_{lang}"])
    _summary(
        pdf,
        [
            (words["reference"], str(snapshot["reference"])),
            (words["date"], f"{submitted_at:%d-%m-%Y}"),
            (words["status"], words["submitted"].title()),
        ],
    )
    _sections(pdf, _filled(snapshot))
    _closing(pdf, words["decl_receipt"], office=False, sign=False)
    return bytes(pdf.output())


def certificate(snapshot: dict[str, Any], issued_at: datetime, lang: Lang = "hi") -> bytes:
    pdf = _page(lang)
    words = WORDS[lang]
    _title(pdf, words["certificate"], words["approved"], snapshot[f"title_{lang}"])
    _summary(
        pdf,
        [
            (words["reference"], str(snapshot["reference"])),
            (words["issued"], f"{issued_at:%d-%m-%Y}"),
            (words["status"], words["approved"].title()),
        ],
    )
    _sections(pdf, _filled(snapshot))
    _closing(pdf, words["decl_cert"], office=False, sign=False)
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
    _title(pdf, words["printable"], words["office"], snapshot[f"title_{lang}"])
    _summary(pdf, [(words["date"], f"{printed_on:%d-%m-%Y}"), (words["why"], reason[pick])])
    _sections(pdf, _filled(snapshot))
    missing = [f for f in snapshot["fields"] if not f["filled"] and not f["at_portal"]]
    if missing:
        _bar(pdf, words["missing"])
        _checklist(pdf, [(True, f[f"label_{lang}"], "") for f in missing])
    _bar(pdf, words["bring"])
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
    _closing(pdf, words["decl_form"], office=True, sign=True)
    return bytes(pdf.output())


def grievance(
    letter_hi: str, letter_en: str, reference: str, drafted_on: datetime, lang: Lang = "hi"
) -> bytes:
    pdf = _page(lang)
    words = WORDS[lang]
    _title(pdf, words["letter"], words["draft"], None)
    _summary(pdf, [(words["reference"], reference), (words["date"], f"{drafted_on:%d-%m-%Y}")])
    pdf.ln(6)
    _text(pdf, 11)
    pdf.multi_cell(0, 6.6, letter_hi if lang == "hi" else letter_en, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    if pdf.get_y() > pdf.h - 50:
        pdf.add_page()
    _signature(pdf, both=False)
    return bytes(pdf.output())
