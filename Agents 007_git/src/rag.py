import atexit
import json
from pathlib import Path

from langchain_ollama import OllamaEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import (Distance, FieldCondition, Filter, MatchValue,
                                  PointStruct, VectorParams)

from .config import Cfg

DB = "data/qdrant"
SRC = "data/questions.json"
DOC, QRY = "search_document: ", "search_query: "   # префиксы, которые ждёт nomic-embed-text


class Rag:
    def __init__(self, cfg: Cfg):
        self.cfg = cfg
        self.emb = OllamaEmbeddings(model=cfg.rag.embed)
        self.db = QdrantClient(path=DB)     # локальный режим: без Docker и сервера
        self.coll = cfg.rag.coll
        atexit.register(self.close)

    def close(self) -> None:
        """Закрыть локальную базу до завершения Python (иначе на Windows шумное сообщение)."""
        try:
            self.db.close()
        except Exception:
            pass

    def index(self, src: str = SRC) -> int:
        """Заново построить индекс из банка вопросов. Возвращает число вопросов."""
        qs = json.loads(Path(src).read_text(encoding="utf-8"))
        vecs = self.emb.embed_documents([DOC + f"{q['topic']}. {q['text']}" for q in qs])
        if self.db.collection_exists(self.coll):
            self.db.delete_collection(self.coll)
        self.db.create_collection(
            self.coll,
            vectors_config=VectorParams(size=len(vecs[0]), distance=Distance.COSINE))
        self.db.upsert(self.coll, points=[
            PointStruct(id=i, vector=v, payload=q)
            for i, (q, v) in enumerate(zip(qs, vecs))])
        return len(qs)

    def ready(self) -> bool:
        """Есть ли готовый непустой индекс."""
        return (self.db.collection_exists(self.coll)
                and self.db.count(self.coll).count > 0)

    def similar(self, topic: str, text: str = "", k: int | None = None,
                level: str | None = None) -> list[dict]:
        """Похожие вопросы прошлых экзаменов по той же теме (с эталонами).

        level: если задан, ищем только среди вопросов этого уровня.
        """
        k = k or self.cfg.rag.top_k
        vec = self.emb.embed_query(QRY + (text or topic))
        must = [FieldCondition(key="topic", match=MatchValue(value=topic))]
        if level:
            must.append(FieldCondition(key="level", match=MatchValue(value=level)))
        flt = Filter(must=must)
        try:
            res = self.db.query_points(
                self.coll, query=vec, query_filter=flt, limit=k).points
        except AttributeError:              # старые версии qdrant-client
            res = self.db.search(
                self.coll, query_vector=vec, query_filter=flt, limit=k)
        return [p.payload for p in res]