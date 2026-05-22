from collections import defaultdict
from typing import Any

from app.models.api import ProofCheckRecord, ProofStatus, SourceRecord, SourceType
from app.reality.evidence_strength import strength_from_evidence_type, stronger_status
from app.reality.taxonomy import TAXONOMY, find_skill_mentions, get_skill


def build_candidate_signals(
    sources: list[SourceRecord],
    proof_checks: list[ProofCheckRecord],
    repo_content_evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    skill_sources: dict[str, set[str]] = defaultdict(set)
    repo_skill_sources: dict[str, set[str]] = defaultdict(set)
    repo_skill_statuses: dict[str, str] = {}
    strongest_evidence_types: dict[str, str] = {}
    notes: dict[str, list[str]] = defaultdict(list)

    for source in sources:
        if source.source_type == SourceType.resume:
            add_mentions(source.raw_text or "", "resume", skill_sources, notes, "Mentioned in resume claim.")
        elif source.source_type == SourceType.linkedin_profile:
            add_mentions(source.raw_text or "", "self_reported_linkedin", skill_sources, notes, "Mentioned in pasted LinkedIn text.")
        elif source.source_type == SourceType.github_repo:
            repo_text = " ".join(
                str(value or "")
                for value in (
                    source.title,
                    source.metadata.get("repo_name"),
                    source.metadata.get("description"),
                    source.metadata.get("language"),
                    source.metadata.get("homepage"),
                )
            )
            for skill in find_skill_mentions(repo_text):
                repo_skill_sources[skill].add(str(source.metadata.get("repo_name") or source.title or source.url))
                repo_skill_statuses[skill] = stronger_status(repo_skill_statuses.get(skill, "not_present"), "repo_evidenced_medium")
                strongest_evidence_types.setdefault(skill, "metadata_evidence")
                notes[skill].append("Evidence appears in GitHub repo metadata.")

    for repo_evidence in repo_content_evidence or []:
        repo_name = str(repo_evidence.get("repo_name") or repo_evidence.get("repo_url") or "repo content")
        for detected_skill in repo_evidence.get("detected_skills", []):
            skill = str(detected_skill.get("skill") or "")
            if not skill:
                continue
            repo_skill_sources[skill].add(repo_name)
            evidence_type = detected_skill.get("evidence_type")
            source = detected_skill.get("evidence_source")
            confidence = detected_skill.get("confidence")
            status = strength_from_evidence_type(str(evidence_type or ""))
            previous_status = repo_skill_statuses.get(skill, "not_present")
            repo_skill_statuses[skill] = stronger_status(previous_status, status)
            if repo_skill_statuses[skill] == status:
                strongest_evidence_types[skill] = str(evidence_type or "")
            if evidence_type == "readme_evidence":
                notes[skill].append(f"README-only repo evidence from {repo_name}; this is weaker than dependency or config evidence.")
            else:
                notes[skill].append(f"{confidence} {evidence_type} from {repo_name} ({source}).")

    live_projects = build_live_proven_projects(sources, proof_checks)
    live_supported_skills = skills_supported_by_live_projects(live_projects, sources)
    all_skills = sorted(set(skill_sources) | set(repo_skill_sources))

    skill_items = []
    claimed_skills = []
    repo_evidenced_skills = []
    weak_signals = []
    missing_proof = []

    for skill_name in all_skills:
        taxonomy_skill = get_skill(skill_name)
        evidence_level = "claimed_only"
        sources_for_skill = sorted(skill_sources.get(skill_name, set()))
        if skill_name in repo_skill_sources:
            evidence_level = repo_skill_statuses.get(skill_name, "repo_evidenced_weak")
            sources_for_skill.extend(sorted(repo_skill_sources[skill_name]))
        if skill_name in live_supported_skills:
            evidence_level = "live_supported"
            strongest_evidence_types[skill_name] = "live_url_works"

        item = {
            "skill": skill_name,
            "category": taxonomy_skill.category,
            "sources": sorted(set(sources_for_skill)),
            "evidence_level": evidence_level,
            "strongest_evidence_type": strongest_evidence_types.get(skill_name),
            "evidence_notes": notes.get(skill_name, []),
        }
        skill_items.append(item)
        if evidence_level == "claimed_only":
            claimed_skills.append(item)
            weak_signals.append(f"{skill_name} is claimed but not evidenced in GitHub proof.")
            missing_proof.append(f"{skill_name} needs repository or live product evidence.")
        elif evidence_level.startswith("repo_evidenced") or evidence_level == "live_supported":
            repo_evidenced_skills.append(item)

    return {
        "claimed_skills": claimed_skills,
        "repo_evidenced_skills": repo_evidenced_skills,
        "live_proven_projects": live_projects,
        "weak_signals": weak_signals,
        "missing_proof": missing_proof,
        "all_skill_signals": skill_items,
        "repo_content_evidence": repo_content_evidence or [],
    }


def add_mentions(
    text: str,
    source_name: str,
    skill_sources: dict[str, set[str]],
    notes: dict[str, list[str]],
    note: str,
) -> None:
    for skill in find_skill_mentions(text):
        skill_sources[skill].add(source_name)
        notes[skill].append(note)


def build_live_proven_projects(sources: list[SourceRecord], proof_checks: list[ProofCheckRecord]) -> list[dict[str, Any]]:
    live_source_ids = {
        str(check.source_id)
        for check in proof_checks
        if check.check_type == "live_url_works" and check.status == ProofStatus.verified and check.source_id
    }
    projects = []
    for source in sources:
        if source.source_type == SourceType.live_project_url and str(source.id) in live_source_ids:
            projects.append(
                {
                    "project_name": source.metadata.get("repo_name") or source.metadata.get("project_name") or source.title,
                    "live_url": source.url,
                    "source_id": str(source.id),
                }
            )
    return projects


def skills_supported_by_live_projects(live_projects: list[dict[str, Any]], sources: list[SourceRecord]) -> set[str]:
    repo_names = {project.get("project_name") for project in live_projects}
    supported: set[str] = set()
    for source in sources:
        if source.source_type != SourceType.github_repo:
            continue
        if source.metadata.get("repo_name") not in repo_names:
            continue
        repo_text = " ".join(str(value or "") for value in (source.title, source.metadata.get("description"), source.metadata.get("language")))
        supported.update(find_skill_mentions(repo_text))
    return supported
