from collections.abc import Mapping
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.dialog.events import Event
from sahayak.eligibility.engine import Status as Eligibility
from sahayak.eligibility.engine import evaluate, profile_from_facts
from sahayak.eligibility.schemes import SCHEMES
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError
from sahayak.forms.models import Application
from sahayak.schemes.sync import load_schemes


async def active_application(session: AsyncSession, conversation_id: str) -> Application | None:
    rows = await session.scalars(
        select(Application)
        .where(Application.conversation_id == conversation_id)
        .order_by(Application.created_at.desc())
    )
    for row in rows:
        if row.status in {flow.Status.cancelled, flow.Status.submitted}:
            continue
        if flow.is_legacy(ApplicationState.model_validate(row.state)):
            continue
        return row
    return None


async def require_active(session: AsyncSession, conversation_id: str) -> Application:
    application = await active_application(session, conversation_id)
    if application is None:
        raise FlowError(404, "There is no open application.", "कोई खुला आवेदन नहीं है।")
    return application


def keep(application: Application, state: ApplicationState) -> None:
    application.state = state.model_dump(mode="json")
    application.status = state.status


async def set_active_values(
    session: AsyncSession,
    conversation_id: str,
    values: Mapping[str, object],
    today: date,
    source: str | None = None,
) -> tuple[Application, ApplicationState, list[Event]]:
    application = await require_active(session, conversation_id)
    state, events = flow.set_values(
        ApplicationState.model_validate(application.state), values, today, source
    )
    keep(application, state)
    return application, state, events


async def declare_active(
    session: AsyncSession, conversation_id: str, text_hi: str, text_en: str, now: datetime
) -> tuple[Application, ApplicationState, list[Event]]:
    application = await require_active(session, conversation_id)
    state, events = flow.declare(
        ApplicationState.model_validate(application.state), text_hi, text_en, now
    )
    keep(application, state)
    return application, state, events


async def consent_to(
    session: AsyncSession,
    conversation_id: str,
    agree: bool,
    now: datetime,
    speaker: str = "self",
) -> tuple[Application, ApplicationState, list[Event]]:
    """The one submit path: the consent route and the spoken "haan, bhejo" both end here."""
    application = await require_active(session, conversation_id)
    state, events = flow.consent(
        ApplicationState.model_validate(application.state), agree, now, speaker=speaker
    )
    keep(application, state)
    return application, state, events


async def cancel_active(
    session: AsyncSession, conversation_id: str
) -> tuple[Application, ApplicationState, list[Event]]:
    application = await require_active(session, conversation_id)
    state, events = flow.cancel(ApplicationState.model_validate(application.state))
    keep(application, state)
    return application, state, events


def has_no_rules(scheme_id: str) -> bool:
    return any(e.id == scheme_id and e.rules_from == "none" for e in load_schemes())


def check_rules(scheme_id: str, confirmed: Mapping[str, object]) -> None:
    if has_no_rules(scheme_id):
        return
    results = {r.scheme_id: r for r in evaluate(profile_from_facts(confirmed))}
    result = results.get(scheme_id)
    if result is None or result.status != Eligibility.eligible:
        raise FlowError(
            409,
            "The rules do not show this scheme as eligible yet.",
            "नियमों के हिसाब से यह योजना अभी आपके लिए तय नहीं हुई है।",
        )


async def open_application_for(
    session: AsyncSession,
    *,
    conversation_id: str,
    user_id: str,
    confirmed: Mapping[str, object],
    scheme_id: str,
    names: Mapping[str, str] | None = None,
) -> tuple[Application, ApplicationState, list[Event]]:
    check_rules(scheme_id, confirmed)
    if await active_application(session, conversation_id) is not None:
        raise FlowError(409, "An application is already open.", "एक आवेदन पहले से खुला है।")
    group = next((s.exclusive_group for s in SCHEMES if s.id == scheme_id), None)
    if group:
        siblings = {s.id for s in SCHEMES if s.exclusive_group == group}
        taken = await session.scalar(
            select(Application.id).where(
                Application.user_id == user_id,
                Application.scheme_id.in_(siblings),
                Application.status == flow.Status.submitted,
            )
        )
        if taken:
            raise FlowError(
                409,
                "Only one of these pensions can be taken, and one is already submitted.",
                "इनमें से एक ही पेंशन मिलती है, और एक का आवेदन हो चुका है।",
            )
    state, events = flow.open_application(scheme_id, {**confirmed, **(names or {})})
    application = Application(
        user_id=user_id,
        conversation_id=conversation_id,
        scheme_id=scheme_id,
        status=state.status,
        state=state.model_dump(mode="json"),
    )
    session.add(application)
    return application, state, events
