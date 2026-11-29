import hashlib
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal[
    "payment_not_received", "status_stuck", "wrong_details", "bribe_demanded", "other"
]

ISSUES: dict[str, tuple[str, str]] = {
    "payment_not_received": (
        "मंज़ूरी के बाद भी मुझे पैसा नहीं मिला है।",
        "I have not received the money even after approval.",
    ),
    "status_stuck": (
        "मेरा आवेदन बहुत दिनों से एक ही जगह रुका हुआ है।",
        "My application has been stuck at the same stage for many days.",
    ),
    "wrong_details": (
        "मेरे आवेदन में मेरी जानकारी गलत दर्ज हुई है।",
        "My details have been recorded wrongly in the application.",
    ),
    "bribe_demanded": (
        "आवेदन के काम के लिए मुझसे रिश्वत माँगी गई है।",
        "I was asked for a bribe for work on my application.",
    ),
    "other": ("मुझे अपने आवेदन में एक समस्या है।", "I have a problem with my application."),
}


class GrievanceIn(BaseModel):
    category: Category
    note: str = Field(default="", max_length=200)


class Letter(BaseModel):
    reference: str
    category: Category
    simulated: bool = True
    letter_hi: str
    letter_en: str


def reference_for(application_reference: str, category: str, note: str, now: datetime) -> str:
    seed = f"{application_reference}|{category}|{note.strip()}"
    digits = int(hashlib.sha256(seed.encode()).hexdigest(), 16) % 1_000_000
    return f"GRV-{now:%y%m%d}-{digits:06d}"


def draft(
    *,
    application_reference: str,
    title_hi: str,
    title_en: str,
    name: str,
    submitted_at: datetime,
    category: Category,
    note: str,
    now: datetime,
) -> Letter:
    issue_hi, issue_en = ISSUES[category]
    extra = note.strip()
    sent = f"{submitted_at:%d-%m-%Y}"
    hi = (
        "सेवा में,\nसंबंधित कार्यालय (ब्लॉक / तहसील)\n\n"
        f"विषय: आवेदन संख्या {application_reference} के बारे में शिकायत\n\n"
        f"मेरा आवेदन ({title_hi}) {sent} को भरा गया था। {issue_hi}"
        f"{(' ' + extra) if extra else ''}\n"
        "कृपया इस पर कार्रवाई करें।\n\n"
        f"{('आवेदक: ' + name) if name else ''}"
    ).rstrip()
    en = (
        "To,\nThe concerned office (Block / Tehsil)\n\n"
        f"Subject: Complaint about application {application_reference}\n\n"
        f"My application ({title_en}) was filled on {sent}. {issue_en}"
        f"{(' ' + extra) if extra else ''}\n"
        "Please take action on this.\n\n"
        f"{('Applicant: ' + name) if name else ''}"
    ).rstrip()
    return Letter(
        reference=reference_for(application_reference, category, extra, now),
        category=category,
        letter_hi=hi,
        letter_en=en,
    )
