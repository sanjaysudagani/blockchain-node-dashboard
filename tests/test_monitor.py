from app.config import EndpointConfig
from app.monitor import (
    EndpointSnapshot,
    apply_block_lag,
    check_endpoint,
    normalize_syncing,
    parse_hex_int,
    summarize_snapshots,
)
from app.rpc_client import RpcResponse


class FakeRpcClient:
    def __init__(self, values: dict[tuple[str, str], object]):
        self.values = values
        self.timeout = 1.0

    def call(self, url: str, method: str, params: list[object] | None = None) -> object:
        key = (url, method)
        value = self.values[key]
        if isinstance(value, Exception):
            raise value
        return value

    def call_optional(
        self, url: str, method: str, params: list[object] | None = None
    ) -> object | None:
        return self.values.get((url, method))

    def timed_call(
        self, url: str, method: str, params: list[object] | None = None
    ) -> RpcResponse:
        return RpcResponse(result=self.call(url, method, params), latency_ms=1.0)

    def cors_preflight(self, url: str, origin: str) -> tuple[bool, str | None]:
        return True, origin


def make_snapshot(name: str, chain: str, status: str, block_number: int | None) -> EndpointSnapshot:
    return EndpointSnapshot(
        name=name,
        chain=chain,
        url=f"https://{name}.example.com",
        tags=[],
        status=status,
        chain_id=1,
        expected_chain_id=1,
        block_number=block_number,
        block_lag=None,
        syncing=False,
        sync_progress_pct=None,
        peer_count=10,
        client_version="test-client",
        rpc_methods_passed=12,
        rpc_methods_failed=0,
        rpc_method_results=[],
        cors_allowed=None,
        cors_message=None,
        websocket_subscription_ok=None,
        websocket_message=None,
        latency_ms=120.0,
        last_checked="2026-03-02T00:00:00+00:00",
        last_success="2026-03-02T00:00:00+00:00",
        last_error=None,
        consecutive_failures=0,
    )


def test_parse_hex_int_handles_hex_and_plain_text():
    assert parse_hex_int("0x2a") == 42
    assert parse_hex_int("42") == 42
    assert parse_hex_int(None) is None


def test_normalize_syncing_handles_false_and_progress_object():
    assert normalize_syncing(False) == (False, None)
    assert normalize_syncing({"currentBlock": "0x32", "highestBlock": "0x64"}) == (True, 50.0)


def test_apply_block_lag_uses_highest_block_per_chain():
    snapshots = [
        make_snapshot("rpc-a", "ethereum", "up", 100),
        make_snapshot("rpc-b", "ethereum", "up", 97),
        make_snapshot("rpc-c", "base", "up", 200),
    ]
    apply_block_lag(snapshots)
    assert snapshots[0].block_lag == 0
    assert snapshots[1].block_lag == 3
    assert snapshots[2].block_lag == 0


def test_summarize_snapshots_marks_service_degraded_when_any_endpoint_is_down():
    summary = summarize_snapshots(
        [
            make_snapshot("rpc-a", "ethereum", "up", 100),
            make_snapshot("rpc-b", "ethereum", "down", None),
        ]
    )
    assert summary.status == "degraded"
    assert summary.up_count == 1
    assert summary.down_count == 1


def test_check_endpoint_marks_chain_mismatch_as_degraded():
    endpoint = EndpointConfig(
        name="ethereum-publicnode",
        chain="ethereum",
        url="https://ethereum.publicnode.com",
        expected_chain_id=1,
        tags=["demo"],
    )
    client = FakeRpcClient(
        {
            (endpoint.url, "eth_chainId"): "0x2",
            (endpoint.url, "eth_blockNumber"): "0x10",
            (endpoint.url, "eth_syncing"): False,
            (endpoint.url, "web3_clientVersion"): "test-client",
            (endpoint.url, "net_version"): "1",
            (endpoint.url, "net_peerCount"): "0x2c",
            (endpoint.url, "eth_getBalance"): "0x0",
            (endpoint.url, "eth_getTransactionCount"): "0x0",
            (endpoint.url, "eth_getCode"): "0x",
            (endpoint.url, "eth_call"): "0x",
            (endpoint.url, "eth_feeHistory"): {"baseFeePerGas": ["0x1", "0x2"]},
            (endpoint.url, "eth_getLogs"): [],
            (endpoint.url, "eth_getTransactionReceipt"): None,
        }
    )
    snapshot = check_endpoint(client, endpoint)
    assert snapshot.status == "degraded"
    assert snapshot.last_error is not None
    assert "Expected chain_id 1, got 2." in snapshot.last_error
    assert snapshot.rpc_methods_passed == 12
