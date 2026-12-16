"""First interview group status calculations."""

from __future__ import annotations

from app.models.common import GroupStatus
from app.models.group import GroupStatusView, InterviewGroup
from app.models.reinterview import ReinterviewReport

STATUS_LABELS = {
    GroupStatus.DONE: "Done",
    GroupStatus.WAITING: "Waiting",
    GroupStatus.NO_REPORTS_YET: "No reports yet",
}


def compute_group_statuses(
    groups: list[InterviewGroup],
    reports: list[ReinterviewReport],
) -> list[GroupStatusView]:
    """Calculate dynamic group statuses from community reinterview reports.

    Done means at least one reinterview email has been reported for the group.
    It does not mean visas were issued or every applicant was contacted.
    """
    by_group: dict[str, list[ReinterviewReport]] = {group.id: [] for group in groups}
    for report in reports:
        by_group.setdefault(report.group_id, []).append(report)

    views: list[GroupStatusView] = []
    for group in groups:
        group_reports = by_group.get(group.id, [])
        email_reports = [r for r in group_reports if r.email_received or r.reinterview_date]
        count = len(group_reports)

        if email_reports:
            status = GroupStatus.DONE
            notes = (
                f"{count} reinterview report(s). Done means emails were reported, "
                "not that visas were issued."
            )
        elif group.is_owner_group:
            status = GroupStatus.WAITING
            notes = "Owner first interview group has no reported reinterview email yet."
        else:
            status = GroupStatus.NO_REPORTS_YET
            notes = "No community reports are available for this group yet."

        views.append(
            GroupStatusView(
                group=group,
                status=status,
                status_label=STATUS_LABELS[status],
                report_count=count,
                report_ids=[r.id for r in group_reports],
                notes=notes,
            )
        )
    return views
