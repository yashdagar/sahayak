import uuid

import httpx

from sahayak.core.config import Settings


class ApiSetuError(RuntimeError):
    pass


class ApiSetuCertificates:
    """Fetches an issued eDistrict UP certificate by its numbers, with the person's consent.

    It never files an application and never handles an OTP or a CAPTCHA."""

    def __init__(
        self, client_id: str, api_key: str, base_url: str, http: httpx.AsyncClient
    ) -> None:
        self.headers = {"X-APISETU-CLIENTID": client_id, "X-APISETU-APIKEY": api_key}
        self.base_url = base_url.rstrip("/")
        self.http = http

    async def income_certificate(self, application_no: str, certificate_id: str) -> bytes | None:
        body = {
            "txnId": str(uuid.uuid4()),
            "format": "pdf",
            "certificateParameters": {
                "ApplicationNo": application_no,
                "CertificateID": certificate_id,
            },
        }
        try:
            response = await self.http.post(
                f"{self.base_url}/incer/certificate", json=body, headers=self.headers
            )
        except httpx.HTTPError as exc:
            raise ApiSetuError("API Setu could not be reached.") from exc
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise ApiSetuError(f"API Setu answered {response.status_code}.")
        return response.content


def apisetu_certificates(settings: Settings, http: httpx.AsyncClient) -> ApiSetuCertificates | None:
    if not (settings.apisetu_client_id and settings.apisetu_api_key):
        return None
    return ApiSetuCertificates(
        settings.apisetu_client_id, settings.apisetu_api_key, settings.apisetu_base_url, http
    )
