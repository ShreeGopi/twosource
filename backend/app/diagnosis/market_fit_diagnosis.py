from typing import Any

from app.diagnosis.diagnosis_rules import has_deployment_gap
from app.diagnosis.proof_gap_analyzer import build_proof_gaps
from app.diagnosis.role_positioning import build_role_positioning
from app.models.api import DiagnosisStatus


def build_market_fit_diagnosis(reality_profile: dict[str, Any], target_role: str = "the selected role") -> dict[str, Any]:
    candidate = reality_profile["candidate_reality_profile"]
    market = reality_profile["market_reality_profile"]
    signal_matrix = reality_profile["signal_matrix"]
    project_credibility = candidate.get("project_credibility", [])
    proof_gaps = build_proof_gaps(signal_matrix, project_credibility)
    positioning = build_role_positioning(candidate, market, signal_matrix)
    project_warnings = build_project_warnings(project_credibility, signal_matrix)
    proof_bottlenecks = build_proof_bottlenecks(proof_gaps, project_warnings)

    diagnosis = {
        "diagnosis_status": DiagnosisStatus.diagnosis_ready.value,
        "message": "Deterministic diagnosis generated from verified proof and selected job descriptions.",
        "target_role_reality_check": build_target_role_reality_check(target_role, positioning, project_credibility, signal_matrix),
        "supported_positioning": build_supported_positioning(candidate, signal_matrix, project_credibility),
        "risky_positioning": build_risky_positioning(signal_matrix, project_credibility),
        "market_demands_without_proof": build_market_demands_without_proof(signal_matrix),
        "proof_bottlenecks": proof_bottlenecks,
        "evidence_basis": build_evidence_basis(candidate, market, signal_matrix),
        "optional_proof_repairs": build_optional_proof_repairs(proof_gaps, proof_bottlenecks),
        # Backward-compatible fields for older callers and persisted reports.
        "current_market_position": positioning["current_market_position"],
        "strong_zone": positioning["strong_zone"],
        "weak_zone": positioning["weak_zone"],
        "blocked_zone": positioning["blocked_zone"],
        "missing_proof": proof_gaps,
        "skill_gaps": build_skill_gap_summary(proof_gaps),
        "project_credibility_warning": project_warnings,
    }
    return diagnosis


def normalize_market_fit_diagnosis_payload(
    payload: dict[str, Any],
    *,
    target_role: str,
    job_description_count: int | None = None,
) -> dict[str, Any]:
    normalized = dict(payload)
    if job_description_count is not None:
        normalized["evidence_basis"] = normalize_evidence_basis(normalized.get("evidence_basis", []), job_description_count)

    if normalized.get("target_role_reality_check"):
        return normalized

    current_position = str(normalized.get("current_market_position") or "").strip()
    role = target_role.strip() or "the selected role"
    normalized["target_role_reality_check"] = (
        f"For {role}, current proof supports parts of the positioning, but the role claim remains limited by missing or weak proof. "
        f"{current_position}"
    ).strip()
    normalized["supported_positioning"] = legacy_supported_positioning(normalized.get("strong_zone", []))
    normalized["risky_positioning"] = legacy_risky_positioning(
        normalized.get("weak_zone", []),
        normalized.get("blocked_zone", []),
    )
    normalized["market_demands_without_proof"] = legacy_market_demands_without_proof(normalized.get("missing_proof", []))
    normalized["proof_bottlenecks"] = legacy_proof_bottlenecks(
        normalized.get("missing_proof", []),
        normalized.get("project_credibility_warning", []),
    )
    repairs = normalized.get("optional_proof_repairs") or normalized.get("proof_repair_plan") or normalized.get("seven_day_proof_plan") or []
    normalized["optional_proof_repairs"] = repairs
    return normalized


def normalize_evidence_basis(items: Any, job_description_count: int) -> list[str]:
    existing = items if isinstance(items, list) else []
    normalized: list[str] = []
    replaced = False
    for item in existing:
        text = str(item)
        if text.startswith("Compared against ") and " pasted job descriptions." in text:
            normalized.append(f"Compared against {job_description_count} pasted job descriptions.")
            replaced = True
        else:
            normalized.append(text)
    if not replaced:
        normalized.append(f"Compared against {job_description_count} pasted job descriptions.")
    return normalized


def legacy_supported_positioning(strong_zone: Any) -> list[dict[str, str]]:
    supported = []
    for item in strong_zone if isinstance(strong_zone, list) else []:
        if not isinstance(item, dict):
            continue
        area = str(item.get("area") or "Verified proof")
        status = str(item.get("label") or item.get("status") or "developing")
        reason = str(item.get("reason") or "")
        supported.append(
            {
                "claim": area,
                "proof_level": status,
                "evidence": reason,
                "why_it_is_supportable": "This claim is supported only to the level shown by verified proof.",
            }
        )
    return supported


def legacy_risky_positioning(weak_zone: Any, blocked_zone: Any) -> list[dict[str, str]]:
    risky = []
    for item in [*(weak_zone if isinstance(weak_zone, list) else []), *(blocked_zone if isinstance(blocked_zone, list) else [])]:
        if not isinstance(item, dict):
            continue
        area = str(item.get("area") or "Unsupported area")
        reason = str(item.get("reason") or "")
        proof = str(item.get("label") or item.get("status") or "weak or missing proof")
        risky.append(
            {
                "claim_or_area": area,
                "current_proof": proof,
                "risk": "Risky to lead with this positioning until proof is stronger.",
                "why": reason,
            }
        )
    return risky


def legacy_market_demands_without_proof(missing_proof: Any) -> list[dict[str, str]]:
    demands = []
    for item in missing_proof if isinstance(missing_proof, list) else []:
        if not isinstance(item, dict):
            continue
        gap_type = str(item.get("gap_type") or "")
        if gap_type not in {"not_claimed", "claimed_but_not_evidenced", "weak_repo_evidence"}:
            continue
        demands.append(
            {
                "market_demand": str(item.get("skill") or "Unknown"),
                "demand_level": str(item.get("market_demand") or "market dependent"),
                "candidate_proof": str(item.get("current_candidate_proof") or "missing or weak proof"),
                "gap": str(item.get("explanation") or "Market demand exists, but proof is missing or weak."),
            }
        )
    return demands


def legacy_proof_bottlenecks(missing_proof: Any, warnings: Any) -> list[dict[str, str]]:
    bottlenecks = []
    for warning in warnings if isinstance(warnings, list) else []:
        if not isinstance(warning, dict):
            continue
        bottlenecks.append(
            {
                "bottleneck": str(warning.get("warning_type") or "Proof warning"),
                "why_it_matters": str(warning.get("message") or "This limits proof strength."),
                "evidence": str(warning.get("message") or "Detected from proof checks."),
            }
        )
    for gap in missing_proof if isinstance(missing_proof, list) else []:
        if not isinstance(gap, dict):
            continue
        gap_type = str(gap.get("gap_type") or "")
        if gap_type in {"missing_live_proof", "weak_repo_evidence", "claimed_but_not_evidenced", "not_claimed"}:
            bottlenecks.append(
                {
                    "bottleneck": gap_type,
                    "why_it_matters": str(gap.get("explanation") or "This limits role positioning."),
                    "evidence": str(gap.get("current_candidate_proof") or gap.get("skill") or "Detected proof gap."),
                }
            )
    return bottlenecks


def build_target_role_reality_check(
    target_role: str,
    positioning: dict[str, Any],
    project_credibility: list[dict[str, Any]],
    signal_matrix: list[dict[str, Any]],
) -> str:
    role = target_role.strip() or "the selected role"
    has_live = any(project.get("credibility_level") == "repository_plus_live_product" for project in project_credibility)
    demanded_gaps = [
        row["skill"]
        for row in signal_matrix
        if row.get("market_demand") in {"high_demand", "moderate_demand"}
        and row.get("candidate_status") in {"not_present", "claimed_only", "repo_evidenced_weak"}
    ]
    if has_live and not demanded_gaps:
        return f"For {role}, current proof supports the positioning through verified repositories, live product proof, and market-relevant evidence."
    if demanded_gaps:
        return (
            f"For {role}, current proof supports parts of the positioning, but it is risky to lead with the full role claim because "
            f"market-demanded proof is missing or weak for: {', '.join(demanded_gaps[:6])}."
        )
    return f"For {role}, current proof shows repository-backed work, but live product proof is still needed before treating the positioning as fully supported."


def build_supported_positioning(
    candidate: dict[str, Any],
    signal_matrix: list[dict[str, Any]],
    project_credibility: list[dict[str, Any]],
) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    if any(project.get("repo_exists") for project in project_credibility):
        repo_names = [str(project.get("repo_name")) for project in project_credibility if project.get("repo_exists")]
        items.append(
            {
                "claim": "Repository-backed builder",
                "proof_level": "Verified repo evidence",
                "evidence": f"Verified repositories: {', '.join(repo_names[:5])}.",
                "why_it_is_supportable": "The projects exist in GitHub and can be inspected as proof.",
            }
        )

    medium_or_strong = [
        row["skill"]
        for row in signal_matrix
        if row.get("candidate_status") in {"repo_evidenced_medium", "repo_evidenced_strong", "live_supported"}
    ]
    frontend = [skill for skill in medium_or_strong if skill in {"React", "Next.js", "TypeScript", "JavaScript", "HTML", "CSS", "Tailwind"}]
    if frontend:
        items.append(
            {
                "claim": "Product/frontend implementation",
                "proof_level": "Medium or stronger repo evidence",
                "evidence": f"Repo evidence exists for: {', '.join(frontend[:8])}.",
                "why_it_is_supportable": "These skills are visible through repository metadata, dependencies, configuration, or source structure.",
            }
        )

    backend = [
        row["skill"]
        for row in signal_matrix
        if row.get("candidate_status") in {"repo_evidenced_strong", "live_supported"}
        and row.get("skill") in {"Express", "REST API", "Node.js", "FastAPI", "Python", "PostgreSQL", "Supabase"}
    ]
    if backend:
        items.append(
            {
                "claim": "API/backend implementation",
                "proof_level": "Strong repo evidence",
                "evidence": f"Dependency or config evidence exists for: {', '.join(backend[:6])}.",
                "why_it_is_supportable": "Strong repo evidence is stronger than README-only or profile claims, though live production proof may still be missing.",
            }
        )
    return items


def build_risky_positioning(signal_matrix: list[dict[str, Any]], project_credibility: list[dict[str, Any]]) -> list[dict[str, str]]:
    risky: list[dict[str, str]] = []
    for row in signal_matrix:
        if row.get("market_demand") not in {"high_demand", "moderate_demand"}:
            continue
        skill = row["skill"]
        status = row.get("candidate_status")
        if status == "claimed_only":
            risky.append(
                {
                    "claim_or_area": skill,
                    "current_proof": "Claimed only",
                    "risk": "Risky to lead with as proven market positioning.",
                    "why": f"{skill} appears in the profile, but inspected repos do not prove it.",
                }
            )
        elif status == "repo_evidenced_weak":
            risky.append(
                {
                    "claim_or_area": skill,
                    "current_proof": "Weak README-only repo evidence",
                    "risk": "Weak proof for a market-demanded skill.",
                    "why": f"{skill} needs dependency, config, implementation, tests, or live product proof before it is safe to emphasize.",
                }
            )
        elif status == "not_present":
            risky.append(
                {
                    "claim_or_area": skill,
                    "current_proof": "Not shown in inspected proof",
                    "risk": "Unsupported market positioning.",
                    "why": f"The selected market demands {skill}, but TWOSOURCE did not find candidate proof for it.",
                }
            )

    if not any(project.get("credibility_level") == "repository_plus_live_product" for project in project_credibility):
        risky.append(
            {
                "claim_or_area": "Production/live product ownership",
                "current_proof": "No verified live product proof",
                "risk": "Risky to lead with production-heavy positioning.",
                "why": "Repos are verified, but TWOSOURCE did not find a working deployed product URL.",
            }
        )
    return risky


def build_market_demands_without_proof(signal_matrix: list[dict[str, Any]]) -> list[dict[str, str]]:
    rows = []
    for row in signal_matrix:
        if row.get("market_demand") not in {"high_demand", "moderate_demand"}:
            continue
        status = row.get("candidate_status")
        if status not in {"not_present", "claimed_only", "repo_evidenced_weak"}:
            continue
        gap = {
            "not_present": "Market demands this, but it is not shown in inspected proof.",
            "claimed_only": "Market demands this, but proof is missing beyond profile claims.",
            "repo_evidenced_weak": "Market demands this, but current proof is weak README-level evidence.",
        }[str(status)]
        rows.append(
            {
                "market_demand": str(row["skill"]),
                "demand_level": str(row["market_demand"]),
                "candidate_proof": str(status),
                "gap": gap,
            }
        )
    return rows


def build_proof_bottlenecks(proof_gaps: list[dict[str, Any]], warnings: list[dict[str, str]]) -> list[dict[str, str]]:
    bottlenecks: list[dict[str, str]] = []
    if any(gap.get("gap_type") == "missing_live_proof" for gap in proof_gaps):
        bottlenecks.append(
            {
                "bottleneck": "Missing live product proof",
                "why_it_matters": "Live product proof is stronger than repository proof for product-facing positioning.",
                "evidence": "No project currently has verified deployed product proof.",
            }
        )
    if any(warning.get("warning_type") == "invalid_live_url" for warning in warnings):
        bottlenecks.append(
            {
                "bottleneck": "Invalid or localhost live URL",
                "why_it_matters": "Localhost does not count as production proof.",
                "evidence": "At least one project points to an invalid or localhost URL.",
            }
        )
    weak = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") == "weak_repo_evidence"]
    if weak:
        bottlenecks.append(
            {
                "bottleneck": "Weak README-only proof",
                "why_it_matters": "README mentions are useful, but weaker than dependency, config, implementation, tests, or live product evidence.",
                "evidence": f"Weak proof found for: {', '.join(weak[:8])}.",
            }
        )
    claimed = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") == "claimed_but_not_evidenced"]
    if claimed:
        bottlenecks.append(
            {
                "bottleneck": "Claimed-only skills",
                "why_it_matters": "Resume or LinkedIn claims are not treated as proven skills without repo or live evidence.",
                "evidence": f"Claimed-only market skills: {', '.join(claimed[:8])}.",
            }
        )
    not_shown = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") == "not_claimed"]
    if not_shown:
        bottlenecks.append(
            {
                "bottleneck": "Market demands not shown in proof",
                "why_it_matters": "A demanded skill that is absent from inspected proof cannot support positioning.",
                "evidence": f"Not shown in inspected proof: {', '.join(not_shown[:8])}.",
            }
        )
    return bottlenecks


def build_optional_proof_repairs(proof_gaps: list[dict[str, Any]], proof_bottlenecks: list[dict[str, str]]) -> list[dict[str, str]]:
    repairs: list[dict[str, str]] = []
    bottleneck_names = {item["bottleneck"] for item in proof_bottlenecks}
    if "Missing live product proof" in bottleneck_names:
        repairs.append(
            {
                "action": "Deploy the strongest verified repo and add the live URL.",
                "reason": "This follows from the missing live product proof bottleneck.",
                "source_gap": "Missing live product proof",
                "proof_outcome": "Upgrades proof from repository-only to live-supported if the URL works.",
            }
        )
    if "Invalid or localhost live URL" in bottleneck_names:
        repairs.append(
            {
                "action": "Replace localhost or invalid homepage URLs with a real deployed URL.",
                "reason": "This follows from invalid or localhost live proof.",
                "source_gap": "Invalid or localhost live URL",
                "proof_outcome": "Removes production-proof rejection caused by localhost or invalid URLs.",
            }
        )
    weak = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") == "weak_repo_evidence"][:3]
    if weak:
        repairs.append(
            {
                "action": f"Make weak README-only evidence visible through dependencies, config, source, tests, or live product: {', '.join(weak)}.",
                "reason": "This follows from weak repo evidence under market demand.",
                "source_gap": "Weak README-only proof",
                "proof_outcome": "Moves proof from weak README-level evidence toward stronger repo evidence.",
            }
        )
    missing = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") == "not_claimed"][:3]
    if missing:
        repairs.append(
            {
                "action": f"Add visible repo or live proof only if these skills remain part of the target market: {', '.join(missing)}.",
                "reason": "This follows from market demands not shown in inspected proof.",
                "source_gap": "Market demands not shown in proof",
                "proof_outcome": "Turns unsupported market demand into inspectable proof.",
            }
        )
    claimed = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") == "claimed_but_not_evidenced"][:3]
    if claimed:
        repairs.append(
            {
                "action": f"Add visible repo or live proof for claimed-only market skills: {', '.join(claimed)}.",
                "reason": "This follows from claimed-only skills under market demand.",
                "source_gap": "Claimed-only skills",
                "proof_outcome": "Turns unsupported market demand into inspectable proof.",
            }
        )
    return repairs


def build_skill_gap_summary(proof_gaps: list[dict[str, Any]]) -> list[dict[str, str]]:
    groups = {
        "not_claimed": [],
        "claimed_but_not_evidenced": [],
        "weak_repo_evidence": [],
    }
    for gap in proof_gaps:
        gap_type = gap.get("gap_type")
        if gap_type in groups:
            groups[gap_type].append(str(gap.get("skill")))

    summaries = []
    labels = {
        "not_claimed": "Not shown but demanded by market",
        "claimed_but_not_evidenced": "Claimed but not evidenced",
        "weak_repo_evidence": "Weak evidence under market demand",
    }
    for gap_type, skills in groups.items():
        if skills:
            summaries.append({"gap_type": gap_type, "summary": labels[gap_type], "skills": ", ".join(skills)})
    return summaries


def build_project_warnings(project_credibility: list[dict[str, Any]], signal_matrix: list[dict[str, Any]]) -> list[dict[str, str]]:
    warnings = []
    if not any(project.get("credibility_level") == "repository_plus_live_product" for project in project_credibility):
        warnings.append(
            {
                "warning_type": "missing_live_proof",
                "message": "No project currently has verified live product proof.",
            }
        )
    if any(str(project.get("live_url_status")) == "failed" for project in project_credibility):
        warnings.append(
            {
                "warning_type": "invalid_live_url",
                "message": "At least one project has invalid or localhost live URL proof.",
            }
        )
    if has_deployment_gap(project_credibility, signal_matrix):
        warnings.append(
            {
                "warning_type": "deployment_gap",
                "message": "Deployment is demanded by the market, but live production proof is missing.",
            }
        )
    return warnings


def build_evidence_basis(candidate: dict[str, Any], market: dict[str, Any], signal_matrix: list[dict[str, Any]]) -> list[str]:
    repo_count = len(candidate.get("project_credibility", []))
    jd_count = market.get("job_description_count", 0)
    demanded = [row["skill"] for row in signal_matrix if row.get("market_demand") in {"high_demand", "moderate_demand"}]
    return [
        f"Inspected {repo_count} verified repository records.",
        f"Compared against {jd_count} pasted job descriptions.",
        f"High/moderate market demands considered: {', '.join(demanded) if demanded else 'none found'}.",
        "Diagnosis uses deterministic signal states, not AI judgment.",
    ]
