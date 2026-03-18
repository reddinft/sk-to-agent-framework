"""
Semantic cache middleware using Qdrant.

KEY DIFFERENCE from v1 Semantic Kernel:
  v1: cache_seed — exact prompt match only ("2+2" ≠ "two plus two")
  v2: vector similarity — cosine ≥ 0.92 treats semantically equivalent queries as cache hits

MAF streaming note: after call_next(), context.result is a ResponseStream.
Use with_result_hook() to store the response after the stream finalises.
"""
import logging
import os
from typing import Awaitable, Callable
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
from agent_framework import AgentMiddleware, AgentContext, AgentResponse, Message
from agent_framework._types import ResponseStream, AgentResponseUpdate, Content

logger = logging.getLogger(__name__)

COLLECTION_NAME = "tutor_semantic_cache"
SIMILARITY_THRESHOLD = float(os.getenv("SEMANTIC_CACHE_THRESHOLD", "0.92"))
EMBEDDING_MODEL = "text-embedding-3-small"
VECTOR_DIM = 1536


class SemanticCacheMiddleware(AgentMiddleware):
    """
    Semantic caching middleware — Qdrant-backed, cosine similarity.
    On cache hit: short-circuits agent call, returns cached response instantly.
    On cache miss: runs agent, stores response for future hits.
    """

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._openai_client = AsyncOpenAI()
        self._qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        self._qdrant_client = AsyncQdrantClient(url=self._qdrant_url)
        self._initialized = False
        self.cache_hits = 0
        self.cache_misses = 0

    async def _ensure_collection(self):
        if self._initialized:
            return
        try:
            await self._qdrant_client.get_collection(COLLECTION_NAME)
            logger.info(f"Qdrant collection '{COLLECTION_NAME}' already exists")
        except Exception:
            logger.info(f"Creating Qdrant collection '{COLLECTION_NAME}'")
            await self._qdrant_client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
            )
        self._initialized = True

    async def _embed(self, text: str) -> list[float]:
        resp = await self._openai_client.embeddings.create(
            input=text, model=EMBEDDING_MODEL
        )
        return resp.data[0].embedding

    async def _store(self, query: str, embedding: list[float], response_text: str):
        try:
            await self._qdrant_client.upsert(
                collection_name=COLLECTION_NAME,
                points=[PointStruct(
                    id=abs(hash(query)) % (2**31),
                    vector=embedding,
                    payload={"query": query, "response": response_text},
                )],
            )
            logger.debug(f"Cached: {query[:50]}...")
        except Exception as e:
            logger.warning(f"Failed to cache response: {e}")

    async def process(
        self,
        context: AgentContext,
        call_next: Callable[[], Awaitable[None]],
    ) -> None:
        if not self.enabled:
            await call_next()
            return

        try:
            await self._ensure_collection()
        except Exception as e:
            logger.error(f"Qdrant init failed: {e}. Skipping cache.")
            await call_next()
            return

        query = (context.messages[-1].text or "") if context.messages else ""
        if not query:
            await call_next()
            return

        try:
            query_embedding = await self._embed(query)

            results = await self._qdrant_client.query_points(
                collection_name=COLLECTION_NAME,
                query=query_embedding,
                limit=1,
                score_threshold=SIMILARITY_THRESHOLD,
            )

            if results.points:
                hit = results.points[0]
                cached_text = hit.payload.get("response", "")
                logger.info(f"Cache HIT (score={hit.score:.3f}): {query[:50]}")
                self.cache_hits += 1

                # Wrap cached text as ResponseStream so MAF streaming pipeline accepts it
                async def _cached_gen(text=cached_text):
                    yield AgentResponseUpdate(
                        contents=[Content(type="text", text=text)],
                        role="assistant",
                    )

                context.result = ResponseStream(
                    _cached_gen(),
                    finalizer=lambda updates: AgentResponse.from_updates(updates),
                )
                return

            # Cache miss — run agent
            self.cache_misses += 1
            await call_next()

            result = context.result
            if result is None:
                return

            if isinstance(result, ResponseStream):
                # Attach hook: store after stream finalises
                async def _store_hook(response: AgentResponse) -> AgentResponse:
                    text = response.text if hasattr(response, "text") else ""
                    if text:
                        await self._store(query, query_embedding, text)
                    return response
                result.with_result_hook(_store_hook)
            else:
                # Non-streaming: store immediately
                text = result.text if hasattr(result, "text") else ""
                if text:
                    await self._store(query, query_embedding, text)

        except Exception as e:
            logger.error(f"Semantic cache error: {e}. Falling back to agent.")
            if context.result is None:
                await call_next()
