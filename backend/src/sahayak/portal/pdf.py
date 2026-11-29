from datetime import datetime
from pathlib import Path
from typing import Any

from fpdf import FPDF

FONT = Path(__file__).with_name("fonts") / "GotuDevanagari-Regular.ttf"
NOTICE_EN = "Demo document. This is a simulation, not issued by any government office."
NOTICE_HI = "डेमो दस्तावेज़। यह एक नकल है, किसी सरकारी कार्यालय ने जारी नहीं किया।"


def _page() -> FPDF:
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("deva", "", str(FONT))
    pdf.set_text_shaping(True)
    pdf.set_auto_page_break(auto=True, margin=15)
    return pdf


def _line(pdf: FPDF, text: str, size: int = 12, gap: float = 7) -> None:
    pdf.set_font("deva", size=size)
    pdf.multi_cell(0, gap, text, new_x="LMARGIN", new_y="NEXT")


def acknowledgement(snapshot: dict[str, Any], submitted_at: datetime) -> bytes:
    pdf = _page()
    _line(pdf, "आवेदन की रसीद / Application receipt", 18, 10)
    _line(pdf, NOTICE_HI, 10)
    _line(pdf, NOTICE_EN, 10, 6)
    pdf.ln(4)
    _line(pdf, f"{snapshot['title_hi']}")
    _line(pdf, f"{snapshot['title_en']}")
    _line(pdf, f"संदर्भ संख्या / Reference: {snapshot['reference']}", 14, 9)
    _line(pdf, f"तारीख / Date: {submitted_at:%d-%m-%Y}")
    pdf.ln(3)
    _line(pdf, "भेजी गई जानकारी / What was sent", 13, 9)
    for field in snapshot["fields"]:
        if field["filled"]:
            _line(pdf, f"{field['label_hi']} / {field['label_en']}: {field['value']}", 11, 6)
    return bytes(pdf.output())


def certificate(snapshot: dict[str, Any], issued_at: datetime) -> bytes:
    pdf = _page()
    _line(pdf, "प्रमाण पत्र / Certificate", 20, 12)
    _line(pdf, NOTICE_HI, 10)
    _line(pdf, NOTICE_EN, 10, 6)
    pdf.ln(6)
    _line(pdf, f"{snapshot['title_hi']}", 13, 9)
    _line(pdf, f"{snapshot['title_en']}", 13, 9)
    _line(pdf, f"संदर्भ संख्या / Reference: {snapshot['reference']}", 12, 8)
    _line(pdf, f"जारी होने की तारीख / Issued on: {issued_at:%d-%m-%Y}", 12, 8)
    pdf.ln(3)
    for field in snapshot["fields"]:
        if field["filled"]:
            _line(pdf, f"{field['label_hi']} / {field['label_en']}: {field['value']}", 11, 6)
    return bytes(pdf.output())
