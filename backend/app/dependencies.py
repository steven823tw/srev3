"""SREv4 Shared FastAPI dependencies.

Provides:
- get_current_user: JWT 认证
- get_db: 数据库 session
"""
from __future__ import annotations

import structlog
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.database import get_db
from app.core.security import decode_token

logger = structlog.get_logger(__name__)


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> str:
    """Extract and validate the current user from the Authorization header.

    Returns the username/subject from the JWT token.

    Security behavior:
    - Production (APP_ENV=production): Always requires valid JWT token
    - Development (APP_ENV=development): Allows dev-user fallback ONLY if
      DEV_DEFAULT_USER is explicitly configured

    Raises:
        HTTPException: If the token is invalid or expired.
    """
    settings = get_settings()

    # No Authorization header provided
    if authorization is None:
        if settings.APP_ENV == "production":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authorization header required in production",
            )
        # Development mode: allow dev-user only if explicitly configured
        if settings.DEV_DEFAULT_USER:
            logger.warning("auth_dev_fallback", user=settings.DEV_DEFAULT_USER)
            return settings.DEV_DEFAULT_USER
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected 'Bearer <token>'",
        )

    token = authorization[7:]  # Strip "Bearer " prefix
    try:
        payload = decode_token(token)
        username = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token does not contain a subject claim",
            )
        return str(username)
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token validation failed: {exc}",
        )


# Type alias for convenience
CurrentUser = Annotated[str, Depends(get_current_user)]
