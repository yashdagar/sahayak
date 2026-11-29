from dataclasses import dataclass
from typing import Literal

Kind = Literal["text", "number", "choice", "date", "phone", "account", "ifsc"]
Section = Literal["applicant", "family", "address", "bank", "land", "contact"]


@dataclass(frozen=True)
class FormField:
    id: str
    label_en: str
    label_hi: str
    kind: Kind
    section: Section
    from_profile: str | None = None
    choices: tuple[str, ...] = ()
    sensitive: bool = False
    at_portal: bool = False


@dataclass(frozen=True)
class FormSpec:
    scheme_id: str
    title_en: str
    title_hi: str
    portal_url: str
    fields: tuple[FormField, ...]

    def field(self, field_id: str) -> FormField | None:
        return next((f for f in self.fields if f.id == field_id), None)

    @property
    def to_fill(self) -> tuple[FormField, ...]:
        return tuple(f for f in self.fields if not f.at_portal)


NAME = FormField("applicant_name", "Applicant's name", "आवेदक का नाम", "text", "applicant")
GENDER = FormField(
    "gender",
    "Gender",
    "लिंग",
    "choice",
    "applicant",
    from_profile="gender",
    choices=("female", "male", "other"),
)
AGE = FormField("age", "Age", "उम्र", "number", "applicant", from_profile="age")
CATEGORY = FormField(
    "category", "Category", "वर्ग", "choice", "applicant", choices=("general", "obc", "sc", "st")
)
FATHER = FormField("father_name", "Father's name", "पिता का नाम", "text", "family")
AREA = FormField(
    "area",
    "Village or town",
    "गाँव या शहर",
    "choice",
    "address",
    from_profile="area",
    choices=("rural", "urban"),
)
DISTRICT = FormField("district", "District", "ज़िला", "text", "address")
TEHSIL = FormField("tehsil", "Tehsil", "तहसील", "text", "address")
VILLAGE = FormField("village", "Village or ward", "गाँव या वार्ड", "text", "address")
INCOME = FormField(
    "annual_income",
    "Family income per year",
    "परिवार की सालाना आय",
    "number",
    "applicant",
    from_profile="annual_income",
)
BANK = FormField("bank_name", "Bank name", "बैंक का नाम", "text", "bank")
ACCOUNT = FormField(
    "account_number", "Bank account number", "बैंक खाता संख्या", "account", "bank", sensitive=True
)
IFSC = FormField("ifsc", "IFSC code", "IFSC कोड", "ifsc", "bank")
MOBILE = FormField("mobile", "Mobile number", "मोबाइल नंबर", "phone", "contact", sensitive=True)
AADHAAR = FormField(
    "aadhaar", "Aadhaar number", "आधार नंबर", "text", "applicant", sensitive=True, at_portal=True
)

WIDOW_PENSION_FORM = FormSpec(
    scheme_id="up_widow_pension",
    title_en="UP Widow Pension application",
    title_hi="विधवा पेंशन आवेदन (उत्तर प्रदेश)",
    portal_url="https://sspy-up.gov.in",
    fields=(
        NAME,
        GENDER,
        AGE,
        CATEGORY,
        FormField("husband_name", "Late husband's name", "स्वर्गीय पति का नाम", "text", "family"),
        FormField(
            "husband_death_date",
            "Date of husband's death",
            "पति की मृत्यु की तारीख",
            "date",
            "family",
        ),
        AREA,
        DISTRICT,
        TEHSIL,
        VILLAGE,
        INCOME,
        BANK,
        ACCOUNT,
        IFSC,
        MOBILE,
        AADHAAR,
    ),
)

OLD_AGE_PENSION_FORM = FormSpec(
    scheme_id="up_old_age_pension",
    title_en="UP Old Age Pension application",
    title_hi="वृद्धावस्था पेंशन आवेदन (उत्तर प्रदेश)",
    portal_url="https://sspy-up.gov.in",
    fields=(
        NAME,
        GENDER,
        AGE,
        CATEGORY,
        FATHER,
        AREA,
        DISTRICT,
        TEHSIL,
        VILLAGE,
        INCOME,
        BANK,
        ACCOUNT,
        IFSC,
        MOBILE,
        AADHAAR,
    ),
)

INCOME_CERTIFICATE_FORM = FormSpec(
    scheme_id="up_income_certificate",
    title_en="Income certificate application (e-District, Uttar Pradesh)",
    title_hi="आय प्रमाण पत्र आवेदन (ई-डिस्ट्रिक्ट, उत्तर प्रदेश)",
    portal_url="https://edistrict.up.gov.in",
    fields=(
        NAME,
        FATHER,
        GENDER,
        VILLAGE,
        TEHSIL,
        DISTRICT,
        INCOME,
        FormField(
            "certificate_purpose",
            "Purpose of the certificate",
            "प्रमाण पत्र किस काम के लिए",
            "text",
            "applicant",
        ),
        MOBILE,
        AADHAAR,
    ),
)

PM_KISAN_FORM = FormSpec(
    scheme_id="pm_kisan",
    title_en="PM-KISAN farmer registration",
    title_hi="पीएम किसान पंजीकरण",
    portal_url="https://pmkisan.gov.in",
    fields=(
        NAME,
        GENDER,
        CATEGORY,
        FATHER,
        FormField(
            "farmer_type",
            "Farmer type",
            "किसान का प्रकार",
            "choice",
            "land",
            choices=("small", "other"),
        ),
        DISTRICT,
        TEHSIL,
        VILLAGE,
        FormField("khasra_number", "Khasra or khata number", "खसरा / खाता संख्या", "text", "land"),
        FormField("land_area", "Land area in hectares", "ज़मीन (हेक्टेयर में)", "number", "land"),
        BANK,
        ACCOUNT,
        IFSC,
        MOBILE,
        AADHAAR,
    ),
)

FORMS: dict[str, FormSpec] = {
    f.scheme_id: f
    for f in (WIDOW_PENSION_FORM, OLD_AGE_PENSION_FORM, INCOME_CERTIFICATE_FORM, PM_KISAN_FORM)
}
