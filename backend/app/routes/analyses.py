from uuid import UUID

from fastapi import APIRouter

from app.core.errors import not_found
from app.diagnosis.market_fit_diagnosis import build_market_fit_diagnosis, normalize_market_fit_diagnosis_payload
from app.models.api import AnalysisCreateRequest, AnalysisRecord, AnalysisReportResponse, DiagnosisStatus, SourcesCreateRequest
from app.models.api import SourceRecord, SourceType
from app.reality.reality_profile import build_reality_gaps, build_reality_profile_with_repo_content, build_signal_matrix
from app.services.proof_verifier import ProofVerifier
from app.services.project_matching import match_projects_to_repos
from app.services.repository import repository
from app.services.source_builder import build_sources
from app.services.source_status import apply_source_statuses

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.post("/create", response_model=AnalysisRecord)
def create_analysis(payload: AnalysisCreateRequest) -> AnalysisRecord:
    return repository.create_analysis(AnalysisRecord(target_role=payload.target_role))


@router.post("/{analysis_id}/sources")
def save_sources(analysis_id: UUID, payload: SourcesCreateRequest) -> dict[str, int]:
    analysis = repository.get_analysis(analysis_id)
    if not analysis:
        raise not_found("Analysis not found")

    sources = build_sources(analysis_id, payload)
    repository.save_sources(analysis_id, sources)
    return {"sources": len(sources)}


@router.post("/{analysis_id}/verify")
async def verify_sources(analysis_id: UUID) -> dict[str, int]:
    analysis = repository.get_analysis(analysis_id)
    if not analysis:
        raise not_found("Analysis not found")

    sources = [
        source
        for source in repository.get_sources(analysis_id)
        if not source.metadata.get("discovered_from_profile")
    ]
    verifier = ProofVerifier()
    discovered_sources, discovery_checks = await verifier.discover_profile_repos(sources)
    sources = [*sources, *discovered_sources, *build_homepage_live_sources(discovered_sources)]
    matching_checks = match_projects_to_repos(sources)
    checks = [*discovery_checks, *matching_checks, *(await verifier.verify(sources))]
    repository.save_sources(analysis_id, apply_source_statuses(sources, checks))
    repository.save_proof_checks(analysis_id, checks)
    return {"proof_checks": len(checks)}


@router.get("/{analysis_id}/report", response_model=AnalysisReportResponse)
def get_report(analysis_id: UUID) -> AnalysisReportResponse:
    report = repository.get_report(analysis_id)
    if not report:
        raise not_found("Analysis not found")

    return report


@router.post("/{analysis_id}/reality")
async def run_reality_evaluation(analysis_id: UUID) -> dict:
    analysis = repository.get_analysis(analysis_id)
    if not analysis:
        raise not_found("Analysis not found")

    profile = await build_reality_profile_with_repo_content(
        sources=repository.get_sources(analysis_id),
        proof_checks=repository.get_proof_checks(analysis_id),
    )
    repository.save_evidence_profile(analysis_id, profile["candidate_reality_profile"])
    repository.save_market_profile(analysis_id, profile["market_reality_profile"])
    repository.update_analysis_diagnosis_status(analysis_id, DiagnosisStatus.reality_evaluation_ready)
    return profile


@router.get("/{analysis_id}/reality")
def get_reality_evaluation(analysis_id: UUID) -> dict:
    analysis = repository.get_analysis(analysis_id)
    if not analysis:
        raise not_found("Analysis not found")

    return load_reality_profile(analysis_id)


@router.post("/{analysis_id}/diagnosis")
def run_market_fit_diagnosis(analysis_id: UUID) -> dict:
    analysis = repository.get_analysis(analysis_id)
    if not analysis:
        raise not_found("Analysis not found")

    reality_profile = load_reality_profile(analysis_id)
    diagnosis = build_market_fit_diagnosis(reality_profile, target_role=analysis.target_role)
    repository.save_final_diagnosis(analysis_id, diagnosis)
    repository.update_analysis_diagnosis_status(analysis_id, DiagnosisStatus.diagnosis_ready)
    return diagnosis


@router.get("/{analysis_id}/diagnosis")
def get_market_fit_diagnosis(analysis_id: UUID) -> dict:
    analysis = repository.get_analysis(analysis_id)
    if not analysis:
        raise not_found("Analysis not found")

    diagnosis = repository.get_final_diagnosis(analysis_id)
    if not diagnosis:
        if reality_profile_exists(analysis_id):
            return {
                "diagnosis_status": DiagnosisStatus.reality_evaluation_ready.value,
                "message": "Market Fit Diagnosis has not been generated yet.",
            }
        return {
            "diagnosis_status": analysis.diagnosis_status.value,
            "message": "Market Fit Diagnosis is not ready. Reality Evaluation must run first."
            if analysis.diagnosis_status == DiagnosisStatus.not_started
            else "Market Fit Diagnosis has not been generated yet.",
        }
    return normalize_market_fit_diagnosis_payload(
        diagnosis,
        target_role=analysis.target_role,
        job_description_count=len([source for source in repository.get_sources(analysis_id) if source.source_type == SourceType.job_description]),
    )


def reality_profile_exists(analysis_id: UUID) -> bool:
    return bool(repository.get_evidence_profile(analysis_id) and repository.get_market_profile(analysis_id))


def load_reality_profile(analysis_id: UUID) -> dict:
    candidate = repository.get_evidence_profile(analysis_id)
    market = repository.get_market_profile(analysis_id)
    if not candidate or not market:
        raise not_found("Reality Evaluation must run before Market Fit Diagnosis.")

    candidate.setdefault("repo_content_evidence", [])
    candidate.setdefault("all_skill_signals", [*candidate.get("claimed_skills", []), *candidate.get("repo_evidenced_skills", [])])
    if not market.get("job_description_count"):
        market["job_description_count"] = len([source for source in repository.get_sources(analysis_id) if source.source_type == SourceType.job_description])
    signal_matrix = build_signal_matrix(candidate, market)
    return {
        "candidate_reality_profile": candidate,
        "market_reality_profile": market,
        "signal_matrix": signal_matrix,
        "reality_gaps": build_reality_gaps(signal_matrix),
    }


def build_homepage_live_sources(discovered_sources: list[SourceRecord]) -> list[SourceRecord]:
    live_sources: list[SourceRecord] = []
    for source in discovered_sources:
        homepage = str(source.metadata.get("homepage") or "").strip()
        if not homepage:
            continue

        live_sources.append(
            SourceRecord(
                analysis_id=source.analysis_id,
                source_type=SourceType.live_project_url,
                title=f"{source.title} homepage",
                url=homepage,
                metadata={
                    "repo_source_id": str(source.id),
                    "repo_name": source.metadata.get("repo_name"),
                    "source_kind": "github_repo_homepage",
                    "discovered_from_repo_homepage": True,
                },
            )
        )
    return live_sources
