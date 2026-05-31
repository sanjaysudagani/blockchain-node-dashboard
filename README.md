# Blockchain Node Dashboard

Open-source EVM JSON-RPC readiness and observability service for node operators,
platform engineers, and dapp teams.

This repository monitors EVM-compatible RPC endpoints continuously. It runs a
Python monitoring API, exercises safe read-only JSON-RPC methods used by wallets
and dapps, exposes Prometheus metrics, and includes a ready-to-use Grafana
dashboard.

## Why This Project Is Useful

You can use this project to:
- monitor your own blockchain RPC nodes
- compare multiple endpoints on the same chain
- detect endpoint outages, latency spikes, sync state, and block lag
- validate common wallet and dapp read methods before routing production traffic
- smoke-test optional `eth_subscribe` WebSocket support
- verify browser-facing CORS behaviour when an expected origin is configured
- learn how to package a Python monitoring service with Docker, Prometheus, Grafana, GitHub Actions, and Kubernetes
- showcase Python + DevOps skills for infrastructure and SRE roles

This repo is especially useful if you work with:
- Ethereum RPC nodes
- Base RPC nodes
- internal full nodes
- public provider endpoints
- validator or indexer support infrastructure

## What The Dashboard Monitors

For each configured endpoint, the service checks:
- `eth_chainId`
- `eth_blockNumber`
- `eth_syncing`
- `web3_clientVersion` when available
- `net_peerCount` when available
- common read-only methods including `eth_getBalance`, `eth_getCode`, `eth_call`,
  `eth_feeHistory`, `eth_getLogs`, and `eth_getTransactionReceipt`
- optional browser CORS preflight behaviour
- optional `eth_subscribe` and `eth_unsubscribe` WebSocket compatibility

From those checks it calculates:
- endpoint status: `up`, `degraded`, or `down`
- latest block number
- block lag inside the same chain group
- RPC latency
- peer count
- sync progress when a node is catching up
- method-level compatibility state and latency
- CORS and WebSocket readiness state when configured

The service deliberately avoids transaction signing and does not send
`eth_sendRawTransaction`. It is safe to point at public endpoints for read-only
diagnostics.

## Included Stack

This repository includes:
- Python FastAPI monitoring service
- Prometheus metrics endpoint
- Grafana with pre-provisioned datasource and dashboard
- Dockerfile
- Docker Compose stack
- GitHub Actions CI
- Kubernetes deployment example
- `.env.example`, `.gitignore`, tests, and Makefile

Supported environments:
- macOS
- Linux
- Windows
- Docker Desktop

## Default Demo Configuration

The repo starts with a working sample config in [config/endpoints.json](config/endpoints.json).

It monitors these public demo endpoints:
- `ethereum.publicnode.com`
- `eth.drpc.org`
- `base-rpc.publicnode.com`

These demo endpoints help the project work quickly for local testing, but for serious production use you should replace them with your own RPC nodes or provider URLs.

## API Endpoints

- `GET /health`
- `GET /state`
- `GET /metrics`

Example checks:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/state
curl http://localhost:8000/metrics
```

## Quick Start For Beginners (macOS / Linux)

1. Download the repository.
2. Open a terminal in the project folder.
3. Run:

```bash
chmod +x easy_start.sh
./easy_start.sh
```

`easy_start.sh` will:
- create `.venv`
- upgrade `pip`
- install development dependencies
- copy `.env.example` to `.env` if needed
- start the monitoring API

After startup:
- health endpoint: `http://localhost:8000/health`
- state endpoint: `http://localhost:8000/state`
- metrics endpoint: `http://localhost:8000/metrics`

## Manual Setup

### macOS / Linux

Runtime only:

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip3 install -r requirements.txt
python3 -m app.main
```

Development setup:

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip3 install -r requirements-dev.txt
python3 -m app.main
```

### Windows PowerShell

Runtime only:

```powershell
Copy-Item .env.example .env
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m app.main
```

Development setup:

```powershell
Copy-Item .env.example .env
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements-dev.txt
py -m app.main
```

### Windows Command Prompt

Runtime only:

```cmd
copy .env.example .env
py -m venv .venv
.\.venv\Scripts\activate.bat
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m app.main
```

Development setup:

```cmd
copy .env.example .env
py -m venv .venv
.\.venv\Scripts\activate.bat
py -m pip install --upgrade pip
py -m pip install -r requirements-dev.txt
py -m app.main
```

## Docker Quick Start

1. Copy the environment file:

```bash
cp .env.example .env
```

2. Start the API, Prometheus, and Grafana:

```bash
docker compose up -d --build
```

3. Check services:

```bash
docker compose ps
curl http://localhost:8000/health
```

4. Open:
- monitoring API: `http://localhost:8000/health`
- current endpoint state: `http://localhost:8000/state`
- Prometheus metrics: `http://localhost:8000/metrics`
- Prometheus UI: `http://localhost:9090`
- Grafana UI: `http://localhost:3000`

Stop the stack:

```bash
docker compose down
```

Default Grafana login:
- username: `admin`
- password: `admin`

## Environment Variables

Copy `.env.example` to `.env` and adjust values only if needed:

```env
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=INFO
CONFIG_PATH=config/endpoints.json
DATA_PATH=data/node_events.jsonl
REQUEST_TIMEOUT_SECONDS=10
POLL_INTERVAL_SECONDS=20
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin
```

Meaning of each value:
- `API_HOST`: FastAPI bind host
- `API_PORT`: FastAPI port
- `LOG_LEVEL`: logging level such as `INFO` or `DEBUG`
- `CONFIG_PATH`: endpoint config file path
- `DATA_PATH`: local event journal path
- `REQUEST_TIMEOUT_SECONDS`: timeout for JSON-RPC requests
- `POLL_INTERVAL_SECONDS`: how often the monitor checks all endpoints
- `PROMETHEUS_PORT`: local Prometheus port in Docker Compose
- `GRAFANA_PORT`: local Grafana port in Docker Compose
- `GRAFANA_ADMIN_USER`: Grafana admin username
- `GRAFANA_ADMIN_PASSWORD`: Grafana admin password

## Endpoint Configuration

All monitored endpoints are defined in [config/endpoints.json](config/endpoints.json).

Current file:

```json
{
  "poll_interval_seconds": 20,
  "endpoints": [
    {
      "name": "ethereum-publicnode",
      "chain": "ethereum",
      "url": "https://ethereum.publicnode.com",
      "expected_chain_id": 1,
      "enabled": true,
      "tags": ["public", "demo"]
    },
    {
      "name": "ethereum-llamarpc",
      "chain": "ethereum",
      "url": "https://eth.llamarpc.com",
      "expected_chain_id": 1,
      "enabled": true,
      "tags": ["public", "demo"]
    },
    {
      "name": "base-publicnode",
      "chain": "base",
      "url": "https://base-rpc.publicnode.com",
      "expected_chain_id": 8453,
      "enabled": true,
      "tags": ["public", "demo"]
    }
  ]
}
```

Meaning:
- `name`: label used in API responses and metrics
- `chain`: grouping key used when comparing block lag
- `url`: JSON-RPC endpoint URL
- `expected_chain_id`: optional safety check for the endpoint
- `enabled`: skip or include the endpoint
- `tags`: optional labels for human readability

If you run your own nodes:
- replace the demo URLs with your own RPC endpoints
- keep multiple endpoints on the same chain if you want block lag comparison
- use names that are clear in Grafana and Prometheus

## Local DevOps Commands

Install development dependencies:

```bash
make install
```

Run the API:

```bash
make run
```

Run tests:

```bash
make test
```

Validate Python syntax:

```bash
make pycheck
```

Run local CI checks:

```bash
make ci-local
```

Build the Docker image:

```bash
make docker-build
```

Start the Docker stack:

```bash
make compose-up
```

Stop the Docker stack:

```bash
make compose-down
```

## Metrics And Grafana

Key Prometheus metrics include:
- `blockchain_endpoint_status_code`
- `blockchain_endpoint_up`
- `blockchain_endpoint_latency_seconds`
- `blockchain_endpoint_block_number`
- `blockchain_endpoint_block_lag`
- `blockchain_endpoint_peer_count`
- `blockchain_endpoint_syncing`
- `blockchain_endpoint_sync_progress_pct`
- `blockchain_endpoint_checks_total`
- `blockchain_endpoint_issues_total`

Grafana files included in the repo:
- [grafana/dashboards/blockchain-node-dashboard.json](grafana/dashboards/blockchain-node-dashboard.json)
- [grafana/provisioning/datasources/default.yml](grafana/provisioning/datasources/default.yml)
- [grafana/provisioning/dashboards/default.yml](grafana/provisioning/dashboards/default.yml)

## Kubernetes Example

Example manifest: [deploy/kubernetes/blockchain-node-dashboard.yaml](deploy/kubernetes/blockchain-node-dashboard.yaml)

The manifest demonstrates:
- Deployment
- Service
- ConfigMap for environment values
- ConfigMap for endpoint JSON config
- readiness probe
- liveness probe
- Prometheus scrape annotations

It is a practical starter manifest, not a full production cluster design.

## Output Data

Endpoint status change events are written to:

```text
data/node_events.jsonl
```

This file helps you:
- inspect outages
- review degraded states
- debug endpoint changes over time

## Project Structure

```text
app/
  config.py
  logger.py
  main.py
  metrics.py
  monitor.py
  rpc_client.py
  service.py
  storage.py

config/
  endpoints.json

data/
  .gitkeep

deploy/kubernetes/
  blockchain-node-dashboard.yaml

grafana/
  dashboards/
    blockchain-node-dashboard.json
  provisioning/
    dashboards/
      default.yml
    datasources/
      default.yml

prometheus/
  prometheus.yml

tests/
  test_monitor.py

.github/workflows/
  ci.yml

.dockerignore
.env.example
.gitignore
Dockerfile
docker-compose.yml
easy_start.sh
Makefile
README.md
requirements-dev.txt
requirements.txt
```

## Production Notes

For real infrastructure monitoring:
- replace demo endpoints with your own nodes or provider URLs
- store Grafana credentials securely
- run Prometheus and Grafana behind proper access control
- increase retention and persistence according to your needs
- add alert routing if you want Slack, email, or PagerDuty notifications

## License

MIT. See [LICENSE](LICENSE).
