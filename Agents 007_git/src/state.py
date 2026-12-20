import operator
from typing import Annotated, Literal, Optional, TypedDict
from pydantic import BaseModel, Field


# модели ответов агентов

class TopicPlan(BaseModel):
    name: str
    hours: float = Field(ge=0)
    prio: int = Field(ge=1, le=5)
    reason: str = ""


class Plan(BaseModel):
    hours: float
    topics: list[TopicPlan]
    strategy: str


class Notes(BaseModel):
    """Что пишет LLM в Planner: часы считает код."""
    strategy: str
    reasons: list[str]


class Question(BaseModel):
    topic: str
    level: Literal["basic", "medium", "advanced"]
    text: str
    ref: str = ""        # эталонный ответ, его составляет Questioner


class Questions(BaseModel):
    items: list[Question]


class Grade(BaseModel):
    # порядок полей важен: модель сначала разбирает ответ, потом ставит балл
    strengths: list[str]
    gaps: list[str]
    feedback: str
    score: int = Field(ge=0, le=10)


class Expl(BaseModel):
    simple: str
    example: str
    analogy: str
    mnemonic: str


class Answer(BaseModel):
    text: str
    conf: int = Field(ge=0, le=10)


# прогресс по теме

class TopicRes(TypedDict):
    topic: str
    tries: int
    scores: list[int]
    best: int
    status: Literal["passed", "review", "pending"]
    expls: int


# State графа

class State(TypedDict):
    # вход
    level: Literal["weak", "medium", "strong"]
    manual: bool

    # план
    plan: Optional[Plan]
    idx: int                          # индекс текущей темы

    # текущая тема
    q: Optional[Question]
    ans: Optional[str]
    grade: Optional[Grade]
    expl: Optional[Expl]
    qs: list[Question]                # вопросы текущей темы

    # счётчики
    tries: int                        # попыток на текущей теме
    fails: int                        # подряд проваленных тем
    replans: int                      # сколько раз пересматривали план

    # результаты: тема - TopicRes (граф линейный,без reducer)
    res: dict[str, TopicRes]
    review: list[str]                 # темы «требует повторения»

    # служебное
    iters: int                        # завершённые оценки
    log: Annotated[list[str], operator.add]   # узлы возвращают только новые записи
    bank: dict[str, list[Question]]   # все вопросы по темам
    tscores: list[int]                # оценки итогового билета
    ticket: Optional[list[Question]]
    final: Optional[float]
    done: bool