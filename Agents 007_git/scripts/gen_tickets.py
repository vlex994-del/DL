import json
import sys
from pathlib import Path

from src.agents.questioner import Questioner
from src.config import load
from src.llm import LLM

TICKETS = 4          # вариантов билета (по одному вопросу на тему)
OUT = Path("data")


def norm(s: str) -> str:
    return " ".join(s.lower().split())


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    cfg = load()
    qr = Questioner(LLM(cfg), cfg)
    names = [t.name for t in cfg.topics]

    # банк вопросов: тема - список вопросов с эталонами
    pool: dict[str, list[dict]] = {}
    for n, name in enumerate(names, 1):
        qs, seen = [], set()
        for k in range(rounds):
            for q in qr.make(name, avoid=[x["text"] for x in qs]):
                key = norm(q.text)
                if q.ref.strip() and key not in seen:
                    seen.add(key)
                    qs.append({"id": f"t{n}-q{len(qs) + 1}", "topic": name,
                               "level": q.level, "text": q.text, "ref": q.ref})
            print(f"[{name}] раунд {k + 1}/{rounds}: вопросов в банке {len(qs)}")
        pool[name] = qs

    ok = [n for n in names if pool[n]]
    for n in names:
        if not pool[n]:
            print(f"Предупреждение: по теме «{n}» нет ни одного вопроса с эталоном")

    # варианты билетов: по одному вопросу на тему, уровни перемешаны между темами
    tickets = []
    for v in range(TICKETS):
        items = [pool[n][(v + i) % len(pool[n])] for i, n in enumerate(ok)]
        tickets.append({"ticket": v + 1, "questions": items})

    OUT.mkdir(exist_ok=True)
    flat = [q for n in names for q in pool[n]]
    (OUT / "questions.json").write_text(
        json.dumps(flat, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "tickets.json").write_text(
        json.dumps(tickets, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [f"# Варианты экзаменационных билетов: {cfg.exam.subject}", ""]
    for t in tickets:
        lines.append(f"## Билет {t['ticket']}")
        for k, q in enumerate(t["questions"], 1):
            lines.append(f"{k}. [{q['topic']} | {q['level']}] {q['text']}")
            lines.append(f"   Эталон: {q['ref']}")
        lines.append("")
    (OUT / "tickets.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"\nГотово: вопросов в банке {len(flat)}, билетов {len(tickets)}.")
    print("Файлы: data/questions.json, data/tickets.json, data/tickets.md")


if __name__ == "__main__":
    main()