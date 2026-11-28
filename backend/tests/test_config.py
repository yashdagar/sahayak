from typing import Any

import pytest

from sahayak.core.config import Settings


@pytest.mark.parametrize("keys", [{"groq_api_key": "g"}, {"gemini_api_key": "m"}])
def test_either_model_key_turns_the_language_model_on(keys: dict[str, Any]) -> None:
    features = Settings(_env_file=None, **keys).features

    assert features["llm"] is True
    assert features["memory"] is True


def test_without_a_model_key_the_language_model_is_off() -> None:
    assert Settings(_env_file=None).features["llm"] is False
