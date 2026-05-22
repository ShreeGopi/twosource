from uuid import uuid4

from app.models.api import AnalysisRecord, ProofCheckRecord, ProofSeverity, ProofStatus, SourceRecord, SourceType
from app.services.supabase_repository import SupabaseRepository


class FakeResponse:
    def __init__(self, rows: list[dict[str, object]] | None = None, status_code: int = 200) -> None:
        self._rows = rows or []
        self.status_code = status_code
        self.content = b"[]" if rows is not None else b""

    def json(self) -> list[dict[str, object]]:
        return self._rows


class FakeClient:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def request(self, method: str, url: str, **kwargs):  # type: ignore[no-untyped-def]
        self.calls.append({"method": method, "url": url, **kwargs})
        table = url.rsplit("/", 1)[-1]
        if method == "POST" and table in {"analyses", "sources", "proof_checks", "evidence_profile", "market_profile"}:
            return FakeResponse(kwargs["json"])
        if method == "PATCH" and table == "analyses":
            payload = {
                "id": str(uuid4()),
                "target_role": "Founding engineer",
                "status": "draft",
                **kwargs["json"],
                "created_at": "2026-05-21T00:00:00Z",
            }
            return FakeResponse([payload])
        return FakeResponse([])


def test_supabase_repository_can_be_instantiated() -> None:
    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=FakeClient())  # type: ignore[arg-type]

    assert repository.mode == "supabase"


def test_supabase_repository_create_analysis_posts_to_analyses() -> None:
    client = FakeClient()
    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=client)  # type: ignore[arg-type]
    analysis = AnalysisRecord(target_role="Founding engineer")

    created = repository.create_analysis(analysis)

    assert created.id == analysis.id
    assert created.diagnosis_status == analysis.diagnosis_status
    assert client.calls[0]["method"] == "POST"
    assert str(client.calls[0]["url"]).endswith("/rest/v1/analyses")


def test_supabase_repository_save_sources_deletes_then_posts_sources() -> None:
    client = FakeClient()
    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=client)  # type: ignore[arg-type]
    analysis_id = uuid4()
    source = SourceRecord(analysis_id=analysis_id, source_type=SourceType.resume, title="Resume", raw_text="proof")

    saved = repository.save_sources(analysis_id, [source])

    assert saved[0].id == source.id
    assert [call["method"] for call in client.calls] == ["DELETE", "DELETE", "POST"]
    assert str(client.calls[2]["url"]).endswith("/rest/v1/sources")


def test_supabase_repository_save_proof_checks_deletes_then_posts_checks() -> None:
    client = FakeClient()
    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=client)  # type: ignore[arg-type]
    analysis_id = uuid4()
    check = ProofCheckRecord(
        analysis_id=analysis_id,
        check_type="resume_text_present",
        status=ProofStatus.verified,
        severity=ProofSeverity.info,
    )

    saved = repository.save_proof_checks(analysis_id, [check])

    assert saved[0].id == check.id
    assert [call["method"] for call in client.calls] == ["DELETE", "POST"]
    assert str(client.calls[1]["url"]).endswith("/rest/v1/proof_checks")


def test_supabase_repository_error_does_not_include_service_key() -> None:
    class ErrorClient(FakeClient):
        def request(self, method: str, url: str, **kwargs):  # type: ignore[no-untyped-def]
            return FakeResponse([], status_code=500)

    repository = SupabaseRepository(
        "https://example.supabase.co",
        "secret-value-that-must-not-appear",
        client=ErrorClient(),  # type: ignore[arg-type]
    )

    try:
        repository.get_sources(uuid4())
    except RuntimeError as exc:
        assert "secret-value-that-must-not-appear" not in str(exc)
    else:
        raise AssertionError("Expected RuntimeError")


def test_supabase_repository_saves_reality_profiles() -> None:
    client = FakeClient()
    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=client)  # type: ignore[arg-type]
    analysis_id = uuid4()

    evidence = repository.save_evidence_profile(
        analysis_id,
        {
            "claimed_skills": [{"skill": "React"}],
            "repo_evidenced_skills": [{"skill": "Next.js"}],
            "all_skill_signals": [{"skill": "React"}, {"skill": "Next.js"}],
            "repo_content_evidence": [{"repo_name": "app", "detected_skills": [{"skill": "Next.js"}]}],
        },
    )
    market = repository.save_market_profile(analysis_id, {"job_description_count": 2})

    assert evidence["claimed_skills"][0]["skill"] == "React"
    assert evidence["unverified_claims"]["all_skill_signals"][1]["skill"] == "Next.js"
    assert evidence["unverified_claims"]["repo_content_evidence"][0]["repo_name"] == "app"
    assert market["repeated_demands"] == []
    assert market["metadata"]["job_description_count"] == 2
    assert str(client.calls[-2]["url"]).endswith("/rest/v1/evidence_profile")
    assert str(client.calls[-1]["url"]).endswith("/rest/v1/market_profile")


def test_supabase_repository_retries_market_profile_without_metadata_for_legacy_schema() -> None:
    class LegacyMarketClient(FakeClient):
        def request(self, method: str, url: str, **kwargs):  # type: ignore[no-untyped-def]
            table = url.rsplit("/", 1)[-1]
            if method == "POST" and table == "market_profile" and "metadata" in kwargs["json"][0]:
                self.calls.append({"method": method, "url": url, **kwargs})
                return FakeResponse([], status_code=400)
            return super().request(method, url, **kwargs)

    client = LegacyMarketClient()
    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=client)  # type: ignore[arg-type]

    saved = repository.save_market_profile(uuid4(), {"job_description_count": 3, "skill_frequency": [{"skill": "React"}]})

    market_posts = [call for call in client.calls if str(call["url"]).endswith("/rest/v1/market_profile")]
    assert len(market_posts) == 2
    assert "metadata" in market_posts[0]["json"][0]
    assert "metadata" not in market_posts[1]["json"][0]
    assert saved["market_reality_profile"]["job_description_count"] == 3


def test_supabase_repository_restores_full_reality_profile_from_jsonb_metadata() -> None:
    class ProfileClient(FakeClient):
        def request(self, method: str, url: str, **kwargs):  # type: ignore[no-untyped-def]
            table = url.rsplit("/", 1)[-1]
            if method == "GET" and table == "evidence_profile":
                return FakeResponse(
                    [
                        {
                            "claimed_skills": [{"skill": "React", "evidence_level": "claimed_only"}],
                            "proven_skills": [{"skill": "Next.js", "evidence_level": "repo_evidenced"}],
                            "strong_signals": [],
                            "weak_signals": [],
                            "missing_proof": [],
                            "project_credibility": [],
                            "unverified_claims": {
                                "all_skill_signals": [
                                    {"skill": "React", "evidence_level": "claimed_only"},
                                    {"skill": "Next.js", "evidence_level": "repo_evidenced"},
                                ],
                                "repo_content_evidence": [{"repo_name": "app"}],
                            },
                        }
                    ]
                )
            return super().request(method, url, **kwargs)

    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=ProfileClient())  # type: ignore[arg-type]

    profile = repository.get_evidence_profile(uuid4())

    assert profile is not None
    assert profile["all_skill_signals"][1]["skill"] == "Next.js"
    assert profile["repo_content_evidence"][0]["repo_name"] == "app"


def test_supabase_repository_saves_final_diagnosis() -> None:
    client = FakeClient()
    repository = SupabaseRepository("https://example.supabase.co", "service-role-key", client=client)  # type: ignore[arg-type]
    diagnosis = {"diagnosis_status": "diagnosis_ready", "current_market_position": "Repository proof exists."}

    saved = repository.save_final_diagnosis(uuid4(), diagnosis)

    assert saved["diagnosis_status"] == "diagnosis_ready"
    assert client.calls[-1]["method"] == "PATCH"
    assert str(client.calls[-1]["url"]).endswith("/rest/v1/analyses")
    assert client.calls[-1]["json"]["final_diagnosis"]["current_market_position"] == "Repository proof exists."
