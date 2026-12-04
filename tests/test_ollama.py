import json

import httpx
import pytest

from devops_ai_companion.ollama import OllamaClient, OllamaError


def test_ollama_generate_returns_model_response():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/generate"
        body = json.loads(request.read())
        assert body["stream"] is False
        assert body["format"] == "json"
        assert body["system"] == "Review system"
        assert body["model"] == "qwen3:8b"
        return httpx.Response(200, json={"response": "  Summary of the review  "})

    client = OllamaClient(
        "http://localhost:11434",
        "qwen3:8b",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.generate("Summarise this report", system="Review system", format="json")

    assert result == {
        "status": "generated",
        "model": "qwen3:8b",
        "response": "Summary of the review",
    }
    client.close()


def test_ollama_connection_error_is_translated():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    client = OllamaClient(
        "http://localhost:11434",
        "qwen3:8b",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(OllamaError, match="Ollama is unavailable"):
        client.generate("Test prompt")

    client.close()


def test_ollama_rejects_empty_prompt():
    client = OllamaClient("http://localhost:11434", "qwen3:8b")

    with pytest.raises(ValueError, match="prompt is required"):
        client.generate("   ")

    client.close()
