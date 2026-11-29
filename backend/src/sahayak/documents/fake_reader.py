from collections.abc import Mapping

from sahayak.documents.fixtures import demo_record
from sahayak.documents.records import DocRecord, DocType, Source

WRONG_MARKERS = ("wrong", "mismatch", "galat")


def read_demo(doc: DocType, filename: str, known: Mapping[str, object]) -> DocRecord:
    """Stands in for OCR in the demo: any file is accepted and read as the person's own document.

    A file whose name says wrong, mismatch or galat is read with a different name and income so
    the mismatch path can be shown."""
    base = demo_record(doc) or DocRecord(doc=doc, source=Source.demo)
    name = known.get("full_name_en") or known.get("full_name_hi")
    update: dict[str, object] = {"source": Source.demo}
    if isinstance(name, str):
        update["name"] = name
    income = known.get("annual_income")
    if doc == DocType.income_certificate and isinstance(income, int):
        update["annual_income"] = income
    if any(marker in filename.lower() for marker in WRONG_MARKERS):
        update["name"] = "Sunita Yadav"
        if doc == DocType.income_certificate:
            update["annual_income"] = (income if isinstance(income, int) else 36_000) + 90_000
    return base.model_copy(update=update)
