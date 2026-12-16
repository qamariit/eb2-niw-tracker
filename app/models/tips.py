"""Interview preparation tip models."""

from pydantic import BaseModel, Field


class Tip(BaseModel):
    """A preparation tip."""

    id: str
    title: str
    body: str
    order: int = 0


class TipsConfig(BaseModel):
    """Root tips YAML document."""

    tips: list[Tip] = Field(default_factory=list)
