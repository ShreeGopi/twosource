import re

from app.models.api import ProofCheckRecord, ProofSeverity, ProofStatus, SourceRecord, SourceType


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def match_projects_to_repos(sources: list[SourceRecord]) -> list[ProofCheckRecord]:
    repo_sources = [
        source
        for source in sources
        if source.source_type == SourceType.github_repo and source.metadata.get("discovered_from_profile")
    ]
    live_project_sources = [
        source
        for source in sources
        if source.source_type == SourceType.live_project_url and not source.metadata.get("discovered_from_repo_homepage")
    ]
    checks: list[ProofCheckRecord] = []

    for project_source in live_project_sources:
        project_name = str(project_source.metadata.get("project_name") or project_source.title or "")
        override = str(project_source.metadata.get("repo_url_override") or "").strip()

        if override:
            project_source.metadata["repo_mapping_source"] = "manual_override"
            project_source.metadata["matched_repo_url"] = override
            project_source.metadata["project_repo_status"] = ProofStatus.partial.value
            continue

        matched_repo = find_matching_repo(project_name, repo_sources)
        if matched_repo:
            project_source.metadata["repo_mapping_source"] = "auto_discovered_from_github_profile"
            project_source.metadata["matched_repo_url"] = matched_repo.url
            project_source.metadata["matched_repo_name"] = matched_repo.metadata.get("repo_name")
            project_source.metadata["project_repo_status"] = ProofStatus.verified.value
            checks.append(
                ProofCheckRecord(
                    analysis_id=project_source.analysis_id,
                    source_id=project_source.id,
                    check_type="project_repo_auto_matched",
                    status=ProofStatus.verified,
                    severity=ProofSeverity.info,
                    result={
                        "project_name": project_name,
                        "repo_name": matched_repo.metadata.get("repo_name"),
                        "repo_url": matched_repo.url,
                        "mapping_source": "auto_discovered_from_github_profile",
                    },
                )
            )
            continue

        project_source.metadata["repo_mapping_source"] = "missing"
        project_source.metadata["project_repo_status"] = ProofStatus.unverified.value
        checks.append(
            ProofCheckRecord(
                analysis_id=project_source.analysis_id,
                source_id=project_source.id,
                check_type="project_repo_missing",
                status=ProofStatus.unverified,
                severity=ProofSeverity.warning,
                result={
                    "project_name": project_name,
                    "reason": "no_repo_override_or_profile_repo_match",
                    "mapping_source": "missing",
                },
            )
        )

    return checks


def find_matching_repo(project_name: str, repo_sources: list[SourceRecord]) -> SourceRecord | None:
    normalized_project = normalize_name(project_name)
    if not normalized_project:
        return None

    for repo in repo_sources:
        normalized_repo = normalize_name(str(repo.metadata.get("repo_name") or repo.title or ""))
        if normalized_project == normalized_repo:
            return repo

    for repo in repo_sources:
        normalized_repo = normalize_name(str(repo.metadata.get("repo_name") or repo.title or ""))
        if normalized_project in normalized_repo or normalized_repo in normalized_project:
            return repo

    return None
