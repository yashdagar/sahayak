import re

from tests.conftest import MakeClient, signup


class FakeMailer:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    async def send(self, to: str, subject: str, body: str) -> None:
        self.sent.append((to, body))

    def token(self) -> str:
        found = re.search(r"token=([\w-]+)", self.sent[-1][1])
        assert found
        return found.group(1)


NEW = "Nayi2026pension"


async def test_the_emailed_link_sets_a_new_password_and_logs_in(make_client: MakeClient) -> None:
    mailer = FakeMailer()
    async with make_client(mailer=mailer) as client:
        await signup(client)
        asked = await client.post("/api/auth/forgot", json={"email": "Kamla@example.com"})
        reset = await client.post(
            "/api/auth/reset", json={"token": mailer.token(), "password": NEW}
        )
        old = await client.post(
            "/api/auth/login", json={"email": "kamla@example.com", "password": "Gaon2026pension"}
        )
        new = await client.post(
            "/api/auth/login", json={"email": "kamla@example.com", "password": NEW}
        )

    assert asked.status_code == 202
    assert mailer.sent[0][0] == "kamla@example.com"
    assert reset.status_code == 200 and reset.json()["access_token"]
    assert old.status_code == 401
    assert new.status_code == 200


async def test_a_reset_link_works_only_once(make_client: MakeClient) -> None:
    mailer = FakeMailer()
    async with make_client(mailer=mailer) as client:
        await signup(client)
        await client.post("/api/auth/forgot", json={"email": "kamla@example.com"})
        body = {"token": mailer.token(), "password": NEW}
        first = await client.post("/api/auth/reset", json=body)
        second = await client.post("/api/auth/reset", json=body)

    assert first.status_code == 200
    assert second.status_code == 400


async def test_a_weak_new_password_does_not_use_up_the_link(make_client: MakeClient) -> None:
    mailer = FakeMailer()
    async with make_client(mailer=mailer) as client:
        await signup(client)
        await client.post("/api/auth/forgot", json={"email": "kamla@example.com"})
        weak = await client.post(
            "/api/auth/reset", json={"token": mailer.token(), "password": "password"}
        )
        strong = await client.post(
            "/api/auth/reset", json={"token": mailer.token(), "password": NEW}
        )

    assert weak.status_code == 422
    assert strong.status_code == 200


async def test_an_unknown_email_gets_the_same_answer_and_no_mail(make_client: MakeClient) -> None:
    mailer = FakeMailer()
    async with make_client(mailer=mailer) as client:
        response = await client.post("/api/auth/forgot", json={"email": "nobody@example.com"})

    assert response.status_code == 202
    assert mailer.sent == []


async def test_without_mail_set_up_reset_is_unavailable(make_client: MakeClient) -> None:
    async with make_client() as client:
        response = await client.post("/api/auth/forgot", json={"email": "kamla@example.com"})

    assert response.status_code == 503
