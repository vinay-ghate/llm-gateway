"""FastAPI application. This layer only handles HTTP and delegates to the router."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from llm_gateway import __version__
from llm_gateway.config import GatewayConfig
from llm_gateway.errors import GatewayError, UnsupportedFeatureError
from llm_gateway.providers.base import Provider
from llm_gateway.providers.registry import build_providers
from llm_gateway.routing.fallback import call_with_fallback
from llm_gateway.routing.router import Router
from llm_gateway.schemas import ChatRequest


def create_app(config: GatewayConfig, providers: dict[str, Provider] | None = None) -> FastAPI:
    """Build the app. Pass `providers` in tests to avoid real network calls."""
    providers = providers if providers is not None else build_providers(config)
    router = Router(config.routes, providers)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        for provider in providers.values():
            await provider.aclose()

    app = FastAPI(title="LLM Gateway", version=__version__, lifespan=lifespan)

    @app.exception_handler(GatewayError)
    async def handle_gateway_error(_: Request, exc: GatewayError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_body())

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "version": __version__}

    @app.get("/v1/models")
    async def list_models() -> dict:
        return {
            "object": "list",
            "data": [{"id": m, "object": "model", "owned_by": "gateway"} for m in router.models()],
        }

    @app.post("/v1/chat/completions")
    async def chat_completions(request: ChatRequest, http_response: Response) -> dict:
        if request.stream:
            raise UnsupportedFeatureError("stream=true is not supported yet")
        targets = router.resolve(request.model)
        result = await call_with_fallback(targets, request, router.max_attempts(request.model))
        http_response.headers["x-gateway-provider"] = result.target.provider.name
        # Report the name the client asked for, not the internal upstream name.
        result.response.model = request.model
        return result.response.model_dump(exclude_none=True)

    return app
