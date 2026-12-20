from src.config import load
from src.llm import LLM
from src.agents.planner import make_planner


def main():
    cfg = load()
    out = make_planner(LLM(cfg), cfg)({"log": []})
    p = out["plan"]
    print(f"\nСтратегия: {p.strategy}\n")
    print(f"{'Тема':38} {'Часы':>5} {'Прио':>5}  Причина")
    print("-" * 90)
    for t in p.topics:
        print(f"{t.name:38} {t.hours:>5.1f} {t.prio:>5}  {t.reason}")
    print("-" * 90)
    print(f"{'ИТОГО':38} {sum(t.hours for t in p.topics):>5.1f}  (цель {cfg.exam.hours})")
    print(f"\nЛог: {out['log']}")


if __name__ == "__main__":
    main()