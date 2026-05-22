from app.models.api import ProofCheckRecord, ProofSeverity, ProofStatus, SourceRecord, SourceType
from app.services.github_client import GithubClient
from app.services.live_url_checker import LiveUrlChecker
from app.services.url_validation import (
    has_http_scheme,
    is_github_profile_url,
    is_linkedin_profile_url,
    is_local_or_private_url,
    parse_github_profile_owner,
    parse_github_repo_url,
)


class ProofVerifier:
    def __init__(self, github_client: GithubClient | None = None, live_checker: LiveUrlChecker | None = None) -> None:
        self.github_client = github_client or GithubClient()
        self.live_checker = live_checker or LiveUrlChecker()

    async def discover_profile_repos(self, sources: list[SourceRecord]) -> tuple[list[SourceRecord], list[ProofCheckRecord]]:
        discovered_sources: list[SourceRecord] = []
        checks: list[ProofCheckRecord] = []

        for source in sources:
            if source.source_type != SourceType.github_profile:
                continue

            owner = parse_github_profile_owner(source.url or "")
            if not owner:
                continue

            repos, result = await self.github_client.list_public_repos(owner)
            if repos is None:
                checks.append(
                    self._check(
                        source,
                        "github_profile_repos_discovered",
                        ProofStatus.unverified,
                        ProofSeverity.warning,
                        {"owner": owner, **result},
                    )
                )
                continue

            checks.append(
                self._check(
                    source,
                    "github_profile_repos_discovered",
                    ProofStatus.verified,
                    ProofSeverity.info,
                    {"owner": owner, **result},
                )
            )
            for repo in repos:
                discovered_sources.append(
                    SourceRecord(
                        analysis_id=source.analysis_id,
                        source_type=SourceType.github_repo,
                        title=str(repo.get("repo_name") or "Discovered repository"),
                        url=str(repo.get("html_url") or ""),
                        metadata={
                            "discovered_from_profile": True,
                            "repo_name": repo.get("repo_name"),
                            "owner": repo.get("owner"),
                            "full_name": repo.get("full_name"),
                            "html_url": repo.get("html_url"),
                            "description": repo.get("description"),
                            "homepage": repo.get("homepage"),
                            "language": repo.get("language"),
                            "visibility": repo.get("visibility"),
                            "private": repo.get("private"),
                            "default_branch": repo.get("default_branch"),
                            "updated_at": repo.get("updated_at"),
                        },
                    )
                )

        return discovered_sources, checks

    async def verify(self, sources: list[SourceRecord]) -> list[ProofCheckRecord]:
        checks: list[ProofCheckRecord] = []
        for source in sources:
            if source.source_type == SourceType.resume:
                checks.extend(self._verify_text_source(source, "resume_text_present", required=True))
            elif source.source_type == SourceType.job_description:
                checks.extend(self._verify_text_source(source, "job_description_present", required=True))
            elif source.source_type == SourceType.linkedin_profile:
                checks.extend(self._verify_linkedin(source))
            elif source.source_type == SourceType.github_profile:
                checks.extend(self._verify_github_profile(source))
            elif source.source_type == SourceType.github_repo:
                checks.extend(await self._verify_github_repo(source))
            elif source.source_type == SourceType.project_claim:
                checks.extend(self._verify_extra_project_claim(source))
            elif source.source_type == SourceType.live_project_url:
                checks.extend(await self._verify_live_url(source))
        return checks

    def _check(
        self,
        source: SourceRecord,
        check_type: str,
        status: ProofStatus,
        severity: ProofSeverity,
        result: dict[str, object],
    ) -> ProofCheckRecord:
        return ProofCheckRecord(
            analysis_id=source.analysis_id,
            source_id=source.id,
            check_type=check_type,
            status=status,
            severity=severity,
            result=result,
        )

    def _verify_text_source(self, source: SourceRecord, check_type: str, required: bool) -> list[ProofCheckRecord]:
        text = (source.raw_text or "").strip()
        if text:
            return [
                self._check(
                    source,
                    check_type,
                    ProofStatus.verified,
                    ProofSeverity.info,
                    {"provided": True, "character_count": len(text), "truth_verified": False},
                )
            ]

        return [
            self._check(
                source,
                check_type,
                ProofStatus.failed if required else ProofStatus.unverified,
                ProofSeverity.critical if required else ProofSeverity.warning,
                {"provided": False, "truth_verified": False},
            )
        ]

    def _verify_linkedin(self, source: SourceRecord) -> list[ProofCheckRecord]:
        url = source.url or ""
        if not url.strip():
            return [
                self._check(
                    source,
                    "linkedin_url_valid",
                    ProofStatus.unverified,
                    ProofSeverity.warning,
                    {"reason": "missing_linkedin_url", "scraped": False},
                )
            ]

        valid = is_linkedin_profile_url(url)
        return [
            self._check(
                source,
                "linkedin_url_valid",
                ProofStatus.verified if valid else ProofStatus.failed,
                ProofSeverity.info if valid else ProofSeverity.warning,
                {"url": url, "scraped": False},
            )
        ]

    def _verify_github_profile(self, source: SourceRecord) -> list[ProofCheckRecord]:
        url = source.url or ""
        if not url.strip():
            status = ProofStatus.unverified
            severity = ProofSeverity.warning
            result = {"reason": "missing_github_profile_url"}
        else:
            valid = is_github_profile_url(url)
            status = ProofStatus.verified if valid else ProofStatus.failed
            severity = ProofSeverity.info if valid else ProofSeverity.warning
            result = {"url": url}

        return [self._check(source, "github_profile_url_valid", status, severity, result)]

    def _verify_extra_project_claim(self, source: SourceRecord) -> list[ProofCheckRecord]:
        has_repo = bool(str(source.metadata.get("repo_url_override") or "").strip())
        return [
            self._check(
                source,
                "extra_project_added",
                ProofStatus.partial if has_repo else ProofStatus.unverified,
                ProofSeverity.info if has_repo else ProofSeverity.warning,
                {
                    "project_name": source.metadata.get("project_name"),
                    "reason": source.metadata.get("reason"),
                    "has_repo_url_override": has_repo,
                    "claim_verified": False,
                },
            )
        ]

    async def _verify_github_repo(self, source: SourceRecord) -> list[ProofCheckRecord]:
        url = source.url or ""
        if not url.strip():
            return [
                self._check(
                    source,
                    "missing_repo_link",
                    ProofStatus.unverified,
                    ProofSeverity.critical,
                    {"reason": "missing_repo_link", "project_name": source.metadata.get("project_name")},
                )
            ]

        repo = parse_github_repo_url(url)
        check_type = "project_repo_manual_override" if source.metadata.get("manual_override") else "repo_url_valid"
        checks = []
        if source.metadata.get("discovered_from_profile"):
            checks.append(
                self._check(
                    source,
                    "github_repo_discovered",
                    ProofStatus.verified,
                    ProofSeverity.info,
                    {
                        "repo_name": source.metadata.get("repo_name"),
                        "url": url,
                        "owner": source.metadata.get("owner"),
                    },
                )
            )
            checks.append(
                self._check(
                    source,
                    "repo_homepage_found",
                    ProofStatus.verified if source.metadata.get("homepage") else ProofStatus.unverified,
                    ProofSeverity.info if source.metadata.get("homepage") else ProofSeverity.warning,
                    {
                        "repo_name": source.metadata.get("repo_name"),
                        "homepage": source.metadata.get("homepage"),
                    },
                )
            )

        checks.append(
            self._check(
                source,
                check_type,
                ProofStatus.verified if repo else ProofStatus.failed,
                ProofSeverity.info if repo else ProofSeverity.critical,
                {
                    "url": url,
                    "mapping_source": "manual_override" if source.metadata.get("manual_override") else source.metadata.get("repo_mapping_source"),
                },
            )
        )
        if not repo:
            return checks

        exists, result = await self.github_client.repo_exists(repo)
        if exists is True:
            status = ProofStatus.verified
            severity = ProofSeverity.info
        elif exists is False:
            status = ProofStatus.failed
            severity = ProofSeverity.critical
        else:
            status = ProofStatus.unverified
            severity = ProofSeverity.warning

        checks.append(self._check(source, "repo_exists", status, severity, result))
        return checks

    async def _verify_live_url(self, source: SourceRecord) -> list[ProofCheckRecord]:
        url = source.url or ""
        if not url.strip():
            return [
                self._check(
                    source,
                    "missing_live_link",
                    ProofStatus.partial,
                    ProofSeverity.warning,
                    {"reason": "missing_live_link", "project_name": source.metadata.get("project_name")},
                )
            ]

        valid = has_http_scheme(url)
        checks = [
            self._check(
                source,
                "live_url_valid",
                ProofStatus.verified if valid else ProofStatus.failed,
                ProofSeverity.info if valid else ProofSeverity.critical,
                {"url": url},
            )
        ]
        if not valid:
            return checks

        is_local = is_local_or_private_url(url)
        checks.append(
            self._check(
                source,
                "localhost_detected",
                ProofStatus.failed if is_local else ProofStatus.verified,
                ProofSeverity.critical if is_local else ProofSeverity.info,
                {"url": url, "localhost_or_private": is_local},
            )
        )
        if is_local:
            return checks

        works, result = await self.live_checker.check(url)
        if works is True:
            status = ProofStatus.verified
            severity = ProofSeverity.info
        elif works is False:
            status = ProofStatus.failed
            severity = ProofSeverity.warning
        else:
            status = ProofStatus.unverified
            severity = ProofSeverity.warning

        checks.append(self._check(source, "live_url_works", status, severity, result))
        return checks
