import contextlib
import io

from src.config import load
from src.graph import build, run
from src.nodes import make_nodes
from src.agents.planner import make_planner
from src.state import Expl, Grade, Notes, Question


class FakeLLM:
    """Вместо модели: Planner получает готовые причины."""
    def __init__(self, n):
        self.n = n

    def struct(self, schema, system, user, retries=2):
        return Notes(strategy="тест", reasons=["причина"] * self.n)


class FakeQr:
    def make(self, topic):
        return [Question(topic=topic, level=l, text=f"вопрос {l}", ref="эталон")
                for l in ["basic", "medium", "advanced"]]


class FakeEx:
    """Examiner с оценками из заранее заданного списка."""
    def __init__(self, scores):
        self.it = iter(scores)

    def ask(self, q):
        pass

    def grade(self, q, ans):
        return Grade(strengths=[], gaps=["пробел"], feedback="тест",
                     score=next(self.it))


class FakeExpl:
    def explain(self, q, g):
        return Expl(simple="s", example="e", analogy="a", mnemonic="m")

    def show(self, e):
        pass


class FakeSt:
    def answer(self, q):
        return "ответ"


BAD = []


def play(cfg, scores):
    nodes = make_nodes(cfg, make_planner(FakeLLM(len(cfg.topics)), cfg),
                       FakeQr(), FakeEx(scores), FakeExpl(), FakeSt())
    app = build(nodes)
    with contextlib.redirect_stdout(io.StringIO()):   # прячем печать узлов
        return run(app, cfg)


def check(name, cond):
    print(("OK      " if cond else "ОШИБКА  ") + name)
    if not cond:
        BAD.append(name)


def table(out):
    for k, v in out["res"].items():
        print(f"  {k:38} {v['status']:8} попыток={v['tries']} "
              f"оценки={v['scores']} объяснений={v['expls']}")


def main():
    cfg = load()
    names = [t.name for t in cfg.topics]

    print("\n=== Сценарий 1: разные исходы + билет ===")
    out = play(cfg, [8, 2, 7, 1, 2, 9, 5] + [10, 8, 6, 4, 2])
    for line in out["log"]:
        print("  " + line)
    print()
    table(out)
    r = out["res"]
    check("итераций 7 (билет в счётчик не входит)", out["iters"] == 7)
    check("статусы: 4 пройдены, тема 3 требует повторения",
          [r[n]["status"] for n in names]
          == ["passed", "passed", "review", "passed", "passed"])
    check("список повторения = [тема 3]", out["review"] == [names[2]])
    check("тема 2: две попытки и одно объяснение",
          r[names[1]]["tries"] == 2 and r[names[1]]["expls"] == 1)
    check("банк вопросов: все 5 тем по 3 вопроса",
          list(out["bank"]) == names and all(len(v) == 3 for v in out["bank"].values()))
    check("билет: 5 вопросов, по одному на тему, все не задававшиеся (advanced)",
          [q.topic for q in out["ticket"]] == names
          and all(q.level == "advanced" for q in out["ticket"]))
    check("оценки билета записаны", out["tscores"] == [10, 8, 6, 4, 2])
    check("итог за билет = среднее = 6.0", out["final"] == 6.0)
    check("в логе есть строка про билет", any("Билет" in x for x in out["log"]))
    check("граф завершён", out["done"])

    print("\n=== Сценарий 2: лимит итераций (max_iters=3, все оценки 0) ===")
    cfg2 = cfg.model_copy(deep=True)
    cfg2.rules.max_iters = 3
    out = play(cfg2, [0] * 20)
    table(out)
    r = out["res"]
    check("итераций 3", out["iters"] == 3)
    check("статусы: 2 требуют повторения, 3 не тронуты",
          [r[n]["status"] for n in names]
          == ["review", "review", "pending", "pending", "pending"])
    check("список повторения = [тема 1, тема 2]",
          out["review"] == [names[0], names[1]])
    check("в логе есть остановка по лимиту", "лимит" in out["log"][-1])
    check("билет пропущен при остановке по лимиту",
          out["ticket"] is None and out["final"] is None)

    print("\n=== Сценарий 3: все темы пройдены ===")
    out = play(cfg, [9] * 5 + [7] * 5)
    table(out)
    check("итераций 5", out["iters"] == 5)
    check("все пройдены, повторять нечего",
          all(v["status"] == "passed" for v in out["res"].values())
          and out["review"] == [])
    check("итог за билет = 7.0", out["final"] == 7.0)

    print("\n=== Сценарий 4: тем меньше пяти (билет повторяет темы) ===")
    cfg4 = cfg.model_copy(deep=True)
    cfg4.topics = cfg4.topics[:2]
    out = play(cfg4, [9, 9] + [5] * 5)
    print("  уровни вопросов билета:", [q.level for q in out["ticket"]])
    check("билет из 5 вопросов, темы чередуются",
          [q.topic for q in out["ticket"]] == [names[0], names[1]] * 2 + [names[0]])
    check("повторные вопросы идут уровнем ниже",
          [q.level for q in out["ticket"]]
          == ["advanced", "advanced", "medium", "medium", "basic"])
    check("итог за билет = 5.0", out["final"] == 5.0)

    print("\nИТОГ:", "все проверки пройдены" if not BAD else f"ошибки: {BAD}")


if __name__ == "__main__":
    main()