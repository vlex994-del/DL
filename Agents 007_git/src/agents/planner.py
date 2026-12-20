from ..config import Cfg
from ..llm import LLM
from ..state import Notes, Plan, State, TopicPlan, TopicRes

REP = " (повторение)"     # суффикс названия темы, добавленной при пересмотре плана

SYSTEM = """Ты — Planner, методист по подготовке к экзамену.
Тебе дан готовый план с часами. Часы не меняй.
Верни ровно {n} причин — по одной на каждую тему, в том же порядке:
одно короткое предложение, почему теме отведено столько времени.
Опирайся только на числа сложности и важности из плана:
важность 4–5 — высокая, 3 — средняя, 1–2 — низкая.
Затем опиши стратегию в 1–2 предложениях.
Отвечай по-русски."""


def make_planner(llm: LLM, cfg: Cfg):
    def planner(state: State) -> dict:
        ts = cfg.topics
        w = [t.diff * t.imp for t in ts]
        items = [
            TopicPlan(
                name=t.name,
                hours=round(cfg.exam.hours * x / sum(w), 1),
                prio=max(1, round(5 * x / max(w))),
            )
            for t, x in zip(ts, w)
        ]
        # подгоняем последнюю тему, чтобы сумма была ровно hours
        items[-1].hours = round(cfg.exam.hours - sum(i.hours for i in items[:-1]), 1)

        rows = "\n".join(
            f"- {i.name} | сложность={t.diff} | важность={t.imp} | часы={i.hours}"
            for i, t in zip(items, ts)
        )
        user = (
            f"Предмет: {cfg.exam.subject}\n"
            f"До экзамена дней: {cfg.exam.days_left()}\n\n"
            f"План:\n{rows}"
        )
        notes = llm.struct(Notes, SYSTEM.format(n=len(items)), user)

        # причины от LLM берём, только если их ровно столько, сколько тем
        ok = len(notes.reasons) == len(items) and all(r.strip() for r in notes.reasons)
        for k, (i, t) in enumerate(zip(items, ts)):
            i.reason = notes.reasons[k] if ok else f"сложность {t.diff}/5, важность {t.imp}/5"

        plan = Plan(hours=cfg.exam.hours, topics=items, strategy=notes.strategy)
        return {
            "plan": plan,
            "idx": 0,
            "tries": 0,
            "fails": 0,
            "replans": 0,
            "iters": 0,
            "done": False,
            "review": [],
            "bank": {},
            "tscores": [],
            "ticket": None,
            "final": None,
            "res": {
                i.name: TopicRes(topic=i.name, tries=0, scores=[], best=0,
                                 status="pending", expls=0)
                for i in items
            },
            "log": [f"Planner → {len(items)} тем, {plan.hours} ч, дней до экзамена: "
                    f"{cfg.exam.days_left()}" + ("" if ok else " (причины по умолчанию)")],
        }
    return planner


def make_replanner():
    """Адаптивный план: добавляет повторение провалённых тем (без LLM)."""
    def replan(state: State) -> dict:
        plan = state["plan"]
        have = {t.name for t in plan.topics}
        todo = [t for t in plan.topics
                if t.name in state["review"]
                and not t.name.endswith(REP)
                and t.name + REP not in have]
        extra = [TopicPlan(name=t.name + REP, hours=round(t.hours / 2, 1),
                           prio=t.prio, reason="повторение после провала темы")
                 for t in todo]
        n = state["replans"] + 1
        names = ", ".join(t.name for t in todo) or "нечего добавлять"
        new = Plan(
            hours=round(plan.hours + sum(e.hours for e in extra), 1),
            topics=plan.topics + extra,
            strategy=plan.strategy + f" Пересмотр плана №{n}: повторение тем: {names}.",
        )
        res = dict(state["res"])
        for e in extra:
            res[e.name] = TopicRes(topic=e.name, tries=0, scores=[], best=0,
                                   status="pending", expls=0)
        print(f"\nПЛАН ПЕРЕСМОТРЕН (№{n}): добавлено повторение тем: {names}. "
              f"Часов в плане: {new.hours}")
        return {"plan": new, "res": res, "fails": 0, "replans": n,
                "log": [f"Planner → пересмотр плана №{n}: повторение тем: {names}; "
                        f"часов в плане {new.hours}"]}
    return replan