from src.config import load
from src.llm import LLM
from src.agents.examiner import Examiner
from src.agents.explainer import Explainer
from src.state import Question

Q = Question(
    topic="Формула Байеса",
    level="medium",
    text="Запишите формулу Байеса и объясните, что такое априорная и апостериорная вероятность.",
    ref=("P(A|B) = P(B|A)·P(A) / P(B), где P(B) считается по формуле полной вероятности. "
         "Априорная вероятность P(A) — вероятность гипотезы до получения данных; "
         "апостериорная P(A|B) — вероятность гипотезы после наблюдения события B."),
)

BAD = ("Формула Байеса — это когда складываем все вероятности и делим на количество "
       "событий. Апостериорная — это самая последняя.")


def main():
    cfg = load()
    llm = LLM(cfg)
    ex, expl = Examiner(llm, cfg), Explainer(llm, cfg)

    g = ex.grade(Q, BAD)
    print(f"Оценка Examiner: {g.score}/10")
    print(f"Пробелы: {g.gaps}")

    if g.score < cfg.rules.pass_score:
        print("\nОценка ниже порога, вызываю Explainer...")
        expl.show(expl.explain(Q, g))
    else:
        print("\nОценка выше порога, Explainer не нужен (для этого теста это странно).")


if __name__ == "__main__":
    main()