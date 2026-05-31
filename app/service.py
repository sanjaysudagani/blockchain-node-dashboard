from __future__ import annotations

import logging
import threading
from copy import deepcopy
from dataclasses import asdict, dataclass
from time import time

from app.config import Settings
from app.metrics import (
    DEGRADED_ENDPOINTS_TOTAL,
    DOWN_ENDPOINTS_TOTAL,
    ENDPOINT_BLOCK_LAG,
    ENDPOINT_BLOCK_NUMBER,
    ENDPOINT_CHECKS_TOTAL,
    ENDPOINT_CORS_ALLOWED,
    ENDPOINT_ISSUES_TOTAL,
    ENDPOINT_LATENCY_SECONDS,
    ENDPOINT_PEER_COUNT,
    ENDPOINT_RPC_METHOD_LATENCY_SECONDS,
    ENDPOINT_RPC_METHOD_UP,
    ENDPOINT_STATUS_CODE,
    ENDPOINT_SYNC_PROGRESS_PCT,
    ENDPOINT_SYNCING,
    ENDPOINT_UP,
    ENDPOINT_WEBSOCKET_SUBSCRIPTION_OK,
    HEALTHY_ENDPOINTS_TOTAL,
    MONITORED_ENDPOINTS_TOTAL,
    SERVICE_CYCLES_TOTAL,
    SERVICE_INTERNAL_ERRORS_TOTAL,
    SERVICE_LAST_RUN_TIMESTAMP,
    SERVICE_LAST_SUCCESS_TIMESTAMP,
)
from app.monitor import (
    EndpointSnapshot,
    apply_block_lag,
    check_endpoint,
    empty_snapshot,
    summarize_snapshots,
)
from app.rpc_client import JsonRpcClient
from app.storage import append_jsonl, read_recent_jsonl

STATUS_CODE = {
    "down": 0,
    "degraded": 1,
    "up": 2,
    "starting": -1,
}


@dataclass(slots=True)
class DashboardState:
    status: str
    total_endpoints: int
    up_count: int
    degraded_count: int
    down_count: int
    last_run: str | None
    last_success: str | None
    last_error: str | None
    cycle_count: int


class BlockchainNodeDashboardService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = JsonRpcClient(timeout=settings.request_timeout_seconds)
        self.logger = logging.getLogger("blockchain-node-dashboard")
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._endpoint_state = {
            endpoint.name: empty_snapshot(endpoint)
            for endpoint in self.settings.endpoints
        }
        self._state = DashboardState(
            status="starting",
            total_endpoints=len(self.settings.endpoints),
            up_count=0,
            degraded_count=0,
            down_count=0,
            last_run=None,
            last_success=None,
            last_error=None,
            cycle_count=0,
        )

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self.run_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)

    def run_forever(self) -> None:
        self.logger.info(
            "Starting dashboard service with %s endpoints and poll interval=%ss",
            len(self.settings.endpoints),
            self.settings.poll_interval_seconds,
        )
        while not self._stop_event.is_set():
            self.run_cycle()
            self._stop_event.wait(self.settings.poll_interval_seconds)

    def run_cycle(self) -> None:
        previous_state = self._endpoint_state
        previous_last_success = self._state.last_success
        snapshots: list[EndpointSnapshot] = []
        try:
            for endpoint in self.settings.endpoints:
                previous_snapshot = previous_state.get(endpoint.name, empty_snapshot(endpoint))
                current_snapshot = check_endpoint(self.client, endpoint)
                if current_snapshot.status == "down":
                    current_snapshot.consecutive_failures = (
                        previous_snapshot.consecutive_failures + 1
                    )
                    current_snapshot.last_success = previous_snapshot.last_success
                else:
                    current_snapshot.consecutive_failures = 0
                snapshots.append(current_snapshot)

            apply_block_lag(snapshots)
            summary = summarize_snapshots(snapshots)
            issue_messages = [
                f"{item.name}: {item.last_error or item.status}"
                for item in snapshots
                if item.status != "up"
            ]
            last_error = issue_messages[0] if issue_messages else None

            self._record_events(previous_state, snapshots)
            self._update_metrics(snapshots, summary)

            cycle_timestamp = snapshots[-1].last_checked if snapshots else None
            last_success = cycle_timestamp if summary.status != "down" else previous_last_success
            with self._lock:
                self._endpoint_state = {item.name: item for item in snapshots}
                self._state.status = summary.status
                self._state.total_endpoints = summary.total_endpoints
                self._state.up_count = summary.up_count
                self._state.degraded_count = summary.degraded_count
                self._state.down_count = summary.down_count
                self._state.last_run = cycle_timestamp
                self._state.last_success = last_success
                self._state.last_error = last_error
                self._state.cycle_count += 1
        except Exception as exc:  # pragma: no cover - defensive guard
            self.logger.exception("Dashboard cycle failed: %s", exc)
            SERVICE_INTERNAL_ERRORS_TOTAL.inc()
            with self._lock:
                self._state.status = "down"
                self._state.last_error = str(exc)

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            state_data = deepcopy(asdict(self._state))
            endpoint_data = [deepcopy(asdict(item)) for item in self._endpoint_state.values()]
        endpoint_data.sort(key=lambda item: (item["chain"], item["name"]))
        state_data["endpoints"] = endpoint_data
        state_data["recent_events"] = read_recent_jsonl(self.settings.data_path, limit=20)
        state_data["config"] = self.settings.public_dict()
        return state_data

    def _record_events(
        self,
        previous_state: dict[str, EndpointSnapshot],
        snapshots: list[EndpointSnapshot],
    ) -> None:
        for snapshot in snapshots:
            previous_snapshot = previous_state.get(snapshot.name)
            if previous_snapshot is None:
                continue
            if (
                previous_snapshot.status == snapshot.status
                and previous_snapshot.last_error == snapshot.last_error
            ):
                continue
            append_jsonl(
                self.settings.data_path,
                {
                    "timestamp": snapshot.last_checked,
                    "endpoint": snapshot.name,
                    "chain": snapshot.chain,
                    "old_status": previous_snapshot.status,
                    "new_status": snapshot.status,
                    "old_error": previous_snapshot.last_error,
                    "new_error": snapshot.last_error,
                    "block_number": snapshot.block_number,
                    "block_lag": snapshot.block_lag,
                },
            )

    def _update_metrics(self, snapshots: list[EndpointSnapshot], summary: object) -> None:
        MONITORED_ENDPOINTS_TOTAL.set(summary.total_endpoints)
        HEALTHY_ENDPOINTS_TOTAL.set(summary.up_count)
        DEGRADED_ENDPOINTS_TOTAL.set(summary.degraded_count)
        DOWN_ENDPOINTS_TOTAL.set(summary.down_count)
        SERVICE_CYCLES_TOTAL.inc()
        SERVICE_LAST_RUN_TIMESTAMP.set(time())
        if summary.status != "down":
            SERVICE_LAST_SUCCESS_TIMESTAMP.set(time())

        for snapshot in snapshots:
            labels = {
                "endpoint": snapshot.name,
                "chain": snapshot.chain,
            }
            ENDPOINT_STATUS_CODE.labels(**labels).set(STATUS_CODE[snapshot.status])
            ENDPOINT_UP.labels(**labels).set(1 if snapshot.status == "up" else 0)
            ENDPOINT_LATENCY_SECONDS.labels(**labels).set(
                snapshot.latency_ms / 1000 if snapshot.latency_ms is not None else float("nan")
            )
            ENDPOINT_BLOCK_NUMBER.labels(**labels).set(
                snapshot.block_number if snapshot.block_number is not None else float("nan")
            )
            ENDPOINT_BLOCK_LAG.labels(**labels).set(
                snapshot.block_lag if snapshot.block_lag is not None else float("nan")
            )
            ENDPOINT_PEER_COUNT.labels(**labels).set(
                snapshot.peer_count if snapshot.peer_count is not None else float("nan")
            )
            ENDPOINT_SYNCING.labels(**labels).set(
                1
                if snapshot.syncing is True
                else (0 if snapshot.syncing is False else float("nan"))
            )
            ENDPOINT_SYNC_PROGRESS_PCT.labels(**labels).set(
                snapshot.sync_progress_pct
                if snapshot.sync_progress_pct is not None
                else float("nan")
            )
            ENDPOINT_CORS_ALLOWED.labels(**labels).set(
                1
                if snapshot.cors_allowed is True
                else (0 if snapshot.cors_allowed is False else float("nan"))
            )
            ENDPOINT_WEBSOCKET_SUBSCRIPTION_OK.labels(**labels).set(
                1
                if snapshot.websocket_subscription_ok is True
                else (
                    0
                    if snapshot.websocket_subscription_ok is False
                    else float("nan")
                )
            )
            for method_result in snapshot.rpc_method_results:
                method_labels = {
                    **labels,
                    "method": str(method_result["method"]),
                    "critical": str(method_result["critical"]).lower(),
                }
                ENDPOINT_RPC_METHOD_UP.labels(**method_labels).set(
                    1 if method_result["passed"] else 0
                )
                ENDPOINT_RPC_METHOD_LATENCY_SECONDS.labels(**method_labels).set(
                    float(method_result["latency_ms"]) / 1000
                    if method_result["latency_ms"] is not None
                    else float("nan")
                )
            ENDPOINT_CHECKS_TOTAL.labels(
                endpoint=snapshot.name,
                chain=snapshot.chain,
                status=snapshot.status,
            ).inc()
            if snapshot.status != "up":
                ENDPOINT_ISSUES_TOTAL.labels(
                    endpoint=snapshot.name,
                    chain=snapshot.chain,
                    status=snapshot.status,
                ).inc()
