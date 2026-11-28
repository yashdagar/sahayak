from fastapi import APIRouter
from pydantic import BaseModel

from sahayak.auth.routes import CurrentUser
from sahayak.eligibility.engine import Profile, SchemeResult, closest_scheme, evaluate

router = APIRouter(prefix="/api/eligibility", tags=["eligibility"])


class EligibilityResponse(BaseModel):
    results: list[SchemeResult]
    closest_scheme_id: str | None


@router.post("")
async def check_eligibility(profile: Profile, _user: CurrentUser) -> EligibilityResponse:
    results = evaluate(profile)
    closest = closest_scheme(results)
    return EligibilityResponse(
        results=results, closest_scheme_id=closest.scheme_id if closest else None
    )
