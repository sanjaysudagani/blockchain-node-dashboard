from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(slots=True)
class EndpointConfig:
    name: str
    chain: str
    url: str
    ws_url: str | None = None
    expected_chain_id: int | None = None
    cors_origin: str | None = None
    enabled: bool = True
    tags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Settings:
    api_host: str
    api_port: int
    log_level: str
    config_path: Path
    data_path: Path
    request_timeout_seconds: float
    poll_interval_seconds: int
    endpoints: list[EndpointConfig]

    def public_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["config_path"] = str(self.config_path)
        data["data_path"] = str(self.data_path)
        return data


def _read_json(path: Path) -> dict[str, object]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _resolve_path(raw_path: str) -> Path:
    path = Path(raw_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")

    config_path = _resolve_path(os.getenv("CONFIG_PATH", "config/endpoints.json"))
    raw_config = _read_json(config_path)

    data_path = _resolve_path(os.getenv("DATA_PATH", "data/node_events.jsonl"))
    endpoints: list[EndpointConfig] = []
    for raw_endpoint in raw_config.get("endpoints", []):
        if not raw_endpoint.get("enabled", True):
            continue
        endpoints.append(
            EndpointConfig(
                name=str(raw_endpoint["name"]).strip(),
                chain=str(raw_endpoint["chain"]).strip(),
                url=str(raw_endpoint["url"]).strip(),
                ws_url=(
                    str(raw_endpoint["ws_url"]).strip()
                    if raw_endpoint.get("ws_url")
                    else None
                ),
                expected_chain_id=(
                    int(raw_endpoint["expected_chain_id"])
                    if raw_endpoint.get("expected_chain_id") is not None
                    else None
                ),
                cors_origin=(
                    str(raw_endpoint["cors_origin"]).strip()
                    if raw_endpoint.get("cors_origin")
                    else None
                ),
                enabled=bool(raw_endpoint.get("enabled", True)),
                tags=[str(item).strip() for item in raw_endpoint.get("tags", [])],
            )
        )

    poll_interval_seconds = int(
        os.getenv(
            "POLL_INTERVAL_SECONDS",
            str(raw_config.get("poll_interval_seconds", 20)),
        )
    )

    settings = Settings(
        api_host=os.getenv("API_HOST", "0.0.0.0").strip(),
        api_port=int(os.getenv("API_PORT", "8000")),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        config_path=config_path,
        data_path=data_path,
        request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "10")),
        poll_interval_seconds=poll_interval_seconds,
        endpoints=endpoints,
    )

    if settings.api_port <= 0:
        raise ValueError("API_PORT must be positive.")
    if settings.request_timeout_seconds <= 0:
        raise ValueError("REQUEST_TIMEOUT_SECONDS must be positive.")
    if settings.poll_interval_seconds <= 0:
        raise ValueError("poll_interval_seconds must be positive.")
    if not settings.endpoints:
        raise ValueError("At least one enabled endpoint must be configured.")

    for endpoint in settings.endpoints:
        if not endpoint.name:
            raise ValueError("Each endpoint must have a name.")
        if not endpoint.chain:
            raise ValueError(f"Endpoint {endpoint.name} must define a chain.")
        if not endpoint.url.startswith(("http://", "https://")):
            raise ValueError(f"Endpoint {endpoint.name} must use http:// or https://.")
        if endpoint.ws_url and not endpoint.ws_url.startswith(("ws://", "wss://")):
            raise ValueError(f"Endpoint {endpoint.name} must use ws:// or wss:// for ws_url.")

    return settings
