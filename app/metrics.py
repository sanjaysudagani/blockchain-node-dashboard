from prometheus_client import Counter, Gauge

SERVICE_CYCLES_TOTAL = Counter(
    "blockchain_service_cycles_total",
    "Total monitoring cycles completed by the dashboard service.",
)
SERVICE_INTERNAL_ERRORS_TOTAL = Counter(
    "blockchain_service_internal_errors_total",
    "Internal service errors raised by the monitoring loop.",
)
SERVICE_LAST_RUN_TIMESTAMP = Gauge(
    "blockchain_service_last_run_timestamp",
    "Unix timestamp of the last monitoring cycle.",
)
SERVICE_LAST_SUCCESS_TIMESTAMP = Gauge(
    "blockchain_service_last_success_timestamp",
    "Unix timestamp of the last monitoring cycle that completed without an internal exception.",
)
MONITORED_ENDPOINTS_TOTAL = Gauge(
    "blockchain_monitored_endpoints_total",
    "Number of configured endpoints monitored by the service.",
)
HEALTHY_ENDPOINTS_TOTAL = Gauge(
    "blockchain_healthy_endpoints_total",
    "Number of endpoints currently marked healthy.",
)
DEGRADED_ENDPOINTS_TOTAL = Gauge(
    "blockchain_degraded_endpoints_total",
    "Number of endpoints currently marked degraded.",
)
DOWN_ENDPOINTS_TOTAL = Gauge(
    "blockchain_down_endpoints_total",
    "Number of endpoints currently marked down.",
)

ENDPOINT_STATUS_CODE = Gauge(
    "blockchain_endpoint_status_code",
    "Endpoint status code where 0=down, 1=degraded, 2=up.",
    ["endpoint", "chain"],
)
ENDPOINT_UP = Gauge(
    "blockchain_endpoint_up",
    "Whether the endpoint is healthy (1) or not (0).",
    ["endpoint", "chain"],
)
ENDPOINT_LATENCY_SECONDS = Gauge(
    "blockchain_endpoint_latency_seconds",
    "Measured latency for the most recent endpoint check.",
    ["endpoint", "chain"],
)
ENDPOINT_BLOCK_NUMBER = Gauge(
    "blockchain_endpoint_block_number",
    "Latest block number reported by the endpoint.",
    ["endpoint", "chain"],
)
ENDPOINT_BLOCK_LAG = Gauge(
    "blockchain_endpoint_block_lag",
    "Block lag behind the highest observed block on the same chain.",
    ["endpoint", "chain"],
)
ENDPOINT_PEER_COUNT = Gauge(
    "blockchain_endpoint_peer_count",
    "Peer count returned by net_peerCount when available.",
    ["endpoint", "chain"],
)
ENDPOINT_SYNCING = Gauge(
    "blockchain_endpoint_syncing",
    "Whether the endpoint reports syncing (1) or not (0).",
    ["endpoint", "chain"],
)
ENDPOINT_SYNC_PROGRESS_PCT = Gauge(
    "blockchain_endpoint_sync_progress_pct",
    "Sync progress percentage when eth_syncing returns progress details.",
    ["endpoint", "chain"],
)
ENDPOINT_RPC_METHOD_UP = Gauge(
    "blockchain_endpoint_rpc_method_up",
    "Whether a read-only JSON-RPC method check passed (1) or failed (0).",
    ["endpoint", "chain", "method", "critical"],
)
ENDPOINT_RPC_METHOD_LATENCY_SECONDS = Gauge(
    "blockchain_endpoint_rpc_method_latency_seconds",
    "Read-only JSON-RPC method latency in seconds.",
    ["endpoint", "chain", "method", "critical"],
)
ENDPOINT_CORS_ALLOWED = Gauge(
    "blockchain_endpoint_cors_allowed",
    "Whether the configured browser origin passed the CORS preflight check.",
    ["endpoint", "chain"],
)
ENDPOINT_WEBSOCKET_SUBSCRIPTION_OK = Gauge(
    "blockchain_endpoint_websocket_subscription_ok",
    "Whether an eth_subscribe and eth_unsubscribe WebSocket smoke check passed.",
    ["endpoint", "chain"],
)
ENDPOINT_CHECKS_TOTAL = Counter(
    "blockchain_endpoint_checks_total",
    "Total endpoint checks by outcome.",
    ["endpoint", "chain", "status"],
)
ENDPOINT_ISSUES_TOTAL = Counter(
    "blockchain_endpoint_issues_total",
    "Total endpoint issues where the endpoint was degraded or down.",
    ["endpoint", "chain", "status"],
)
