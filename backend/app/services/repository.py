from typing import Protocol
from uuid import UUID

from app.core.config import Settings, settings
from app.core.logging import logger
from app.models.api import AnalysisRecord, AnalysisReportResponse, DiagnosisStatus, ProofCheckRecord, SourceRecord
from app.services.report_assembler import assemble_report


class Repository(Protocol):
    def create_analysis(self, analysis: AnalysisRecord) -> AnalysisRecord:
        ...

    def get_analysis(self, analysis_id: UUID) -> AnalysisRecord | None:
        ...

    def save_sources(self, analysis_id: UUID, sources: list[SourceRecord]) -> list[SourceRecord]:
        ...

    def get_sources(self, analysis_id: UUID) -> list[SourceRecord]:
        ...

    def save_proof_checks(self, analysis_id: UUID, proof_checks: list[ProofCheckRecord]) -> list[ProofCheckRecord]:
        ...

    def get_proof_checks(self, analysis_id: UUID) -> list[ProofCheckRecord]:
        ...

    def get_report(self, analysis_id: UUID) -> AnalysisReportResponse | None:
        ...

    def save_evidence_profile(self, analysis_id: UUID, profile: dict) -> dict:
        ...

    def save_market_profile(self, analysis_id: UUID, profile: dict) -> dict:
        ...

    def get_evidence_profile(self, analysis_id: UUID) -> dict | None:
        ...

    def get_market_profile(self, analysis_id: UUID) -> dict | None:
        ...

    def update_analysis_diagnosis_status(self, analysis_id: UUID, status: DiagnosisStatus) -> AnalysisRecord | None:
        ...

    def save_final_diagnosis(self, analysis_id: UUID, diagnosis: dict) -> dict:
        ...

    def get_final_diagnosis(self, analysis_id: UUID) -> dict | None:
        ...


class InMemoryRepository:
    mode = "memory"

    def __init__(self) -> None:
        self.analyses: dict[UUID, AnalysisRecord] = {}
        self.sources: dict[UUID, list[SourceRecord]] = {}
        self.proof_checks: dict[UUID, list[ProofCheckRecord]] = {}
        self.evidence_profiles: dict[UUID, dict] = {}
        self.market_profiles: dict[UUID, dict] = {}
        self.final_diagnoses: dict[UUID, dict] = {}

    def create_analysis(self, analysis: AnalysisRecord) -> AnalysisRecord:
        self.analyses[analysis.id] = analysis
        self.sources[analysis.id] = []
        self.proof_checks[analysis.id] = []
        return analysis

    def get_analysis(self, analysis_id: UUID) -> AnalysisRecord | None:
        return self.analyses.get(analysis_id)

    def save_sources(self, analysis_id: UUID, sources: list[SourceRecord]) -> list[SourceRecord]:
        self.sources[analysis_id] = sources
        self.proof_checks[analysis_id] = []
        return sources

    def get_sources(self, analysis_id: UUID) -> list[SourceRecord]:
        return self.sources.get(analysis_id, [])

    def save_proof_checks(self, analysis_id: UUID, proof_checks: list[ProofCheckRecord]) -> list[ProofCheckRecord]:
        self.proof_checks[analysis_id] = proof_checks
        return proof_checks

    def get_proof_checks(self, analysis_id: UUID) -> list[ProofCheckRecord]:
        return self.proof_checks.get(analysis_id, [])

    def get_report(self, analysis_id: UUID) -> AnalysisReportResponse | None:
        analysis = self.get_analysis(analysis_id)
        if not analysis:
            return None
        report_analysis = analysis.model_copy()
        if (
            report_analysis.diagnosis_status == DiagnosisStatus.not_started
            and self.get_evidence_profile(analysis_id)
            and self.get_market_profile(analysis_id)
        ):
            report_analysis.diagnosis_status = DiagnosisStatus.reality_evaluation_ready

        return assemble_report(
            analysis=report_analysis,
            sources=self.get_sources(analysis_id),
            proof_checks=self.get_proof_checks(analysis_id),
        )

    def save_evidence_profile(self, analysis_id: UUID, profile: dict) -> dict:
        self.evidence_profiles[analysis_id] = profile
        return profile

    def save_market_profile(self, analysis_id: UUID, profile: dict) -> dict:
        self.market_profiles[analysis_id] = profile
        return profile

    def get_evidence_profile(self, analysis_id: UUID) -> dict | None:
        return self.evidence_profiles.get(analysis_id)

    def get_market_profile(self, analysis_id: UUID) -> dict | None:
        return self.market_profiles.get(analysis_id)

    def update_analysis_diagnosis_status(self, analysis_id: UUID, status: DiagnosisStatus) -> AnalysisRecord | None:
        analysis = self.get_analysis(analysis_id)
        if not analysis:
            return None
        analysis.diagnosis_status = status
        self.analyses[analysis_id] = analysis
        return analysis

    def save_final_diagnosis(self, analysis_id: UUID, diagnosis: dict) -> dict:
        self.final_diagnoses[analysis_id] = diagnosis
        analysis = self.get_analysis(analysis_id)
        if analysis:
            analysis.final_diagnosis = diagnosis
            self.analyses[analysis_id] = analysis
        return diagnosis

    def get_final_diagnosis(self, analysis_id: UUID) -> dict | None:
        return self.final_diagnoses.get(analysis_id)


def create_repository(config: Settings = settings) -> Repository:
    if config.supabase_url and config.supabase_service_role_key:
        from app.services.supabase_repository import SupabaseRepository

        logger.info("repository mode: supabase")
        return SupabaseRepository(config.supabase_url, config.supabase_service_role_key)

    logger.warning(
        "WARNING: TWOSOURCE is running with InMemoryRepository. Data will be lost on backend restart. "
        "Use SupabaseRepository for durable persistence."
    )
    return InMemoryRepository()


repository = create_repository()
