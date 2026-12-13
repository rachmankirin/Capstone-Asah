"""Startup factory for a reusable SOP RAG provider."""

import asyncio

from pathlib import Path
from typing import TypeVar

from app.services.sop_generation_adapter import (
    SopGenerationAdapter,
    ValidatingFailoverProvider,
)
from app.services.sop_rag_provider import (
    SopRagProvider,
    SopResultFactory,
)
from app.services.sop_rag_service import SopRagService
from app.services.sop_retrieval_service import (
    SopRetrievalService,
)


ResultT = TypeVar("ResultT")

WARMUP_QUERY = "Prosedur operasional toko"


async def build_sop_rag_provider(
    index_path: str | Path,
    *,
    failover: ValidatingFailoverProvider,
    result_factory: SopResultFactory[ResultT],
) -> SopRagProvider[ResultT]:
    """Build and warm a RAG provider once per application lifespan.

    The caller owns the provider lifecycle and must reuse the
    returned instance across requests.

    Startup does not call either generation provider.
    Initialization errors propagate to the lifecycle owner.
    """

    generation = SopGenerationAdapter(failover)

    if not callable(result_factory):
        raise TypeError("SOP result factory must be callable.")

    def initialize_retrieval() -> SopRetrievalService:
        retrieval = SopRetrievalService.from_existing_index(
            str(index_path)
        )

        warmup = retrieval.retrieve(WARMUP_QUERY)

        if not warmup:
            raise RuntimeError(
                "SOP retrieval warmup returned no context."
            )

        return retrieval

    retrieval = await asyncio.to_thread(
        initialize_retrieval
    )

    rag_service = SopRagService(
        retrieval=retrieval,
        generate=generation,
    )

    return SopRagProvider(
        rag_service=rag_service,
        result_factory=result_factory,
    )