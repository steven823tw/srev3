"""Platform database model for SREv4."""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON

from app.models.base import Base


class PlatformRecord(Base):
    """Registered infrastructure platform.

    external_id maps our auto-increment id to the platform server's UUID.
    """
    __tablename__ = "platforms"

    id = Column(Integer, primary_key=True, autoincrement=True)
    # platform_server returns 8-char UUIDs; full UUID kept for future-proof
    external_id = Column(String(64), nullable=True, index=True)
    name = Column(String(128), nullable=False)
    platform_type = Column(String(32), nullable=False)  # vsphere, kvm, fusioncompute, cnware, openstack, ssh_linux
    host = Column(String(255), nullable=False, default="localhost")
    port = Column(Integer, default=0)
    username = Column(String(128), default="")
    # Password is stored encrypted in production; dev only
    password = Column(String(512), default="")
    extra = Column(JSON, default=dict)
    verify_ssl = Column(Boolean, default=False)
    connected = Column(Boolean, default=False)
    last_sync_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
