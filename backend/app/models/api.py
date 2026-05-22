from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


class ProofStatus(StrEnum):
    verified = "verified"
    partial = "partial"
    unverified = "unverified"
    failed = "failed"


class ProofSeverity(StrEnum):
    info = "info"
    warning = "warning"
    critical = "critical"


class DiagnosisStatus(StrEnum):
    not_started = "not_started"
    reality_evaluation_ready = "reality_evaluation_ready"
    diagnosis_ready = "diagnosis_ready"
    failed = "failed"


class SourceType(StrEnum):
    resume = "resume"
    linkedin_profile = "linkedin_profile"
    github_profile = "github_profile"
    github_repo = "github_repo"
    project_claim = "project_claim"
    live_project_url = "live_project_url"
    job_description = "job_description"


class AnalysisCreateRequest(BaseModel):
    target_role: str = Field(min_length=1)


class ExtraProjectInput(BaseModel):
    project_name: str = ""
    live_url: str = ""
    repo_url_override: str = ""
    reason: str = ""

    @model_validator(mode="before")
    @classmethod
    def support_legacy_github_repo_url(cls, data: Any) -> Any:
        if isinstance(data, dict) and "repo_url_override" not in data and "github_repo_url" in data:
            data = {**data, "repo_url_override": data.get("github_repo_url") or ""}
        return data


ProjectSourceInput = ExtraProjectInput


class SourcesCreateRequest(BaseModel):
    target_role: str = ""
    resume_text: str = ""
    linkedin_url: str = ""
    linkedin_text: str = ""
    github_profile_url: str = ""
    extra_projects: list[ExtraProjectInput] = Field(default_factory=list)
    job_descriptions: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def support_legacy_projects(cls, data: Any) -> Any:
        if isinstance(data, dict) and "extra_projects" not in data and "projects" in data:
            data = {**data, "extra_projects": data.get("projects") or []}
        return data


class AnalysisRecord(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    target_role: str
    status: str = "draft"
    diagnosis_status: DiagnosisStatus = DiagnosisStatus.not_started
    final_diagnosis: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SourceRecord(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    analysis_id: UUID
    source_type: SourceType
    title: str | None = None
    url: str | None = None
    raw_text: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    verification_status: ProofStatus = ProofStatus.unverified
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProofCheckRecord(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    analysis_id: UUID
    source_id: UUID | None = None
    check_type: str
    status: ProofStatus
    severity: ProofSeverity
    result: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CandidateSignal(BaseModel):
    claimed_skills: list[str] = Field(default_factory=list)
    proven_skills: list[str] = Field(default_factory=list)
    weak_signals: list[str] = Field(default_factory=list)
    strong_signals: list[str] = Field(default_factory=list)
    missing_proof: list[str] = Field(default_factory=list)


class MarketSignal(BaseModel):
    required_skills: list[str] = Field(default_factory=list)
    repeated_demands: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    seniority_signals: list[str] = Field(default_factory=list)


class FitScore(BaseModel):
    score: int | None = None
    status: str = "pending_deterministic_evaluation"
    factors: dict[str, Any] = Field(default_factory=dict)


class MarketFitDiagnosis(BaseModel):
    diagnosis_status: DiagnosisStatus = DiagnosisStatus.not_started
    message: str = "Diagnosis has not started yet. Reality Evaluation must run first."
    target_role_reality_check: str | None = None
    supported_positioning: list[dict[str, Any]] = Field(default_factory=list)
    risky_positioning: list[dict[str, Any]] = Field(default_factory=list)
    market_demands_without_proof: list[dict[str, Any]] = Field(default_factory=list)
    proof_bottlenecks: list[dict[str, Any]] = Field(default_factory=list)
    optional_proof_repairs: list[dict[str, Any]] = Field(default_factory=list)
    current_market_position: str | None = None
    strong_zone: list[dict[str, Any]] = Field(default_factory=list)
    weak_zone: list[dict[str, Any]] = Field(default_factory=list)
    blocked_zone: list[dict[str, Any]] = Field(default_factory=list)
    missing_proof: list[dict[str, Any] | str] = Field(default_factory=list)
    skill_gaps: list[dict[str, Any]] = Field(default_factory=list)
    project_credibility_warning: list[dict[str, Any] | str] = Field(default_factory=list)
    resume_repositioning_direction: list[dict[str, Any] | str] = Field(default_factory=list)
    application_strategy: list[dict[str, Any]] = Field(default_factory=list)
    proof_repair_plan: list[dict[str, Any]] = Field(default_factory=list)
    seven_day_proof_plan: list[dict[str, Any]] = Field(default_factory=list)
    evidence_basis: list[str] = Field(default_factory=list)


class EvaluationResult(BaseModel):
    warnings: list[str] = Field(default_factory=list)
    status: str = "pending"


class ProjectSummary(BaseModel):
    project_name: str
    live_url: str | None = None
    live_url_status: ProofStatus
    matched_repo_url: str | None = None
    matched_repo_name: str | None = None
    repo_mapping_source: str
    repo_status: ProofStatus
    proof_status: ProofStatus


class GithubProofSummary(BaseModel):
    repo_name: str
    repo_url: str
    description: str | None = None
    language: str | None = None
    updated_at: str | None = None
    homepage: str | None = None
    live_url_status: ProofStatus | None = None
    proof_status: ProofStatus


class AnalysisReportResponse(BaseModel):
    analysis: AnalysisRecord
    sources: list[SourceRecord]
    proof_checks: list[ProofCheckRecord]
    project_summaries: list[ProjectSummary] = Field(default_factory=list)
    github_proof_summaries: list[GithubProofSummary] = Field(default_factory=list)
    diagnosis: MarketFitDiagnosis = Field(default_factory=MarketFitDiagnosis)
