"""SSH Collector — adapted for SREv4 credentials.

Re-exports SSHCollector from base module for convenience.
"""
from __future__ import annotations

from app.collectors.v2.base import SSHCollector

__all__ = ["SSHCollector"]
