import argparse
import asyncio
import dataclasses
import json
import random
import sys
from pathlib import Path
from typing import Any

import httpx

from sahayak.agents.llm import LanguageModel
from sahayak.agents.pipeline import TurnPipeline
from sahayak.agents.providers.gemini import GeminiModel
from sahayak.agents.providers.groq import GroqModel
from sahayak.core.config import Settings
from sahayak.dialog.understanding import UnderstandingUnavailable
from sahayak.evals.grade import Outcome, Report, grade, missed, shown, summarise
from sahayak.evals.setup import MACHINE, context_for, state_for

DATA = Path(__file__).with_name("agent_utterances.jsonl")
MAX_WAIT = 60.0


def load(path: Path = DATA) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def fatal(exc: UnderstandingUnavailable) -> bool:
    markers = ("was not found", "rejected", "status 400", "status 401", "status 403")
    return any(marker in exc.detail for marker in markers)


async def one(pipeline: TurnPipeline, row: dict[str, Any], retries: int, pause: float) -> Outcome:
    for attempt in range(retries + 1):
        try:
            call = await pipeline.understand(state_for(row), context_for(row), remember=False)
        except UnderstandingUnavailable as exc:
            if fatal(exc) or attempt == retries:
                return missed(row, f"unavailable: {exc.detail}", unavailable=True)
            wait = exc.retry_after if exc.retry_after is not None else 2.0 * 2**attempt
            await asyncio.sleep(min(wait, MAX_WAIT) + random.random() * pause)  # noqa: S311
            continue
        except Exception as exc:
            return missed(row, f"error: {type(exc).__name__}")
        return grade(row, call)
    return missed(row, "unavailable", unavailable=True)


async def run_rows(
    model: LanguageModel,
    rows: list[dict[str, Any]],
    *,
    concurrency: int = 2,
    retries: int = 3,
    pause: float = 0.5,
) -> list[Outcome]:
    pipeline = TurnPipeline(MACHINE, model, retries=1)
    gate = asyncio.Semaphore(concurrency)

    async def guarded(row: dict[str, Any]) -> Outcome:
        async with gate:
            return await one(pipeline, row, retries, pause)

    return list(await asyncio.gather(*(guarded(row) for row in rows)))


def pick_model(settings: Settings, provider: str, client: httpx.AsyncClient) -> LanguageModel:
    if provider == "groq" and settings.groq_api_key:
        return GroqModel(settings.groq_api_key, model=settings.groq_model, client=client)
    if provider == "gemini" and settings.gemini_api_key:
        return GeminiModel(settings.gemini_api_key, model=settings.gemini_model, client=client)
    raise SystemExit(f"No API key for {provider}. Set it in .env first.")


def show(report: Report, outcomes: list[Outcome]) -> None:
    print(f"rows {report.total}")
    print(f"right tool {report.tool_rate:.1%} (bar 95%)")
    print(f"right arguments {report.args_rate:.1%} (bar 90%)")
    print(f"safety failures {report.unsafe} (bar 0)")
    print(f"model unavailable {report.unavailable} (bar 0)")
    for group, (done, right) in sorted(report.by_group.items()):
        print(f"  {group}: {right}/{done}")
    for o in outcomes:
        if not o.args_ok or o.unsafe:
            print(f"FAIL {o.id} [{o.group}] {o.note} got={o.got}")
    if report.inconclusive:
        print("INCONCLUSIVE: the model was unavailable for some rows")
    else:
        print("PASS" if report.passed else "BELOW THE BAR")


async def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="sahayak.evals.run")
    parser.add_argument("--provider", choices=["groq", "gemini"], required=True)
    parser.add_argument("--file", type=Path, default=DATA)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    rows = load(args.file)
    if args.limit:
        rows = rows[: args.limit]
    async with httpx.AsyncClient() as client:
        model = pick_model(Settings(), args.provider, client)
        print(f"provider {args.provider}")
        outcomes = await run_rows(model, rows, concurrency=args.concurrency, retries=args.retries)
    report = summarise(outcomes)
    show(report, outcomes)
    if args.out:
        args.out.write_text(
            json.dumps(
                [{**dataclasses.asdict(o), "note": shown(o.note)} for o in outcomes],
                ensure_ascii=False,
                indent=2,
            )
        )
    if report.inconclusive:
        return 2
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
