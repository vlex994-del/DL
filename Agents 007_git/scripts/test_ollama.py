"""Проверка связи с Ollama тестовым запросом"""
from pydantic import BaseModel
from src.config import load
from src.llm import LLM


class Ping(BaseModel):
    ok: bool
    msg: str


def main():
    cfg = load()
    print(f"Модель: {cfg.llm.model}")
    llm = LLM(cfg)
    try:
        t = llm.text("Отвечай кратко, по-русски.",
                     "Одним предложением: что такое условная вероятность?")
        print(f"\n[text] {t}")
        p = llm.struct(Ping, "Верни JSON: ok=true, msg — короткое приветствие.",
                       "Проверка связи.")
    except Exception as e:
        print(f"\n✗ Ошибка: {e}\nПроверь, что Ollama запущена и модель скачана (ollama list).")
        return
    print(f"\n[struct] ok={p.ok}, msg={p.msg}")
    print("\n Ollama отвечает и поддерживает structured output" if p.ok
          else "\n structured output не сработал")


if __name__ == "__main__":
    main()