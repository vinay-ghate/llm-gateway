"""FastAPI application. This layer only handles HTTP and delegates to the service."""

from __future__ import annotations

import os
from collections.abc import Mapping
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, Request, Response
from fastapi.responses import JSONResponse

from llm_gateway import __version__
from llm_gateway.auth.admin import build_admin_check
from llm_gateway.auth.clients import build_authenticator
from llm_gateway.cache.memory import ResponseCache
from llm_gateway.config import GatewayConfig
from llm_gateway.cost.pricing import PriceTable
from llm_gateway.cost.tracker import UsageTracker
from llm_gateway.errors import GatewayError, UnsupportedFeatureError
from llm_gateway.providers.base import Provider
from llm_gateway.providers.registry import build_providers
from llm_gateway.ratelimit.limiter import RateLimiter
from llm_gateway.routing.router import Router
from llm_gateway.schemas import ChatRequest
from llm_gateway.service import GatewayService


def build_service(config: GatewayConfig, providers: dict[str, Provider]) -> GatewayService:
    cache = None
    if config.cache.enabled:
        cache = ResponseCache(config.cache.ttl_seconds, config.cache.max_entries)
    return GatewayService(
        Router(config.routes, providers),
        cache=cache,
        cache_nonzero_temperature=config.cache.cache_nonzero_temperature,
        limiter=RateLimiter(),
        prices=PriceTable(config.prices),
        tracker=UsageTracker(),
    )


def create_app(
    config: GatewayConfig,
    providers: dict[str, Provider] | None = None,
    environ: Mapping[str, str] | None = None,
) -> FastAPI:
    """Build the app. Pass `providers` in tests to avoid real network calls.

    `environ` supplies API keys named in the config (default: os.environ).
    """
    environ_map = os.environ if environ is None else environ
    authenticator = build_authenticator(config, environ_map)
    providers = providers if providers is not None else build_providers(config)
    service = build_service(config, providers)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        for provider in providers.values():
            await provider.aclose()

    app = FastAPI(title="LLM Gateway", version=__version__, lifespan=lifespan)

    @app.exception_handler(GatewayError)
    async def handle_gateway_error(_: Request, exc: GatewayError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_body(), headers=exc.headers)

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "version": __version__}

    @app.get("/v1/models")
    async def list_models(authorization: str | None = Header(default=None)) -> dict:
        authenticator.authenticate(authorization)
        return {
            "object": "list",
            "data": [
                {"id": m, "object": "model", "owned_by": "gateway"} for m in service.router.models()
            ],
        }

    @app.post("/v1/chat/completions")
    async def chat_completions(
        request: ChatRequest,
        http_response: Response,
        authorization: str | None = Header(default=None),
    ) -> dict:
        client = authenticator.authenticate(authorization)
        if request.stream:
            raise UnsupportedFeatureError("stream=true is not supported yet")
        result = await service.chat(request, client)
        http_response.headers["x-gateway-provider"] = result.provider_name
        http_response.headers["x-gateway-cost-usd"] = f"{result.cost_usd:.6f}"
        if result.cache_status:
            http_response.headers["x-gateway-cache"] = result.cache_status
        return result.response.model_dump(exclude_none=True)

    if config.admin is not None:
        check_admin = build_admin_check(config.admin, environ_map)

        @app.get("/admin/usage")
        async def usage(authorization: str | None = Header(default=None)) -> dict:
            check_admin(authorization)
            return {
                "total_cost_usd": round(service.tracker.total_cost(), 6),
                "usage": service.tracker.summary(),
            }

    return app
