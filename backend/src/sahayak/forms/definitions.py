from dataclasses import dataclass
from typing import Literal

from sahayak.forms.catalog.schema import (
    FieldType,
    FormDefinition,
    Owner,
    Storage,
    load_catalog,
)

Kind = Literal["text", "number", "choice", "date", "phone", "account", "ifsc", "boolean"]
KINDS: dict[FieldType, Kind] = {
    FieldType.number: "number",
    FieldType.choice: "choice",
    FieldType.date: "date",
    FieldType.boolean: "boolean",
    FieldType.phone: "phone",
    FieldType.account: "account",
    FieldType.ifsc: "ifsc",
}


@dataclass(frozen=True)
class FormField:
    id: str
    label_en: str
    label_hi: str
    kind: Kind
    section: str
    choices: tuple[str, ...] = ()
    sensitive: bool = False
    at_portal: bool = False
    required: bool = True
    min: float | None = None
    max: float | None = None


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

    @property
    def required(self) -> tuple[FormField, ...]:
        return tuple(f for f in self.to_fill if f.required)


def from_catalog(form: FormDefinition) -> FormSpec:
    """A person's form read from the catalog JSON: its sections and fields, in order."""
    catalog = load_catalog().fields
    fields = []
    for section in form.sections:
        for entry in section.fields:
            spec = catalog[entry.key]
            fields.append(
                FormField(
                    id=spec.key,
                    label_en=spec.label_en,
                    label_hi=spec.label_hi,
                    kind=KINDS.get(spec.type, "text"),
                    section=section.id,
                    choices=tuple(c.value for c in spec.choices),
                    sensitive=spec.storage == Storage.encrypted,
                    at_portal=spec.storage == Storage.never_stored,
                    required=entry.required,
                    min=spec.min,
                    max=spec.max,
                )
            )
    return FormSpec(
        scheme_id=form.scheme_id,
        title_en=form.title_en,
        title_hi=form.title_hi,
        portal_url=form.portal_url,
        fields=tuple(fields),
    )


NAME = FormField("applicant_name", "Applicant's name", "आवेदक का नाम", "text", "applicant")
GENDER = FormField(
    "gender", "Gender", "लिंग", "choice", "applicant", choices=("female", "male", "other")
)
CATEGORY = FormField(
    "category", "Category", "वर्ग", "choice", "applicant", choices=("general", "obc", "sc", "st")
)
FATHER = FormField("father_name", "Father's name", "पिता का नाम", "text", "family")
DISTRICT = FormField("district", "District", "ज़िला", "text", "address")
TEHSIL = FormField("tehsil", "Tehsil", "तहसील", "text", "address")
VILLAGE = FormField("village", "Village or ward", "गाँव या वार्ड", "text", "address")
BANK = FormField("bank_name", "Bank name", "बैंक का नाम", "text", "bank")
ACCOUNT = FormField(
    "account_number", "Bank account number", "बैंक खाता संख्या", "account", "bank", sensitive=True
)
IFSC = FormField("ifsc", "IFSC code", "IFSC कोड", "ifsc", "bank")
MOBILE = FormField("mobile", "Mobile number", "मोबाइल नंबर", "phone", "contact", sensitive=True)
AADHAAR = FormField(
    "aadhaar", "Aadhaar number", "आधार नंबर", "text", "applicant", sensitive=True, at_portal=True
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
        FormField("land_area", "Land area in hectares", "ज़मीन (हेक्टेयर में)", "number", "land", min=0),
        BANK,
        ACCOUNT,
        IFSC,
        MOBILE,
        AADHAAR,
    ),
)

FORMS: dict[str, FormSpec] = {
    **{
        f.scheme_id: from_catalog(f)
        for f in load_catalog().forms.values()
        if f.applies_to == Owner.person
    },
    PM_KISAN_FORM.scheme_id: PM_KISAN_FORM,
}
