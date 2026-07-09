"""Collectors package — data collection from remote targets."""
from app.collectors.base import BaseCollector, CollectResult
from app.collectors.factory import get_collector

__all__ = ["BaseCollector", "CollectResult", "get_collector"]
