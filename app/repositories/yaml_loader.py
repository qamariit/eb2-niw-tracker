"""YAML loading utilities with validation error context."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class YamlLoadError(Exception):
    """Raised when a YAML file cannot be loaded or validated."""

    def __init__(self, path: Path, message: str, original: Exception | None = None) -> None:
        self.path = path
        self.original = original
        super().__init__(f"{path}: {message}")


def load_yaml_file(path: Path) -> Any:
    """Load a YAML file and return the parsed document."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise YamlLoadError(path, f"Unable to read file: {exc}", exc) from exc
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise YamlLoadError(path, f"Invalid YAML syntax: {exc}", exc) from exc
    if data is None:
        raise YamlLoadError(path, "YAML file is empty")
    return data


def parse_model(path: Path, model: type[T], data: Any | None = None) -> T:
    """Validate YAML content against a Pydantic model."""
    payload = load_yaml_file(path) if data is None else data
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        raise YamlLoadError(path, f"Validation failed:\n{exc}", exc) from exc


def load_directory_models(
    directory: Path,
    model: type[T],
    *,
    pattern: str = "*.yaml",
) -> tuple[list[T], list[YamlLoadError]]:
    """Load every matching YAML file in a directory.

    Invalid records are collected as errors and never silently discarded.
    """
    items: list[T] = []
    errors: list[YamlLoadError] = []
    if not directory.exists():
        return items, errors

    for path in sorted(directory.glob(pattern)):
        if path.name.startswith("."):
            continue
        try:
            item = parse_model(path, model)
            if hasattr(item, "source_file"):
                object.__setattr__(item, "source_file", str(path))
            items.append(item)
        except YamlLoadError as exc:
            logger.error("Failed to load %s: %s", path, exc)
            errors.append(exc)
    return items, errors


def directory_mtime(path: Path) -> float:
    """Return the newest mtime under a path, or 0 if missing."""
    if not path.exists():
        return 0.0
    newest = path.stat().st_mtime
    if path.is_file():
        return newest
    for child in path.rglob("*"):
        try:
            newest = max(newest, child.stat().st_mtime)
        except OSError:
            continue
    return newest
