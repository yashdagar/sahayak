import httpx
import pytest

from sahayak.core.config import Settings
from sahayak.documents.apisetu import ApiSetuCertificates, ApiSetuError, apisetu_certificates


def adapter(handler: httpx.MockTransport) -> ApiSetuCertificates:
    http = httpx.AsyncClient(transport=handler)
    return ApiSetuCertificates("client", "key", "https://apisetu.example/edistrictup/v3/", http)


async def test_a_certificate_request_sends_the_numbers_and_the_partner_headers() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=b"%PDF-1.4 certificate")

    pdf = await adapter(httpx.MockTransport(handler)).income_certificate("APP1", "CERT1")

    request = seen[0]
    assert pdf == b"%PDF-1.4 certificate"
    assert str(request.url) == "https://apisetu.example/edistrictup/v3/incer/certificate"
    assert request.headers["X-APISETU-CLIENTID"] == "client"
    assert request.headers["X-APISETU-APIKEY"] == "key"
    assert b"APP1" in request.content and b"CERT1" in request.content


async def test_an_unknown_certificate_is_none() -> None:
    http = httpx.MockTransport(lambda r: httpx.Response(404))

    assert await adapter(http).income_certificate("A", "B") is None


@pytest.mark.parametrize("status", [401, 500, 503])
async def test_other_failures_are_errors_never_a_guess(status: int) -> None:
    http = httpx.MockTransport(lambda r: httpx.Response(status))

    with pytest.raises(ApiSetuError):
        await adapter(http).income_certificate("A", "B")


async def test_a_network_failure_is_an_error() -> None:
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(ApiSetuError):
        await adapter(httpx.MockTransport(down)).income_certificate("A", "B")


async def test_the_adapter_is_off_without_credentials() -> None:
    settings = Settings(_env_file=None, jwt_secret="x" * 40)

    async with httpx.AsyncClient() as http:
        assert apisetu_certificates(settings, http) is None
