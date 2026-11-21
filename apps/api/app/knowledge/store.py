"""Per-user knowledge base: incremental ingest, embedding and retrieval (UPSC mentor, M9c).

- `sync` makes the stored chunks equal to the wanted set (by content hash): new chunks are
  inserted without a vector, chunks no longer wanted are deleted. Idempotent.
- `embed_pending` embeds chunks with no vector (or a vector from another model). The DB
  transaction is committed before every embedding call.
- `search` embeds the query (transaction committed first) and ranks by cosine similarity,
  then fills up from Postgres full-text search, which also covers chunks without vectors.

Every query is scoped to one user and one department.
"""

import hashlib
import re
from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import Float, bindparam, delete, func, literal_column, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.ai import gateway
from app.ai.gateway import GatewayError
from app.models import EMBEDDING_DIMS, KnowledgeChunk, Vector

CHUNK_CHARS = 1500
EMBED_LIMIT = 500  # per call, so one re-index never runs for minutes
MIN_SIMILARITY = 0.15  # drops one-shared-word matches of the mock vectors
MAX_QUERY_WORDS = 30
_WORD = re.compile(r"[a-z0-9]{2,}")
# Constants (not bound parameters) so the expression matches the GIN index in migration 0008.
ENGLISH: ColumnElement[str] = literal_column("'english'::regconfig")
SPACE: ColumnElement[str] = literal_column("' '")

SearchMode = Literal["vector", "keyword", "hybrid", "none"]


@dataclass(frozen=True)
class ChunkIn:
    source_kind: str
    source_ref: str
    title: str
    text: str

    @property
    def content_hash(self) -> str:
        raw = "\x1f".join((self.source_kind, self.source_ref, self.title, self.text))
        return hashlib.sha256(raw.encode()).hexdigest()


def split_text(body: str, limit: int = CHUNK_CHARS) -> list[str]:
    """Split on blank lines into pieces of at most `limit` characters (long paragraphs are
    cut on word boundaries). Empty text gives no pieces."""
    pieces: list[str] = []
    current = ""
    for para in (p.strip() for p in re.split(r"\n\s*\n", body)):
        if not para:
            continue
        while len(para) > limit:
            cut = para.rfind(" ", 0, limit)
            cut = cut if cut > limit // 2 else limit
            if current:
                pieces.append(current)
                current = ""
            pieces.append(para[:cut].strip())
            para = para[cut:].strip()
        if current and len(current) + 2 + len(para) > limit:
            pieces.append(current)
            current = ""
        current = f"{current}\n\n{para}" if current else para
    if current:
        pieces.append(current)
    return pieces


@dataclass(frozen=True)
class SyncResult:
    added: int
    removed: int
    unchanged: int


def _scope(user_id: int, department_id: str) -> list[ColumnElement[bool]]:
    return [KnowledgeChunk.user_id == user_id, KnowledgeChunk.department_id == department_id]


def diff(
    session: Session, user_id: int, department_id: str, wanted: Sequence[ChunkIn]
) -> tuple[list[ChunkIn], list[int], int]:
    """(chunks to add, ids to remove, unchanged count) without changing anything."""
    want = {c.content_hash: c for c in wanted}
    have = {
        content_hash: chunk_id
        for content_hash, chunk_id in session.execute(
            select(KnowledgeChunk.content_hash, KnowledgeChunk.id).where(
                *_scope(user_id, department_id)
            )
        )
    }
    add = [c for h, c in want.items() if h not in have]
    remove = [i for h, i in have.items() if h not in want]
    return add, remove, len(want) - len(add)


def sync(
    session: Session, user_id: int, department_id: str, wanted: Sequence[ChunkIn]
) -> SyncResult:
    add, remove, unchanged = diff(session, user_id, department_id, wanted)
    if remove:
        session.execute(
            delete(KnowledgeChunk).where(
                *_scope(user_id, department_id), KnowledgeChunk.id.in_(remove)
            )
        )
    session.add_all(
        KnowledgeChunk(
            user_id=user_id,
            department_id=department_id,
            source_kind=c.source_kind,
            source_ref=c.source_ref[:100],
            title=c.title[:300],
            text=c.text,
            content_hash=c.content_hash,
        )
        for c in add
    )
    session.commit()
    return SyncResult(added=len(add), removed=len(remove), unchanged=unchanged)


def current_model() -> str | None:
    """The embedding model the configured provider would use (None: no embeddings)."""
    return gateway.embedding_model()


def _needs_vector(model: str | None) -> ColumnElement[bool]:
    if model is None:
        return KnowledgeChunk.embedding.is_(None)
    return or_(KnowledgeChunk.embedding.is_(None), KnowledgeChunk.embedding_model != model)


@dataclass(frozen=True)
class EmbedResult:
    embedded: int
    failed: int
    model: str | None
    error: str | None


def embed_pending(
    session: Session, user_id: int, department_id: str, limit: int = EMBED_LIMIT
) -> EmbedResult:
    model = current_model()
    rows = session.execute(
        select(KnowledgeChunk.id, KnowledgeChunk.title, KnowledgeChunk.text)
        .where(*_scope(user_id, department_id), _needs_vector(model))
        .order_by(KnowledgeChunk.id)
        .limit(limit)
    ).all()
    session.commit()  # never hold a transaction across the embedding call
    if not rows or model is None:
        error = None if model else "This AI provider has no embeddings; keyword search is used."
        return EmbedResult(0, len(rows) if model is None else 0, model, error)
    try:
        result = gateway.embed([f"{r.title}\n{r.text}" for r in rows], "document")
    except GatewayError as exc:
        return EmbedResult(0, len(rows), model, str(exc))
    for row, vector in zip(rows, result.vectors, strict=True):
        chunk = session.get(KnowledgeChunk, row.id)
        if chunk is not None and chunk.user_id == user_id:  # may have been removed meanwhile
            chunk.embedding = vector
            chunk.embedding_model = result.model
    session.commit()
    return EmbedResult(len(rows), 0, result.model, None)


@dataclass(frozen=True)
class Status:
    chunks: int
    embedded: int
    by_kind: dict[str, int]
    model: str | None


def status(session: Session, user_id: int, department_id: str) -> Status:
    model = current_model()
    kinds: Counter[str] = Counter()
    for kind, count in session.execute(
        select(KnowledgeChunk.source_kind, func.count())
        .where(*_scope(user_id, department_id))
        .group_by(KnowledgeChunk.source_kind)
    ):
        kinds[kind] = count
    embedded = session.scalar(
        select(func.count()).where(
            *_scope(user_id, department_id),
            KnowledgeChunk.embedding.is_not(None),
            KnowledgeChunk.embedding_model == model,
        )
    )
    return Status(sum(kinds.values()), int(embedded or 0), dict(kinds), model)


@dataclass(frozen=True)
class Hit:
    chunk: KnowledgeChunk
    score: float  # cosine similarity (vector) or ts_rank (keyword)
    method: Literal["vector", "keyword"]


@dataclass(frozen=True)
class SearchResult:
    hits: list[Hit]
    mode: SearchMode


def keyword_query(query: str) -> str:
    """An OR full-text query of the distinct words (letters/digits only, so it is safe)."""
    words = list(dict.fromkeys(_WORD.findall(query.lower())))[:MAX_QUERY_WORDS]
    return " | ".join(words)


def search(
    session: Session,
    user_id: int,
    department_id: str,
    query: str,
    k: int = 5,
    exclude_kinds: Collection[str] = (),
) -> SearchResult:
    """Top-k chunks for `query`: cosine similarity first, then keyword matches. Commits the
    session before embedding the query; callers should commit again before an AI call."""
    session.commit()
    scope = _scope(user_id, department_id)
    if exclude_kinds:
        scope.append(KnowledgeChunk.source_kind.not_in(list(exclude_kinds)))
    found: list[tuple[int, float, Literal["vector", "keyword"]]] = []

    model = current_model()
    vector: list[float] | None = None
    if model is not None and query.strip():
        try:
            embedded = gateway.embed([query], "query")
            vector, model = embedded.vectors[0], embedded.model
        except GatewayError:
            vector = None
    if vector is not None:
        distance = KnowledgeChunk.embedding.op("<=>", return_type=Float)(
            bindparam("q", vector, type_=Vector(EMBEDDING_DIMS))
        )
        rows = session.execute(
            select(KnowledgeChunk.id, (1 - distance).label("sim"))
            .where(
                *scope,
                KnowledgeChunk.embedding.is_not(None),
                KnowledgeChunk.embedding_model == model,
            )
            .order_by(distance, KnowledgeChunk.id)
            .limit(k)
        ).all()
        found += [(r.id, round(float(r.sim), 4), "vector") for r in rows if r.sim > MIN_SIMILARITY]

    terms = keyword_query(query)
    if len(found) < k and terms:
        tsquery = func.to_tsquery(ENGLISH, bindparam("tsq", terms))
        document = func.to_tsvector(
            ENGLISH, KnowledgeChunk.title.op("||")(SPACE).op("||")(KnowledgeChunk.text)
        )
        rank = func.ts_rank(document, tsquery)
        rows = session.execute(
            select(KnowledgeChunk.id, rank.label("rank"))
            .where(*scope, document.op("@@")(tsquery))
            .order_by(rank.desc(), KnowledgeChunk.id)
            .limit(k * 2)
        ).all()
        seen = {i for i, _, _ in found}
        for r in rows:
            if len(found) == k:
                break
            if r.id not in seen:
                found.append((r.id, round(float(r.rank), 4), "keyword"))

    if not found:
        return SearchResult([], "none")
    chunks = {
        c.id: c
        for c in session.scalars(
            select(KnowledgeChunk).where(
                *_scope(user_id, department_id), KnowledgeChunk.id.in_([i for i, _, _ in found])
            )
        )
    }
    hits = [Hit(chunks[i], score, method) for i, score, method in found if i in chunks]
    methods = {h.method for h in hits}
    mode: SearchMode = "hybrid" if len(methods) == 2 else hits[0].method if hits else "none"
    return SearchResult(hits, mode)
