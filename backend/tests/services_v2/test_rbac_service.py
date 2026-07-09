# -*- coding: utf-8 -*-
"""Tests for app.services.v2.rbac_service.RBACService.

Covers:
- create_user: persists user with hashed password
- authenticate: valid and invalid credentials
- list_users: returns empty and populated lists
- update_user: patch fields and re-hash password
- delete_user: soft delete (is_active=False)
- check_permission: positive and negative cases
- seed_default_permissions: inserts the default RBAC matrix
"""
from __future__ import annotations

import pytest
import pytest_asyncio

from app.models.rbac import PermissionRecord, Role, UserRecord


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def rbac_service(db_session):
    """Return an RBACService bound to the test session."""
    from app.services.v2.rbac_service import RBACService

    return RBACService(db_session)


@pytest_asyncio.fixture
async def admin_user(rbac_service):
    """Create an admin user and return its namespace."""
    return await rbac_service.create_user(
        username="admin1", password="AdminPass1!", role=Role.ADMIN.value, email="admin@test.com"
    )


@pytest_asyncio.fixture
async def seeded_permissions(rbac_service):
    """Seed the default permission matrix."""
    await rbac_service.seed_default_permissions()


# ---------------------------------------------------------------------------
# create_user()
# ---------------------------------------------------------------------------


class TestCreateUser:
    """Tests for RBACService.create_user()."""

    @pytest.mark.asyncio
    async def test_create_user_persists_record(self, db_session, rbac_service):
        """create_user() returns a namespace with id set and password NOT in dict."""
        result = await rbac_service.create_user(
            username="alice", password="Secret123!", role=Role.VIEWER.value
        )

        assert result.id is not None
        assert result.username == "alice"
        assert result.role == Role.VIEWER.value
        assert result.is_active is True
        # password_hash must NOT leak through
        assert not hasattr(result, "password_hash")

    @pytest.mark.asyncio
    async def test_create_user_password_is_hashed(self, db_session, rbac_service):
        """The stored password hash must NOT equal the plaintext."""
        plain = "Secret123!"
        await rbac_service.create_user(username="bob", password=plain)

        # Re-read from DB
        from sqlalchemy import select

        stmt = select(UserRecord).where(UserRecord.username == "bob")
        db_record = (await db_session.execute(stmt)).scalar_one()

        assert db_record.password_hash != plain
        assert len(db_record.password_hash) > 0

    @pytest.mark.asyncio
    async def test_create_user_default_role_is_viewer(self, rbac_service):
        """If no role is given, the default is viewer."""
        result = await rbac_service.create_user(username="carol", password="pass")
        assert result.role == Role.VIEWER.value


# ---------------------------------------------------------------------------
# authenticate()
# ---------------------------------------------------------------------------


class TestAuthenticate:
    """Tests for RBACService.authenticate()."""

    @pytest.mark.asyncio
    async def test_authenticate_valid_credentials(self, rbac_service):
        """authenticate() returns user namespace on valid credentials."""
        await rbac_service.create_user(username="dave", password="MyPass!")
        result = await rbac_service.authenticate("dave", "MyPass!")
        assert result is not None
        assert result.username == "dave"

    @pytest.mark.asyncio
    async def test_authenticate_wrong_password(self, rbac_service):
        """authenticate() returns None on wrong password."""
        await rbac_service.create_user(username="eve", password="Correct!")
        result = await rbac_service.authenticate("eve", "Wrong!")
        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_nonexistent_user(self, rbac_service):
        """authenticate() returns None for unknown username."""
        result = await rbac_service.authenticate("ghost", "anypass")
        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_inactive_user(self, rbac_service):
        """authenticate() returns None for inactive users."""
        user = await rbac_service.create_user(username="frank", password="Pass1!")
        await rbac_service.delete_user(user.id)
        result = await rbac_service.authenticate("frank", "Pass1!")
        assert result is None


# ---------------------------------------------------------------------------
# list_users()
# ---------------------------------------------------------------------------


class TestListUsers:
    """Tests for RBACService.list_users()."""

    @pytest.mark.asyncio
    async def test_list_users_empty(self, rbac_service):
        """list_users() returns empty list when no users exist."""
        result = await rbac_service.list_users()
        assert result == []

    @pytest.mark.asyncio
    async def test_list_users_returns_all(self, rbac_service, admin_user):
        """list_users() returns all users (including inactive)."""
        await rbac_service.create_user(username="other", password="p")
        users = await rbac_service.list_users()
        names = {u.username for u in users}
        assert "admin1" in names
        assert "other" in names


# ---------------------------------------------------------------------------
# update_user()
# ---------------------------------------------------------------------------


class TestUpdateUser:
    """Tests for RBACService.update_user()."""

    @pytest.mark.asyncio
    async def test_update_user_email(self, rbac_service, admin_user):
        """update_user() patches email field."""
        updated = await rbac_service.update_user(admin_user.id, {"email": "new@email.com"})
        assert updated.email == "new@email.com"

    @pytest.mark.asyncio
    async def test_update_user_password_rehashes(self, db_session, rbac_service, admin_user):
        """update_user() re-hashes the password."""
        await rbac_service.update_user(admin_user.id, {"password": "BrandNewPass1!"})

        from sqlalchemy import select

        stmt = select(UserRecord).where(UserRecord.id == admin_user.id)
        db_record = (await db_session.execute(stmt)).scalar_one()
        assert db_record.password_hash != "BrandNewPass1!"
        # Verify it still authenticates
        result = await rbac_service.authenticate("admin1", "BrandNewPass1!")
        assert result is not None

    @pytest.mark.asyncio
    async def test_update_user_not_found(self, rbac_service):
        """update_user() returns None for non-existent user."""
        result = await rbac_service.update_user(9999, {"email": "x"})
        assert result is None


# ---------------------------------------------------------------------------
# delete_user()
# ---------------------------------------------------------------------------


class TestDeleteUser:
    """Tests for RBACService.delete_user()."""

    @pytest.mark.asyncio
    async def test_delete_user_soft_deletes(self, db_session, rbac_service, admin_user):
        """delete_user() sets is_active=False, does NOT remove the row."""
        deleted = await rbac_service.delete_user(admin_user.id)
        assert deleted is True

        from sqlalchemy import select

        stmt = select(UserRecord).where(UserRecord.id == admin_user.id)
        db_record = (await db_session.execute(stmt)).scalar_one()
        assert db_record.is_active is False

    @pytest.mark.asyncio
    async def test_delete_user_not_found(self, rbac_service):
        """delete_user() returns False for non-existent user."""
        result = await rbac_service.delete_user(9999)
        assert result is False


# ---------------------------------------------------------------------------
# check_permission()
# ---------------------------------------------------------------------------


class TestCheckPermission:
    """Tests for RBACService.check_permission()."""

    @pytest.mark.asyncio
    async def test_check_permission_positive(self, rbac_service, seeded_permissions):
        """Admin has full platform read permission."""
        result = await rbac_service.check_permission(Role.ADMIN.value, "platform", "read")
        assert result is True

    @pytest.mark.asyncio
    async def test_check_permission_negative(self, rbac_service, seeded_permissions):
        """Viewer does NOT have create permission on platform."""
        result = await rbac_service.check_permission(Role.VIEWER.value, "platform", "create")
        assert result is False

    @pytest.mark.asyncio
    async def test_check_permission_operator_can_execute(self, rbac_service, seeded_permissions):
        """Operator can execute inspections."""
        result = await rbac_service.check_permission(Role.OPERATOR.value, "inspection", "execute")
        assert result is True

    @pytest.mark.asyncio
    async def test_check_permission_operator_cannot_create(self, rbac_service, seeded_permissions):
        """Operator cannot create users."""
        result = await rbac_service.check_permission(Role.OPERATOR.value, "user", "create")
        assert result is False


# ---------------------------------------------------------------------------
# seed_default_permissions()
# ---------------------------------------------------------------------------


class TestSeedPermissions:
    """Tests for RBACService.seed_default_permissions()."""

    @pytest.mark.asyncio
    async def test_seed_permissions_inserts_records(self, db_session, rbac_service):
        """seed_default_permissions() inserts the default RBAC matrix."""
        count = await rbac_service.seed_default_permissions()
        assert count > 0

        # Verify a sample permission was inserted
        from sqlalchemy import select

        stmt = select(PermissionRecord).where(PermissionRecord.role == Role.ADMIN.value)
        perms = (await db_session.execute(stmt)).scalars().all()
        assert len(perms) > 0

    @pytest.mark.asyncio
    async def test_seed_permissions_idempotent(self, rbac_service):
        """Calling seed_default_permissions() twice does NOT duplicate records."""
        count1 = await rbac_service.seed_default_permissions()
        count2 = await rbac_service.seed_default_permissions()
        assert count2 == 0  # No new records second time
