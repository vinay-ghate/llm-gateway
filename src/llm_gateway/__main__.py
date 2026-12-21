"""Entry point: `llm-gateway` or `python -m llm_gateway`."""

from __future__ import annotations

import argparse
import sys

import uvicorn

from llm_gateway.api.app import create_app
from llm_gateway.config import load_config
from llm_gateway.errors import ConfigError


def main() -> None:
    parser = argparse.ArgumentParser(prog="llm-gateway", description="Run the LLM gateway.")
    parser.add_argument(
        "--config", help="path to gateway.yaml (default: $GATEWAY_CONFIG or ./gateway.yaml)"
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    try:
        app = create_app(load_config(args.config))
    except ConfigError as exc:
        sys.exit(f"configuration error: {exc}")
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
