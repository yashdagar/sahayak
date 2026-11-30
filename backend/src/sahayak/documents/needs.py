from pydantic import BaseModel

from sahayak.documents.records import DocType
from sahayak.schemes.sync import load_schemes

KINDS: dict[str, DocType] = {
    "aadhaar_copy": DocType.aadhaar,
    "bank_passbook_first_page": DocType.bank_passbook,
    "income_certificate": DocType.income_certificate,
    "husband_death_certificate": DocType.death_certificate,
    "ration_card_copy": DocType.ration_card,
    "applicant_photo": DocType.photo,
    "head_photo": DocType.photo,
    "family_photo": DocType.photo,
    "age_certificate": DocType.age_certificate,
    "no_other_pension_affidavit": DocType.affidavit,
    "pension_pay_slip": DocType.other,
}
OUTLINES = {
    DocType.aadhaar: "card",
    DocType.photo: "face",
}
KEYPAD = frozenset({"member_aadhaar_numbers"})


class DocNeed(BaseModel):
    key: str
    kind: DocType
    label_hi: str
    label_en: str
    outline: str


def needs_for(scheme_id: str) -> list[DocNeed]:
    entry = next((e for e in load_schemes() if e.id == scheme_id), None)
    if entry is None:
        return []
    return [
        DocNeed(
            key=d.key,
            kind=KINDS.get(d.key, DocType.other),
            label_hi=d.label_hi,
            label_en=d.label_en,
            outline=OUTLINES.get(KINDS.get(d.key, DocType.other), "page"),
        )
        for d in entry.documents
        if d.required and not d.made_by_sahayak and d.key not in KEYPAD
    ]


def need_of(scheme_id: str, key: str) -> DocNeed | None:
    return next((n for n in needs_for(scheme_id) if n.key == key), None)
