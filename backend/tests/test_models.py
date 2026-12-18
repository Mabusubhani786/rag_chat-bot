import asyncio
import json
from collections.abc import Callable, Coroutine
from typing import Any

import httpx
import pytest

from app.core.config import Settings
from app.providers.models import ModelError, draft_answer, embed_text

SETTINGS = Settings(
    _env_file=None,
    qivo_llm_url="http://localhost:8081/v1",
    qivo_llm_model="fixture-llm",
    qivo_embedding_url="http://localhost:8082/v1",
    qivo_embedding_model="fixture-encoder",
)


def run_with_transport[T](
    handler: Callable[[httpx.Request], httpx.Response],
    operation: Callable[[httpx.AsyncClient], Coroutine[Any, Any, T]],
) -> T:
    async def run() -> T:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await operation(client)

    return asyncio.run(run())


def test_embedding_checks_dimensions_and_adds_query_instruction() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/embeddings"
        payload = json.loads(request.content)
        assert payload["model"] == "fixture-encoder"
        assert payload["input"].endswith(": Where is Qivo?")
        return httpx.Response(200, json={"data": [{"embedding": [1.0] * 384}]})

    result = run_with_transport(handle, lambda client: embed_text(client, SETTINGS, "Where is Qivo?", for_search=True))
    assert len(result) == 384


@pytest.mark.parametrize("evidence_id", ["chunk-1", "unknown"])
def test_draft_requires_evidence_ids_from_the_supplied_context(evidence_id: str) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        assert request.url.path == "/v1/chat/completions"
        assert payload["response_format"]["type"] == "json_schema"
        assert "tools" not in payload
        content = json.dumps({"claims": [{"text": "The boat is blue.", "evidence_ids": [evidence_id]}]})
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": content}}]})

    async def operation(client: httpx.AsyncClient) -> None:
        result = await draft_answer(client, SETTINGS, "What color is the boat?", {"chunk-1": "The boat is blue."})
        assert result.claims[0].evidence_ids == ["chunk-1"]

    if evidence_id == "unknown":
        with pytest.raises(ModelError, match="unknown evidence ID"):
            run_with_transport(handle, operation)
    else:
        run_with_transport(handle, operation)


def test_provider_error_omits_response_body() -> None:
    with pytest.raises(ModelError, match=r"^Private model returned HTTP 503$"):
        run_with_transport(
            lambda _: httpx.Response(503, text="private service detail"),
            lambda client: embed_text(client, SETTINGS, "text"),
        )


def test_invalid_embedding_dimension_is_rejected() -> None:
    with pytest.raises(ModelError, match="invalid response"):
        run_with_transport(
            lambda _: httpx.Response(200, json={"data": [{"embedding": [1.0]}]}),
            lambda client: embed_text(client, SETTINGS, "text"),
        )
