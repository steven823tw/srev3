# -*- coding: utf-8 -*-
"""End-to-end tests for the V2 RBAC API.

Tests all RBAC endpoints via the FastAPI test client:
- POST /rbac/users: create user
- GET /rbac/users: list users
- GET /rbac/users/{id}: get user detail
- PUT /rbac/users/{id}: update user
- DELETE /rbac/users/{id}: deactivate user
- GET /rbac/permissions: list permissions
- POST /rbac/permissions: add permission
- POST /rbac/seed: seed default permissions
"""
from __future__ import annotations

import pytest
from sqlalchemy import select as sa_select
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def auth_headers():
    """Return headers with a valid JWT token for an admin user."""
    from app.core.security import create_access_token

    token = create_access_token(subject="admin")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
async def seed_admin_user(db_session: AsyncSession):
    """Seed an admin user and permissions before each test."""
    from app.models.rbac import PermissionRecord, UserRecord
    from app.services.v2.rbac_service import _hash_password

    # Seed admin user
    stmt = sa_select(UserRecord).where(UserRecord.username == "admin")
    existing = (await db_session.execute(stmt)).scalar_one_or_none()
    if existing is None:
        db_session.add(
            UserRecord(
                username="admin",
                password_hash=_hash_password("admin-pass"),
                role="admin",
                is_active=True,
            )
        )

    # Seed admin permissions
    for action in ("create", "update", "delete"):
        ps = sa_select(PermissionRecord).where(
            PermissionRecord.role == "admin",
            PermissionRecord.resource == "user",
            PermissionRecord.action == action,
        )
        if (await db_session.execute(ps)).scalar_one_or_none() is None:
            db_session.add(
                PermissionRecord(role="admin", resource="user", action=action)
            )

    await db_session.commit()
    yield


class TestCreateUserEndpoint:
    """POST /api/v1/rbac/users — create a new user."""

    @pytest.mark.asyncio
    async def test_create_user_returns_201(self, client, auth_headers):
        """POST /rbac/users returns 201 and user fields (no password)."""
        resp = await client.post(
            "/api/v1/rbac/users",
            json={"username": "newuser", "password": "Pass123!", "role": "viewer"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "newuser"
        assert data["role"] == "viewer"
        assert "password" not in data
        assert "password_hash" not in data

    @pytest.mark.asyncio
    async def test_create_user_invalid_role(self, client, auth_headers):
        """POST /rbac/users with invalid role returns 400."""
        resp = await client.post(
            "/api/v1/rbac/users",
            json={"username": "badrole", "password": "p", "role": "superuser"},
            headers=auth_headers,
        )
        assert resp.status_code == 400


class TestListUsersEndpoint:
    """GET /api/v1/rbac/users — list all users."""

    @pytest.mark.asyncio
    async def test_list_users_returns_all(self, client, auth_headers):
        """GET /rbac/users returns created users plus the admin."""
        await client.post(
            "/api/v1/rbac/users",
            json={"username": "user_a", "password": "p"},
            headers=auth_headers,
        )
        await client.post(
            "/api/v1/rbac/users",
            json={"username": "user_b", "password": "p"},
            headers=auth_headers,
        )
        resp = await client.get("/api/v1/rbac/users", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        # 3 users: admin (seeded) + user_a + user_b
        assert data["total"] == 3
        names = {u["username"] for u in data["items"]}
        assert names == {"admin", "user_a", "user_b"}


class TestGetUserEndpoint:
    """GET /api/v1/rbac/users/{id} — get single user."""

    @pytest.mark.asyncio
    async def test_get_user_returns_detail(self, client, auth_headers):
        """GET /rbac/users/{id} returns the user detail."""
        create_resp = await client.post(
            "/api/v1/rbac/users",
            json={"username": "detail_user", "password": "p"},
            headers=auth_headers,
        )
        user_id = create_resp.json()["id"]

        resp = await client.get(f"/api/v1/rbac/users/{user_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["username"] == "detail_user"

    @pytest.mark.asyncio
    async def test_get_user_not_found(self, client, auth_headers):
        """GET /rbac/users/{id} for non-existent ID returns 404."""
        resp = await client.get("/api/v1/rbac/users/99999", headers=auth_headers)
        assert resp.status_code == 404


class TestUpdateUserEndpoint:
    """PUT /api/v1/rbac/users/{id} — update user."""

    @pytest.mark.asyncio
    async def test_update_user_email(self, client, auth_headers):
        """PUT /rbac/users/{id} patches email."""
        create_resp = await client.post(
            "/api/v1/rbac/users",
            json={"username": "upd_user", "password": "p"},
            headers=auth_headers,
        )
        user_id = create_resp.json()["id"]

        resp = await client.put(
            f"/api/v1/rbac/users/{user_id}",
            json={"email": "updated@test.com"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["email"] == "updated@test.com"


class TestDeleteUserEndpoint:
    """DELETE /api/v1/rbac/users/{id} — deactivate user."""

    @pytest.mark.asyncio
    async def test_delete_user_soft_deletes(self, client, auth_headers):
        """DELETE /rbac/users/{id} sets is_active=False."""
        create_resp = await client.post(
            "/api/v1/rbac/users",
            json={"username": "del_user", "password": "p"},
            headers=auth_headers,
        )
        user_id = create_resp.json()["id"]

        resp = await client.delete(f"/api/v1/rbac/users/{user_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["is_active"] is False


class TestPermissionsEndpoints:
    """Permission listing, adding, and seeding."""

    @pytest.mark.asyncio
    async def test_seed_permissions(self, client, auth_headers):
        """POST /rbac/seed inserts default permissions."""
        resp = await client.post("/api/v1/rbac/seed", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["permissions_added"] > 0

    @pytest.mark.asyncio
    async def test_list_permissions(self, client, auth_headers):
        """GET /rbac/permissions returns seeded permissions."""
        await client.post("/api/v1/rbac/seed", headers=auth_headers)

        resp = await client.get("/api/v1/rbac/permissions", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["total"] > 0

    @pytest.mark.asyncio
    async def test_list_permissions_filter_by_role(self, client, auth_headers):
        """GET /rbac/permissions?role=admin filters correctly."""
        await client.post("/api/v1/rbac/seed", headers=auth_headers)

        resp = await client.get("/api/v1/rbac/permissions?role=admin", headers=auth_headers)
        assert resp.status_code == 200
        for perm in resp.json()["items"]:
            assert perm["role"] == "admin"

    @pytest.mark.asyncio
    async def test_add_permission(self, client, auth_headers):
        """POST /rbac/permissions adds a new permission."""
        resp = await client.post(
            "/api/v1/rbac/permissions",
            json={"role": "viewer", "resource": "logs", "action": "read"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["role"] == "viewer"
        assert data["resource"] == "logs"
        assert data["action"] == "read"


class TestLoginEndpoint:
    """POST /api/v1/rbac/login — authenticate user."""

    @pytest.mark.asyncio
    async def test_login_success(self, client):
        """POST /rbac/login with valid credentials returns token."""
        resp = await client.post(
            "/api/v1/rbac/login",
            json={"username": "admin", "password": "admin-pass"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == "admin"
        assert data["user"]["role"] == "admin"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client):
        """POST /rbac/login with wrong password returns 401."""
        resp = await client.post(
            "/api/v1/rbac/login",
            json={"username": "admin", "password": "wrong"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client):
        """POST /rbac/login with unknown user returns 401."""
        resp = await client.post(
            "/api/v1/rbac/login",
            json={"username": "nobody", "password": "x"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_login_empty_body(self, client):
        """POST /rbac/login with empty body returns 422."""
        resp = await client.post("/api/v1/rbac/login", json={})
        assert resp.status_code == 422
