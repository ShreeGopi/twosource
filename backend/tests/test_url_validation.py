from app.services.url_validation import (
    is_github_profile_url,
    is_linkedin_profile_url,
    is_local_or_private_url,
    parse_github_repo_url,
)


def test_parse_github_repo_url() -> None:
    repo = parse_github_repo_url("https://github.com/example/twosource")

    assert repo is not None
    assert repo.owner == "example"
    assert repo.repo == "twosource"


def test_parse_github_repo_url_rejects_profile() -> None:
    assert parse_github_repo_url("https://github.com/example") is None


def test_profile_url_checks() -> None:
    assert is_github_profile_url("https://github.com/example")
    assert is_linkedin_profile_url("https://www.linkedin.com/in/example")


def test_localhost_detection() -> None:
    assert is_local_or_private_url("http://localhost:3000")
    assert is_local_or_private_url("http://127.0.0.1:8000")
    assert not is_local_or_private_url("https://example.com")
