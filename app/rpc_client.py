from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Any

import requests


@dataclass(slots=True)
class RpcResponse:
    result: Any
    latency_ms: float


class RpcError(RuntimeError):
    pass


class JsonRpcClient:
    def __init__(self, timeout: float):
        self.timeout = timeout
        self.session = requests.Session()
        self._request_id = 0

    def _next_request_id(self) -> int:
        self._request_id += 1
        return self._request_id

    def call(self, url: str, method: str, params: list[Any] | None = None) -> Any:
        return self.timed_call(url, method, params).result

    def timed_call(
        self, url: str, method: str, params: list[Any] | None = None
    ) -> RpcResponse:
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or [],
            "id": self._next_request_id(),
        }
        started_at = perf_counter()
        try:
            response = self.session.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise RpcError(f"{method} request failed: {exc}") from exc
        response.raise_for_status()
        try:
            body = response.json()
        except requests.JSONDecodeError as exc:
            raise RpcError(f"{method} returned invalid JSON.") from exc
        if body.get("error"):
            error = body["error"]
            raise RpcError(f"{method} failed: {error.get('code')} {error.get('message')}")
        if "result" not in body:
            raise RpcError(f"{method} did not return a result.")
        return RpcResponse(
            result=body["result"],
            latency_ms=round((perf_counter() - started_at) * 1000, 2),
        )

    def call_optional(self, url: str, method: str, params: list[Any] | None = None) -> Any | None:
        try:
            return self.call(url, method, params)
        except Exception:
            return None

    def cors_preflight(self, url: str, origin: str) -> tuple[bool, str | None]:
        try:
            response = self.session.options(
                url,
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type",
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RpcError(f"CORS preflight failed: {exc}") from exc
        allowed_origin = response.headers.get("Access-Control-Allow-Origin")
        return allowed_origin in {"*", origin}, allowed_origin
