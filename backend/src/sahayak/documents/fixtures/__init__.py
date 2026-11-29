import json
from pathlib import Path

from sahayak.documents.records import DocRecord, DocType

FILE = Path(__file__).with_name("demo.json")


def demo_records() -> list[DocRecord]:
    return [DocRecord.model_validate(r) for r in json.loads(FILE.read_text())["records"]]


def demo_record(doc: DocType) -> DocRecord | None:
    return next((r for r in demo_records() if r.doc == doc), None)
