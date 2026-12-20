from src.config import load
from src.llm import LLM
from src.agents.examiner import Examiner
from src.agents.student import Student
from src.state import Question

Q = Question(
    topic="Формула Байеса",
    level="medium",
    text="Запишите формулу Байеса и объясните, что такое априорная и апостериорная вероятность.",
    ref=("P(A|B) = P(B|A)·P(A) / P(B), где P(B) считается по формуле полной вероятности. "
         "Априорная вероятность P(A) — вероятность гипотезы до получения данных; "
         "апостериорная P(A|B) — вероятность гипотезы после наблюдения события B."),
)


def main():
    cfg = load()
    llm = LLM(cfg)
    st, ex = Student(llm, cfg), Examiner(llm, cfg)

    for lvl in ["weak", "medium", "strong"]:
        ans = st.answer(Q, lvl)
        g = ex.grade(Q, ans)
        print(f"\n=== {lvl} ===")
        print(f"ответ: {ans}")
        print(f"оценка: {g.score}/10")
        print(f"пробелы: {g.gaps}")


if __name__ == "__main__":
    main()