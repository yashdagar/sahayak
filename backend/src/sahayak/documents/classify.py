import re

from sahayak.documents.records import DocType

HINTS: dict[DocType, tuple[str, ...]] = {
    DocType.aadhaar: ("aadhaar", "आधार", "uidai", "unique identification"),
    DocType.bank_passbook: ("passbook", "पासबुक", "ifsc", "account no", "खाता संख्या", "branch"),
    DocType.income_certificate: (
        "income certificate",
        "आय प्रमाण",
        "आय प्रमाणपत्र",
        "annual income",
        "वार्षिक आय",
    ),
    DocType.ration_card: ("ration card", "राशन कार्ड", "antyodaya", "अंत्योदय", "पात्र गृहस्थी"),
    DocType.age_certificate: (
        "age certificate",
        "date of birth",
        "जन्म प्रमाण",
        "आयु प्रमाण",
        "birth certificate",
    ),
    DocType.affidavit: ("affidavit", "शपथ पत्र", "शपथपत्र"),
    DocType.death_certificate: ("death certificate", "मृत्यु प्रमाण", "मृत्यु प्रमाणपत्र"),
}


def classify(text: str) -> DocType:
    lowered = re.sub(r"\s+", " ", text.lower())
    scores = {doc: sum(lowered.count(hint) for hint in hints) for doc, hints in HINTS.items()}
    best = max(scores, key=lambda d: scores[d])
    return best if scores[best] > 0 else DocType.unknown
