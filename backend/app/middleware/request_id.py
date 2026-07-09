"""Request ID tracking middleware.

Assigns a unique request ID to every incoming request and adds it
to the response headers for distributed tracing. Binds
request_id to structlog context so all logs include it automatically.
"""
from __future__ import annotations

import uuid
from contextvars import ContextVar

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

# Context variable for the current request ID, accessible anywhere in the async context
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")

REQUEST_ID_HEADER = "X-Request-ID"


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Assigns and propagates a unique request ID."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Use incoming header if present (validated: max 128 printable chars), otherwise generate UUID
        raw_id = request.headers.get(REQUEST_ID_HEADER)
        if raw_id and len(raw_id) <= 128 and raw_id.isprintable():
            req_id = raw_id
        else:
            req_id = str(uuid.uuid4())
        request_id_ctx.set(req_id)

        # Store on request state for access in route handlers
        request.state.request_id = req_id

        # Bind request_id to structlog context for all downstream logs
        structlog.contextvars.bind_contextvars(request_id=req_id)

        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = req_id

        # Clear context after request
        structlog.contextvars.unbind_contextvars("request_id")

        return response
