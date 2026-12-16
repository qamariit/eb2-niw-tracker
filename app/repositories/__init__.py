"""Repository layer for YAML-backed data access."""

from app.repositories.data_store import DataStore, get_data_store

__all__ = ["DataStore", "get_data_store"]
