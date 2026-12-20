from src.config import load
from src.rag import Rag

CHECKS = [
    ("Формула Байеса",
     "тест на болезнь: какова вероятность болезни при положительном результате"),
    ("Закон больших чисел", "неравенство Чебышёва"),
]


def main():
    cfg = load()
    rag = Rag(cfg)
    n = rag.index()
    print(f"Проиндексировано вопросов: {n}")
    print(f"Индекс готов: {rag.ready()}")

    for topic, text in CHECKS:
        print(f"\nЗапрос: [{topic}] {text}")
        for q in rag.similar(topic, text):
            print(f"  - {q['id']} [{q['level']}] {q['text'][:90]}")


if __name__ == "__main__":
    main()