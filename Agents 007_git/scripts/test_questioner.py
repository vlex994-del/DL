from src.config import load
from src.llm import LLM
from src.agents.questioner import Questioner


def main():
    cfg = load()
    qr = Questioner(LLM(cfg), cfg)
    topic = "Формула Байеса"
    qs = qr.make(topic)
    print(f"\nТема: {topic}. Вопросов: {len(qs)}")
    for i, q in enumerate(qs, 1):
        print(f"\n--- {i}. [{q.level}] ---")
        print(f"вопрос: {q.text}")
        print(f"эталон: {q.ref}")


if __name__ == "__main__":
    main()