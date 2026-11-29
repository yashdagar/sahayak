import re
from typing import Protocol

from sahayak.documents.classify import classify
from sahayak.documents.records import DocRecord, DocType, Source

IFSC = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
INCOME = re.compile(r"(?:income|आय)\D{0,40}?(\d[\d,]{3,9})", re.IGNORECASE)
NAME = re.compile(r"(?:name|नाम)\s*[:\-]?\s*([^\n\d:]{2,60})", re.IGNORECASE)
ACCOUNT = re.compile(r"(?:account|a/c|खाता)\D{0,30}?(\d{9,18})", re.IGNORECASE)


class TextReader(Protocol):
    async def read(self, image: bytes) -> str: ...


def parse_text(text: str, doc: DocType | None = None) -> DocRecord:
    found = doc or classify(text)
    name = NAME.search(text)
    income = INCOME.search(text)
    ifsc = IFSC.search(text)
    account = ACCOUNT.search(text)
    return DocRecord(
        doc=found,
        source=Source.ocr,
        name=name.group(1).strip() if name else None,
        annual_income=int(income.group(1).replace(",", "")) if income else None,
        ifsc=ifsc.group(0) if ifsc else None,
        last4=account.group(1)[-4:] if account else None,
    )
