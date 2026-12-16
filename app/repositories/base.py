"""Abstract repository interface for future SQLite/PostgreSQL backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    """Minimal repository contract shared by YAML and future DB backends."""

    @abstractmethod
    def list(self) -> list[T]:
        """Return all records."""

    @abstractmethod
    def get(self, record_id: str) -> T | None:
        """Return a single record by id, if present."""

    @abstractmethod
    def reload(self) -> None:
        """Force a reload from the underlying store."""
