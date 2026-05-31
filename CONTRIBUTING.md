# Contributing

Contributions are welcome. This project aims to provide a small, auditable EVM
RPC readiness monitor that operators can run locally, in Docker, or on
Kubernetes.

## Development Setup

```bash
make install
make ci-local
```

Run the API:

```bash
cp .env.example .env
make run
```

## Pull Requests

- Keep probes read-only by default.
- Never add private keys, provider tokens, or real internal URLs.
- Add tests for behavioural changes.
- Update documentation when metrics or configuration fields change.
- Keep pull requests focused and explain the operational impact.

## Reporting Bugs

Use the bug report issue template. Include redacted logs, expected behaviour,
actual behaviour, and a minimal endpoint configuration when possible.

## Feature Requests

Please explain the operator problem first. A new probe should be broadly useful,
safe against public RPC endpoints, and observable through the metrics surface.
