# -*- coding: utf-8 -*-
"""V2 RBAC API endpoints — SREv4 user and permission management.

Provides CRUD for users and permission management.
Uses ``Depends(get_current_user)`` (not ``Depends(CurrentUser)``) due to a
FastAPI bug with Annotated type aliases.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.rbac import Role
from app.services.v2.rbac_service import RBACService

router = APIRouter(prefix="/rbac", tags=["RBAC V2"])


# ---------------------------------------------------------------------------
# Pydantic request schemas
# ---------------------------------------------------------------------------


class UserCreateRequest(BaseModel):
    """Request body to create a new user."""

    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=256)
    role: str = Field(default=Role.VIEWER.value)
    email: str | None = Field(None, max_length=256)


class UserUpdateRequest(BaseModel):
    """Request body for partial user update (PUT)."""

    username: str | None = Field(None, min_length=1, max_length=128)
    password: str | None = Field(None, min_length=1, max_length=256)
    role: str | None = None
    email: str | None = Field(None, max_length=256)
    is_active: bool | None = None


class PermissionCreateRequest(BaseModel):
    """Request body to add a permission."""

    role: str = Field(..., max_length=20)
    resource: str = Field(..., max_length=64)
    action: str = Field(..., max_length=32)


# ---------------------------------------------------------------------------
# Service dependency
# ---------------------------------------------------------------------------


def get_rbac_service(session: AsyncSession = Depends(get_db)) -> RBACService:
    """Return an RBACService bound to the current DB session."""
    return RBACService(session)


# ---------------------------------------------------------------------------
# Auth endpoints
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    """Login request body."""
    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=256)


class LoginResponse(BaseModel):
    """Login response body."""
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


@router.post("/login", summary="User login")
async def login(
    data: LoginRequest,
    service: RBACService = Depends(get_rbac_service),
) -> LoginResponse:
    """Authenticate user and return JWT token."""
    from app.core.security import create_access_token

    user = await service.authenticate(data.username, data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = create_access_token(
        subject=user.username,
        extra_claims={"role": user.role},
    )
    return LoginResponse(
        access_token=token,
        user={
            "id": user.id,
            "username": user.username,
            "role": user.role,
            "email": user.email,
        },
    )


# ---------------------------------------------------------------------------
# User endpoints
# ---------------------------------------------------------------------------


@router.post("/users", status_code=201, summary="Create user")
async def create_user(
    data: UserCreateRequest,
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """Create a new user. First user (bootstrap) is auto-granted admin."""
    # Bootstrap: if no users exist yet, allow first user creation
    existing_users = await service.list_users()
    is_bootstrap = len(existing_users) == 0
    print(f"[DEBUG] list_users returned {len(existing_users)} users, is_bootstrap={is_bootstrap}")

    if not is_bootstrap:
        # Authorization: only admins can create subsequent users
        caller_role = await service.get_user_role(user)
        print(f"[DEBUG] caller_role={caller_role}")
        if not await service.check_permission(caller_role or "", "user", "create"):
            raise HTTPException(status_code=403, detail="Insufficient permissions: admin role required")

    # Force first user to be admin
    if is_bootstrap:
        data.role = Role.ADMIN.value

    # Validate role
    valid_roles = {r.value for r in Role}
    if data.role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Valid: {valid_roles}")

    result = await service.create_user(
        username=data.username,
        password=data.password,
        role=data.role,
        email=data.email,
    )
    return vars(result)


@router.get("/users", summary="List users")
async def list_users(
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """List all users."""
    items = await service.list_users()
    return {"items": [vars(i) for i in items], "total": len(items)}


@router.get("/users/{user_id}", summary="Get user")
async def get_user(
    user_id: int,
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """Get a single user by ID."""
    result = await service.get_user(user_id)
    if result is None:
        raise HTTPException(status_code=404, detail="User not found")
    return vars(result)


@router.put("/users/{user_id}", summary="Update user")
async def update_user(
    user_id: int,
    data: UserUpdateRequest,
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """Update user fields (patch semantic: only provided fields updated). Requires admin role."""
    # Authorization: only admins can update users
    caller_role = await service.get_user_role(user)
    if not await service.check_permission(caller_role or "", "user", "update"):
        raise HTTPException(status_code=403, detail="Insufficient permissions: admin role required")

    fields = data.model_dump(exclude_unset=True)
    result = await service.update_user(user_id, fields)
    if result is None:
        raise HTTPException(status_code=404, detail="User not found")
    return vars(result)


@router.delete("/users/{user_id}", summary="Deactivate user")
async def delete_user(
    user_id: int,
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """Soft-delete a user (set is_active=False). Requires admin role."""
    # Authorization: only admins can delete users
    caller_role = await service.get_user_role(user)
    if not await service.check_permission(caller_role or "", "user", "delete"):
        raise HTTPException(status_code=403, detail="Insufficient permissions: admin role required")

    deleted = await service.delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
    return {"success": True, "user_id": user_id, "is_active": False}


# ---------------------------------------------------------------------------
# Permission endpoints
# ---------------------------------------------------------------------------


@router.get("/permissions", summary="List permissions")
async def list_permissions(
    role: str | None = None,
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """List all permissions, optionally filtered by role."""
    items = await service.list_permissions(role=role)
    return {"items": [vars(i) for i in items], "total": len(items)}


@router.post("/permissions", status_code=201, summary="Add permission")
async def add_permission(
    data: PermissionCreateRequest,
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """Add a new permission (role x resource x action). Requires admin role."""
    # Authorization: only admins can manage permissions
    caller_role = await service.get_user_role(user)
    if not await service.check_permission(caller_role or "", "user", "create"):
        raise HTTPException(status_code=403, detail="Insufficient permissions: admin role required")

    result = await service.add_permission(
        role=data.role,
        resource=data.resource,
        action=data.action,
    )
    return vars(result)


@router.post("/seed", summary="Seed default permissions")
async def seed_permissions(
    user: str = Depends(get_current_user),
    service: RBACService = Depends(get_rbac_service),
) -> dict[str, Any]:
    """Seed the default RBAC permission matrix."""
    # Allow if no users exist (bootstrap) or caller is admin
    existing_users = await service.list_users()
    is_bootstrap = len(existing_users) == 0
    if not is_bootstrap:
        caller_role = await service.get_user_role(user)
        if not await service.check_permission(caller_role or "", "user", "create"):
            raise HTTPException(status_code=403, detail="Insufficient permissions: admin role required")

    count = await service.seed_default_permissions()
    return {"success": True, "permissions_added": count}
