"""Practice interview question models."""

from pydantic import BaseModel, Field


class PracticeQuestion(BaseModel):
    """A practice question with optional reveal tip."""

    id: str
    prompt: str
    tip: str
    category: str = "general"
    commonly_reported: bool = False
    order: int = 0


class QuestionsConfig(BaseModel):
    """Root questions YAML document."""

    questions: list[PracticeQuestion] = Field(default_factory=list)
