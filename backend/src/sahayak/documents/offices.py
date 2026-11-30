from pydantic import BaseModel


class Office(BaseModel):
    key: str
    en: str
    hi: str


OFFICES: dict[str, Office] = {
    "aadhaar": Office(key="aadhaar", en="Aadhaar seva kendra", hi="आधार सेवा केंद्र"),
    "bank_passbook": Office(key="bank_passbook", en="your bank branch", hi="आपकी बैंक शाखा"),
    "income_certificate": Office(
        key="income_certificate", en="the tehsil office", hi="तहसील कार्यालय"
    ),
    "ration_card": Office(
        key="ration_card", en="the block supply office", hi="ब्लॉक का आपूर्ति कार्यालय"
    ),
    "death_certificate": Office(
        key="death_certificate", en="the gram panchayat or nagar nigam", hi="ग्राम पंचायत या नगर निगम"
    ),
    "age_certificate": Office(
        key="age_certificate",
        en="your school or the medical officer",
        hi="आपका स्कूल या चिकित्सा अधिकारी",
    ),
    "affidavit": Office(
        key="affidavit", en="a notary or the tehsil office", hi="नोटरी या तहसील कार्यालय"
    ),
    "land_record": Office(key="land_record", en="the lekhpal", hi="लेखपाल"),
}


def office_for(doc: str) -> Office | None:
    return OFFICES.get(doc)
