from typing import Any

from app.models.api import ProofCheckRecord, SourceRecord
from app.reality.candidate_signals import build_candidate_signals
from app.reality.market_signals import build_market_signals
from app.reality.project_credibility import build_project_credibility
from app.reality.repo_content_evidence import build_repo_content_evidence
from app.reality.taxonomy import TAXONOMY


def build_reality_profile(
    sources: list[SourceRecord],
    proof_checks: list[ProofCheckRecord],
    repo_content_evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    candidate = build_candidate_signals(sources, proof_checks, repo_content_evidence=repo_content_evidence)
    market = build_market_signals(sources)
    project_credibility = build_project_credibility(sources, proof_checks)
    candidate["project_credibility"] = project_credibility
    signal_matrix = build_signal_matrix(candidate, market)
    add_weak_market_proof_warnings(candidate, signal_matrix)
    reality_gaps = build_reality_gaps(signal_matrix)
    return {
        "candidate_reality_profile": candidate,
        "market_reality_profile": market,
        "signal_matrix": signal_matrix,
        "reality_gaps": reality_gaps,
    }


async def build_reality_profile_with_repo_content(
    sources: list[SourceRecord],
    proof_checks: list[ProofCheckRecord],
) -> dict[str, Any]:
    repo_content_evidence = await build_repo_content_evidence(sources)
    return build_reality_profile(sources, proof_checks, repo_content_evidence=repo_content_evidence)


def build_signal_matrix(candidate: dict[str, Any], market: dict[str, Any]) -> list[dict[str, Any]]:
    candidate_by_skill = {item["skill"]: item for item in candidate.get("all_skill_signals", [])}
    market_by_skill = {item["skill"]: item for item in market.get("skill_frequency", [])}
    rows = []
    for skill in TAXONOMY:
        candidate_status = candidate_status_for(candidate_by_skill.get(skill.canonical_name))
        market_demand = market_by_skill.get(skill.canonical_name, {}).get("demand_level", "none")
        rows.append(
            {
                "skill": skill.canonical_name,
                "category": skill.category,
                "candidate_status": candidate_status,
                "market_demand": market_demand,
                "signal_state": signal_state(candidate_status, market_demand),
            }
        )
    return rows


def candidate_status_for(item: dict[str, Any] | None) -> str:
    if not item:
        return "not_present"
    evidence_level = item.get("evidence_level")
    if evidence_level == "live_supported":
        return "live_supported"
    if evidence_level == "repo_evidenced":
        return "repo_evidenced_medium"
    if evidence_level in {"repo_evidenced_weak", "repo_evidenced_medium", "repo_evidenced_strong"}:
        return evidence_level
    return "claimed_only"


def signal_state(candidate_status: str, market_demand: str) -> str:
    has_market = market_demand != "none"
    if candidate_status == "not_present" and not has_market:
        return "irrelevant_or_absent"
    if candidate_status == "claimed_only" and not has_market:
        return "claimed_no_market_signal"
    if candidate_status == "not_present" and has_market:
        return "market_demand_not_claimed"
    if candidate_status == "claimed_only" and has_market:
        return "market_demand_claimed_but_not_evidenced"
    if candidate_status == "repo_evidenced_weak" and has_market:
        return "weak_evidence_for_market_demand"
    if candidate_status == "repo_evidenced_medium" and has_market:
        return "medium_evidence_for_market_demand"
    if candidate_status == "repo_evidenced_strong" and has_market:
        return "strong_evidence_for_market_demand"
    if candidate_status == "live_supported" and has_market:
        return "live_supported_market_skill"
    return "irrelevant_or_absent"


def add_weak_market_proof_warnings(candidate: dict[str, Any], signal_matrix: list[dict[str, Any]]) -> None:
    missing_proof = candidate.setdefault("missing_proof", [])
    for row in signal_matrix:
        if row["signal_state"] != "weak_evidence_for_market_demand":
            continue
        warning = (
            f"{row['skill']} has weak repo evidence only. Stronger proof from dependencies, config, "
            "implementation files, or live product is still needed."
        )
        if warning not in missing_proof:
            missing_proof.append(warning)


def build_reality_gaps(signal_matrix: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    return {
        "market_demands_not_claimed": [row for row in signal_matrix if row["signal_state"] == "market_demand_not_claimed"],
        "market_demands_claimed_but_not_evidenced": [
            row for row in signal_matrix if row["signal_state"] == "market_demand_claimed_but_not_evidenced"
        ],
        "market_demands_evidenced_but_not_live_proven": [
            row
            for row in signal_matrix
            if row["signal_state"] in {"weak_evidence_for_market_demand", "medium_evidence_for_market_demand", "strong_evidence_for_market_demand"}
        ],
    }
