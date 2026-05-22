from app.models.api import ProjectSourceInput


def test_project_source_input_accepts_repo_url_override() -> None:
    project = ProjectSourceInput(project_name="OneSource", live_url="https://example.com", repo_url_override="https://github.com/a/b")

    assert project.repo_url_override == "https://github.com/a/b"


def test_project_source_input_accepts_legacy_github_repo_url() -> None:
    project = ProjectSourceInput.model_validate(
        {
            "project_name": "OneSource",
            "live_url": "https://example.com",
            "github_repo_url": "https://github.com/a/b",
        }
    )

    assert project.repo_url_override == "https://github.com/a/b"
