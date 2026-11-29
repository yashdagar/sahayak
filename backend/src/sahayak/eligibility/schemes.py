from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal

from sahayak.core.config import get_settings

Field = Literal[
    "age",
    "gender",
    "marital_status",
    "area",
    "annual_income",
    "owns_cultivable_land",
    "other_pension",
    "income_tax_payer",
    "government_employee",
]
Op = Literal["eq", "gte", "lte", "is_true", "is_false"]


class Area(StrEnum):
    rural = "rural"
    urban = "urban"


@dataclass(frozen=True)
class Condition:
    field: Field
    op: Op
    value: object = None
    reason_hi: str = ""
    reason_en: str = ""
    only_if_area: Area | None = None


@dataclass(frozen=True)
class Scheme:
    id: str
    name_en: str
    name_hi: str
    source_url: str
    conditions: tuple[Condition, ...]
    exclusive_group: str | None = None
    benefit_en: str = ""
    benefit_hi: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)


PROOF_DOCUMENTS: dict[str, tuple[str, str]] = {
    "age": ("Aadhaar card or birth certificate", "आधार कार्ड या जन्म प्रमाण पत्र"),
    "gender": ("Aadhaar card", "आधार कार्ड"),
    "marital_status": ("husband's death certificate", "पति का मृत्यु प्रमाण पत्र"),
    "area": ("address proof such as the ration card", "पते का प्रमाण, जैसे राशन कार्ड"),
    "annual_income": ("income certificate from the tehsil", "तहसील से आय प्रमाण पत्र"),
    "owns_cultivable_land": ("land record (khatauni)", "ज़मीन का खाता (खतौनी)"),
    "other_pension": (
        "a declaration that you get no other pension",
        "कोई और पेंशन न मिलने का घोषणा पत्र",
    ),
    "income_tax_payer": ("a declaration about income tax", "इनकम टैक्स के बारे में घोषणा पत्र"),
    "government_employee": (
        "a declaration about government jobs",
        "सरकारी नौकरी के बारे में घोषणा पत्र",
    ),
}


def age_ceiling(age_max: int | None) -> tuple[Condition, ...]:
    if age_max is None:
        return ()
    return (
        Condition(
            "age",
            "lte",
            age_max,
            reason_hi=f"उम्र {age_max} साल से ज़्यादा नहीं होनी चाहिए",
            reason_en=f"You must be at most {age_max}",
        ),
    )


def widow_pension(age_max: int | None = None) -> Scheme:
    return Scheme(
        id="up_widow_pension",
        name_en="UP Widow Pension",
        name_hi="विधवा पेंशन (उत्तर प्रदेश)",
        source_url="https://www.myscheme.gov.in/schemes/wpup",
        exclusive_group="up_state_pension",
        benefit_en="Monthly pension paid to the bank account",
        benefit_hi="हर महीने पेंशन, सीधे बैंक खाते में",
        conditions=(
            *age_ceiling(age_max),
            Condition(
                "gender",
                "eq",
                "female",
                reason_hi="यह पेंशन महिलाओं के लिए है",
                reason_en="This pension is for women",
            ),
            Condition(
                "marital_status",
                "eq",
                "widow",
                reason_hi="यह पेंशन उन महिलाओं के लिए है जिनके पति नहीं रहे",
                reason_en="This pension is for women whose husband has died",
            ),
            Condition(
                "age",
                "gte",
                18,
                reason_hi="उम्र कम से कम 18 साल होनी चाहिए",
                reason_en="You must be at least 18",
            ),
            Condition(
                "annual_income",
                "lte",
                200_000,
                reason_hi="परिवार की सालाना आय 2 लाख रुपये से ज़्यादा नहीं होनी चाहिए",
                reason_en="Family income must be at most Rs 2,00,000 a year",
            ),
            Condition(
                "other_pension",
                "is_false",
                reason_hi="कोई दूसरी सरकारी पेंशन नहीं मिलनी चाहिए",
                reason_en="You must not get another government pension",
            ),
        ),
    )


OLD_AGE_PENSION = Scheme(
    id="up_old_age_pension",
    name_en="UP Old Age Pension",
    name_hi="वृद्धावस्था पेंशन (उत्तर प्रदेश)",
    source_url="https://www.myscheme.gov.in/schemes/upoaps",
    exclusive_group="up_state_pension",
    benefit_en="Rs 1,000 a month paid to the bank account",
    benefit_hi="हर महीने 1,000 रुपये, सीधे बैंक खाते में",
    conditions=(
        Condition(
            "age",
            "gte",
            60,
            reason_hi="उम्र कम से कम 60 साल होनी चाहिए",
            reason_en="You must be at least 60",
        ),
        Condition(
            "annual_income",
            "lte",
            46_080,
            only_if_area=Area.rural,
            reason_hi="गाँव में सालाना आय 46,080 रुपये से ज़्यादा नहीं होनी चाहिए",
            reason_en="In a village, income must be at most Rs 46,080 a year",
        ),
        Condition(
            "annual_income",
            "lte",
            56_460,
            only_if_area=Area.urban,
            reason_hi="शहर में सालाना आय 56,460 रुपये से ज़्यादा नहीं होनी चाहिए",
            reason_en="In a town, income must be at most Rs 56,460 a year",
        ),
        Condition(
            "other_pension",
            "is_false",
            reason_hi="कोई दूसरी सरकारी पेंशन नहीं मिलनी चाहिए",
            reason_en="You must not get another government pension",
        ),
    ),
)

PM_KISAN = Scheme(
    id="pm_kisan",
    name_en="PM-KISAN",
    name_hi="पीएम किसान सम्मान निधि",
    source_url="https://www.myscheme.gov.in/schemes/pm-kisan",
    benefit_en="Rs 6,000 a year in three instalments",
    benefit_hi="साल में 6,000 रुपये, तीन किस्तों में",
    conditions=(
        Condition(
            "owns_cultivable_land",
            "is_true",
            reason_hi="खेती की ज़मीन आपके नाम पर होनी चाहिए",
            reason_en="Cultivable land must be in your name",
        ),
        Condition(
            "income_tax_payer",
            "is_false",
            reason_hi="परिवार में कोई इनकम टैक्स भरता हो तो यह योजना नहीं मिलती",
            reason_en="Families that pay income tax are not eligible",
        ),
        Condition(
            "government_employee",
            "is_false",
            reason_hi="सरकारी नौकरी वाले परिवार इस योजना में नहीं आते",
            reason_en="Families with a government employee are not eligible",
        ),
    ),
)

WIDOW_PENSION = widow_pension(get_settings().widow_age_max)
SCHEMES: tuple[Scheme, ...] = (WIDOW_PENSION, OLD_AGE_PENSION, PM_KISAN)
