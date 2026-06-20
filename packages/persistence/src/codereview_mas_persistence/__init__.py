"""PostgreSQL persistence adapters for CodeReview-MAS."""

from .database import create_database_engine, set_tenant_context
from .schema import metadata

__version__ = "1.0.0"

__all__ = ["create_database_engine", "metadata", "set_tenant_context"]
