from uuid import UUID

from app.models.api import SourceRecord, SourceType, SourcesCreateRequest


def build_sources(analysis_id: UUID, payload: SourcesCreateRequest) -> list[SourceRecord]:
    sources: list[SourceRecord] = []

    sources.append(
        SourceRecord(
            analysis_id=analysis_id,
            source_type=SourceType.resume,
            title="Resume",
            raw_text=payload.resume_text,
        )
    )

    sources.append(
        SourceRecord(
            analysis_id=analysis_id,
            source_type=SourceType.linkedin_profile,
            title="LinkedIn Profile",
            url=payload.linkedin_url,
            raw_text=payload.linkedin_text or None,
        )
    )

    sources.append(
        SourceRecord(
            analysis_id=analysis_id,
            source_type=SourceType.github_profile,
            title="GitHub Profile",
            url=payload.github_profile_url,
        )
    )

    for project in payload.extra_projects:
        metadata = {
            "project_name": project.project_name,
            "repo_url_override": project.repo_url_override,
            "reason": project.reason,
            "extra_project": True,
        }
        sources.append(
            SourceRecord(
                analysis_id=analysis_id,
                source_type=SourceType.project_claim,
                title=project.project_name or "Extra project proof",
                metadata=metadata,
            )
        )
        if project.repo_url_override.strip():
            sources.append(
                SourceRecord(
                    analysis_id=analysis_id,
                    source_type=SourceType.github_repo,
                    title=project.project_name or "Project repository override",
                    url=project.repo_url_override,
                    metadata={**metadata, "manual_override": True},
                )
            )
        sources.append(
            SourceRecord(
                analysis_id=analysis_id,
                source_type=SourceType.live_project_url,
                title=project.project_name or "Live project",
                url=project.live_url,
                metadata={**metadata, "source_kind": "extra_project"},
            )
        )

    for index, job_description in enumerate(payload.job_descriptions, start=1):
        sources.append(
            SourceRecord(
                analysis_id=analysis_id,
                source_type=SourceType.job_description,
                title=f"Job description {index}",
                raw_text=job_description,
            )
        )

    return sources
