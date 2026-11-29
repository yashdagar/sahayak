"""PR #31 review: a fact is committed only when the user's own words were a yes."""

from tests.flow import KAMLA_NAME, YES, Talk, facts, intent, named

AGE = facts(age=64)


async def at_age_readback() -> Talk:
    t = await named()
    await t.turn(AGE)
    assert t.state == "intake.readback"
    return t


def asked_yes_no(t: Talk) -> bool:
    last = t.last()
    return "हाँ या नहीं में बताइए" in last["hi"] and last["expects"] == "yes_no"


async def test_nahi_galat_hai_never_commits_even_if_the_model_says_yes() -> None:
    t = await at_age_readback()
    await t.turn(YES, text="nahi galat hai")

    assert t.session.confirmed == {}
    assert t.session.pending == {"age": 64}
    assert asked_yes_no(t)


async def test_live_mahine_ke_teen_hazaar_does_not_commit_the_age() -> None:
    t = await at_age_readback()
    await t.turn(YES, text="mahine ke teen hazaar rupaye")

    assert t.session.confirmed == {}
    assert asked_yes_no(t)
    assert t.of_type("confirm.refused")


async def test_cancelling_needs_a_spoken_yes() -> None:
    t = await named()
    await t.turn(intent("cancel"))
    await t.turn(YES, text="ek minute")

    assert t.state == "cancel.confirm"
    assert asked_yes_no(t)


# the spelled name


async def test_a_model_yes_on_the_name_readback_needs_the_users_yes() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, KAMLA_NAME)
    await t.turn(YES, text="kamla")

    assert t.session.subject is None
    assert asked_yes_no(t)


# number words


async def test_a_yes_in_other_words_commits_once_a_second_reading_agrees() -> None:
    t = await at_age_readback()
    await t.turn(YES, text="that is what I said, go ahead")
    assert t.session.confirmed == {}

    t.model.replies.extend([YES, '{"means": "yes"}'])
    await t.turn(None, text="bilkul theek pakda aapne")

    assert t.session.confirmed == {"age": 64}
