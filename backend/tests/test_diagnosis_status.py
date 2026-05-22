from app.models.api import AnalysisRecord, DiagnosisStatus
from app.services.repository import InMemoryRepository


def test_analysis_default_diagnosis_status_is_not_started() -> None:
    analysis = AnalysisRecord(target_role="Founding engineer")

    assert analysis.diagnosis_status == DiagnosisStatus.not_started


def test_report_returns_diagnosis_status() -> None:
    repository = InMemoryRepository()
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding engineer"))

    report = repository.get_report(analysis.id)

    assert report is not None
    assert report.analysis.diagnosis_status == DiagnosisStatus.not_started
    assert report.diagnosis.diagnosis_status == DiagnosisStatus.not_started


def test_report_derives_reality_ready_status_from_saved_profiles() -> None:
    repository = InMemoryRepository()
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding engineer"))
    repository.save_evidence_profile(analysis.id, {"claimed_skills": []})
    repository.save_market_profile(analysis.id, {"job_description_count": 1})

    report = repository.get_report(analysis.id)

    assert report is not None
    assert report.analysis.diagnosis_status == DiagnosisStatus.reality_evaluation_ready
    assert report.diagnosis.diagnosis_status == DiagnosisStatus.reality_evaluation_ready


def test_report_handles_final_diagnosis_payload_with_status() -> None:
    repository = InMemoryRepository()
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding engineer"))
    diagnosis = {
        "diagnosis_status": "diagnosis_ready",
        "message": "Deterministic diagnosis generated.",
        "current_market_position": "Repository proof exists.",
    }
    repository.save_final_diagnosis(analysis.id, diagnosis)
    repository.update_analysis_diagnosis_status(analysis.id, DiagnosisStatus.diagnosis_ready)

    report = repository.get_report(analysis.id)

    assert report is not None
    assert report.diagnosis.diagnosis_status == DiagnosisStatus.diagnosis_ready
    assert report.diagnosis.current_market_position == "Repository proof exists."
