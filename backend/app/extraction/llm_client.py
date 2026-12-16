"""Client for a loopback schema-capable Chat Completions server."""

import json
from http.client import HTTPConnection, HTTPException
from math import isfinite
from urllib.parse import urlsplit


DEFAULT_URL = "http://127.0.0.1:8080/v1"
MAX_RESPONSE_BYTES = 1024 * 1024


class LlmExtractionError(ValueError):
    """An LLM extraction attempt did not produce a usable result."""


class LocalLlmClient:
    def __init__(self, model: str, url: str = DEFAULT_URL, timeout: float = 120):
        endpoint = urlsplit(url)
        if (
            endpoint.scheme != "http"
            or endpoint.hostname not in ("127.0.0.1", "::1", "localhost")
            or endpoint.username is not None
            or endpoint.query
            or endpoint.fragment
            or endpoint.path.rstrip("/") != "/v1"
        ):
            raise LlmExtractionError(
                "The LLM URL must be an HTTP loopback URL ending in /v1"
            )
        if not model.strip():
            raise LlmExtractionError(
                "Set ONCOTRACK_LLM_MODEL to the server's model name"
            )
        if not isfinite(timeout) or timeout <= 0:
            raise LlmExtractionError(
                "The LLM timeout must be a positive number of seconds"
            )
        self.host = endpoint.hostname
        self.port = endpoint.port
        self.model = model.strip()
        self.timeout = timeout

    def complete(self, messages: list[dict[str, str]], schema: dict) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "temperature": 0,
                "max_tokens": 4096,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "oncotrack_report",
                        "strict": True,
                        "schema": schema,
                    },
                },
            },
            ensure_ascii=False,
        ).encode("utf-8")
        connection = HTTPConnection(self.host, self.port, timeout=self.timeout)
        try:
            connection.request(
                "POST",
                "/v1/chat/completions",
                body=payload,
                headers={"Content-Type": "application/json"},
            )
            response = connection.getresponse()
            if response.status != 200:
                raise LlmExtractionError(
                    f"The local LLM server returned HTTP {response.status}"
                )
            body = response.read(MAX_RESPONSE_BYTES + 1)
        except TimeoutError:
            raise LlmExtractionError("The local LLM request timed out") from None
        except (OSError, HTTPException):
            raise LlmExtractionError(
                "Could not read a response from the local LLM server"
            ) from None
        finally:
            connection.close()

        if len(body) > MAX_RESPONSE_BYTES:
            raise LlmExtractionError("The local LLM response exceeds the size limit")
        try:
            [choice] = json.loads(body)["choices"]
            content = choice["message"]["content"]
            reason = choice["finish_reason"]
        except (ValueError, TypeError, KeyError):
            raise LlmExtractionError(
                "The local LLM server returned an invalid response"
            ) from None
        if reason != "stop" or not isinstance(content, str) or not content.strip():
            raise LlmExtractionError(
                "The local LLM did not return a complete JSON answer"
            )
        return content
