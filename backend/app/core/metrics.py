"""Prometheus metrics for the SREv4 platform.

Defines business-level metrics for inspection, tickets, and auto-execution.
Requires: pip install prometheus-client
"""
from __future__ import annotations

try:
    from prometheus_client import Counter, Histogram, Gauge, Info

    # Inspection metrics
    SRE_INSPECTION_TOTAL = Counter(
        "sre_inspection_total",
        "Total inspection runs",
        ["platform", "status"],
    )
    SRE_INSPECTION_DURATION = Histogram(
        "sre_inspection_duration_seconds",
        "Inspection run duration",
        ["platform"],
        buckets=[1, 5, 10, 30, 60, 120, 300, 600],
    )
    SRE_CHECK_TOTAL = Counter(
        "sre_check_total",
        "Total individual checks executed",
        ["platform", "check_unit_id", "status"],
    )

    # Ticket metrics
    SRE_TICKET_TOTAL = Counter(
        "sre_ticket_total",
        "Total tickets generated",
        ["risk_level", "status"],
    )
    SRE_TICKET_OPEN = Gauge(
        "sre_ticket_open",
        "Currently open tickets",
        ["risk_level"],
    )

    # Auto-execution metrics
    SRE_AUTO_EXECUTE_TOTAL = Counter(
        "sre_auto_execute_total",
        "Total auto-executions",
        ["result"],
    )
    SRE_AUTO_EXECUTE_DURATION = Histogram(
        "sre_auto_execute_duration_seconds",
        "Auto-execution duration",
        buckets=[1, 5, 10, 30, 60, 120, 300],
    )

    # Platform connection metrics
    SRE_PLATFORM_CONNECTED = Gauge(
        "sre_platform_connected",
        "Platform connection status (1=connected, 0=disconnected)",
        ["platform_id", "platform_type"],
    )

    # Health score
    SRE_HEALTH_SCORE = Gauge(
        "sre_health_score",
        "Current health score (0-100)",
        ["platform"],
    )

    # System info
    SRE_PLATFORM_INFO = Info(
        "sre_platform",
        "SRE platform information",
    )

    METRICS_AVAILABLE = True

except ImportError:
    # prometheus-client not installed — metrics disabled
    METRICS_AVAILABLE = False
    SRE_INSPECTION_TOTAL = None
    SRE_INSPECTION_DURATION = None
    SRE_CHECK_TOTAL = None
    SRE_TICKET_TOTAL = None
    SRE_TICKET_OPEN = None
    SRE_AUTO_EXECUTE_TOTAL = None
    SRE_AUTO_EXECUTE_DURATION = None
    SRE_PLATFORM_CONNECTED = None
    SRE_HEALTH_SCORE = None
    SRE_PLATFORM_INFO = None
