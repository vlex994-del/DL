import datetime as dt
from pathlib import Path
from typing import Literal
import yaml
from pydantic import BaseModel, Field


class TopicCfg(BaseModel):
    name: str
    diff: int = Field(ge=1, le=5)
    imp: int = Field(ge=1, le=5)


class ExamCfg(BaseModel):
    subject: str
    date: dt.date
    hours: float = Field(gt=0)

    def days_left(self) -> int:
        return (self.date - dt.date.today()).days


class RulesCfg(BaseModel):
    max_tries: int = 2
    pass_score: int = 4
    fail_limit: int = 2
    max_iters: int = 30
    max_replans: int = 2

    @property
    def rec_limit(self) -> int:
        """Лимит рекурсии LangGraph: с запасом выше max_iters × узлов в цикле."""
        return self.max_iters * 6 + 10


class StudentCfg(BaseModel):
    level: Literal["weak", "medium", "strong"] = "medium"
    manual: bool = False


class RagCfg(BaseModel):
    url: str = "http://localhost:6333"
    coll: str = "exam_questions"
    top_k: int = 3
    embed: str = "nomic-embed-text"


class LlmCfg(BaseModel):
    model: str = "qwen2.5:7b"
    temp: float = 0.4


class Cfg(BaseModel):
    exam: ExamCfg
    topics: list[TopicCfg]
    rules: RulesCfg = RulesCfg()
    student: StudentCfg = StudentCfg()
    rag: RagCfg = RagCfg()
    llm: LlmCfg = LlmCfg()


def load(path: str | Path = "config.yaml") -> Cfg:
    with open(path, "r", encoding="utf-8") as f:
        return Cfg(**yaml.safe_load(f))