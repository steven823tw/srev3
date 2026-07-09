"""Base collector — abstract interface for data collection."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class CollectResult:
    """Result of a data collection attempt.

    Attributes:
        success: Whether the collection succeeded.
        raw_value: The raw output from the collector.
        error: Error message if collection failed.
        duration_ms: Collection time in milliseconds.
    """
    success: bool
    raw_value: Any = None
    error: str | None = None
    duration_ms: int = 0


class BaseCollector(ABC):
    """Abstract base class for all collectors."""

    @abstractmethod
    async def collect(self, target: str, cmd: str, args: dict | None = None) -> CollectResult:
        """Execute a collection command against a target.

        Args:
            target: The target hostname or address.
            cmd: The command template to execute.
            args: Optional arguments to substitute in the command.

        Returns:
            CollectResult with raw value or error.
        """
        ...

    def render_cmd(self, cmd_template: str, target: str, args: dict | None = None) -> str:
        """Render a command template by substituting placeholders.

        Replaces {target} with the target value and {args.key} with
        the corresponding argument value.

        Args:
            cmd_template: The command template string.
            target: The target value to substitute.
            args: Optional arguments dictionary.

        Returns:
            The rendered command string.
        """
        rendered = cmd_template.replace("{target}", target)
        if args:
            for key, value in args.items():
                rendered = rendered.replace(f"{{args.{key}}}", str(value))
        return rendered
