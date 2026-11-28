import httpx
import jwt

from tests.conftest import MakeClient, signup


async def test_signup_returns_tokens_and_the_new_user(client: httpx.AsyncClient) -> None:
    response = await signup(client)

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "kamla@example.com"
    assert body["user"]["name"] == "Kamla Devi"
    assert body["access_token"] and body["refresh_token"]
    assert "password" not in str(body)


async def test_access_token_from_signup_unlocks_me(client: httpx.AsyncClient) -> None:
    token = (await signup(client)).json()["access_token"]

    response = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["email"] == "kamla@example.com"


async def test_signup_with_an_existing_email_is_rejected(client: httpx.AsyncClient) -> None:
    await signup(client)

    response = await signup(client, email="KAMLA@example.com")

    assert response.status_code == 409


async def test_signup_rejects_a_weak_password_with_reasons(client: httpx.AsyncClient) -> None:
    response = await signup(client, password="password")

    assert response.status_code == 422
    assert "This password is too common." in response.json()["detail"]


async def test_signup_rejects_a_password_containing_the_email_name(
    client: httpx.AsyncClient,
) -> None:
    response = await signup(client, password="kamla12345")

    assert response.status_code == 422


async def test_signup_rejects_an_invalid_email_with_field_errors(
    client: httpx.AsyncClient,
) -> None:
    response = await signup(client, email="not-an-email")

    assert response.status_code == 422
    assert response.json()["fields"][0]["field"] == "email"


async def test_login_is_case_insensitive_on_email(client: httpx.AsyncClient) -> None:
    await signup(client)

    response = await client.post(
        "/api/auth/login", json={"email": "Kamla@Example.com", "password": "Gaon2026pension"}
    )

    assert response.status_code == 200


async def test_wrong_password_and_unknown_email_give_the_same_error(
    client: httpx.AsyncClient,
) -> None:
    await signup(client)

    wrong = await client.post(
        "/api/auth/login", json={"email": "kamla@example.com", "password": "Wrong2026pass"}
    )
    unknown = await client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": "Wrong2026pass"}
    )

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


async def test_account_locks_after_repeated_failures_even_with_the_right_password(
    make_client: MakeClient,
) -> None:
    async with make_client(login_max_failures=3, auth_rate_limit=100) as client:
        await signup(client)
        for _ in range(3):
            await client.post(
                "/api/auth/login", json={"email": "kamla@example.com", "password": "Wrong2026pass"}
            )

        response = await client.post(
            "/api/auth/login", json={"email": "kamla@example.com", "password": "Gaon2026pension"}
        )

    assert response.status_code == 423


async def test_refresh_returns_a_new_pair_and_retires_the_old_token(
    client: httpx.AsyncClient,
) -> None:
    first = (await signup(client)).json()["refresh_token"]

    rotated = await client.post("/api/auth/refresh", json={"refresh_token": first})
    reused = await client.post("/api/auth/refresh", json={"refresh_token": first})

    assert rotated.status_code == 200
    assert rotated.json()["refresh_token"] != first
    assert reused.status_code == 401


async def test_reusing_a_retired_refresh_token_signs_out_the_whole_session(
    client: httpx.AsyncClient,
) -> None:
    first = (await signup(client)).json()["refresh_token"]
    second = (await client.post("/api/auth/refresh", json={"refresh_token": first})).json()[
        "refresh_token"
    ]

    await client.post("/api/auth/refresh", json={"refresh_token": first})
    response = await client.post("/api/auth/refresh", json={"refresh_token": second})

    assert response.status_code == 401


async def test_logout_makes_the_refresh_token_unusable(client: httpx.AsyncClient) -> None:
    token = (await signup(client)).json()["refresh_token"]

    logout = await client.post("/api/auth/logout", json={"refresh_token": token})
    response = await client.post("/api/auth/refresh", json={"refresh_token": token})

    assert logout.status_code == 204
    assert response.status_code == 401


async def test_me_without_a_token_is_unauthorised(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


async def test_me_rejects_a_token_signed_with_another_secret(client: httpx.AsyncClient) -> None:
    user_id = (await signup(client)).json()["user"]["id"]
    forged = jwt.encode(
        {"sub": user_id, "iss": "sahayak", "iat": 0, "exp": 9999999999, "type": "access"},
        "another-secret-that-is-long-enough-for-hs256",
        algorithm="HS256",
    )

    response = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"})

    assert response.status_code == 401


async def test_me_rejects_an_expired_token(make_client: MakeClient) -> None:
    async with make_client(access_token_minutes=-1) as client:
        token = (await signup(client)).json()["access_token"]

        response = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
