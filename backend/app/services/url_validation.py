from dataclasses import dataclass
from urllib.parse import urlparse


LOCAL_HOSTNAMES = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


@dataclass(frozen=True)
class GithubRepo:
    owner: str
    repo: str


def has_http_scheme(url: str) -> bool:
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def is_local_or_private_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    hostname = parsed.hostname or ""
    if hostname in LOCAL_HOSTNAMES:
        return True
    return hostname.startswith("10.") or hostname.startswith("192.168.") or hostname.startswith("172.16.")


def parse_github_repo_url(url: str) -> GithubRepo | None:
    parsed = urlparse(url.strip())
    if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        return None

    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) < 2:
        return None

    owner, repo = parts[0], parts[1].removesuffix(".git")
    if not owner or not repo:
        return None

    return GithubRepo(owner=owner, repo=repo)


def is_github_profile_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    return parsed.netloc.lower() in {"github.com", "www.github.com"} and len(parts) == 1


def parse_github_profile_owner(url: str) -> str | None:
    if not is_github_profile_url(url):
        return None
    parsed = urlparse(url.strip())
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    return parts[0] if parts else None


def is_linkedin_profile_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower()
    return host in {"linkedin.com", "www.linkedin.com"} and parsed.path.startswith("/in/")
