"""Embassy holiday models."""

from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.models.common import Certainty, SourceType


class Holiday(BaseModel):
    """A holiday or estimated closure window."""

    id: str
    date: date
    end_date: date | None = None
    name: str
    certainty: Certainty
    source_type: SourceType
    notes: str | None = None

    @model_validator(mode="after")
    def validate_range(self) -> "Holiday":
        """Ensure end_date is not before start date."""
        if self.end_date is not None and self.end_date < self.date:
            raise ValueError(f"Holiday {self.id} end_date cannot precede date")
        return self

    @property
    def is_official_confirmed(self) -> bool:
        """True only for confirmed official holidays."""
        return self.certainty == Certainty.CONFIRMED and self.source_type == SourceType.OFFICIAL

    @property
    def label_suffix(self) -> str:
        """Human-readable certainty/source suffix for UI labels."""
        if self.is_official_confirmed:
            return "Confirmed"
        if self.certainty == Certainty.APPROXIMATE:
            return "Approximate"
        return "Unverified"


class HolidaysConfig(BaseModel):
    """Root holidays YAML document."""

    holidays: list[Holiday] = Field(default_factory=list)
