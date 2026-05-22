from datetime import datetime, timezone
from typing import Any

from app.models.api import ProofCheckRecord, ProofStatus, SourceRecord, SourceType


RECENT_ACTIVITY_DAYS = 365


def build_project_credibility(sources: list[SourceRecord], proof_checks: list[ProofCheckRecord]) -> list[dict[str, Any]]:
    checks_by_source = group_checks(proof_checks)
    live_by_repo_source_id = {
        source.metadata.get("repo_source_id"): source
        for source in sources
        if source.source_type == SourceType.live_project_url and source.metadata.get("repo_source_id")
    }
    projects: list[dict[str, Any]] = []
    for source in sources:
        if source.source_type != SourceType.github_repo:
            continue

        repo_checks = checks_by_source.get(str(source.id), [])
        repo_exists = any(check.check_type == "repo_exists" and check.status == ProofStatus.verified for check in repo_checks)
        live_source = live_by_repo_source_id.get(str(source.id))
        live_status = live_source.verification_status if live_source else None
        has_live = live_status == ProofStatus.verified
        recent = is_recent(str(source.metadata.get("updated_at") or ""))
        credibility = credibility_level(repo_exists, recent, has_live)
        projects.append(
            {
                "repo_name": source.metadata.get("repo_name") or source.title,
                "repo_url": source.url,
                "repo_exists": repo_exists,
                "language": source.metadata.get("language"),
                "updated_at": source.metadata.get("updated_at"),
                "live_url": live_source.url if live_source else None,
                "live_url_status": live_status.value if live_status else "missing",
                "credibility_level": credibility,
                "explanation": credibility_explanation(credibility),
            }
        )
    return projects


def group_checks(proof_checks: list[ProofCheckRecord]) -> dict[str, list[ProofCheckRecord]]:
    grouped: dict[str, list[ProofCheckRecord]] = {}
    for check in proof_checks:
        if check.source_id:
            grouped.setdefault(str(check.source_id), []).append(check)
    return grouped


def is_recent(updated_at: str) -> bool:
    if not updated_at:
        return False
    try:
        parsed = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
    except ValueError:
        return False
    return (datetime.now(timezone.utc) - parsed).days <= RECENT_ACTIVITY_DAYS


def credibility_level(repo_exists: bool, recent: bool, has_live: bool) -> str:
    if not repo_exists:
        return "weak_or_unverified"
    if has_live:
        return "repository_plus_live_product"
    if recent:
        return "repository_plus_recent_activity"
    return "repository_only"


def credibility_explanation(level: str) -> str:
    explanations = {
        "weak_or_unverified": "Repository proof could not be verified.",
        "repository_only": "Repository exists, but live product proof is missing.",
        "repository_plus_recent_activity": "Repository exists and has recent activity, but live product proof is missing.",
        "repository_plus_live_product": "Repository exists and a live product URL is verified.",
    }
    return explanations[level]
