from uuid import UUID

from app.models.api import ProofCheckRecord, ProofStatus, SourceRecord, SourceType


STATUS_RANK = {
    ProofStatus.failed: 0,
    ProofStatus.unverified: 1,
    ProofStatus.partial: 2,
    ProofStatus.verified: 3,
}


def apply_source_statuses(sources: list[SourceRecord], checks: list[ProofCheckRecord]) -> list[SourceRecord]:
    checks_by_source: dict[UUID, list[ProofCheckRecord]] = {}
    for check in checks:
        if check.source_id is not None:
            checks_by_source.setdefault(check.source_id, []).append(check)

    updated: list[SourceRecord] = []
    for source in sources:
        source_checks = checks_by_source.get(source.id, [])
        if not source_checks:
            updated.append(source)
            continue

        statuses = [check.status for check in source_checks]
        check_statuses = {check.check_type: check.status for check in source_checks}

        if source.source_type == SourceType.github_repo and check_statuses.get("repo_exists") == ProofStatus.verified:
            source.verification_status = ProofStatus.verified
        elif source.source_type.value == "live_project_url" and source.metadata.get("project_repo_status") == ProofStatus.verified.value:
            if ProofStatus.failed in statuses:
                source.verification_status = ProofStatus.partial
            elif ProofStatus.unverified in statuses:
                source.verification_status = ProofStatus.partial
            else:
                source.verification_status = ProofStatus.verified
        elif ProofStatus.failed in statuses:
            source.verification_status = ProofStatus.failed
        elif ProofStatus.unverified in statuses:
            source.verification_status = ProofStatus.unverified
        elif ProofStatus.partial in statuses:
            source.verification_status = ProofStatus.partial
        else:
            source.verification_status = ProofStatus.verified

        updated.append(source)

    return updated
