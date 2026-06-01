from uuid import uuid4

from fastapi.testclient import TestClient

from app.diagnosis.market_fit_diagnosis import build_market_fit_diagnosis
from app.main import app
from app.models.api import AnalysisRecord, DiagnosisStatus, SourceRecord, SourceType
from app.routes import analyses
from app.services.repository import InMemoryRepository


def reality_profile() -> dict:
    return {
        "candidate_reality_profile": {
            "claimed_skills": [{"skill": "Python", "evidence_level": "claimed_only"}],
            "repo_evidenced_skills": [{"skill": "React", "evidence_level": "repo_evidenced_weak"}],
            "live_proven_projects": [],
            "weak_signals": [],
            "missing_proof": [],
            "project_credibility": [
                {
                    "repo_name": "OneSource",
                    "repo_exists": True,
                    "live_url_status": "failed",
                    "credibility_level": "repository_plus_recent_activity",
                }
            ],
            "all_skill_signals": [
                {"skill": "Python", "category": "Backend", "evidence_level": "claimed_only"},
                {"skill": "React", "category": "Frontend", "evidence_level": "repo_evidenced_weak"},
                {"skill": "REST API", "category": "Backend", "evidence_level": "repo_evidenced_strong"},
                {"skill": "deployment", "category": "Production", "evidence_level": "repo_evidenced_weak"},
            ],
            "repo_content_evidence": [],
        },
        "market_reality_profile": {
            "job_description_count": 3,
            "skill_frequency": [
                {"skill": "LLM", "category": "AI/Data", "demand_level": "moderate_demand"},
                {"skill": "Python", "category": "Backend", "demand_level": "moderate_demand"},
                {"skill": "React", "category": "Frontend", "demand_level": "moderate_demand"},
                {"skill": "REST API", "category": "Backend", "demand_level": "moderate_demand"},
                {"skill": "deployment", "category": "Production", "demand_level": "moderate_demand"},
            ],
            "repeated_demands": [],
            "required_skill_candidates": [],
            "demand_levels": [],
        },
        "signal_matrix": [
            {
                "skill": "LLM",
                "candidate_status": "not_present",
                "market_demand": "moderate_demand",
                "signal_state": "market_demand_not_claimed",
            },
            {
                "skill": "Python",
                "candidate_status": "claimed_only",
                "market_demand": "moderate_demand",
                "signal_state": "market_demand_claimed_but_not_evidenced",
            },
            {
                "skill": "React",
                "candidate_status": "repo_evidenced_weak",
                "market_demand": "moderate_demand",
                "signal_state": "weak_evidence_for_market_demand",
            },
            {
                "skill": "REST API",
                "candidate_status": "repo_evidenced_strong",
                "market_demand": "moderate_demand",
                "signal_state": "strong_evidence_for_market_demand",
            },
            {
                "skill": "deployment",
                "candidate_status": "repo_evidenced_weak",
                "market_demand": "moderate_demand",
                "signal_state": "weak_evidence_for_market_demand",
            },
        ],
    }


def test_diagnosis_builder_creates_expected_gaps_and_zones() -> None:
    diagnosis = build_market_fit_diagnosis(reality_profile(), target_role="Founding engineer")

    gap_types = {gap["skill"]: gap["gap_type"] for gap in diagnosis["missing_proof"] if "skill" in gap}
    assert gap_types["LLM"] == "not_claimed"
    assert gap_types["Python"] == "claimed_but_not_evidenced"
    assert gap_types["React"] == "weak_repo_evidence"
    assert "Founding engineer" in diagnosis["target_role_reality_check"]
    assert any(item["claim"] == "Repository-backed builder" for item in diagnosis["supported_positioning"])
    assert any(item["claim"] == "API/backend implementation" for item in diagnosis["supported_positioning"])
    assert not any(
        item.get("claim") == "Product/frontend implementation" and item.get("proof_level") == "Strong repo evidence"
        for item in diagnosis["supported_positioning"]
    )
    assert any(item["claim_or_area"] == "LLM" for item in diagnosis["risky_positioning"])
    assert any(item["market_demand"] == "LLM" for item in diagnosis["market_demands_without_proof"])
    assert any(item["bottleneck"] == "Missing live product proof" for item in diagnosis["proof_bottlenecks"])
    assert any(item["area"] == "API/backend evidence" for item in diagnosis["strong_zone"])
    assert any(item["warning_type"] == "missing_live_proof" for item in diagnosis["project_credibility_warning"])
    assert diagnosis["diagnosis_status"] == DiagnosisStatus.diagnosis_ready.value
    assert diagnosis["optional_proof_repairs"]
    assert all("source_gap" in item for item in diagnosis["optional_proof_repairs"])
    bottlenecks = {item["bottleneck"] for item in diagnosis["proof_bottlenecks"]}
    assert all(item["source_gap"] in bottlenecks for item in diagnosis["optional_proof_repairs"])
    assert "Compared against 3 pasted job descriptions." in diagnosis["evidence_basis"]
    assert any(item["area"] == "API/backend evidence" and item["label"] == "limited_but_real" for item in diagnosis["strong_zone"])
    assert any(item["summary"] == "Not shown but demanded by market" for item in diagnosis["skill_gaps"])


def test_diagnosis_route_requires_reality_first(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    repository = InMemoryRepository()
    monkeypatch.setattr(analyses, "repository", repository)
    client = TestClient(app)
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding engineer"))

    response = client.post(f"/analyses/{analysis.id}/diagnosis")

    assert response.status_code == 404
    assert "Reality Evaluation must run" in response.text


def test_diagnosis_route_allows_saved_reality_even_if_status_is_stale(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    repository = InMemoryRepository()
    monkeypatch.setattr(analyses, "repository", repository)
    client = TestClient(app)
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding engineer"))
    repository.save_evidence_profile(analysis.id, reality_profile()["candidate_reality_profile"])
    repository.save_market_profile(analysis.id, reality_profile()["market_reality_profile"])

    status_response = client.get(f"/analyses/{analysis.id}/diagnosis")
    diagnosis_response = client.post(f"/analyses/{analysis.id}/diagnosis")

    assert status_response.json()["diagnosis_status"] == "reality_evaluation_ready"
    assert diagnosis_response.status_code == 200
    assert diagnosis_response.json()["diagnosis_status"] == "diagnosis_ready"


def test_diagnosis_route_updates_status_and_persists(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    repository = InMemoryRepository()
    monkeypatch.setattr(analyses, "repository", repository)
    client = TestClient(app)
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding engineer"))
    repository.save_evidence_profile(analysis.id, reality_profile()["candidate_reality_profile"])
    repository.save_market_profile(analysis.id, reality_profile()["market_reality_profile"])
    repository.update_analysis_diagnosis_status(analysis.id, DiagnosisStatus.reality_evaluation_ready)

    response = client.post(f"/analyses/{analysis.id}/diagnosis")
    stored = client.get(f"/analyses/{analysis.id}/diagnosis")

    assert response.status_code == 200
    assert response.json()["diagnosis_status"] == "diagnosis_ready"
    assert repository.get_analysis(analysis.id).diagnosis_status == DiagnosisStatus.diagnosis_ready  # type: ignore[union-attr]
    assert repository.get_final_diagnosis(analysis.id) is not None
    assert stored.json()["diagnosis_status"] == "diagnosis_ready"


def test_old_saved_diagnosis_is_normalized_for_report(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    repository = InMemoryRepository()
    monkeypatch.setattr(analyses, "repository", repository)
    client = TestClient(app)
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding Engineer"))
    repository.save_sources(
        analysis.id,
        [
            SourceRecord(analysis_id=analysis.id, source_type=SourceType.job_description, title="Job 1", raw_text="React"),
            SourceRecord(analysis_id=analysis.id, source_type=SourceType.job_description, title="Job 2", raw_text="Python"),
            SourceRecord(analysis_id=analysis.id, source_type=SourceType.job_description, title="Job 3", raw_text="LLM"),
        ],
    )
    repository.save_final_diagnosis(
        analysis.id,
        {
            "diagnosis_status": "diagnosis_ready",
            "current_market_position": "Candidate shows repository proof, but live proof is missing.",
            "strong_zone": [{"area": "Product-building proof", "label": "developing", "reason": "Verified repos exist."}],
            "weak_zone": [{"area": "Python", "label": "weak", "reason": "Claimed only."}],
            "blocked_zone": [{"area": "LLM", "label": "blocked_by_missing_proof", "reason": "Not shown."}],
            "missing_proof": [
                {
                    "skill": "Python",
                    "market_demand": "moderate_demand",
                    "current_candidate_proof": "claimed_only",
                    "gap_type": "claimed_but_not_evidenced",
                    "explanation": "Python appears in profile, but repos do not prove usage.",
                }
            ],
            "project_credibility_warning": [{"warning_type": "missing_live_proof", "message": "No live proof."}],
            "evidence_basis": ["Compared against 0 pasted job descriptions."],
        },
    )

    response = client.get(f"/analyses/{analysis.id}/report")
    diagnosis = response.json()["diagnosis"]

    assert response.status_code == 200
    assert diagnosis["target_role_reality_check"]
    assert diagnosis["supported_positioning"][0]["claim"] == "Product-building proof"
    assert diagnosis["risky_positioning"]
    assert diagnosis["market_demands_without_proof"][0]["market_demand"] == "Python"
    assert "Compared against 3 pasted job descriptions." in diagnosis["evidence_basis"]
