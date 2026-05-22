from fastapi.testclient import TestClient

from app.main import app
from app.routes import analyses
from app.services.github_client import GithubClient
from app.services.repository import InMemoryRepository


async def fake_list_public_repos(self: GithubClient, owner: str):  # type: ignore[no-untyped-def]
    return [
        {
            "repo_name": "OneSource",
            "owner": owner,
            "html_url": f"https://github.com/{owner}/OneSource",
            "visibility": "public",
            "private": False,
            "default_branch": "main",
            "updated_at": "2026-05-19T00:00:00Z",
        }
    ], {"authenticated": False, "repo_count": 1}


async def fake_repo_exists(self: GithubClient, repo):  # type: ignore[no-untyped-def]
    return True, {"html_url": f"https://github.com/{repo.owner}/{repo.repo}"}


def test_analysis_flow_discovers_and_matches_profile_repo(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(analyses, "repository", InMemoryRepository())
    monkeypatch.setattr(GithubClient, "list_public_repos", fake_list_public_repos)
    monkeypatch.setattr(GithubClient, "repo_exists", fake_repo_exists)

    client = TestClient(app)
    created = client.post("/analyses/create", json={"target_role": "Founding engineer"})
    analysis_id = created.json()["id"]

    client.post(
        f"/analyses/{analysis_id}/sources",
        json={
            "resume_text": "Built OneSource",
            "linkedin_url": "https://www.linkedin.com/in/example",
            "github_profile_url": "https://github.com/example",
            "projects": [{"project_name": "OneSource", "live_url": "https://onesource.example"}],
            "job_descriptions": ["Founding engineer role"],
        },
    )
    verified = client.post(f"/analyses/{analysis_id}/verify")
    report = client.get(f"/analyses/{analysis_id}/report").json()

    assert verified.status_code == 200
    assert any(check["check_type"] == "github_profile_repos_discovered" for check in report["proof_checks"])
    assert any(check["check_type"] == "project_repo_auto_matched" for check in report["proof_checks"])
    assert report["project_summaries"][0]["matched_repo_name"] == "OneSource"
