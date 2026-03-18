"""
Semantic cache middleware using Qdrant.
Caches agent responses by embedding similarity.
On cache hit (>0.92 cosine), returns cached response without calling agent.
"""
import logging
import os
from typing import Awaitable, Callable
import numpy as np
from openai import AsyncOpenAI
from qdrant_client.async_client import AsyncQdrantClient
from agent_framework import AgentMiddleware, AgentContext, AgentResponse, Message

logger = logging.getLogger(__name__)

COLLECTION_NAME = "tutor_semantic_cache"
SIMILARITY_THRESHOLD = float(os.getenv("SEMANTIC_CACHE_THRESHOLD", "0.92"))
EMBEDDING_MODEL = "text-embedding-3-small"


class SemanticCacheMiddleware(AgentMiddleware):
    """
    Semantic caching middleware using Qdrant.
    Embeds queries and checks for similar cached responses.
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
        """Create Qdrant collection if it doesn't exist."""
        if self._initialized:
            return
        
        try:
            await self._qdrant_client.get_collection(COLLECTION_NAME)
            logger.info(f"Qdrant collection '{COLLECTION_NAME}' already exists")
        except Exception:
            logger.info(f"Creating Qdrant collection '{COLLECTION_NAME}'")
            await self._qdrant_client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config={
                    "size": 1536,  # text-embedding-3-small size
                    "distance": "Cosine",
                },
            )
        
        self._initialized = True

    async def _embed(self, text: str) -> list[float]:
        """Embed text using OpenAI."""
        resp = await self._openai_client.embeddings.create(
            input=text,
            model=EMBEDDING_MODEL,
        )
        return resp.data[0].embedding

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two embedding vectors."""
        a_arr = np.array(a)
        b_arr = np.array(b)
        return float(
            np.dot(a_arr, b_arr) / (np.linalg.norm(a_arr) * np.linalg.norm(b_arr))
        )

    async def process(
        self,
        context: AgentContext,
        call_next: Callable[[], Awaitable[None]],
    ) -> None:
        """Check cache before running agent, store result after."""
        if not self.enabled:
            await call_next()
            return

        try:
            await self._ensure_collection()
        except Exception as e:
            logger.error(f"Failed to initialize Qdrant: {e}. Skipping cache.")
            await call_next()
            return

        # Extract query from context
        query = ""
        if context.messages:
            query = context.messages[-1].text or ""

        if not query:
            await call_next()
            return

        try:
            # Check cache
            query_embedding = await self._embed(query)
            
            search_results = await self._qdrant_client.search(
                collection_name=COLLECTION_NAME,
                query_vector=query_embedding,
                limit=1,
                score_threshold=SIMILARITY_THRESHOLD,
            )

            if search_results:
                # Cache hit
                cached_response = search_results[0].payload.get("response", "")
                similarity = search_results[0].score
                logger.info(
                    f"Cache HIT (similarity={similarity:.3f}): {query[:50]}..."
                )
                self.cache_hits += 1
                
                context.result = AgentResponse(
                    messages=[
                        Message("assistant", [cached_response]),
                        Message("system", [f"[cached response, similarity={similarity:.2f}]"])
                    ]
                )
                return

            # Cache miss: run agent
            self.cache_misses += 1
            await call_next()

            # Store result in cache
            if context.result and context.result.messages:
                response_text = context.result.messages[0].text or ""
                if response_text:
                    try:
                        await self._qdrant_client.upsert(
                            collection_name=COLLECTION_NAME,
                            points=[
                                {
                                    "id": hash(query) % (2**31),  # Simple ID generation
                                    "vector": query_embedding,
                                    "payload": {
                                        "query": query,
                                        "response": response_text,
                                    },
                                }
                            ],
                        )
                        logger.debug(f"Cached response for: {query[:50]}...")
                    except Exception as e:
                        logger.warning(f"Failed to cache response: {e}")

        except Exception as e:
            logger.error(f"Semantic cache error: {e}. Falling back to agent.")
            await call_next()
