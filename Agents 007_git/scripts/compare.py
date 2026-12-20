import re
from pathlib import Path

from src.agents.planner import REP
from src.config import load

RUNS = ["weak", "medium", "strong", "strong_rag"]
LABEL = {"weak": "weak", "medium": "medium", "strong": "strong", "strong_rag": "strong+RAG"}
ROW = re.compile(
    r"^(.+?)\s+(passed|review|pending)\s+оценки=\[([^\]]*)\]\s+объяснений=(\d+)", re.M)
FINAL = re.compile(r"Итоговый билет: оценки \[[^\]]*\], итог ([\d.]+)/10")


def parse(text: str) -> list[dict]:
    """Строки таблицы из блока ИТОГИ лога прогона."""
    block = text.split("ИТОГИ")[-1]
    rows = []
    for name, status, scores, expls in ROW.findall(block):
        sc = [int(x) for x in scores.split(",") if x.strip()]
        rows.append({"topic": name.strip(), "status": status,
                     "scores": sc, "expls": int(expls)})
    return rows


def avg(xs: list[int]) -> float:
    return round(sum(xs) / len(xs), 1) if xs else 0


def stats(text: str, pass_score: int) -> dict | None:
    rows = parse(text)
    main = [r for r in rows if not r["topic"].endswith(REP)]
    if not main:
        return None                       # лог неполный (прогон оборвался)
    first = [r["scores"][0] for r in main if r["scores"]]
    allsc = [s for r in rows for s in r["scores"]]
    fin = FINAL.search(text)
    return {
        "тем пройдено": f"{sum(r['status'] == 'passed' for r in main)} из {len(main)}",
        "требуют повторения": sum(r["status"] == "review" for r in main),
        "прошли с 1-й попытки": sum(s >= pass_score for s in first),
        "пересмотров плана": text.count("Planner → пересмотр плана"),
        "итераций (оценок)": len(allsc),
        "вызовов Explainer": sum(r["expls"] for r in rows),
        "средняя оценка": avg(allsc),
        "средняя, 1-я попытка": avg(first),
        "итог за билет": fin.group(1) if fin else "-",
    }


def main():
    ps = load().rules.pass_score
    data = {}
    for run in RUNS:
        p = Path(f"logs/run_{run}.txt")
        if not p.exists():
            print(f"Нет файла {p}")
            continue
        st = stats(p.read_text(encoding="utf-8"), ps)
        if st is None:
            print(f"Лог {p} неполный: прогон оборвался, запустите его заново")
            continue
        data[run] = st
    if not data:
        return

    keys = list(next(iter(data.values())))
    head = f"{'метрика':26}" + "".join(f"{LABEL[r]:>12}" for r in data)
    lines = [head, "-" * len(head)]
    for k in keys:
        lines.append(f"{k:26}" + "".join(f"{str(data[r][k]):>12}" for r in data))
    out = "\n".join(lines)
    print("\n" + out)
    Path("logs/compare.txt").write_text(out, encoding="utf-8")
    print("\nТаблица сохранена: logs/compare.txt")


if __name__ == "__main__":
    main()