from typing import Any
from uuid import UUID

import httpx

from app.models.api import AnalysisRecord, AnalysisReportResponse, DiagnosisStatus, ProofCheckRecord, SourceRecord
from app.services.report_assembler import assemble_report


class SupabaseRepository:
    mode = "supabase"

    def __init__(self, supabase_url: str, service_role_key: str, client: httpx.Client | None = None) -> None:
        self.base_url = supabase_url.rstrip("/")
        self.client = client or httpx.Client(timeout=20)
        self.headers = {
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    def create_analysis(self, analysis: AnalysisRecord) -> AnalysisRecord:
        rows = self._request(
            "POST",
            "analyses",
            json=[analysis_to_row(analysis)],
        )
        return AnalysisRecord.model_validate(rows[0])

    def get_analysis(self, analysis_id: UUID) -> AnalysisRecord | None:
        rows = self._request("GET", "analyses", params={"id": f"eq.{analysis_id}", "limit": "1"})
        if not rows:
            return None
        return analysis_from_row(rows[0])

    def save_sources(self, analysis_id: UUID, sources: list[SourceRecord]) -> list[SourceRecord]:
        self._delete("proof_checks", analysis_id)
        self._delete("sources", analysis_id)
        if not sources:
            return []

        rows = self._request("POST", "sources", json=[source_to_row(source) for source in sources])
        return [SourceRecord.model_validate(row) for row in rows]

    def get_sources(self, analysis_id: UUID) -> list[SourceRecord]:
        rows = self._request(
            "GET",
            "sources",
            params={"analysis_id": f"eq.{analysis_id}", "order": "created_at.asc"},
        )
        return [SourceRecord.model_validate(row) for row in rows]

    def save_proof_checks(self, analysis_id: UUID, proof_checks: list[ProofCheckRecord]) -> list[ProofCheckRecord]:
        self._delete("proof_checks", analysis_id)
        if not proof_checks:
            return []

        rows = self._request("POST", "proof_checks", json=[proof_check_to_row(check) for check in proof_checks])
        return [ProofCheckRecord.model_validate(row) for row in rows]

    def get_proof_checks(self, analysis_id: UUID) -> list[ProofCheckRecord]:
        rows = self._request(
            "GET",
            "proof_checks",
            params={"analysis_id": f"eq.{analysis_id}", "order": "created_at.asc"},
        )
        return [ProofCheckRecord.model_validate(row) for row in rows]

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
        row = {
            "analysis_id": str(analysis_id),
            "candidate_reality_profile": profile,
            "claimed_skills": profile.get("claimed_skills", []),
            "proven_skills": profile.get("repo_evidenced_skills", []),
            "weak_signals": profile.get("weak_signals", []),
            "strong_signals": profile.get("live_proven_projects", []),
            "unverified_claims": {
                "all_skill_signals": profile.get("all_skill_signals", []),
                "repo_content_evidence": profile.get("repo_content_evidence", []),
            },
            "missing_proof": profile.get("missing_proof", []),
            "project_credibility": profile.get("project_credibility", []),
        }
        try:
            rows = self._upsert_evidence_profile(row)
        except RuntimeError:
            legacy_row = dict(row)
            legacy_row.pop("candidate_reality_profile", None)
            rows = self._upsert_evidence_profile(legacy_row)
        return rows[0]

    def _upsert_evidence_profile(self, row: dict[str, Any]) -> Any:
        return self._request(
            "POST",
            "evidence_profile",
            params={"on_conflict": "analysis_id"},
            json=[row],
            extra_headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        )

    def save_market_profile(self, analysis_id: UUID, profile: dict) -> dict:
        row = {
            "analysis_id": str(analysis_id),
            "market_reality_profile": profile,
            "required_skills": profile.get("required_skill_candidates", []),
            "repeated_demands": profile.get("repeated_demands", []),
            "tools": profile.get("skill_frequency", []),
            "responsibilities": profile.get("demand_levels", []),
            "seniority_signals": [],
            "metadata": {"job_description_count": profile.get("job_description_count", 0)},
        }
        try:
            rows = self._upsert_market_profile(row)
        except RuntimeError:
            legacy_row = dict(row)
            legacy_row.pop("metadata", None)
            rows = self._upsert_market_profile(legacy_row)
        return rows[0]

    def _upsert_market_profile(self, row: dict[str, Any]) -> Any:
        return self._request(
            "POST",
            "market_profile",
            params={"on_conflict": "analysis_id"},
            json=[row],
            extra_headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        )

    def get_evidence_profile(self, analysis_id: UUID) -> dict | None:
        rows = self._request("GET", "evidence_profile", params={"analysis_id": f"eq.{analysis_id}", "limit": "1"})
        if not rows:
            return None
        row = rows[0]
        full_profile = row.get("candidate_reality_profile")
        if isinstance(full_profile, dict) and full_profile:
            return full_profile
        stored_metadata = row.get("unverified_claims", {})
        if not isinstance(stored_metadata, dict):
            stored_metadata = {}
        return {
            "claimed_skills": row.get("claimed_skills", []),
            "repo_evidenced_skills": row.get("proven_skills", []),
            "live_proven_projects": row.get("strong_signals", []),
            "weak_signals": row.get("weak_signals", []),
            "missing_proof": row.get("missing_proof", []),
            "project_credibility": row.get("project_credibility", []),
            "all_skill_signals": stored_metadata.get("all_skill_signals", []),
            "repo_content_evidence": stored_metadata.get("repo_content_evidence", []),
        }

    def get_market_profile(self, analysis_id: UUID) -> dict | None:
        rows = self._request("GET", "market_profile", params={"analysis_id": f"eq.{analysis_id}", "limit": "1"})
        if not rows:
            return None
        row = rows[0]
        full_profile = row.get("market_reality_profile")
        if isinstance(full_profile, dict) and full_profile:
            return full_profile
        return {
            "job_description_count": row.get("metadata", {}).get("job_description_count", 0) if isinstance(row.get("metadata"), dict) else 0,
            "skill_frequency": row.get("tools", []),
            "repeated_demands": row.get("repeated_demands", []),
            "required_skill_candidates": row.get("required_skills", []),
            "demand_levels": row.get("responsibilities", []),
        }

    def update_analysis_diagnosis_status(self, analysis_id: UUID, status: DiagnosisStatus) -> AnalysisRecord | None:
        rows = self._request(
            "PATCH",
            "analyses",
            params={"id": f"eq.{analysis_id}"},
            json={"diagnosis_status": status.value},
        )
        if not rows:
            return None
        return analysis_from_row(rows[0])

    def save_final_diagnosis(self, analysis_id: UUID, diagnosis: dict) -> dict:
        payload = {"final_diagnosis": diagnosis, "diagnosis": diagnosis, "diagnosis_status": DiagnosisStatus.diagnosis_ready.value}
        try:
            rows = self._request("PATCH", "analyses", params={"id": f"eq.{analysis_id}"}, json=payload)
        except RuntimeError:
            rows = self._request(
                "PATCH",
                "analyses",
                params={"id": f"eq.{analysis_id}"},
                json={"diagnosis": diagnosis, "diagnosis_status": DiagnosisStatus.diagnosis_ready.value},
            )
        return diagnosis if rows else {}

    def get_final_diagnosis(self, analysis_id: UUID) -> dict | None:
        analysis = self.get_analysis(analysis_id)
        if not analysis:
            return None
        return analysis.final_diagnosis or None

    def _delete(self, table: str, analysis_id: UUID) -> None:
        self._request(
            "DELETE",
            table,
            params={"analysis_id": f"eq.{analysis_id}"},
            expect_json=False,
        )

    def _request(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        json: Any | None = None,
        expect_json: bool = True,
        extra_headers: dict[str, str] | None = None,
    ) -> Any:
        headers = {**self.headers, **(extra_headers or {})}
        response = self.client.request(
            method,
            f"{self.base_url}/rest/v1/{table}",
            headers=headers,
            params=params,
            json=json,
        )
        if response.status_code >= 400:
            raise RuntimeError(f"Supabase request failed for {table}: HTTP {response.status_code}")
        if not expect_json or response.status_code == 204 or not response.content:
            return []
        return response.json()


def analysis_to_row(analysis: AnalysisRecord) -> dict[str, Any]:
    return {
        "id": str(analysis.id),
        "target_role": analysis.target_role,
        "status": analysis.status,
        "diagnosis_status": analysis.diagnosis_status.value,
        "created_at": analysis.created_at.isoformat(),
    }


def analysis_from_row(row: dict[str, Any]) -> AnalysisRecord:
    data = dict(row)
    data["final_diagnosis"] = data.get("final_diagnosis") or data.get("diagnosis") or {}
    return AnalysisRecord.model_validate(data)


def source_to_row(source: SourceRecord) -> dict[str, Any]:
    return {
        "id": str(source.id),
        "analysis_id": str(source.analysis_id),
        "source_type": source.source_type.value,
        "title": source.title,
        "url": source.url,
        "raw_text": source.raw_text,
        "metadata": source.metadata,
        "verification_status": source.verification_status.value,
        "created_at": source.created_at.isoformat(),
    }


def proof_check_to_row(check: ProofCheckRecord) -> dict[str, Any]:
    return {
        "id": str(check.id),
        "analysis_id": str(check.analysis_id),
        "source_id": str(check.source_id) if check.source_id else None,
        "check_type": check.check_type,
        "status": check.status.value,
        "severity": check.severity.value,
        "result": check.result,
        "created_at": check.created_at.isoformat(),
    }
