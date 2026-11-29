import httpx

from sahayak.memory.mem0 import Mem0
from sahayak.memory.store import MemoryFake
from tests.flow import YES, Talk
from tests.form_talk import at_consent
from tests.scripted import tool_call

META = {"kind": "applied", "scheme_id": "up_old_age_pension", "area": "rural"}


async def test_a_filed_application_is_remembered_without_numbers_or_names() -> None:
    t = await at_consent()
    store = MemoryFake()
    t.memory_store = store
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")

    person, text, meta = store.saved[0]
    assert person == "u1"
    assert meta == META
    assert "up_old_age_pension" in text
    assert "9876543210" not in text and "31415926535" not in text
    assert "Kamla" not in text


async def test_without_a_store_nothing_is_remembered_and_the_submit_still_works() -> None:
    t = await at_consent()
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")

    assert t.state == "submit.done"


async def test_the_greeting_says_what_was_done_last_time_when_it_is_remembered() -> None:
    store = MemoryFake()
    await store.remember("u1", "Applied.", META)
    t = Talk()
    t.memory_store = store
    await t.start()
    await t.turn(YES)
    await t.turn(
        tool_call(
            "record_facts",
            about="subject",
            facts={"full_name_en": "Kamla Devi", "full_name_hi": "कमला देवी"},
        ),
        text="mera naam Kamla Devi hai",
    )
    await t.turn(YES)

    assert "Last time you applied for UP Old Age Pension" in t.last()["en"]


async def test_mem0_sends_the_text_with_the_token_and_the_metadata() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={})

    memory = Mem0(
        "key", "https://mem0.example/", httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    await memory.remember("u1", "Applied.", META)

    assert str(seen[0].url) == "https://mem0.example/v1/memories/"
    assert seen[0].headers["Authorization"] == "Token key"
    assert b"up_old_age_pension" in seen[0].content


async def test_mem0_recall_returns_the_metadata_of_what_it_finds() -> None:
    http = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json=[{"metadata": META}]))
    )

    assert await Mem0("key", "https://mem0.example", http).recall("u1", "applied") == [META]


async def test_a_memory_service_that_is_down_never_breaks_a_turn() -> None:
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    memory = Mem0(
        "key", "https://mem0.example", httpx.AsyncClient(transport=httpx.MockTransport(down))
    )
    await memory.remember("u1", "Applied.", META)

    assert await memory.recall("u1", "applied") == []
