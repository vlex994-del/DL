import os
import sys

from src.config import load
from src.llm import LLM
from src.graph import build, run
from src.nodes import make_nodes
from src.rag import Rag
from src.agents.planner import make_planner
from src.agents.questioner import Questioner
from src.agents.examiner import Examiner
from src.agents.explainer import Explainer
from src.agents.student import Student

LEVELS = ("weak", "medium", "strong")
LINE = "=" * 70


class Tee:
    """Пишет вывод и в консоль, и в файл."""
    def __init__(self, *fs):
        self.fs = fs

    def write(self, s):
        for f in self.fs:
            f.write(s)

    def flush(self):
        for f in self.fs:
            f.flush()


def report(out, use_rag):
    p = out["plan"]
    print(f"\n{LINE}\nПЛАН ПОДГОТОВКИ\n{LINE}")
    print(f"Режим: {'с RAG (образцы из Qdrant)' if use_rag else 'без RAG'}")
    print(f"Стратегия: {p.strategy}\n")
    for t in p.topics:
        print(f"{t.name:38} {t.hours:>5.1f} ч  приоритет {t.prio}  {t.reason}")

    print(f"\n{LINE}\nЛОГ РАБОТЫ ГРАФА\n{LINE}")
    for line in out["log"]:
        print(line)

    print(f"\n{LINE}\nИТОГИ\n{LINE}")
    for k, v in out["res"].items():
        print(f"{k:38} {v['status']:8} оценки={v['scores']} объяснений={v['expls']}")
    print(f"\nИтераций: {out['iters']}. Требуют повторения: {out['review'] or 'нет'}")
    if out.get("final") is not None:
        print(f"Итоговый билет: оценки {out['tscores']}, итог {out['final']}/10")


def main():
    cfg = load()
    args = sys.argv[1:]
    use_rag = "rag" in args
    n = next((int(a[2:]) for a in args if a.startswith("n=")), None)
    rest = [a for a in args if a != "rag" and not a.startswith("n=")]
    arg = rest[0] if rest else cfg.student.level

    if arg == "manual":
        cfg.student.manual = True
    elif arg in LEVELS:
        cfg.student.level = arg
    else:
        sys.exit("Аргументы: weak | medium | strong | manual [rag] [n=2]\n"
                 f"Получено: {' '.join(args) or '(пусто)'}")
    if n:
        cfg.topics = cfg.topics[:n]

    rag = None
    if use_rag:
        rag = Rag(cfg)
        if not rag.ready():
            sys.exit("Индекс Qdrant пуст. Сначала выполните: python -m scripts.index_rag")

    llm = LLM(cfg)
    nodes = make_nodes(cfg, make_planner(llm, cfg), Questioner(llm, cfg, rag),
                       Examiner(llm, cfg), Explainer(llm, cfg), Student(llm, cfg))
    app = build(nodes)

    os.makedirs("logs", exist_ok=True)
    tag = arg + ("_rag" if use_rag else "") + (f"_n{n}" if n else "")
    path = f"logs/run_{tag}.txt"
    with open(path, "w", encoding="utf-8") as f:
        sys.stdout = Tee(sys.__stdout__, f)
        try:
            report(run(app, cfg), use_rag)
        finally:
            sys.stdout = sys.__stdout__
    print(f"\nЛог сохранён: {path}")


if __name__ == "__main__":
    main()