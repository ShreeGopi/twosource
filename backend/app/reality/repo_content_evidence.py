import json
from collections.abc import Awaitable, Callable
from typing import Any

from app.models.api import SourceRecord, SourceType
from app.reality.taxonomy import find_skill_mentions, get_skill
from app.services.github_client import GithubClient, decode_github_file_content


SAFE_ROOT_FILES = (
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "README.md",
    "README",
    "next.config.js",
    "next.config.mjs",
    "tailwind.config.js",
    "tailwind.config.ts",
    "vite.config.js",
    "tsconfig.json",
    "Dockerfile",
    "docker-compose.yml",
    "vercel.json",
    "netlify.toml",
    "supabase/config.toml",
    ".env.example",
)

SAFE_PATHS = (
    "src",
    "app",
    "pages",
    "api",
    "routes",
    "backend",
    "server",
    "tests",
    "__tests__",
    "supabase",
    "prisma",
    "migrations",
)

MAX_SAFE_FILE_BYTES = 200_000

FetchContents = Callable[[str, str, str], Awaitable[tuple[Any | None, dict[str, object]]]]


async def build_repo_content_evidence(
    sources: list[SourceRecord],
    client: GithubClient | None = None,
) -> list[dict[str, Any]]:
    github_client = client or GithubClient()
    results = []
    for source in sources:
        if source.source_type != SourceType.github_repo:
            continue
        results.append(await inspect_repo_source(source, github_client.get_contents))
    return results


async def inspect_repo_source(source: SourceRecord, fetch_contents: FetchContents) -> dict[str, Any]:
    owner = str(source.metadata.get("owner") or "").strip()
    repo_name = str(source.metadata.get("repo_name") or source.title or "").strip()
    repo_url = str(source.metadata.get("html_url") or source.url or "").strip()
    evidence = {
        "repo_name": repo_name,
        "repo_url": repo_url,
        "files_checked": [],
        "paths_checked": [],
        "detected_skills": [],
        "detected_capabilities": [],
        "warnings": [],
    }

    if not owner or not repo_name:
        evidence["warnings"].append("content_fetch_failed")
        return evidence

    detected: dict[tuple[str, str, str], dict[str, Any]] = {}
    capabilities: set[str] = set()
    metadata_text = " ".join(
        str(value or "")
        for value in (
            source.title,
            source.metadata.get("repo_name"),
            source.metadata.get("description"),
            source.metadata.get("language"),
            source.metadata.get("homepage"),
        )
    )
    for skill in find_skill_mentions(metadata_text):
        add_skill(detected, skill, "metadata_evidence", "github_repo_metadata", "medium", "Evidence appears in GitHub repo metadata.")

    for path in SAFE_ROOT_FILES:
        data, meta = await fetch_contents(owner, repo_name, path)
        reason = str(meta.get("reason") or "")
        if reason == "github_content_rate_limited_or_forbidden":
            evidence["warnings"].append("rate_limited")
        elif reason and reason not in {"content_not_found"}:
            evidence["warnings"].append("content_fetch_failed")
        if not isinstance(data, dict) or data.get("type") != "file":
            continue

        size = data.get("size")
        if isinstance(size, int) and size > MAX_SAFE_FILE_BYTES:
            evidence["warnings"].append("file_too_large_skipped")
            continue

        content = decode_github_file_content(data)
        if content is None:
            continue

        evidence["files_checked"].append(path)
        detect_from_file(path, content, detected, capabilities)

    for path in SAFE_PATHS:
        data, meta = await fetch_contents(owner, repo_name, path)
        reason = str(meta.get("reason") or "")
        if reason == "github_content_rate_limited_or_forbidden":
            evidence["warnings"].append("rate_limited")
        elif reason and reason not in {"content_not_found"}:
            evidence["warnings"].append("content_fetch_failed")
        if data is None:
            continue

        evidence["paths_checked"].append(path)
        detect_from_path(path, detected, capabilities)

    evidence["detected_skills"] = sorted(detected.values(), key=lambda item: (item["skill"], item["evidence_type"]))
    evidence["detected_capabilities"] = sorted(capabilities)
    evidence["warnings"] = sorted(set(evidence["warnings"]))
    return evidence


def detect_from_file(
    path: str,
    content: str,
    detected: dict[tuple[str, str, str], dict[str, Any]],
    capabilities: set[str],
) -> None:
    lower_path = path.lower()
    if lower_path == "package.json":
        detect_from_package_json(content, path, detected, capabilities)
        return
    if lower_path in {"requirements.txt", "pyproject.toml"}:
        detect_from_python_manifest(content, path, detected, capabilities)
        return
    if lower_path in {"readme.md", "readme"}:
        for skill in find_skill_mentions(content):
            add_skill(detected, skill, "readme_evidence", path, "weak", "Mentioned in README; this is weaker than dependency or config evidence.")
        return

    detect_from_config_path(path, detected, capabilities)


def detect_from_package_json(
    content: str,
    path: str,
    detected: dict[tuple[str, str, str], dict[str, Any]],
    capabilities: set[str],
) -> None:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        return
    dependencies = {}
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        value = parsed.get(key)
        if isinstance(value, dict):
            dependencies.update(value)
    packages = {str(name).lower() for name in dependencies}
    mapping = {
        "react": ("React",),
        "next": ("Next.js",),
        "typescript": ("TypeScript",),
        "tailwindcss": ("Tailwind",),
        "express": ("Express", "REST API"),
        "@supabase/supabase-js": ("Supabase",),
        "openai": ("OpenAI",),
        "vitest": ("tests",),
        "jest": ("tests",),
        "playwright": ("tests",),
        "cypress": ("tests",),
        "pg": ("database", "PostgreSQL"),
        "postgres": ("database", "PostgreSQL"),
        "prisma": ("database",),
    }
    for package_name, skills in mapping.items():
        if package_name in packages:
            for skill in skills:
                add_skill(detected, skill, "dependency_evidence", path, "strong", f"{package_name} is listed in package.json.")
    if "express" in packages:
        capabilities.add("api_routes")
    if "@supabase/supabase-js" in packages:
        capabilities.add("supabase_usage")
        capabilities.add("database_usage")
    if packages.intersection({"vitest", "jest", "playwright", "cypress"}):
        capabilities.add("tests_present")
    if packages.intersection({"pg", "postgres", "prisma"}):
        capabilities.add("database_usage")


def detect_from_python_manifest(
    content: str,
    path: str,
    detected: dict[tuple[str, str, str], dict[str, Any]],
    capabilities: set[str],
) -> None:
    lower = content.lower()
    mapping = {
        "fastapi": ("FastAPI", "REST API"),
        "openai": ("OpenAI",),
        "supabase": ("Supabase",),
        "pytest": ("tests",),
        "psycopg": ("database", "PostgreSQL"),
        "postgres": ("database", "PostgreSQL"),
        "sqlalchemy": ("database",),
    }
    for dependency, skills in mapping.items():
        if dependency in lower:
            for skill in skills:
                add_skill(detected, skill, "dependency_evidence", path, "strong", f"{dependency} is listed in Python dependency files.")
    if "fastapi" in lower:
        capabilities.add("api_routes")
    if "supabase" in lower:
        capabilities.add("supabase_usage")
        capabilities.add("database_usage")
    if "pytest" in lower:
        capabilities.add("tests_present")
    if any(item in lower for item in ("psycopg", "postgres", "sqlalchemy")):
        capabilities.add("database_usage")


def detect_from_config_path(
    path: str,
    detected: dict[tuple[str, str, str], dict[str, Any]],
    capabilities: set[str],
) -> None:
    lower_path = path.lower()
    if lower_path.startswith("next.config"):
        add_skill(detected, "Next.js", "config_evidence", path, "strong", "Next.js config exists.")
    if lower_path.startswith("tailwind.config"):
        add_skill(detected, "Tailwind", "config_evidence", path, "strong", "Tailwind config exists.")
    if lower_path in {"dockerfile", "docker-compose.yml", "vercel.json", "netlify.toml"}:
        add_skill(detected, "deployment", "config_evidence", path, "strong", "Deployment or runtime config exists.")
        capabilities.add("deployment_config")
    if lower_path == "supabase/config.toml":
        add_skill(detected, "Supabase", "config_evidence", path, "strong", "Supabase config exists.")
        add_skill(detected, "database", "config_evidence", path, "strong", "Supabase config indicates database usage.")
        capabilities.add("supabase_usage")
        capabilities.add("database_usage")


def detect_from_path(
    path: str,
    detected: dict[tuple[str, str, str], dict[str, Any]],
    capabilities: set[str],
) -> None:
    lower_path = path.lower()
    if lower_path in {"api", "routes", "backend", "server"}:
        add_skill(detected, "REST API", "path_evidence", path, "medium", f"{path}/ path exists.")
        capabilities.add("api_routes")
    if lower_path in {"tests", "__tests__"}:
        add_skill(detected, "tests", "path_evidence", path, "medium", f"{path}/ path exists.")
        capabilities.add("tests_present")
    if lower_path == "supabase":
        add_skill(detected, "Supabase", "path_evidence", path, "medium", "supabase/ path exists.")
        add_skill(detected, "database", "path_evidence", path, "medium", "supabase/ path indicates database usage.")
        capabilities.add("supabase_usage")
        capabilities.add("database_usage")
    if lower_path in {"prisma", "migrations"}:
        add_skill(detected, "database", "path_evidence", path, "medium", f"{path}/ path indicates database usage.")
        capabilities.add("database_usage")


def add_skill(
    detected: dict[tuple[str, str, str], dict[str, Any]],
    skill: str,
    evidence_type: str,
    evidence_source: str,
    confidence: str,
    note: str,
) -> None:
    taxonomy_skill = get_skill(skill)
    key = (skill, evidence_type, evidence_source)
    detected[key] = {
        "skill": skill,
        "category": taxonomy_skill.category,
        "evidence_type": evidence_type,
        "evidence_source": evidence_source,
        "confidence": confidence,
        "notes": note,
    }
