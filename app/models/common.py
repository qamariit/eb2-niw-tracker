"""Shared enums and helpers for domain models."""

from enum import Enum


class Certainty(str, Enum):
    """How certain a date or holiday claim is."""

    CONFIRMED = "confirmed"
    APPROXIMATE = "approximate"
    UNVERIFIED = "unverified"


class SourceType(str, Enum):
    """Origin of a holiday or schedule claim."""

    OFFICIAL = "official"
    COMMUNITY = "community"
    COMMUNITY_ESTIMATE = "community_estimate"


class DatePrecision(str, Enum):
    """Precision of a first-interview group date."""

    EXACT = "exact"
    MONTH = "month"
    APPROXIMATE = "approximate"


class ReportStatus(str, Enum):
    """Distinct reinterview-related event statuses.

    These are intentionally not interchangeable:
    - email_received_no_date: email reported, no confirmed reinterview date
    - reinterview_scheduled: a reinterview date was reported
    - reinterview_completed: a reinterview actually happened
    - administrative_processing: AP after interview
    - conditional_approval: conditional approval reported
    - visa_issued: visas reported as received
    """

    EMAIL_RECEIVED_NO_DATE = "email_received_no_date"
    REINTERVIEW_SCHEDULED = "reinterview_scheduled"
    REINTERVIEW_COMPLETED = "reinterview_completed"
    ADMINISTRATIVE_PROCESSING = "administrative_processing"
    CONDITIONAL_APPROVAL = "conditional_approval"
    VISA_ISSUED = "visa_issued"


class GroupStatus(str, Enum):
    """Dynamic first-interview group status."""

    DONE = "done"
    WAITING = "waiting"
    NO_REPORTS_YET = "no_reports_yet"


class ExperienceOutcome(str, Enum):
    """Interview experience outcomes."""

    ADMINISTRATIVE_PROCESSING = "administrative_processing"
    CONDITIONAL_APPROVAL = "conditional_approval"
    APPROVED = "approved"
    VISA_ISSUED = "visa_issued"
    PENDING = "pending"
    UNKNOWN = "unknown"
