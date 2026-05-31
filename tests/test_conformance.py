from app.conformance import check_cors, check_read_methods
from app.rpc_client import RpcResponse


class FakeRpcClient:
    def __init__(self, failures: set[str] | None = None):
        self.failures = failures or set()

    def timed_call(
        self, url: str, method: str, params: list[object] | None = None
    ) -> RpcResponse:
        if method in self.failures:
            raise RuntimeError(f"{method} disabled")
        return RpcResponse(result=_result_for(method), latency_ms=2.5)

    def cors_preflight(self, url: str, origin: str) -> tuple[bool, str | None]:
        return True, origin


def _result_for(method: str) -> object:
    if method in {"eth_getLogs"}:
        return []
    if method == "eth_getTransactionReceipt":
        return None
    if method == "eth_feeHistory":
        return {"baseFeePerGas": ["0x1", "0x2"]}
    if method == "eth_syncing":
        return False
    return "0x1"


def test_read_only_conformance_checks_standard_dapp_methods():
    results = check_read_methods(FakeRpcClient(), "https://rpc.example")
    assert len(results) == 12
    assert all(result.passed for result in results)
    assert {result.method for result in results} >= {
        "eth_chainId",
        "eth_blockNumber",
        "eth_getBalance",
        "eth_call",
        "eth_feeHistory",
    }


def test_failed_critical_method_is_exposed():
    results = check_read_methods(
        FakeRpcClient(failures={"eth_getBalance"}),
        "https://rpc.example",
    )
    balance = next(result for result in results if result.method == "eth_getBalance")
    assert balance.critical is True
    assert balance.passed is False


def test_cors_check_is_skipped_when_origin_is_not_configured():
    assert check_cors(FakeRpcClient(), "https://rpc.example", None) == (None, None)


def test_cors_check_reports_allowed_origin():
    assert check_cors(FakeRpcClient(), "https://rpc.example", "https://app.example") == (
        True,
        "CORS allows https://app.example.",
    )
