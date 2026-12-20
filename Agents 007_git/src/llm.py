import os
import re
import time
from typing import Type, TypeVar
from pydantic import BaseModel
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

from .config import Cfg

# Ollama работает локально: запросы к localhost не должны идти через прокси или VPN
os.environ["NO_PROXY"] = "localhost,127.0.0.1," + os.environ.get("NO_PROXY", "")

T = TypeVar("T", bound=BaseModel)

# иероглифы (китайский, японский, корейский): Qwen иногда переходит на них посреди ответа
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
RU = ("\nПиши только по-русски. Иероглифы и слова на китайском, японском, корейском запрещены."
      "\nФормулы пиши обычным текстом, например: P(A|B) = P(B|A)*P(A)/P(B), S_n = (X1+...+Xn)/n. "
      "Не используй LaTeX, знаки доллара и обратные слэши.")


class LLM:
    def __init__(self, cfg: Cfg):
        self.m = ChatOllama(model=cfg.llm.model, temperature=cfg.llm.temp)

    def struct(self, schema: Type[T], system: str, user: str, retries: int = 4) -> T:
        """Ответ LLM, разобранный в Pydantic-модель.

        Сообщения передаются напрямую, а не через ChatPromptTemplate:
        фигурные скобки в ответах студента и формулах не ломают шаблон.
        Повторы нужны, потому что локальные модели иногда дают None, битый JSON
        или иероглифы. Если Ollama вернула ошибку (пустой поток, обрыв связи),
        ждём с нарастающей паузой: сервер мог перезапуститься.
        Если все попытки с иероглифами, возвращаем последний ответ.
        """
        m = self.m.with_structured_output(schema)
        msgs = [SystemMessage(content=system + RU), HumanMessage(content=user)]
        err: Exception | None = None
        last = None
        for k in range(retries + 1):
            try:
                r = m.invoke(msgs)
            except Exception as e:
                err = e
                time.sleep(10 * (k + 1))
                continue
            if r is None:
                continue
            last = r
            if not CJK.search(str(r.model_dump())):
                return r
        if last is not None:
            return last
        raise RuntimeError("LLM не вернула валидный ответ") from err

    def text(self, system: str, user: str, retries: int = 2) -> str:
        msgs = [SystemMessage(content=system + RU), HumanMessage(content=user)]
        out = ""
        for _ in range(retries + 1):
            out = self.m.invoke(msgs).content
            if not CJK.search(out):
                break
        return out