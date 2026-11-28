import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from sahayak.agents.context import TurnContext
from sahayak.agents.generation import (
    OPENING_KINDS,
    Generation,
    GenerationAgent,
    GenerationRequest,
)


@dataclass(frozen=True)
class Verdict:
    passed: bool
    problems: tuple[str, ...] = ()

    @classmethod
    def of(cls, problems: list[str]) -> "Verdict":
        return cls(passed=not problems, problems=tuple(problems))


class EvaluationRule(ABC):
    name: str = ""

    @abstractmethod
    def check(self, generation: Generation, request: GenerationRequest) -> list[str]: ...


QUESTION_END = re.compile("[?\uff1f]\\s*[\"'\u201d\u2019)]*\\s*$")


def ends_with_question(text: str) -> bool:
    return bool(QUESTION_END.search(text.strip()))


class OpeningEndsWithQuestion(EvaluationRule):
    name = "opening_ends_with_question"

    def check(self, generation: Generation, request: GenerationRequest) -> list[str]:
        if generation.kind not in OPENING_KINDS:
            return []
        problems = []
        if not ends_with_question(generation.hi):
            problems.append("A greeting or welcome must end with a question (Hindi).")
        if not ends_with_question(generation.en):
            problems.append("A greeting or welcome must end with a question (English).")
        return problems


class NotEmpty(EvaluationRule):
    name = "not_empty"

    def check(self, generation: Generation, request: GenerationRequest) -> list[str]:
        return [] if generation.hi.strip() and generation.en.strip() else ["Text is empty."]


DEFAULT_RULES: tuple[EvaluationRule, ...] = (NotEmpty(), OpeningEndsWithQuestion())


class EvaluatorAgent(ABC):
    def __init__(self, rules: tuple[EvaluationRule, ...] = DEFAULT_RULES) -> None:
        self.rules = rules

    async def evaluate(
        self, generation: Generation, request: GenerationRequest, ctx: TurnContext
    ) -> Verdict:
        problems = [p for rule in self.rules for p in rule.check(generation, request)]
        problems += await self.judge(generation, request, ctx)
        return Verdict.of(problems)

    @abstractmethod
    async def judge(
        self, generation: Generation, request: GenerationRequest, ctx: TurnContext
    ) -> list[str]: ...


class RulesOnlyEvaluator(EvaluatorAgent):
    async def judge(
        self, generation: Generation, request: GenerationRequest, ctx: TurnContext
    ) -> list[str]:
        return []


class GenerationRejected(RuntimeError):
    def __init__(self, problems: tuple[str, ...]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass
class CheckedGenerator:
    generator: GenerationAgent
    evaluator: EvaluatorAgent
    attempts: int = 3
    history: list[Verdict] = field(default_factory=list)

    async def generate(self, request: GenerationRequest, ctx: TurnContext) -> Generation:
        current = request
        verdict = Verdict(passed=False)
        for _ in range(self.attempts):
            generation = await self.generator.generate(current, ctx)
            verdict = await self.evaluator.evaluate(generation, current, ctx)
            self.history.append(verdict)
            ctx.emit(
                "agent.evaluated",
                kind=generation.kind,
                passed=verdict.passed,
                problems=list(verdict.problems),
            )
            if verdict.passed:
                return generation
            current = GenerationRequest(
                kind=request.kind,
                purpose=request.purpose,
                facts=request.facts,
                follow_up_question=request.follow_up_question,
                feedback=verdict.problems,
            )
        raise GenerationRejected(verdict.problems)
