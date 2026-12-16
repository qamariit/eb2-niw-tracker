"""Interview experience and pending voice-note models."""

from datetime import date

from pydantic import BaseModel, Field, field_validator

from app.models.common import ExperienceOutcome


class Experience(BaseModel):
    """A community-reported interview experience or outcome update."""

    id: str
    slug: str
    display_name: str
    anonymous: bool = False
    interview_date: date | None = None
    interview_date_approximate: bool = False
    date_is_post_date: bool = False
    post_date: date | None = None
    location: str | None = "Not specified"
    interview_type: str = "interview"
    outcome: ExperienceOutcome
    outcome_label: str
    duration_minutes: int | None = None
    duration_text: str | None = None
    passports_kept: bool | None = None
    questions: list[str] = Field(default_factory=list)
    additional_documents_requested: list[str] = Field(default_factory=list)
    questions_similar_to_first: bool | None = None
    travel_history_notes: str | None = None
    notes: str | None = None
    reported_date: date | None = None
    source_notes: str | None = None
    verified: bool = False
    source_file: str | None = Field(default=None, exclude=True)

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        """Require URL-safe slugs."""
        cleaned = value.strip().lower()
        if not cleaned or " " in cleaned:
            raise ValueError("slug must be a non-empty URL-safe string")
        return cleaned

    @property
    def public_name(self) -> str:
        """Return display name or anonymous label."""
        if self.anonymous:
            return "Anonymous applicant"
        return self.display_name

    @property
    def effective_sort_date(self) -> date | None:
        """Date used for sorting; never treat post dates as interview dates."""
        if self.interview_date is not None:
            return self.interview_date
        return self.reported_date or self.post_date


class PendingVoiceReport(BaseModel):
    """A pending voice note that is not yet a completed experience."""

    id: str
    name: str
    status: str = "awaiting_transcript"
    media_type: str = "voice_note"
    notes: str | None = None
    reported_date: date | None = None
    source_notes: str | None = None


class PendingVoiceNotes(BaseModel):
    """Root pending voice-notes YAML document."""

    items: list[PendingVoiceReport] = Field(default_factory=list)
