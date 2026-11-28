import json

import pytest

from sahayak.agents.providers.base import RateLimited
from sahayak.agents.providers.chain import ProviderChain
from sahayak.core.config import Settings
from sahayak.dialog.model_understanding import ModelUnderstander
from sahayak.dialog.understanding import (
    Command,
    DialogView,
    Extraction,
    Name,
    NoModelUnderstander,
    Reply,
    UnderstandingUnavailable,
)
from sahayak.main import default_understander
from tests.scripted import ScriptedModel

ASKING_NAME = DialogView(
    phase="asking",
    expecting="name",
    profile={},
    pending={},
    unknown=[],
    last_question_hi="आपका नाम क्या है?",
    last_question_en="What is your name?",
)


def reply(**data: object) -> str:
    return json.dumps(data, ensure_ascii=False)


async def understand(raw: str, text: str = "kuch bhi") -> tuple[ScriptedModel, Extraction]:
    model = ScriptedModel(raw)
    extraction = await ModelUnderstander(model).understand(text, ASKING_NAME)
    return model, extraction


async def test_facts_from_the_model_become_an_extraction() -> None:
    _, x = await understand(reply(facts={"age": 64, "marital_status": "widow"}))

    assert x.facts == {"age": 64, "marital_status": "widow"}


async def test_a_name_comes_back_in_both_scripts() -> None:
    _, x = await understand(reply(name={"hi": "कमला देवी", "en": "Kamla Devi"}))

    assert x.name == Name(hi="कमला देवी", en="Kamla Devi")


async def test_a_name_with_digits_is_dropped() -> None:
    _, x = await understand(reply(name={"hi": "कमला 2", "en": "Kamla 2"}))

    assert x.name is None


async def test_values_outside_the_profile_rules_are_dropped() -> None:
    _, x = await understand(reply(facts={"age": 400, "area": "moon", "gender": "female"}))

    assert x.facts == {"gender": "female"}


async def test_reply_command_and_unknown_are_read() -> None:
    _, x = await understand(
        reply(reply="no", command="pause", unknown=["owns_cultivable_land", "shoe_size"])
    )

    assert x.reply == Reply.no
    assert x.command == Command.pause
    assert x.unknown == {"owns_cultivable_land"}


async def test_text_that_is_not_json_means_nothing_was_understood() -> None:
    _, x = await understand("sorry, I cannot help")

    assert x == Extraction()


async def test_an_aadhaar_number_never_reaches_the_model() -> None:
    model, _ = await understand(reply(), text="mera aadhaar 2345 6789 0123 hai")

    sent = " ".join(m.content for m in model.calls[0])
    assert "2345" not in sent
    assert "[aadhaar]" in sent


async def test_the_model_is_told_which_question_is_being_answered() -> None:
    model, _ = await understand(reply())

    sent = " ".join(m.content for m in model.calls[0])
    assert "It is asking for: name." in sent
    assert model.schemas[0] is not None


async def test_a_model_outage_becomes_understanding_unavailable_with_a_retry_time() -> None:
    chain = ProviderChain([ScriptedModel(RateLimited("groq", 9), name="groq")])

    with pytest.raises(UnderstandingUnavailable) as unavailable:
        await ModelUnderstander(chain).understand("haan", ASKING_NAME)

    assert unavailable.value.retry_after == 9


def test_a_groq_or_gemini_key_turns_the_model_understander_on() -> None:
    settings = Settings(_env_file=None, gemini_api_key="m")

    assert isinstance(default_understander(settings), ModelUnderstander)


def test_without_a_model_key_the_placeholder_explains_the_missing_key() -> None:
    assert isinstance(default_understander(Settings(_env_file=None)), NoModelUnderstander)
