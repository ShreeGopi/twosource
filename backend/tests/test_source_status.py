from uuid import uuid4

from app.models.api import ProofCheckRecord, ProofSeverity, ProofStatus, SourceRecord, SourceType
from app.services.source_status import apply_source_statuses


def test_verified_repo_stays_verified_when_homepage_is_missing() -> None:
    analysis_id = uuid4()
    repo_source = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.github_repo,
        url="https://github.com/example/project",
        metadata={"discovered_from_profile": True},
    )
    checks = [
        ProofCheckRecord(
            analysis_id=analysis_id,
            source_id=repo_source.id,
            check_type="repo_homepage_found",
            status=ProofStatus.unverified,
            severity=ProofSeverity.warning,
        ),
        ProofCheckRecord(
            analysis_id=analysis_id,
            source_id=repo_source.id,
            check_type="repo_exists",
            status=ProofStatus.verified,
            severity=ProofSeverity.info,
        ),
    ]

    [updated] = apply_source_statuses([repo_source], checks)

    assert updated.verification_status == ProofStatus.verified
