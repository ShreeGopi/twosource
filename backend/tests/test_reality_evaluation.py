import base64
import json
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.models.api import (
    AnalysisRecord,
    DiagnosisStatus,
    ProofCheckRecord,
    ProofSeverity,
    ProofStatus,
    SourceRecord,
    SourceType,
)
from app.reality.candidate_signals import build_candidate_signals
from app.reality.evidence_strength import strongest_candidate_status, strength_from_evidence_type
from app.reality.market_signals import build_market_signals
from app.reality.project_credibility import build_project_credibility
from app.reality.repo_content_evidence import inspect_repo_source
from app.reality.reality_profile import build_reality_profile, candidate_status_for
from app.reality.taxonomy import find_skill_mentions
from app.routes import analyses
from app.services.repository import InMemoryRepository


def test_taxonomy_alias_matching() -> None:
    mentions = find_skill_mentions("Built with React.js, NextJS, TS, and pgvector.")

    assert {"React", "Next.js", "TypeScript", "vector database"}.issubset(mentions)


def test_resume_and_linkedin_mentions_are_claimed_only() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="React and FastAPI"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.linkedin_profile, raw_text="Supabase and RAG"),
    ]

    profile = build_candidate_signals(sources, [])

    claimed = {item["skill"]: item["evidence_level"] for item in profile["claimed_skills"]}
    assert claimed["React"] == "claimed_only"
    assert claimed["FastAPI"] == "claimed_only"
    assert claimed["Supabase"] == "claimed_only"
    assert claimed["RAG"] == "claimed_only"


def test_github_repo_metadata_creates_repo_evidenced_skill() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(
            analysis_id=analysis_id,
            source_type=SourceType.github_repo,
            title="api",
            metadata={"repo_name": "api", "description": "FastAPI REST API", "language": "Python"},
        )
    ]

    profile = build_candidate_signals(sources, [])

    evidenced = {item["skill"] for item in profile["repo_evidenced_skills"]}
    assert {"FastAPI", "REST API", "Python"}.issubset(evidenced)
    levels = {item["skill"]: item["evidence_level"] for item in profile["repo_evidenced_skills"]}
    assert levels["FastAPI"] == "repo_evidenced_medium"


def test_market_skill_frequency_and_demand_levels() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React TypeScript RAG"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React FastAPI RAG"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React monitoring"),
    ]

    market = build_market_signals(sources)
    levels = {item["skill"]: item["demand_level"] for item in market["skill_frequency"]}

    assert levels["React"] == "high_demand"
    assert levels["RAG"] == "moderate_demand"
    assert levels["FastAPI"] == "low_demand"


def test_localhost_does_not_count_as_live_product_proof() -> None:
    analysis_id = uuid4()
    repo = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.github_repo,
        url="https://github.com/example/project",
        metadata={"repo_name": "project", "updated_at": "2026-05-01T00:00:00Z"},
    )
    live = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.live_project_url,
        url="localhost:3000",
        metadata={"repo_source_id": str(repo.id)},
        verification_status=ProofStatus.failed,
    )
    checks = [
        ProofCheckRecord(analysis_id=analysis_id, source_id=repo.id, check_type="repo_exists", status=ProofStatus.verified, severity=ProofSeverity.info),
        ProofCheckRecord(analysis_id=analysis_id, source_id=live.id, check_type="live_url_valid", status=ProofStatus.failed, severity=ProofSeverity.critical),
    ]

    credibility = build_project_credibility([repo, live], checks)

    assert credibility[0]["credibility_level"] == "repository_plus_recent_activity"


def test_repo_verified_with_working_live_url_is_repository_plus_live_product() -> None:
    analysis_id = uuid4()
    repo = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.github_repo,
        url="https://github.com/example/project",
        metadata={"repo_name": "project"},
    )
    live = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.live_project_url,
        url="https://project.example",
        metadata={"repo_source_id": str(repo.id)},
        verification_status=ProofStatus.verified,
    )
    checks = [
        ProofCheckRecord(analysis_id=analysis_id, source_id=repo.id, check_type="repo_exists", status=ProofStatus.verified, severity=ProofSeverity.info),
        ProofCheckRecord(analysis_id=analysis_id, source_id=live.id, check_type="live_url_works", status=ProofStatus.verified, severity=ProofSeverity.info),
    ]

    credibility = build_project_credibility([repo, live], checks)

    assert credibility[0]["credibility_level"] == "repository_plus_live_product"


def test_signal_matrix_states() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="React FastAPI"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.github_repo, metadata={"repo_name": "app", "description": "React"}, title="app"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React FastAPI Python"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React Python"),
    ]

    profile = build_reality_profile(sources, [])
    states = {row["skill"]: row["signal_state"] for row in profile["signal_matrix"]}

    assert states["React"] == "medium_evidence_for_market_demand"
    assert states["FastAPI"] == "market_demand_claimed_but_not_evidenced"
    assert states["Python"] == "market_demand_not_claimed"


def test_reality_route_updates_diagnosis_status(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    repository = InMemoryRepository()
    monkeypatch.setattr(analyses, "repository", repository)
    client = TestClient(app)
    analysis = repository.create_analysis(AnalysisRecord(target_role="Founding engineer"))
    repository.save_sources(
        analysis.id,
        [
            SourceRecord(analysis_id=analysis.id, source_type=SourceType.resume, raw_text="React"),
            SourceRecord(analysis_id=analysis.id, source_type=SourceType.job_description, raw_text="React"),
        ],
    )

    response = client.post(f"/analyses/{analysis.id}/reality")

    assert response.status_code == 200
    assert repository.get_analysis(analysis.id).diagnosis_status == DiagnosisStatus.reality_evaluation_ready  # type: ignore[union-attr]


def test_package_json_detects_repo_content_skills() -> None:
    content = json.dumps(
        {
            "dependencies": {
                "react": "^18.0.0",
                "next": "^16.0.0",
                "typescript": "^5.0.0",
                "tailwindcss": "^3.0.0",
                "express": "^4.0.0",
                "@supabase/supabase-js": "^2.0.0",
                "openai": "^4.0.0",
            },
            "devDependencies": {"vitest": "^1.0.0"},
        }
    )

    evidence = run_inspection_with_files({"package.json": content})
    skills = {item["skill"] for item in evidence["detected_skills"]}

    assert {"React", "Next.js", "TypeScript", "Tailwind", "Express", "REST API", "Supabase", "OpenAI", "tests"}.issubset(skills)
    assert {"api_routes", "supabase_usage", "tests_present"}.issubset(set(evidence["detected_capabilities"]))


def test_requirements_detects_fastapi_openai_and_pytest() -> None:
    evidence = run_inspection_with_files({"requirements.txt": "fastapi\nopenai\npytest\npsycopg\n"})
    skills = {item["skill"] for item in evidence["detected_skills"]}

    assert {"FastAPI", "REST API", "OpenAI", "tests", "database", "PostgreSQL"}.issubset(skills)


def test_readme_only_evidence_is_weak() -> None:
    evidence = run_inspection_with_files({"README.md": "Built with React and Supabase."})

    react = next(item for item in evidence["detected_skills"] if item["skill"] == "React")
    assert react["evidence_type"] == "readme_evidence"
    assert react["confidence"] == "weak"


def test_path_evidence_detects_capabilities() -> None:
    evidence = run_inspection_with_paths({"api", "routes", "tests", "supabase"})
    skills = {item["skill"] for item in evidence["detected_skills"]}

    assert {"REST API", "tests", "Supabase", "database"}.issubset(skills)
    assert {"api_routes", "tests_present", "supabase_usage", "database_usage"}.issubset(set(evidence["detected_capabilities"]))


def test_env_file_is_never_fetched() -> None:
    requested: list[str] = []

    async def fake_fetch(owner: str, repo: str, path: str) -> tuple[Any | None, dict[str, object]]:
        requested.append(path)
        return None, {"reason": "content_not_found", "path": path}

    source = SourceRecord(
        analysis_id=uuid4(),
        source_type=SourceType.github_repo,
        title="app",
        url="https://github.com/example/app",
        metadata={"owner": "example", "repo_name": "app"},
    )
    import asyncio

    asyncio.run(inspect_repo_source(source, fake_fetch))

    assert ".env" not in requested
    assert ".env.example" in requested


def test_content_fetch_failure_does_not_fail_whole_evaluation() -> None:
    evidence = run_inspection_with_failure()

    assert "content_fetch_failed" in evidence["warnings"]
    assert evidence["detected_skills"] == []


def test_claimed_skill_upgraded_when_package_json_proves_it() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="React"),
        SourceRecord(
            analysis_id=analysis_id,
            source_type=SourceType.github_repo,
            title="app",
            metadata={"owner": "example", "repo_name": "app"},
        ),
    ]
    repo_content = run_inspection_with_files({"package.json": json.dumps({"dependencies": {"react": "^18.0.0"}})})

    profile = build_candidate_signals(sources, [], repo_content_evidence=[repo_content])
    levels = {item["skill"]: item["evidence_level"] for item in profile["all_skill_signals"]}

    assert levels["React"] == "repo_evidenced_strong"


def test_repo_content_does_not_create_live_supported() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="React"),
        SourceRecord(
            analysis_id=analysis_id,
            source_type=SourceType.github_repo,
            title="app",
            metadata={"owner": "example", "repo_name": "app"},
        ),
    ]
    repo_content = run_inspection_with_files({"package.json": json.dumps({"dependencies": {"react": "^18.0.0"}})})

    profile = build_candidate_signals(sources, [], repo_content_evidence=[repo_content])
    levels = {item["skill"]: item["evidence_level"] for item in profile["all_skill_signals"]}

    assert levels["React"] == "repo_evidenced_strong"


def test_reality_profile_includes_repo_content_evidence() -> None:
    analysis_id = uuid4()
    sources = [SourceRecord(analysis_id=analysis_id, source_type=SourceType.github_repo, title="app", metadata={"repo_name": "app"})]
    repo_content = run_inspection_with_files({"package.json": json.dumps({"dependencies": {"next": "^16.0.0"}})})

    profile = build_reality_profile(sources, [], repo_content_evidence=[repo_content])

    assert profile["candidate_reality_profile"]["repo_content_evidence"][0]["repo_name"] == "app"


def test_evidence_strength_mapping() -> None:
    assert strength_from_evidence_type("readme_evidence") == "repo_evidenced_weak"
    assert strength_from_evidence_type("metadata_evidence") == "repo_evidenced_medium"
    assert strength_from_evidence_type("path_evidence") == "repo_evidenced_medium"
    assert strength_from_evidence_type("dependency_evidence") == "repo_evidenced_strong"
    assert strength_from_evidence_type("config_evidence") == "repo_evidenced_strong"


def test_strongest_evidence_wins() -> None:
    assert strongest_candidate_status({"repo_evidenced_weak", "repo_evidenced_strong"}) == "repo_evidenced_strong"
    assert strongest_candidate_status({"live_supported", "repo_evidenced_strong"}) == "live_supported"


def test_readme_only_evidence_becomes_repo_evidenced_weak() -> None:
    analysis_id = uuid4()
    sources = [SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="React")]
    repo_content = run_inspection_with_files({"README.md": "Built with React."})

    profile = build_candidate_signals(sources, [], repo_content_evidence=[repo_content])
    levels = {item["skill"]: item["evidence_level"] for item in profile["all_skill_signals"]}

    assert levels["React"] == "repo_evidenced_weak"


def test_path_evidence_becomes_repo_evidenced_medium() -> None:
    analysis_id = uuid4()
    sources = [SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="REST API")]
    repo_content = run_inspection_with_paths({"api"})

    profile = build_candidate_signals(sources, [], repo_content_evidence=[repo_content])
    levels = {item["skill"]: item["evidence_level"] for item in profile["all_skill_signals"]}

    assert levels["REST API"] == "repo_evidenced_medium"


def test_config_evidence_becomes_repo_evidenced_strong() -> None:
    analysis_id = uuid4()
    sources = [SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="deployment")]
    repo_content = run_inspection_with_files({"vercel.json": "{}"})

    profile = build_candidate_signals(sources, [], repo_content_evidence=[repo_content])
    levels = {item["skill"]: item["evidence_level"] for item in profile["all_skill_signals"]}

    assert levels["deployment"] == "repo_evidenced_strong"


def test_live_supported_is_not_downgraded_by_weak_evidence() -> None:
    analysis_id = uuid4()
    repo = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.github_repo,
        title="app",
        metadata={"repo_name": "app", "description": "React"},
    )
    live = SourceRecord(
        analysis_id=analysis_id,
        source_type=SourceType.live_project_url,
        title="app live",
        url="https://app.example",
        metadata={"repo_name": "app"},
        verification_status=ProofStatus.verified,
    )
    checks = [
        ProofCheckRecord(analysis_id=analysis_id, source_id=live.id, check_type="live_url_works", status=ProofStatus.verified, severity=ProofSeverity.info)
    ]
    repo_content = run_inspection_with_files({"README.md": "React"})

    profile = build_candidate_signals([repo, live], checks, repo_content_evidence=[repo_content])
    levels = {item["skill"]: item["evidence_level"] for item in profile["all_skill_signals"]}

    assert levels["React"] == "live_supported"


def test_weak_repo_evidence_with_market_demand_gets_weak_signal_state() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="React"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React"),
    ]
    repo_content = run_inspection_with_files({"README.md": "React"})

    profile = build_reality_profile(sources, [], repo_content_evidence=[repo_content])
    states = {row["skill"]: row["signal_state"] for row in profile["signal_matrix"]}

    assert states["React"] == "weak_evidence_for_market_demand"
    assert any("React has weak repo evidence only" in item for item in profile["candidate_reality_profile"]["missing_proof"])


def test_strong_repo_evidence_with_market_demand_gets_strong_signal_state() -> None:
    analysis_id = uuid4()
    sources = [
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, raw_text="React"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React"),
        SourceRecord(analysis_id=analysis_id, source_type=SourceType.job_description, raw_text="React"),
    ]
    repo_content = run_inspection_with_files({"package.json": json.dumps({"dependencies": {"react": "^18.0.0"}})})

    profile = build_reality_profile(sources, [], repo_content_evidence=[repo_content])
    states = {row["skill"]: row["signal_state"] for row in profile["signal_matrix"]}

    assert states["React"] == "strong_evidence_for_market_demand"


def test_legacy_repo_evidenced_status_reads_as_medium_evidence() -> None:
    assert candidate_status_for({"skill": "React", "evidence_level": "repo_evidenced"}) == "repo_evidenced_medium"


def run_inspection_with_files(files: dict[str, str]) -> dict[str, Any]:
    async def fake_fetch(owner: str, repo: str, path: str) -> tuple[Any | None, dict[str, object]]:
        if path not in files:
            return None, {"reason": "content_not_found", "path": path}
        encoded = base64.b64encode(files[path].encode("utf-8")).decode("ascii")
        return {"type": "file", "path": path, "size": len(files[path]), "encoding": "base64", "content": encoded}, {"path": path}

    return run_inspection(fake_fetch)


def run_inspection_with_paths(paths: set[str]) -> dict[str, Any]:
    async def fake_fetch(owner: str, repo: str, path: str) -> tuple[Any | None, dict[str, object]]:
        if path not in paths:
            return None, {"reason": "content_not_found", "path": path}
        return [], {"path": path}

    return run_inspection(fake_fetch)


def run_inspection_with_failure() -> dict[str, Any]:
    async def fake_fetch(owner: str, repo: str, path: str) -> tuple[Any | None, dict[str, object]]:
        return None, {"reason": "github_content_fetch_failed", "path": path}

    return run_inspection(fake_fetch)


def run_inspection(fake_fetch) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    import asyncio

    source = SourceRecord(
        analysis_id=uuid4(),
        source_type=SourceType.github_repo,
        title="app",
        url="https://github.com/example/app",
        metadata={"owner": "example", "repo_name": "app"},
    )
    return asyncio.run(inspect_repo_source(source, fake_fetch))
