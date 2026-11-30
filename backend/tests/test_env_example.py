import re
from pathlib import Path

from sahayak.core.config import Settings

EXAMPLE = Path(__file__).resolve().parents[2] / ".env.example"


def test_every_setting_is_listed_in_the_env_example() -> None:
    listed = set(re.findall(r"^#?\s?([A-Z][A-Z0-9_]*)=", EXAMPLE.read_text(), re.MULTILINE))

    missing = [name.upper() for name in Settings.model_fields if name.upper() not in listed]

    assert missing == []
