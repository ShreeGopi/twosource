from app.diagnosis.market_fit_diagnosis import normalize_market_fit_diagnosis_payload
from app.models.api import (
    AnalysisRecord,
    AnalysisReportResponse,
    GithubProofSummary,
    MarketFitDiagnosis,
    ProjectSummary,
    ProofCheckRecord,
    ProofStatus,
    SourceRecord,
    SourceType,
)


def assemble_report(
    analysis: AnalysisRecord,
    sources: list[SourceRecord],
    proof_checks: list[ProofCheckRecord],
) -> AnalysisReportResponse:
    return AnalysisReportResponse(
        analysis=analysis,
        sources=sources,
        proof_checks=proof_checks,
        project_summaries=build_project_summaries(sources),
        github_proof_summaries=build_github_proof_summaries(sources),
        diagnosis=build_market_fit_diagnosis_model(analysis, sources),
    )


def build_market_fit_diagnosis_model(analysis: AnalysisRecord, sources: list[SourceRecord]) -> MarketFitDiagnosis:
    if not analysis.final_diagnosis:
        return MarketFitDiagnosis(diagnosis_status=analysis.diagnosis_status)

    payload = dict(analysis.final_diagnosis)
    payload["diagnosis_status"] = payload.get("diagnosis_status", analysis.diagnosis_status)
    payload = normalize_market_fit_diagnosis_payload(
        payload,
        target_role=analysis.target_role,
        job_description_count=len([source for source in sources if source.source_type == SourceType.job_description]),
    )
    return MarketFitDiagnosis.model_validate(payload)


def build_github_proof_summaries(sources: list[SourceRecord]) -> list[GithubProofSummary]:
    summaries: list[GithubProofSummary] = []
    homepage_sources_by_repo = {
        source.metadata.get("repo_source_id"): source
        for source in sources
        if source.source_type == SourceType.live_project_url and source.metadata.get("discovered_from_repo_homepage")
    }

    for source in sources:
        if source.source_type != SourceType.github_repo or not source.metadata.get("discovered_from_profile"):
            continue

        homepage_source = homepage_sources_by_repo.get(str(source.id))
        live_status = homepage_source.verification_status if homepage_source else None
        summaries.append(
            GithubProofSummary(
                repo_name=str(source.metadata.get("repo_name") or source.title or ""),
                repo_url=source.url or str(source.metadata.get("html_url") or ""),
                description=source.metadata.get("description"),
                language=source.metadata.get("language"),
                updated_at=source.metadata.get("updated_at"),
                homepage=source.metadata.get("homepage"),
                live_url_status=live_status,
                proof_status=combine_github_proof_status(source.verification_status, live_status),
            )
        )

    return summaries


def combine_github_proof_status(repo_status: ProofStatus, live_status: ProofStatus | None) -> ProofStatus:
    if live_status == ProofStatus.verified:
        return ProofStatus.verified
    if repo_status == ProofStatus.verified:
        return ProofStatus.partial
    return repo_status


def build_project_summaries(sources: list[SourceRecord]) -> list[ProjectSummary]:
    summaries: list[ProjectSummary] = []
    for source in sources:
        if source.source_type != SourceType.live_project_url or source.metadata.get("discovered_from_repo_homepage"):
            continue

        repo_status = resolve_project_repo_status(source, sources)
        proof_status = combine_project_status(source.verification_status, repo_status)
        summaries.append(
            ProjectSummary(
                project_name=str(source.metadata.get("project_name") or source.title or ""),
                live_url=source.url,
                live_url_status=source.verification_status,
                matched_repo_url=source.metadata.get("matched_repo_url"),
                matched_repo_name=source.metadata.get("matched_repo_name"),
                repo_mapping_source=str(source.metadata.get("repo_mapping_source") or "missing"),
                repo_status=repo_status,
                proof_status=proof_status,
            )
        )
    return summaries


def resolve_project_repo_status(project_source: SourceRecord, sources: list[SourceRecord]) -> ProofStatus:
    mapping_source = project_source.metadata.get("repo_mapping_source")
    matched_repo_url = project_source.metadata.get("matched_repo_url")

    if mapping_source == "manual_override" and matched_repo_url:
        for source in sources:
            if source.source_type == SourceType.github_repo and source.url == matched_repo_url and source.metadata.get("manual_override"):
                return source.verification_status

    return ProofStatus(project_source.metadata.get("project_repo_status", ProofStatus.unverified.value))


def combine_project_status(live_status: ProofStatus, repo_status: ProofStatus) -> ProofStatus:
    if live_status == ProofStatus.verified and repo_status == ProofStatus.verified:
        return ProofStatus.verified
    if live_status == ProofStatus.failed and repo_status in {ProofStatus.failed, ProofStatus.unverified}:
        return ProofStatus.failed
    if live_status == ProofStatus.unverified and repo_status == ProofStatus.unverified:
        return ProofStatus.unverified
    if live_status == ProofStatus.failed and repo_status == ProofStatus.partial:
        return ProofStatus.partial
    if repo_status == ProofStatus.verified or live_status == ProofStatus.verified:
        return ProofStatus.partial
    return ProofStatus.partial
