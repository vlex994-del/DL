from ..config import Cfg
from ..llm import LLM
from ..state import Expl, Grade, Question

SYSTEM = """Ты — Explainer, преподаватель по предмету «{subject}».
Ты объясняешь тему студенту, который плохо ответил на вопрос.
Правила:
1. simple: объясни суть простыми словами, 3–5 предложений, без лишних терминов.
2. example: один короткий пример с простыми числами; если нужны вычисления,
   считай по шагам и аккуратно.
3. analogy: одна бытовая аналогия.
4. mnemonic: короткая запоминалка (рифма, акроним или образ)
   для главной формулы или идеи.
5. Исправляй именно те пробелы, которые перечислены, и не противоречь эталонному ответу.
Отвечай по-русски."""


class Explainer:
    def __init__(self, llm: LLM, cfg: Cfg):
        self.llm = llm
        self.cfg = cfg

    def explain(self, q: Question, g: Grade) -> Expl:
        """Объяснить тему с учётом пробелов, найденных Examiner'ом."""
        gaps = "; ".join(g.gaps) or "не указаны"
        user = (
            f"Тема: {q.topic}\n"
            f"Вопрос: {q.text}\n"
            f"Эталонный ответ: {q.ref}\n"
            f"Пробелы студента: {gaps}"
        )
        return self.llm.struct(Expl, SYSTEM.format(subject=self.cfg.exam.subject), user)

    def show(self, e: Expl) -> None:
        """Показать объяснение студенту (LLM не нужен)."""
        print(f"\nОбъяснение: {e.simple}")
        print(f"Пример: {e.example}")
        print(f"Аналогия: {e.analogy}")
        print(f"Запоминалка: {e.mnemonic}")