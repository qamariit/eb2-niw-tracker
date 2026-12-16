"""Community response-form board models."""

from datetime import date

from pydantic import BaseModel, Field, model_validator


class ResponseEntry(BaseModel):
    """A single response-form entry on the date board."""

    id: str
    date: date
    location: str


class ResponseMonth(BaseModel):
    """One month card on the board."""

    id: str
    label: str
    year: int
    entries: list[ResponseEntry] = Field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.entries)


class CurrentUpdate(BaseModel):
    """A current community status note shown on the board."""

    id: str
    label: str = "Current"
    title: str
    body: str
    reported_date: date | None = None
    verified: bool = False


class ResponsesBoard(BaseModel):
    """Root responses board YAML document."""

    title: str
    subtitle: str
    source_notes: str | None = None
    total_responses: int
    earliest_date: date
    latest_date: date
    location_totals: dict[str, int] = Field(default_factory=dict)
    current_updates: list[CurrentUpdate] = Field(default_factory=list)
    months: list[ResponseMonth] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_totals(self) -> "ResponsesBoard":
        actual = sum(len(month.entries) for month in self.months)
        if actual != self.total_responses:
            raise ValueError(f"total_responses={self.total_responses} but found {actual} entries")
        return self
