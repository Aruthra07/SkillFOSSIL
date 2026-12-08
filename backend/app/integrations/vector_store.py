import json
import math
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.ai_service import ai_service, tokenize
from app.models.memory_echo import SemanticChunk


def _cosine(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class VectorStore:
    """Semantic retrieval over SemanticChunk with strict owner/visibility enforcement."""

    def status_info(self) -> Dict[str, Any]:
        return {
            "provider": "qdrant" if settings.QDRANT_URL else "sqlalchemy_semantic_index",
            "qdrant_configured": bool(settings.QDRANT_URL),
            "pgvector_ready": settings.DATABASE_URL.startswith("postgresql"),
        }

    def index_chunk(
        self,
        db: Session,
        module: str,
        ref_id: str,
        text: str,
        visibility: str,
        owner_id: Optional[str] = None,
        timestamp_sec: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> SemanticChunk:
        embedding = ai_service.generate_embedding(text)
        chunk = SemanticChunk(
            owner_id=owner_id,
            module=module,
            ref_id=ref_id,
            visibility=visibility,
            chunk_text=text,
            timestamp_sec=timestamp_sec,
            embedding_json=json.dumps(embedding),
            metadata_json=json.dumps(metadata or {}),
        )
        db.add(chunk)
        return chunk

    def search(
        self,
        db: Session,
        query: str,
        current_user_id: Optional[str],
        modules: Optional[List[str]] = None,
        include_private_owned: bool = True,
        limit: int = 12,
    ) -> List[Dict[str, Any]]:
        q = db.query(SemanticChunk)
        if modules:
            q = q.filter(SemanticChunk.module.in_(modules))

        if current_user_id and include_private_owned:
            q = q.filter(
                (SemanticChunk.visibility == "public") | (SemanticChunk.owner_id == current_user_id)
            )
        else:
            q = q.filter(SemanticChunk.visibility == "public")

        rows = q.all()
        if not rows or not query.strip():
            return []

        q_tokens = set(tokenize(query))
        q_lower = query.lower().strip()
        q_emb = ai_service.generate_embedding(query)

        scored: List[Dict[str, Any]] = []
        for row in rows:
            text_lower = row.chunk_text.lower()
            r_tokens = set(tokenize(row.chunk_text))
            lexical = len(q_tokens & r_tokens) / max(1, len(q_tokens))
            exact_bonus = 0.35 if q_lower in text_lower else 0.0
            try:
                r_emb = json.loads(row.embedding_json)
            except Exception:
                r_emb = []
            vec_sim = max(0.0, _cosine(q_emb, r_emb))
            # Avoid noisy false positives from weak 64-d n-gram similarity when zero lexical tokens matched
            if lexical == 0.0 and exact_bonus == 0.0 and vec_sim < 0.45:
                continue
            score = round(0.55 * lexical + 0.35 * vec_sim + exact_bonus, 4)
            if score > 0.12:
                scored.append(
                    {
                        "chunk_id": row.id,
                        "module": row.module,
                        "ref_id": row.ref_id,
                        "visibility": row.visibility,
                        "text": row.chunk_text,
                        "timestamp_sec": row.timestamp_sec,
                        "score": min(0.99, score),
                        "metadata": json.loads(row.metadata_json or "{}"),
                    }
                )

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]


vector_store = VectorStore()
