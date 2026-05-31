from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from time import perf_counter
from typing import Any

from app.rpc_client import JsonRpcClient

ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"
ZERO_HASH = "0x" + ("0" * 64)


@dataclass(slots=True)
class MethodResult:
    method: str
    passed: bool
    critical: bool
    latency_ms: float | None
    message: str


def check_read_methods(client: JsonRpcClient, url: str) -> list[MethodResult]:
    probes: list[tuple[str, list[Any], bool]] = [
        ("web3_clientVersion", [], True),
        ("net_version", [], True),
        ("eth_chainId", [], True),
        ("eth_syncing", [], True),
        ("eth_blockNumber", [], True),
        ("eth_getBalance", [ZERO_ADDRESS, "latest"], True),
        ("eth_getTransactionCount", [ZERO_ADDRESS, "latest"], True),
        ("eth_getCode", [ZERO_ADDRESS, "latest"], True),
        ("eth_call", [{"to": ZERO_ADDRESS, "data": "0x"}, "latest"], True),
        ("eth_feeHistory", ["0x1", "latest", []], False),
        ("eth_getLogs", [{"fromBlock": "latest", "toBlock": "latest"}], False),
        ("eth_getTransactionReceipt", [ZERO_HASH], False),
    ]
    results: list[MethodResult] = []
    for method, params, critical in probes:
        try:
            response = client.timed_call(url, method, params)
            results.append(
                MethodResult(
                    method=method,
                    passed=True,
                    critical=critical,
                    latency_ms=response.latency_ms,
                    message="JSON-RPC result received.",
                )
            )
        except Exception as exc:
            results.append(
                MethodResult(
                    method=method,
                    passed=False,
                    critical=critical,
                    latency_ms=None,
                    message=str(exc),
                )
            )
    return results


def check_cors(
    client: JsonRpcClient, url: str, origin: str | None
) -> tuple[bool | None, str | None]:
    if origin is None:
        return None, None
    try:
        allowed, allowed_origin = client.cors_preflight(url, origin)
    except Exception as exc:
        return False, str(exc)
    if allowed:
        return True, f"CORS allows {allowed_origin}."
    return False, f"CORS returned unexpected Access-Control-Allow-Origin: {allowed_origin!r}."


def check_websocket_subscription(
    ws_url: str | None, timeout: float
) -> tuple[bool | None, str | None]:
    if ws_url is None:
        return None, None
    try:
        return asyncio.run(_check_websocket_subscription(ws_url, timeout))
    except Exception as exc:
        return False, str(exc)


async def _check_websocket_subscription(ws_url: str, timeout: float) -> tuple[bool, str]:
    import websockets

    started_at = perf_counter()
    async with websockets.connect(ws_url, open_timeout=timeout, close_timeout=timeout) as socket:
        await socket.send(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "eth_subscribe",
                    "params": ["newHeads"],
                }
            )
        )
        response = json.loads(await asyncio.wait_for(socket.recv(), timeout=timeout))
        subscription_id = response.get("result")
        if not subscription_id:
            return False, f"eth_subscribe failed: {response}"
        await socket.send(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "eth_unsubscribe",
                    "params": [subscription_id],
                }
            )
        )
        unsubscribe = json.loads(await asyncio.wait_for(socket.recv(), timeout=timeout))
        if unsubscribe.get("result") is not True:
            return False, f"eth_unsubscribe failed: {unsubscribe}"
    latency_ms = round((perf_counter() - started_at) * 1000, 2)
    return True, f"eth_subscribe and eth_unsubscribe passed in {latency_ms} ms."
