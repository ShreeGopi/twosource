from uuid import uuid4

from app.models.api import SourceRecord, SourceType
from app.services.project_matching import match_projects_to_repos


def test_project_matching_auto_matches_discovered_repo() -> None:
    analysis_id = uuid4()
    live_source = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.live_project_url,
        title="OneSource",
        url="https://onesource.example",
        metadata={"project_name": "OneSource"},
    )
    repo_source = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.github_repo,
        title="onesource",
        url="https://github.com/example/onesource",
        metadata={"discovered_from_profile": True, "repo_name": "onesource"},
    )

    checks = match_projects_to_repos([live_source, repo_source])

    assert checks[0].check_type == "project_repo_auto_matched"
    assert live_source.metadata["repo_mapping_source"] == "auto_discovered_from_github_profile"
    assert live_source.metadata["matched_repo_url"] == "https://github.com/example/onesource"


def test_project_matching_marks_missing_without_override_or_match() -> None:
    analysis_id = uuid4()
    live_source = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.live_project_url,
        title="MediaTranslate",
        url="https://media.example",
        metadata={"project_name": "MediaTranslate"},
    )

    checks = match_projects_to_repos([live_source])

    assert checks[0].check_type == "project_repo_missing"
    assert live_source.metadata["repo_mapping_source"] == "missing"
