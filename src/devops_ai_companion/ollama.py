from __future__ import annotations

from typing import Any

import httpx


class OllamaError(RuntimeError):
    """Raised when the optional local Ollama service is unavailable."""


class OllamaClient:
    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        client: httpx.Client | None = None,
        timeout: float = 30.0,
    ) -> None:
        if not base_url.strip():
            raise ValueError("base_url is required")
        if not model.strip():
            raise ValueError("model is required")

        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client = client or httpx.Client(timeout=timeout)

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        format: str | dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not prompt.strip():
            raise ValueError("prompt is required")

        body: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            body["system"] = system
        if format:
            body["format"] = format

        try:
            response = self._client.post(f"{self.base_url}/api/generate", json=body)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            raise OllamaError(f"Ollama request failed with HTTP {exc.response.status_code}") from exc
        except (httpx.RequestError, ValueError) as exc:
            raise OllamaError("Ollama is unavailable") from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("response"), str):
            raise OllamaError("Ollama returned an unexpected response")

        return {
            "status": "generated",
            "model": self.model,
            "response": payload["response"].strip(),
        }

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "OllamaClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
