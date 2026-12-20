import json
import shutil
from pathlib import Path

from src.config import load

D = Path("data")
RAW = D / "questions_raw.json"
TICKETS = 4

# вопросы с ошибками в условии или эталоне, дубли и вопросы не по теме
DROP = {"t2-q2", "t2-q3", "t2-q4", "t2-q5", "t2-q8", "t3-q4", "t4-q4", "t4-q6",
        "t5-q2", "t5-q3", "t5-q4", "t5-q6"}

# исправленные эталоны: id -> новый эталон
FIX = {
    "t1-q4": "P(Синий вторым | Красный первым) = 15 / 24",
    "t2-q1": ("Формула Байеса: P(A|B) = P(B|A) * P(A) / P(B). Она выражает вероятность "
              "гипотезы A после наблюдения события B через вероятность B при условии A, "
              "априорную вероятность A и вероятность B."),
}

# новые вопросы, проверенные вручную: (номер темы, уровень, текст, эталон)
NEW = [
    (2, "basic",
     "Запишите формулу Байеса для гипотез H1, ..., Hn и события E.",
     "P(Hi|E) = P(E|Hi) * P(Hi) / (P(E|H1) * P(H1) + ... + P(E|Hn) * P(Hn))"),
    (2, "medium",
     "Болезнью страдает 1% населения. Тест выявляет болезнь у больного с вероятностью 0.95 "
     "и ошибочно даёт положительный результат у здорового с вероятностью 0.05. Запишите "
     "выражение для вероятности того, что человек болен, если тест положительный "
     "(считать не нужно).",
     "P(Болен | +) = 0.95 * 0.01 / (0.95 * 0.01 + 0.05 * 0.99)"),
    (2, "advanced",
     "Три цеха выпускают 50%, 30% и 20% всех деталей, доля брака в них 1%, 2% и 3% "
     "соответственно. Наугад взятая деталь оказалась бракованной. Запишите выражение для "
     "вероятности того, что она произведена вторым цехом (считать не нужно).",
     "P(Цех 2 | Брак) = 0.02 * 0.3 / (0.01 * 0.5 + 0.02 * 0.3 + 0.03 * 0.2)"),
    (5, "basic",
     "Сформулируйте закон больших чисел для среднего арифметического независимых "
     "одинаково распределённых случайных величин с конечным математическим ожиданием.",
     "Если X1, ..., Xn независимы, одинаково распределены и имеют конечное математическое "
     "ожидание μ, то среднее арифметическое S_n = (X1 + ... + Xn) / n сходится по "
     "вероятности к μ: для любого ε > 0 P(|S_n - μ| ≥ ε) → 0 при n → ∞."),
    (5, "medium",
     "Запишите неравенство Чебышёва для случайной величины X с математическим ожиданием "
     "E(X) и дисперсией D(X).",
     "P(|X - E(X)| ≥ ε) ≤ D(X) / ε² для любого ε > 0."),
    (5, "medium",
     "Запишите выражение для среднего арифметического S_n результатов n независимых "
     "наблюдений X1, ..., Xn случайной величины с математическим ожиданием μ и укажите, "
     "к чему оно приближается при больших n.",
     "S_n = (X1 + X2 + ... + Xn) / n; при n → ∞ S_n сходится по вероятности к μ."),
    (5, "advanced",
     "Монету с вероятностью выпадения орла p бросают n раз, m — число выпавших орлов. "
     "К чему стремится частота m/n при росте n и в каком смысле? Запишите соответствующее "
     "утверждение.",
     "Частота m/n сходится по вероятности к p (закон больших чисел в форме Бернулли): "
     "для любого ε > 0 P(|m/n - p| ≥ ε) → 0 при n → ∞."),
]


def main():
    cfg = load()
    names = [t.name for t in cfg.topics]
    if not RAW.exists():
        shutil.copy(D / "questions.json", RAW)      # копия исходного банка
    bank = json.loads(RAW.read_text(encoding="utf-8"))

    bank = [q for q in bank if q["id"] not in DROP]
    for q in bank:
        if q["id"] in FIX:
            q["ref"] = FIX[q["id"]]
    cnt: dict[int, int] = {}
    for ti, level, text, ref in NEW:
        cnt[ti] = cnt.get(ti, 0) + 1
        bank.append({"id": f"t{ti}-n{cnt[ti]}", "topic": names[ti - 1],
                     "level": level, "text": text, "ref": ref})
    bank.sort(key=lambda q: names.index(q["topic"]))   # порядок внутри темы сохраняется

    # варианты билетов: по одному вопросу на тему
    pool = {n: [q for q in bank if q["topic"] == n] for n in names}
    tickets = [{"ticket": v + 1,
                "questions": [pool[n][(v + i) % len(pool[n])] for i, n in enumerate(names)]}
               for v in range(TICKETS)]

    (D / "questions.json").write_text(
        json.dumps(bank, ensure_ascii=False, indent=2), encoding="utf-8")
    (D / "tickets.json").write_text(
        json.dumps(tickets, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"# Варианты экзаменационных билетов: {cfg.exam.subject}", ""]
    for t in tickets:
        lines.append(f"## Билет {t['ticket']}")
        for k, q in enumerate(t["questions"], 1):
            lines.append(f"{k}. [{q['topic']} | {q['level']}] {q['text']}")
            lines.append(f"   Эталон: {q['ref']}")
        lines.append("")
    (D / "tickets.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"Вопросов в банке: {len(bank)} (было {len(json.loads(RAW.read_text(encoding='utf-8')))})")
    for n in names:
        print(f"  {n}: {len(pool[n])}")
    print("Готово: data/questions.json, data/tickets.json, data/tickets.md")


if __name__ == "__main__":
    main()