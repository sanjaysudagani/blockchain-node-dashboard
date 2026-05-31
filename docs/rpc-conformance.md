# RPC Conformance Checks

## Purpose

`blockchain-node-dashboard` checks more than endpoint reachability. A node may
respond to `eth_blockNumber` and still be unsuitable for a browser wallet, a
dapp backend, or a production RPC gateway.

The dashboard therefore runs safe, read-only JSON-RPC probes and exports
method-level Prometheus metrics.

## Critical Methods

Failure of any critical method marks an endpoint as degraded:

| Method | Why it matters |
|---|---|
| `web3_clientVersion` | Identifies the execution client |
| `net_version` | Confirms the network identifier |
| `eth_chainId` | Prevents chain-routing mistakes |
| `eth_syncing` | Detects nodes that are still catching up |
| `eth_blockNumber` | Confirms block progression |
| `eth_getBalance` | Wallet balance reads |
| `eth_getTransactionCount` | Wallet nonce reads |
| `eth_getCode` | Contract detection |
| `eth_call` | Read-only contract execution |

## Optional Methods

Failure is reported without marking the endpoint down:

| Method | Why it matters |
|---|---|
| `eth_feeHistory` | EIP-1559 fee estimation |
| `eth_getLogs` | Event queries |
| `eth_getTransactionReceipt` | Transaction tracking |

## Optional Browser And WebSocket Checks

Add `cors_origin` when a browser frontend should be allowed to call the RPC
endpoint. Add `ws_url` when the endpoint exposes WebSocket subscriptions.

```json
{
  "name": "ethereum-example",
  "chain": "ethereum",
  "url": "https://eth-rpc.example.com",
  "ws_url": "wss://eth-rpc.example.com/ws",
  "cors_origin": "https://app.example.com",
  "expected_chain_id": 1,
  "enabled": true,
  "tags": ["production"]
}
```

The WebSocket smoke check subscribes and unsubscribes from `newHeads`. It does
not sign or submit transactions.

## Prometheus Metrics

Key metrics:

```text
blockchain_endpoint_up
blockchain_endpoint_latency_seconds
blockchain_endpoint_block_lag
blockchain_endpoint_rpc_method_up
blockchain_endpoint_rpc_method_latency_seconds
blockchain_endpoint_cors_allowed
blockchain_endpoint_websocket_subscription_ok
```

## Safety Boundary

This project intentionally sends read-only requests. Keep signing, private
keys, and write workflows outside this monitor.
