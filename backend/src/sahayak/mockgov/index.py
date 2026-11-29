from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from sahayak.mockgov import html, sspy

router = APIRouter(prefix="/api/mockgov", tags=["mockgov"])


@router.get("/", response_class=HTMLResponse)
async def landing() -> HTMLResponse:
    body = f"""<p>Simulated government portals, laid out like the real ones. Fill the forms, type the
letters in the picture, and watch the status move on.</p>
<ul>
<li><a href="{sspy.BASE}/">SSPY pensions (sspy-up.gov.in)</a>: registration, status, mobile update</li>
<li><a href="/api/mockgov/edistrict.up.gov.in/edistrict/Certificate/IncomeCertificateApplication.aspx">e-District income certificate (edistrict.up.gov.in)</a></li>
<li><a href="/api/mockgov/nfsa.up.gov.in/Food/TrackingRationCard/TrackApplication.aspx">Track a ration card (nfsa.up.gov.in)</a>, OTP and letters</li>
<li><a href="/api/docs#/mockgov">API Setu eDistrict UP v3 (apisetu.gov.in)</a>: income, caste, domicile, birth,
death and disability certificates. Demo keys: client <code>demo-client</code>, key <code>demo-key</code>;
demo record <code>DEMO-APP-1</code> / <code>DEMO-CERT-1</code>.</li>
</ul>"""
    return html.page("Mock government portals", "Sahayak demo", body)
