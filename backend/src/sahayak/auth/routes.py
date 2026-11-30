import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.auth.email_speech import Said, SayRequest, say_email
from sahayak.auth.mailer import Mailer, MailUnavailable
from sahayak.auth.models import User
from sahayak.auth.schemas import (
    ForgotRequest,
    LoginRequest,
    RefreshRequest,
    ResetRequest,
    SignupRequest,
    TokenPair,
    UserOut,
)
from sahayak.auth.service import AuthError, AuthService, IssuedTokens
from sahayak.auth.sessions import RefreshSessions
from sahayak.auth.understand import UnderstandRequest, Understood, understand
from sahayak.core.budget import anonymous_budget
from sahayak.core.db import get_session
from sahayak.core.rate_limit import rate_limit
from sahayak.dialog.understanding import UnderstandingUnavailable

logger = logging.getLogger("sahayak.auth")
router = APIRouter(prefix="/api/auth", tags=["auth"])
BUSY = "Understanding is busy for today. Answers are read on the device."
bearer = HTTPBearer(auto_error=False)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_service(request: Request, session: SessionDep) -> AuthService:
    settings = request.app.state.settings
    sessions = RefreshSessions(request.app.state.redis, settings.refresh_token_days * 86400)
    return AuthService(session, settings, sessions)


ServiceDep = Annotated[AuthService, Depends(get_service)]


async def current_user(
    service: ServiceDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthError(401, "Not signed in.")
    return await service.user_from_access_token(credentials.credentials)


CurrentUser = Annotated[User, Depends(current_user)]


def _pair(tokens: IssuedTokens) -> TokenPair:
    return TokenPair(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        expires_in=tokens.expires_in,
        user=UserOut.model_validate(tokens.user),
    )


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("auth"))],
)
async def signup(body: SignupRequest, service: ServiceDep) -> TokenPair:
    return _pair(await service.signup(body.name, body.email, body.password))


@router.post(
    "/understand",
    dependencies=[
        Depends(rate_limit("understand", "understand_rate_limit")),
        Depends(anonymous_budget("understand", lambda: UnderstandingUnavailable(BUSY))),
    ],
)
async def understand_reply(body: UnderstandRequest, request: Request) -> Understood:
    return await understand(request.app.state.model, body)


@router.post(
    "/say-email",
    dependencies=[
        Depends(rate_limit("understand", "understand_rate_limit")),
        Depends(anonymous_budget("understand", lambda: UnderstandingUnavailable(BUSY))),
    ],
)
async def say_email_aloud(body: SayRequest, request: Request) -> Said:
    return await say_email(request.app.state.model, body)


@router.post("/login", dependencies=[Depends(rate_limit("auth"))])
async def login(body: LoginRequest, service: ServiceDep) -> TokenPair:
    return _pair(await service.login(body.email, body.password))


RESET_SUBJECT = "Sahayak: naya password banaiye / Set a new password"


def reset_body(name: str, link: str, minutes: int) -> str:
    return (
        f"Namaste {name},\n\n"
        f"Naya password banane ke liye yeh link kholiye. Yeh {minutes} minute tak chalega.\n"
        f"Open this link to set a new password. It works for {minutes} minutes.\n\n"
        f"{link}\n\n"
        "Agar aapne yeh nahi maanga tha, to is email ko chhod dijiye.\n"
        "If you did not ask for this, ignore this email.\n"
    )


async def send_quietly(mailer: Mailer, to: str, subject: str, body: str) -> None:
    try:
        await mailer.send(to, subject, body)
    except MailUnavailable:
        logger.warning("auth.reset_mail_failed")


@router.post(
    "/forgot",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limit("auth"))],
)
async def forgot(
    body: ForgotRequest, request: Request, service: ServiceDep, tasks: BackgroundTasks
) -> dict[str, str]:
    mailer: Mailer | None = request.app.state.mailer
    if mailer is None:
        raise AuthError(503, "Password reset by email is not set up.")
    started = await service.start_reset(body.email)
    if started is not None:
        user, raw = started
        settings = request.app.state.settings
        link = f"{settings.public_url}/#/reset-password?token={raw}"
        text = reset_body(user.name, link, settings.reset_token_minutes)
        tasks.add_task(send_quietly, mailer, user.email, RESET_SUBJECT, text)
    return {"status": "sent"}


@router.post("/reset", dependencies=[Depends(rate_limit("auth"))])
async def reset(body: ResetRequest, service: ServiceDep) -> TokenPair:
    return _pair(await service.reset_password(body.token, body.password))


@router.post("/refresh", dependencies=[Depends(rate_limit("refresh"))])
async def refresh(body: RefreshRequest, service: ServiceDep) -> TokenPair:
    return _pair(await service.refresh(body.refresh_token))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: RefreshRequest, service: ServiceDep) -> Response:
    await service.logout(body.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me")
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
