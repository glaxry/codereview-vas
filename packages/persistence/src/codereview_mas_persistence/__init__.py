"""PostgreSQL persistence adapters for CodeReview-MAS."""

from .database import create_database_engine, set_tenant_context
from .memory import (
    persist_verified_memory,
    record_index_usage,
    record_memory_usage,
    tasks_affected_by_memory,
    tasks_using_index,
)
from .schema import metadata

__version__ = "1.0.0"

__all__ = [
    "create_database_engine",
    "metadata",
    "persist_verified_memory",
    "record_index_usage",
    "record_memory_usage",
    "set_tenant_context",
    "tasks_affected_by_memory",
    "tasks_using_index",
]
