"""YAML-backed data store with caching and automatic invalidation."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from app.config import Settings, get_settings
from app.models.checklist import ChecklistConfig, ChecklistItem
from app.models.experience import Experience, PendingVoiceNotes, PendingVoiceReport
from app.models.group import InterviewGroup
from app.models.holiday import Holiday, HolidaysConfig
from app.models.owner import SiteConfig
from app.models.questions import PracticeQuestion, QuestionsConfig
from app.models.reinterview import ReinterviewReport
from app.models.responses import ResponsesBoard
from app.models.tips import Tip, TipsConfig
from app.repositories.yaml_loader import (
    YamlLoadError,
    directory_mtime,
    load_directory_models,
    parse_model,
)

logger = logging.getLogger(__name__)


@dataclass
class LoadedData:
    """Immutable snapshot of all validated application data."""

    site: SiteConfig
    # Alias retained for templates/tests that still expect `.owner`.
    owner: SiteConfig
    holidays: list[Holiday]
    checklist: list[ChecklistItem]
    questions: list[PracticeQuestion]
    tips: list[Tip]
    groups: list[InterviewGroup]
    reinterviews: list[ReinterviewReport]
    experiences: list[Experience]
    pending: list[PendingVoiceReport]
    responses_board: ResponsesBoard | None = None
    load_errors: list[str] = field(default_factory=list)
    duplicate_warnings: list[str] = field(default_factory=list)
    loaded_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    data_updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class DataStore:
    """Repository facade over YAML files.

    Business logic depends on this interface so SQLite/PostgreSQL can replace
    the YAML implementation later without rewriting services.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.data_dir = Path(self.settings.data_dir)
        self._lock = threading.RLock()
        self._cache: LoadedData | None = None
        self._source_mtime: float = 0.0

    def _paths(self) -> dict[str, Path]:
        return {
            "site": self.data_dir / "config" / "site.yaml",
            "holidays": self.data_dir / "config" / "holidays.yaml",
            "checklist": self.data_dir / "config" / "checklist.yaml",
            "questions": self.data_dir / "config" / "questions.yaml",
            "tips": self.data_dir / "config" / "tips.yaml",
            "groups": self.data_dir / "groups",
            "reinterviews": self.data_dir / "reinterviews",
            "experiences": self.data_dir / "experiences",
            "pending": self.data_dir / "pending" / "voice-notes.yaml",
            "responses": self.data_dir / "responses" / "board.yaml",
        }

    def _current_mtime(self) -> float:
        paths = self._paths()
        return max(directory_mtime(path) for path in paths.values())

    def reload(self) -> LoadedData:
        """Force reload of all YAML data."""
        with self._lock:
            self._cache = None
            return self.get_data()

    def get_data(self) -> LoadedData:
        """Return cached data, reloading when source files change."""
        with self._lock:
            mtime = self._current_mtime()
            if self._cache is not None and mtime <= self._source_mtime:
                return self._cache
            loaded = self._load_all()
            self._cache = loaded
            self._source_mtime = mtime
            return loaded

    def _load_all(self) -> LoadedData:
        paths = self._paths()
        errors: list[str] = []
        warnings: list[str] = []

        try:
            site = parse_model(paths["site"], SiteConfig)
        except YamlLoadError as exc:
            raise RuntimeError(f"Site configuration is required: {exc}") from exc

        holidays: list[Holiday] = []
        try:
            holidays = parse_model(paths["holidays"], HolidaysConfig).holidays
        except YamlLoadError as exc:
            errors.append(str(exc))

        checklist: list[ChecklistItem] = []
        try:
            checklist = sorted(
                parse_model(paths["checklist"], ChecklistConfig).items,
                key=lambda item: item.order,
            )
        except YamlLoadError as exc:
            errors.append(str(exc))

        questions: list[PracticeQuestion] = []
        try:
            questions = sorted(
                parse_model(paths["questions"], QuestionsConfig).questions,
                key=lambda item: item.order,
            )
        except YamlLoadError as exc:
            errors.append(str(exc))

        tips: list[Tip] = []
        try:
            tips = sorted(
                parse_model(paths["tips"], TipsConfig).tips,
                key=lambda item: item.order,
            )
        except YamlLoadError as exc:
            errors.append(str(exc))

        groups, group_errors = load_directory_models(paths["groups"], InterviewGroup)
        errors.extend(str(err) for err in group_errors)
        groups = sorted(groups, key=lambda g: g.first_interview_date)

        reinterviews, reinterview_errors = load_directory_models(
            paths["reinterviews"], ReinterviewReport
        )
        errors.extend(str(err) for err in reinterview_errors)
        reinterviews = sorted(reinterviews, key=lambda r: r.id)

        experiences, experience_errors = load_directory_models(paths["experiences"], Experience)
        errors.extend(str(err) for err in experience_errors)
        experiences = sorted(
            experiences,
            key=lambda e: (
                e.effective_sort_date is None,
                e.effective_sort_date or datetime.min.date(),
                e.slug,
            ),
            reverse=True,
        )

        pending: list[PendingVoiceReport] = []
        try:
            pending = parse_model(paths["pending"], PendingVoiceNotes).items
        except YamlLoadError as exc:
            errors.append(str(exc))

        responses_board: ResponsesBoard | None = None
        if paths["responses"].exists():
            try:
                responses_board = parse_model(paths["responses"], ResponsesBoard)
            except YamlLoadError as exc:
                errors.append(str(exc))

        warnings.extend(self._detect_duplicates(reinterviews, experiences, groups))

        updated_at = datetime.fromtimestamp(self._current_mtime(), tz=UTC)
        if errors:
            logger.warning("Loaded data with %s validation error(s)", len(errors))
        return LoadedData(
            site=site,
            owner=site,
            holidays=holidays,
            checklist=checklist,
            questions=questions,
            tips=tips,
            groups=groups,
            reinterviews=reinterviews,
            experiences=experiences,
            pending=pending,
            responses_board=responses_board,
            load_errors=errors,
            duplicate_warnings=warnings,
            loaded_at=datetime.now(UTC),
            data_updated_at=updated_at,
        )

    def _detect_duplicates(
        self,
        reinterviews: list[ReinterviewReport],
        experiences: list[Experience],
        groups: list[InterviewGroup],
    ) -> list[str]:
        warnings: list[str] = []

        def check(ids: list[str], label: str) -> None:
            seen: set[str] = set()
            for item_id in ids:
                if item_id in seen:
                    warnings.append(f"Duplicate {label} id detected: {item_id}")
                seen.add(item_id)

        check([r.id for r in reinterviews], "reinterview")
        check([e.id for e in experiences], "experience")
        check([e.slug for e in experiences], "experience slug")
        check([g.id for g in groups], "group")

        # Near-duplicate reinterview content: same first + reinterview + category
        signature_seen: dict[tuple[object, ...], str] = {}
        for report in reinterviews:
            signature = (
                report.first_interview_date,
                report.reinterview_date,
                report.category.strip().lower(),
                report.group_id,
            )
            if signature in signature_seen:
                warnings.append(
                    "Possible duplicate reinterview content: "
                    f"{signature_seen[signature]} and {report.id}"
                )
            else:
                signature_seen[signature] = report.id
        return warnings

    # Convenience accessors used by routes/services
    def get_owner(self) -> SiteConfig:
        return self.get_data().site

    def get_site(self) -> SiteConfig:
        return self.get_data().site

    def list_holidays(self) -> list[Holiday]:
        return self.get_data().holidays

    def list_groups(self) -> list[InterviewGroup]:
        return self.get_data().groups

    def list_reinterviews(self) -> list[ReinterviewReport]:
        return self.get_data().reinterviews

    def get_reinterview(self, report_id: str) -> ReinterviewReport | None:
        for report in self.list_reinterviews():
            if report.id == report_id:
                return report
        return None

    def list_experiences(self) -> list[Experience]:
        return self.get_data().experiences

    def get_experience_by_slug(self, slug: str) -> Experience | None:
        for experience in self.list_experiences():
            if experience.slug == slug:
                return experience
        return None

    def list_pending(self) -> list[PendingVoiceReport]:
        return self.get_data().pending

    def list_checklist(self) -> list[ChecklistItem]:
        return self.get_data().checklist

    def list_questions(self) -> list[PracticeQuestion]:
        return self.get_data().questions

    def list_tips(self) -> list[Tip]:
        return self.get_data().tips

    def get_responses_board(self) -> ResponsesBoard | None:
        return self.get_data().responses_board


_store: DataStore | None = None
_store_lock = threading.Lock()


def get_data_store(settings: Settings | None = None) -> DataStore:
    """Return the process-wide data store singleton."""
    global _store
    with _store_lock:
        if _store is None:
            _store = DataStore(settings=settings)
        return _store


def reset_data_store() -> None:
    """Reset the singleton (used by tests)."""
    global _store
    with _store_lock:
        _store = None
