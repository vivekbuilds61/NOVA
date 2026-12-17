
import asyncio
import logging
import sqlite3
import uuid

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from nova.application.command_service import (
    CommandService,
    AuditPersistenceError,
)
from nova.config import get_settings
from nova.domain.schemas import CommandRequest, CommandResponse
from nova.infrastructure.audit import AuditRepository
from nova.infrastructure.model_router import (
    HybridModelRouter,
    ModelProviderTimeoutError,
    ModelProviderUnavailableError,
)
from nova.interfaces.api.dependencies import verify_api_key
from nova.interfaces.api.middleware import RequestBodyLimitMiddleware
from nova.agents.factory import create_agent_registry
from nova.application.agent_dispatcher import AgentDispatcher


settings = get_settings()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger("nova.api")



@asynccontextmanager
async def lifespan(app: FastAPI):
    audit = AuditRepository(settings.database_path)
    router = HybridModelRouter(settings)

    # Initialize specialist agents.
    agent_registry = create_agent_registry()
    agent_dispatcher = AgentDispatcher(agent_registry)

    # Store application dependencies.
    app.state.settings = settings
    app.state.audit = audit
    app.state.agent_registry = agent_registry
    app.state.agent_dispatcher = agent_dispatcher

    app.state.command_service = CommandService(
        router,
        audit,
        dispatcher=agent_dispatcher,
    )

    logger.info(
        "NOVA started env=%s provider=%s phase=1 agents=%s",
        settings.env,
        settings.model_provider,
        agent_registry.list_agent_ids(),
    )

    yield

    logger.info("NOVA shutdown")



app = FastAPI(
    title="NOVA Personal AI",
    version="0.2.0",
    description=(
        "Production-oriented personal AI platform; "
        "Phase 1 is planning-only."
    ),
    lifespan=lifespan,
)


# CORS configuration
origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=[
        "Content-Type",
        "X-NOVA-API-Key",
        "X-Request-ID",
    ],
)


# Request body size limit: maximum 1 MiB
app.add_middleware(
    RequestBodyLimitMiddleware,
    max_body_size=1024 * 1024,
)


# Request context and security headers
@app.middleware("http")
async def request_context(request: Request, call_next):
    supplied = request.headers.get("X-Request-ID", "")

    valid = (
        supplied[:80]
        if supplied
        and all(
            char.isalnum() or char in "-_."
            for char in supplied
        )
        else str(uuid.uuid4())
    )

    request.state.request_id = valid

    response = await call_next(request)

    response.headers["X-Request-ID"] = valid
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"

    return response


# Public health endpoint
@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "app": settings.app_name,
        "environment": settings.env,
        "provider": settings.model_provider,
        "phase": 1,
        "tool_execution_enabled": False,
    }


# Protected command endpoint
@app.post(
    "/api/v1/commands",
    response_model=CommandResponse,
)
async def submit_command(
    payload: CommandRequest,
    request: Request,
    _: bool = Depends(verify_api_key),
):
    try:
        return await request.app.state.command_service.handle(
            payload,
            request.state.request_id,
        )

    except AuditPersistenceError as exc:
        logger.error(
            "Audit persistence failed request_id=%s",
            request.state.request_id,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Command could not be safely recorded. "
                "Please retry later."
            ),
        ) from exc

    except (
        ModelProviderTimeoutError,
        TimeoutError,
    ) as exc:
        logger.warning(
            "Model provider timed out request_id=%s",
            request.state.request_id,
        )

        raise HTTPException(
            status_code=504,
            detail=(
                "Model provider timed out. "
                "Please retry later."
            ),
        ) from exc

    except ModelProviderUnavailableError as exc:
        logger.warning(
            "Model provider unavailable request_id=%s",
            request.state.request_id,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Model provider is temporarily unavailable. "
                "Please retry later."
            ),
        ) from exc

    except (RuntimeError, ValueError) as exc:
        logger.warning(
            "Planning rejected request_id=%s",
            request.state.request_id,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Request could not be processed. "
                "Please review it and retry."
            ),
        ) from exc

    except Exception as exc:
        logger.exception(
            "Planning failed request_id=%s",
            request.state.request_id,
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Planning provider failed; "
                "use request ID to inspect server logs"
            ),
        ) from exc


# Protected audit endpoint
@app.get("/api/v1/audit")
async def get_audit(
    request: Request,
    limit: int = 20,
    _: bool = Depends(verify_api_key),
):
    if not 1 <= limit <= 100:
        raise HTTPException(
            status_code=422,
            detail="limit must be between 1 and 100",
        )

    try:
        records = await asyncio.to_thread(
            request.app.state.audit.recent,
            limit,
        )

        # Return only approved audit metadata.
        items = [
            {
                "id": record["id"],
                "command_id": record["command_id"],
                "request_id": record["request_id"],
                "provider": record["provider"],
                "status": record["status"],
                "created_at": record["created_at"],
            }
            for record in records
        ]

        return {"items": items}

    except sqlite3.Error as exc:
        logger.exception(
            "Audit retrieval failed request_id=%s",
            request.state.request_id,
        )

        raise HTTPException(
            status_code=503,
            detail="Audit records are temporarily unavailable.",
        ) from exc
