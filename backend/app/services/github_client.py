import base64
from typing import Any

import httpx

from app.core.config import settings
from app.services.url_validation import GithubRepo


class GithubClient:
    def headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        return headers

    async def list_public_repos(self, owner: str) -> tuple[list[dict[str, object]] | None, dict[str, object]]:
        url = f"https://api.github.com/users/{owner}/repos"
        params = {"type": "public", "sort": "updated", "per_page": 100}

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, headers=self.headers(), params=params)
        except httpx.HTTPError as exc:
            return None, {"reason": "github_repo_discovery_failed", "error": str(exc)}

        if response.status_code == 200:
            repos = []
            for repo in response.json():
                repos.append(
                    {
                        "repo_name": repo.get("name"),
                        "owner": (repo.get("owner") or {}).get("login"),
                        "full_name": repo.get("full_name"),
                        "html_url": repo.get("html_url"),
                        "description": repo.get("description"),
                        "homepage": repo.get("homepage"),
                        "language": repo.get("language"),
                        "visibility": repo.get("visibility"),
                        "private": repo.get("private"),
                        "default_branch": repo.get("default_branch"),
                        "updated_at": repo.get("updated_at"),
                    }
                )
            return repos, {"authenticated": bool(settings.github_token), "repo_count": len(repos)}

        if response.status_code in {401, 403} and not settings.github_token:
            return None, {
                "reason": "github_rate_limited_or_forbidden_missing_token",
                "status_code": response.status_code,
            }

        return None, {"reason": "github_repo_discovery_unexpected_status", "status_code": response.status_code}

    async def repo_exists(self, repo: GithubRepo) -> tuple[bool | None, dict[str, object]]:
        url = f"https://api.github.com/repos/{repo.owner}/{repo.repo}"

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, headers=self.headers())
        except httpx.HTTPError as exc:
            return None, {"reason": "github_request_failed", "error": str(exc)}

        if response.status_code == 200:
            body = response.json()
            return True, {
                "authenticated": bool(settings.github_token),
                "full_name": body.get("full_name"),
                "private": body.get("private"),
                "pushed_at": body.get("pushed_at"),
                "html_url": body.get("html_url"),
            }

        if response.status_code == 404:
            return False, {"reason": "repo_not_found_or_inaccessible"}

        if response.status_code in {401, 403} and not settings.github_token:
            return None, {
                "reason": "github_rate_limited_or_forbidden_missing_token",
                "status_code": response.status_code,
            }

        return None, {"reason": "github_unexpected_status", "status_code": response.status_code}

    async def get_contents(self, owner: str, repo: str, path: str) -> tuple[Any | None, dict[str, object]]:
        url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, headers=self.headers())
        except httpx.HTTPError as exc:
            return None, {"reason": "github_content_fetch_failed", "error": str(exc), "path": path}

        if response.status_code == 200:
            return response.json(), {"authenticated": bool(settings.github_token), "path": path}

        if response.status_code == 404:
            return None, {"reason": "content_not_found", "path": path}

        if response.status_code in {401, 403}:
            return None, {
                "reason": "github_content_rate_limited_or_forbidden",
                "status_code": response.status_code,
                "path": path,
            }

        return None, {"reason": "github_content_unexpected_status", "status_code": response.status_code, "path": path}


def decode_github_file_content(file_data: dict[str, Any]) -> str | None:
    content = file_data.get("content")
    encoding = file_data.get("encoding")
    if not isinstance(content, str) or encoding != "base64":
        return None
    try:
        return base64.b64decode(content).decode("utf-8", errors="replace")
    except (ValueError, TypeError):
        return None
