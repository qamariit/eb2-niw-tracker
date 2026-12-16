"""Preparation checklist models."""

from pydantic import BaseModel, Field


class ChecklistItem(BaseModel):
    """A single preparation checklist item."""

    id: str
    label: str
    category: str = "documents"
    order: int = 0


class ChecklistConfig(BaseModel):
    """Root checklist YAML document."""

    items: list[ChecklistItem] = Field(default_factory=list)
