from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from time import perf_counter
from typing import Any

from app.config import EndpointConfig
from app.conformance import check_cors, check_read_methods, check_websocket_subscription
from app.rpc_client import JsonRpcClient


@dataclass(slots=True)
class EndpointSnapshot:
    name: str
    chain: str
    url: str
    tags: list[str]
    status: str
    chain_id: int | None
    expected_chain_id: int | None
    block_number: int | None
    block_lag: int | None
    syncing: bool | None
    sync_progress_pct: float | None
    peer_count: int | None
    client_version: str | None
    rpc_methods_passed: int
    rpc_methods_failed: int
    rpc_method_results: list[dict[str, object]]
    cors_allowed: bool | None
    cors_message: str | None
    websocket_subscription_ok: bool | None
    websocket_message: str | None
    latency_ms: float | None
    last_checked: str | None
    last_success: str | None
    last_error: str | None
    consecutive_failures: int


@dataclass(slots=True)
class ServiceSummary:
    status: str
    total_endpoints: int
    up_count: int
    degraded_count: int
    down_count: int


def empty_snapshot(endpoint: EndpointConfig) -> EndpointSnapshot:
    return EndpointSnapshot(
        name=endpoint.name,
        chain=endpoint.chain,
        url=endpoint.url,
        tags=list(endpoint.tags),
        status="starting",
        chain_id=None,
        expected_chain_id=endpoint.expected_chain_id,
        block_number=None,
        block_lag=None,
        syncing=None,
        sync_progress_pct=None,
        peer_count=None,
        client_version=None,
        rpc_methods_passed=0,
        rpc_methods_failed=0,
        rpc_method_results=[],
        cors_allowed=None,
        cors_message=None,
        websocket_subscription_ok=None,
        websocket_message=None,
        latency_ms=None,
        last_checked=None,
        last_success=None,
        last_error=None,
        consecutive_failures=0,
    )


def parse_hex_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if not text:
        return None
    try:
        return int(text, 16) if text.startswith("0x") else int(text)
    except ValueError:
        return None


def normalize_syncing(payload: Any) -> tuple[bool | None, float | None]:
    if payload is False:
        return False, None
    if payload is True:
        return True, None
    if not isinstance(payload, dict):
        return None, None

    current_block = parse_hex_int(payload.get("currentBlock"))
    highest_block = parse_hex_int(payload.get("highestBlock"))
    if current_block is None or highest_block in {None, 0}:
        return True, None

    progress_pct = max(0.0, min((current_block / highest_block) * 100, 100.0))
    return True, round(progress_pct, 2)


def check_endpoint(client: JsonRpcClient, endpoint: EndpointConfig) -> EndpointSnapshot:
    checked_at = datetime.now(UTC).isoformat()
    started_at = perf_counter()
    try:
        chain_id = parse_hex_int(client.call(endpoint.url, "eth_chainId"))
        block_number = parse_hex_int(client.call(endpoint.url, "eth_blockNumber"))
        syncing, sync_progress_pct = normalize_syncing(client.call(endpoint.url, "eth_syncing"))
        client_version = client.call_optional(endpoint.url, "web3_clientVersion")
        peer_count = parse_hex_int(client.call_optional(endpoint.url, "net_peerCount"))
        method_results = check_read_methods(client, endpoint.url)
        cors_allowed, cors_message = check_cors(client, endpoint.url, endpoint.cors_origin)
        websocket_subscription_ok, websocket_message = check_websocket_subscription(
            endpoint.ws_url,
            client.timeout,
        )

        issues: list[str] = []
        if endpoint.expected_chain_id is not None and chain_id != endpoint.expected_chain_id:
            issues.append(
                f"Expected chain_id {endpoint.expected_chain_id}, got {chain_id}."
            )
        if syncing is True:
            issues.append("Endpoint reports syncing.")
        failed_critical_methods = [
            item.method for item in method_results if item.critical and not item.passed
        ]
        if failed_critical_methods:
            issues.append(f"Critical RPC methods failed: {', '.join(failed_critical_methods)}.")
        if cors_allowed is False:
            issues.append(cors_message or "CORS preflight failed.")
        if websocket_subscription_ok is False:
            issues.append(websocket_message or "WebSocket subscription check failed.")

        status = "degraded" if issues else "up"
        latency_ms = round((perf_counter() - started_at) * 1000, 2)
        return EndpointSnapshot(
            name=endpoint.name,
            chain=endpoint.chain,
            url=endpoint.url,
            tags=list(endpoint.tags),
            status=status,
            chain_id=chain_id,
            expected_chain_id=endpoint.expected_chain_id,
            block_number=block_number,
            block_lag=None,
            syncing=syncing,
            sync_progress_pct=sync_progress_pct,
            peer_count=peer_count,
            client_version=str(client_version) if client_version is not None else None,
            rpc_methods_passed=sum(item.passed for item in method_results),
            rpc_methods_failed=sum(not item.passed for item in method_results),
            rpc_method_results=[
                {
                    "method": item.method,
                    "passed": item.passed,
                    "critical": item.critical,
                    "latency_ms": item.latency_ms,
                    "message": item.message,
                }
                for item in method_results
            ],
            cors_allowed=cors_allowed,
            cors_message=cors_message,
            websocket_subscription_ok=websocket_subscription_ok,
            websocket_message=websocket_message,
            latency_ms=latency_ms,
            last_checked=checked_at,
            last_success=checked_at,
            last_error=" ".join(issues) if issues else None,
            consecutive_failures=0,
        )
    except Exception as exc:
        latency_ms = round((perf_counter() - started_at) * 1000, 2)
        return EndpointSnapshot(
            name=endpoint.name,
            chain=endpoint.chain,
            url=endpoint.url,
            tags=list(endpoint.tags),
            status="down",
            chain_id=None,
            expected_chain_id=endpoint.expected_chain_id,
            block_number=None,
            block_lag=None,
            syncing=None,
            sync_progress_pct=None,
            peer_count=None,
            client_version=None,
            rpc_methods_passed=0,
            rpc_methods_failed=0,
            rpc_method_results=[],
            cors_allowed=None,
            cors_message=None,
            websocket_subscription_ok=None,
            websocket_message=None,
            latency_ms=latency_ms,
            last_checked=checked_at,
            last_success=None,
            last_error=str(exc),
            consecutive_failures=0,
        )


def apply_block_lag(snapshots: list[EndpointSnapshot]) -> None:
    highest_blocks: dict[str, int] = {}
    for snapshot in snapshots:
        if snapshot.block_number is None:
            continue
        highest_blocks[snapshot.chain] = max(
            highest_blocks.get(snapshot.chain, 0),
            snapshot.block_number,
        )

    for snapshot in snapshots:
        if snapshot.block_number is None:
            snapshot.block_lag = None
            continue
        snapshot.block_lag = highest_blocks[snapshot.chain] - snapshot.block_number


def summarize_snapshots(snapshots: list[EndpointSnapshot]) -> ServiceSummary:
    up_count = sum(1 for item in snapshots if item.status == "up")
    degraded_count = sum(1 for item in snapshots if item.status == "degraded")
    down_count = sum(1 for item in snapshots if item.status == "down")
    total_endpoints = len(snapshots)

    if total_endpoints == 0:
        status = "starting"
    elif down_count == 0 and degraded_count == 0:
        status = "healthy"
    elif up_count == 0 and degraded_count == 0:
        status = "down"
    else:
        status = "degraded"

    return ServiceSummary(
        status=status,
        total_endpoints=total_endpoints,
        up_count=up_count,
        degraded_count=degraded_count,
        down_count=down_count,
    )
