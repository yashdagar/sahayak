import re
from datetime import datetime
from typing import Any

import httpx

from sahayak.mockgov.sspy import FATHER_KEY, KEY_OF
from sahayak.portal.adapter import (
    Captcha,
    CaptchaRejected,
    Filed,
    PortalUnavailable,
    Receipt,
    Step,
    Submission,
    Timeline,
)
from sahayak.portal.mock import reference_for

SSPY_SCHEMES = {"up_old_age_pension": "OldAgePension", "up_widow_pension": "WidowPension"}
CAPTCHA_LENGTH = 5
TOKEN = re.compile(r'name="hd_captcha" value="([^"]+)"')
NUMBER = re.compile(r"(?:lblRegNo|lblAppNo)'>([^<]+)<")


class HttpPortal:
    """Files and tracks applications the way a person would: by posting the portal's own form.

    The portal base is a setting, so the same code reads the mock portals today and a real
    portal once the department approves. The CAPTCHA is always typed by the person."""

    def __init__(self, http: httpx.AsyncClient, base: str = "/api/mockgov") -> None:
        self.http = http
        self.base = base.rstrip("/")

    def sspy_page(self, scheme_id: str) -> str:
        return (
            f"{self.base}/sspy-up.gov.in/oap/public_new/UserRegistrationForm.aspx"
            f"?Scheme={SSPY_SCHEMES[scheme_id]}"
        )

    def edistrict_page(self) -> str:
        folder = "edistrict.up.gov.in/edistrict/Certificate"
        return f"{self.base}/{folder}/IncomeCertificateApplication.aspx"

    def page_of(self, scheme_id: str) -> str:
        if scheme_id in SSPY_SCHEMES:
            return self.sspy_page(scheme_id)
        if scheme_id == "up_income_certificate":
            return self.edistrict_page()
        raise PortalUnavailable(f"No portal page for {scheme_id}.")

    async def fetch(self, method: str, url: str, **kw: Any) -> httpx.Response:
        try:
            response = await self.http.request(method, url, **kw)
        except httpx.HTTPError as exc:
            raise PortalUnavailable("The portal could not be reached.") from exc
        if response.status_code >= 500:
            raise PortalUnavailable(f"The portal answered {response.status_code}.")
        return response

    async def captcha(self, scheme_id: str) -> Captcha | None:
        page = self.page_of(scheme_id)
        response = await self.fetch("GET", page)
        found = TOKEN.search(response.text)
        if found is None:
            return None
        token = found.group(1)
        folder = page.split("?")[0].rsplit("/", 1)[0]
        return Captcha(
            token=token, image_url=f"{folder}/Captcha.ashx?t={token}", length=CAPTCHA_LENGTH
        )

    def form_data(self, submission: Submission, reference: str) -> dict[str, str]:
        values = submission.values
        if submission.scheme_id == "up_income_certificate":
            data = {k: v for k, v in values.items() if k != "aadhaar_number"}
            data["txt_captcha"] = submission.captcha_answer or ""
        else:
            data = {name: values[key] for name, key in KEY_OF.items() if key in values}
            father = FATHER_KEY[SSPY_SCHEMES[submission.scheme_id]]
            data["txt_fathers_name"] = values.get(father, "")
            data["txt_mobile_Confirm"] = values.get("mobile", "")
            data["txt_confirm_account_no"] = values.get("bank_account_number", "")
            data["txt_captcha"] = submission.captcha_answer or ""
        data["hd_captcha"] = submission.captcha_token or ""
        data["sahayak_ref"] = reference
        return data

    async def submit(self, submission: Submission, now: datetime) -> Receipt:
        page = self.page_of(submission.scheme_id)
        reference = submission.reference or reference_for(submission.form_hash, now)
        response = await self.fetch("POST", page, data=self.form_data(submission, reference))
        found = NUMBER.search(response.text)
        if found is None:
            fresh = await self.captcha(submission.scheme_id)
            if fresh is not None and "do not match" in response.text:
                raise CaptchaRejected(fresh)
            raise PortalUnavailable("The portal did not accept the form.")
        return Receipt(reference=found.group(1), submitted_at=now, simulated=True)

    async def status(self, filed: Filed, now: datetime) -> Timeline:
        url = f"{self.base}/sspy-up.gov.in/oap/public_new/ApplicationStatus.ashx"
        response = await self.fetch("GET", url, params={"regno": filed.reference})
        if response.status_code != 200:
            raise PortalUnavailable("The portal has no record of this application.")
        payload = response.json()
        return Timeline(
            reference=payload["reference"],
            simulated=True,
            current=payload["current"],
            steps=[Step.model_validate(s) for s in payload["steps"]],
        )
