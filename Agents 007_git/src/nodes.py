from .agents.planner import REP, make_replanner
from .config import Cfg
from .state import State

# какой по счёту вопрос из qs задавать на 1-й, 2-й, 3-й попытке:
# сначала medium, после объяснения — basic
ORDER = [1, 0, 2]
N_TICKET = 5      # вопросов в итоговом билете


def make_nodes(cfg: Cfg, planner, qr, ex, expl, st) -> dict:
    """Узлы и роутеры графа. Агенты передаются снаружи, чтобы их можно было подменить заглушками."""
    r = cfg.rules
    replanner = make_replanner()

    def topic_of(s: State) -> str:
        return s["plan"].topics[s["idx"]].name

    def base_of(t: str) -> str:
        """Исходное название темы (без суффикса повторения)."""
        return t[:-len(REP)] if t.endswith(REP) else t

    def upd(s: State, **kw) -> dict:
        """Копия s['res'] с обновлёнными полями текущей темы."""
        res = {k: dict(v) for k, v in s["res"].items()}
        res[topic_of(s)].update(kw)
        return res

    # узлы

    def quest(s: State) -> dict:
        t = topic_of(s)
        b = base_of(t)
        qs = qr.make(b)
        used = getattr(qr, "used", [])      # образцы из Qdrant (у заглушек атрибута нет)
        rag = f", образцы Qdrant: {', '.join(used)}" if used else ""
        if t != b:
            print(f"\nПовторение темы «{b}»")
        # банк вопросов только по исходным темам (из него собирается билет)
        bank = s["bank"] if t != b else {**s["bank"], b: qs}
        return {"qs": qs, "bank": bank,
                "tries": 0, "q": None, "ans": None,
                "grade": None, "expl": None,
                "log": [f"Questioner → тема «{t}»: {len(qs)} вопросов{rag}"]}
        
    def ask(s: State) -> dict:
        qs = s["qs"]
        q = qs[ORDER[s["tries"] % len(ORDER)] % len(qs)]
        ex.ask(q)
        return {"q": q,
                "log": [f"Examiner → вопрос [{q.level}] по теме «{q.topic}»"]}

    def answer(s: State) -> dict:
        a = st.answer(s["q"])
        if not cfg.student.manual:
            print(f"\nОтвет студента: {a}")
        return {"ans": a, "log": ["Student → ответ получен"]}

    def evaluate(s: State) -> dict:
        g = ex.grade(s["q"], s["ans"])
        n = s["tries"] + 1
        sc = s["res"][topic_of(s)]["scores"] + [g.score]
        print(f"\nОценка: {g.score}/10. {g.feedback}")
        return {"grade": g, "tries": n, "iters": s["iters"] + 1,
                "res": upd(s, tries=n, scores=sc, best=max(sc)),
                "log": [f"Examiner → оценка {g.score}/10 "
                        f"(попытка {n}, итерация {s['iters'] + 1})"]}

    def explain(s: State) -> dict:
        e = expl.explain(s["q"], s["grade"])
        expl.show(e)
        k = s["res"][topic_of(s)]["expls"] + 1
        return {"expl": e, "res": upd(s, expls=k),
                "log": [f"Explainer → объяснение темы «{topic_of(s)}»"]}

    def advance(s: State) -> dict:
        t = topic_of(s)
        rep = t.endswith(REP)
        ok = s["grade"].score >= r.pass_score
        res = upd(s, status="passed" if ok else "review")
        review = list(s["review"])
        if rep:
            # повторение не влияет на счётчик провалов; пройдено — тема закрыта
            fails = s["fails"]
            if ok:
                b = base_of(t)
                res[b]["status"] = "passed"
                review = [x for x in review if x != b]
            msg = f"повторение темы «{base_of(t)}»: {'пройдено' if ok else 'не пройдено'}"
        else:
            fails = 0 if ok else s["fails"] + 1
            if not ok:
                review.append(t)
            msg = f"тема «{t}»: {'пройдена' if ok else 'требует повторения'}"
        return {"res": res, "review": review, "fails": fails,
                "idx": s["idx"] + 1, "log": [f"Граф → {msg}"]}

    def replan(s: State) -> dict:
        return replanner(s)

    def exam(s: State) -> dict:
        """Итоговый билет: по одному вопросу на исходную тему, берём не задававшиеся (с конца списка)."""
        names = [t.name for t in s["plan"].topics if not t.name.endswith(REP)]
        qs = []
        for i in range(N_TICKET):
            pool = s["bank"][names[i % len(names)]]
            qs.append(pool[-1 - (i // len(names)) % len(pool)])

        print("\n" + "=" * 70 + "\nИТОГОВЫЙ БИЛЕТ\n" + "=" * 70)
        scores = []
        for k, q in enumerate(qs, 1):
            print(f"\nВопрос {k} из {len(qs)}", end="")
            ex.ask(q)
            a = st.answer(q)
            if not cfg.student.manual:
                print(f"\nОтвет студента: {a}")
            g = ex.grade(q, a)
            print(f"\nОценка: {g.score}/10. {g.feedback}")
            scores.append(g.score)
        final = round(sum(scores) / len(scores), 1)
        print(f"\nИтоговая оценка за билет: {final}/10")
        return {"ticket": qs, "tscores": scores, "final": final,
                "log": [f"Билет → {len(qs)} вопросов, оценки {scores}, итог {final}/10"]}

    def finish(s: State) -> dict:
        res = {k: dict(v) for k, v in s["res"].items()}
        rev = list(s["review"])
        cut = False                       # остановились раньше времени?
        for k, v in res.items():
            if v["status"] == "pending":
                cut = True
                if v["tries"] > 0:        # тему начали, но не закончили
                    v["status"] = "review"
                    if k not in rev and not k.endswith(REP):
                        rev.append(k)
        main = {k: v for k, v in res.items() if not k.endswith(REP)}
        ok = sum(v["status"] == "passed" for v in main.values())
        fin = f", билет {s['final']}/10" if s.get("final") is not None else ""
        note = " (остановка по лимиту итераций)" if cut else ""
        return {"res": res, "review": rev, "done": True,
                "log": [f"Граф → завершено: пройдено {ok} из {len(main)}{fin}{note}"]}

    # роутеры 

    def after_eval(s: State) -> str:
        if s["grade"].score >= r.pass_score or s["tries"] >= r.max_tries:
            return "advance"
        if s["iters"] >= r.max_iters:     # защита от зацикливания
            return "finish"
        return "explain"

    def nxt(s: State) -> str:
        if s["idx"] >= len(s["plan"].topics):
            return "exam"                 # билет линейный, цикла в нём нет
        if s["iters"] >= r.max_iters:
            return "finish"
        return "quest"

    def after_adv(s: State) -> str:
        # адаптивный план: провалены темы подряд, и пересмотры ещё не исчерпаны
        if s["fails"] >= r.fail_limit and s["replans"] < r.max_replans:
            return "replan"
        return nxt(s)

    return {"planner": planner, "quest": quest, "ask": ask, "answer": answer,
            "evaluate": evaluate, "explain": explain, "advance": advance,
            "replan": replan, "exam": exam, "finish": finish,
            "after_eval": after_eval, "after_adv": after_adv, "after_replan": nxt}