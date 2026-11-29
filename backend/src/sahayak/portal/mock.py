import hashlib
from datetime import datetime, timedelta

from sahayak.portal.adapter import (
    Captcha,
    Filed,
    PortalUnavailable,
    Receipt,
    Step,
    Submission,
    Timeline,
)

PENSION_STEPS = (
    ("submitted", "Submitted", "जमा हुआ"),
    ("block_verification", "Block office is checking", "ब्लॉक कार्यालय जाँच रहा है"),
    ("approved", "Approved", "मंज़ूर हुआ"),
    ("first_payment", "First payment sent", "पहली किस्त भेजी गई"),
)
CERTIFICATE_STEPS = (
    ("submitted", "Submitted", "जमा हुआ"),
    ("block_verification", "Tehsil is checking", "तहसील जाँच रही है"),
    ("approved", "Approved", "मंज़ूर हुआ"),
    ("first_payment", "Certificate ready", "प्रमाण पत्र तैयार"),
)
CARD_STEPS = (
    ("submitted", "Submitted", "जमा हुआ"),
    ("block_verification", "Supply inspector is checking", "आपूर्ति निरीक्षक जाँच रहे हैं"),
    ("approved", "Approved", "मंज़ूर हुआ"),
    ("first_payment", "Ration card ready", "राशन कार्ड तैयार"),
)
CERTIFICATE_SCHEMES = frozenset({"up_income_certificate"})


def reference_for(form_hash: str, now: datetime) -> str:
    digits = int(hashlib.sha256(form_hash.encode()).hexdigest(), 16) % 1_000_000
    return f"SHY-{now:%y%m%d}-{digits:06d}"


class MockPortal:
    """A stand-in for the real portals: a fixed timeline that moves on by the clock."""

    def __init__(self, step_seconds: float = 45.0, down: bool = False) -> None:
        self.step = timedelta(seconds=step_seconds)
        self.down = down

    async def submit(self, submission: Submission, now: datetime) -> Receipt:
        if self.down:
            raise PortalUnavailable("The portal is not reachable.")
        return Receipt(
            reference=reference_for(submission.form_hash, now), submitted_at=now, simulated=True
        )

    async def status(self, filed: Filed, now: datetime) -> Timeline:
        names = PENSION_STEPS
        if filed.scheme_id in CERTIFICATE_SCHEMES:
            names = CERTIFICATE_STEPS
        elif filed.scheme_id == "up_ration_card":
            names = CARD_STEPS
        steps = []
        for index, (key, en, hi) in enumerate(names):
            due = filed.submitted_at + self.step * index
            done = index == 0 or now >= due
            steps.append(
                Step(key=key, label_en=en, label_hi=hi, at=due if done else None, done=done)
            )
        reached = [s.key for s in steps if s.done]
        return Timeline(reference=filed.reference, simulated=True, current=reached[-1], steps=steps)

    async def captcha(self, scheme_id: str) -> Captcha | None:
        return None
