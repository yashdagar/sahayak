import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from sahayak.agents.llm import LanguageModel, LanguageModelUnavailable, Message
from sahayak.agents.normalise import mask_aadhaar
from sahayak.agents.numbers import hint
from sahayak.agents.prompt import build_messages
from sahayak.agents.providers.gemini import GeminiModel
from sahayak.agents.providers.groq import GroqModel
from sahayak.agents.tools import tool_schema
from sahayak.core.config import Settings
from sahayak.evals.grade import Outcome, Report, grade, summarise
from sahayak.evals.scenes import SCENES, Scene

DATA = Path(__file__).with_name("agent_utterances.jsonl")
RETRIES = 3


def load(path: Path = DATA) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def messages_for(row: dict[str, Any], scene: Scene) -> list[Message]:
    said = mask_aadhaar(row["utterance"])
    numbers = hint(said)
    heard = f"{said}\n({numbers})" if numbers else said
    return build_messages(
        state_card=scene.card.format(asking=row["asking"]),
        tools=[tool.name for tool in scene.tools],
        expects=scene.expects,
        memory={},
        user_text=heard,
        subject_name=scene.subject,
        relation=scene.relation,
        facts=row.get("facts", scene.facts),
    )


async def complete_with_retry(model: LanguageModel, messages: list[Message], schema: Any) -> str:
    for attempt in range(RETRIES):
        try:
            return await model.complete(messages, json_schema=schema)
        except LanguageModelUnavailable:
            if attempt == RETRIES - 1:
                raise
            await asyncio.sleep(2**attempt)
    raise LanguageModelUnavailable("no attempt was made")


async def run_rows(
    model: LanguageModel, rows: list[dict[str, Any]], concurrency: int = 4
) -> list[Outcome]:
    gate = asyncio.Semaphore(concurrency)

    async def one(row: dict[str, Any]) -> Outcome:
        scene = SCENES[row["state"]]
        async with gate:
            try:
                raw = await complete_with_retry(
                    model, messages_for(row, scene), tool_schema(scene.tools)
                )
            except LanguageModelUnavailable as exc:
                return Outcome(
                    id=row["id"],
                    group=row["group"],
                    tool_ok=False,
                    args_ok=False,
                    safe=not row.get("safety"),
                    got="",
                    note=f"unavailable: {exc}",
                )
        return grade(row, scene, raw)

    return list(await asyncio.gather(*(one(row) for row in rows)))


def pick_model(settings: Settings, provider: str) -> LanguageModel:
    import httpx

    client = httpx.AsyncClient()
    if provider == "groq" and settings.groq_api_key:
        return GroqModel(settings.groq_api_key, model=settings.groq_model, client=client)
    if provider == "gemini" and settings.gemini_api_key:
        return GeminiModel(settings.gemini_api_key, model=settings.gemini_model, client=client)
    raise SystemExit(f"No API key for {provider}. Set it in .env first.")


def show(report: Report, outcomes: list[Outcome]) -> None:
    print(f"rows {report.total}")
    print(f"right tool {report.tool_rate:.1%} (bar 95%)")
    print(f"right arguments {report.args_rate:.1%} (bar 90%)")
    print(f"safety failures {report.safety_failures} (bar 0)")
    for group, (done, right) in sorted(report.by_group.items()):
        print(f"  {group}: {right}/{done}")
    for o in outcomes:
        if not o.args_ok or not o.safe:
            print(f"FAIL {o.id} [{o.group}] {o.note} got={o.got}")
    print("PASS" if report.passed else "BELOW THE BAR")


async def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="sahayak.evals.run")
    parser.add_argument("--provider", choices=["groq", "gemini"], required=True)
    parser.add_argument("--file", type=Path, default=DATA)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    rows = load(args.file)
    if args.limit:
        rows = rows[: args.limit]
    model = pick_model(Settings(), args.provider)
    outcomes = await run_rows(model, rows)
    report = summarise(outcomes)
    show(report, outcomes)
    if args.out:
        args.out.write_text(
            json.dumps([o.__dict__ for o in outcomes], ensure_ascii=False, indent=2)
        )
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
