from typing import Any

from app.diagnosis.diagnosis_rules import has_live_product_proof, has_repo_proof, is_claimed_but_unproven, is_market_gap, is_strong_evidence_for_market, is_weak_evidence_for_market


def build_role_positioning(candidate: dict[str, Any], market: dict[str, Any], signal_matrix: list[dict[str, Any]]) -> dict[str, Any]:
    projects = candidate.get("project_credibility", [])
    repo_evidenced = candidate.get("repo_evidenced_skills", [])
    strong_market = [row for row in signal_matrix if is_strong_evidence_for_market(row)]
    weak_market = [row for row in signal_matrix if is_weak_evidence_for_market(row) or is_claimed_but_unproven(row)]
    market_gaps = [row for row in signal_matrix if is_market_gap(row)]

    current_position = (
        "Candidate shows real repository proof and product-building direction, but current market positioning is weakened "
        "by missing live product proof and unproven demanded skills."
    )
    if strong_market and has_live_product_proof(projects):
        current_position = "Candidate has verified repo proof plus live product proof for some market-relevant skills."
    elif strong_market:
        current_position = "Candidate has strong repository proof for some market-relevant skills, but live product proof is still missing."
    elif not repo_evidenced:
        current_position = "Candidate claims skills, but current inspected sources do not yet provide enough repository evidence."

    return {
        "current_market_position": current_position,
        "strong_zone": build_strong_zone(repo_evidenced, strong_market, projects),
        "weak_zone": build_weak_zone(weak_market, projects),
        "blocked_zone": build_blocked_zone(market_gaps, weak_market, projects),
    }


def build_strong_zone(repo_evidenced: list[dict[str, Any]], strong_market: list[dict[str, Any]], projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    zones = []
    strong_skills = [row["skill"] for row in strong_market]
    if strong_skills:
        zones.append({"label": "limited_but_real", "area": "API/backend evidence", "reason": f"Dependency-level evidence exists for: {', '.join(strong_skills)}. Live production proof is still missing."})
    if has_repo_proof(projects):
        zones.append({"label": "developing", "area": "Verified repository ownership / project activity", "reason": "Repos are verified and recently updated."})
    product_skills = [item["skill"] for item in repo_evidenced if item.get("category") in {"Frontend", "Backend"}]
    if product_skills and has_repo_proof(projects):
        zones.append({"label": "developing", "area": "Product/frontend-building signal", "reason": "Repo evidence exists for frontend/product-related technologies."})
    return zones


def build_weak_zone(weak_market: list[dict[str, Any]], projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    zones = []
    for row in weak_market:
        zones.append({"label": "weak", "area": row["skill"], "reason": "Market demand exists, but proof is claimed-only or weak."})
    if not has_live_product_proof(projects):
        zones.append({"label": "weak", "area": "Live product proof", "reason": "No verified deployed project is currently available."})
    return zones


def build_blocked_zone(market_gaps: list[dict[str, Any]], weak_market: list[dict[str, Any]], projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    zones = []
    for row in market_gaps:
        zones.append({"label": "blocked_by_missing_proof", "area": row["skill"], "reason": "Selected market asks for this, but candidate proof does not show it."})
    if not has_live_product_proof(projects):
        zones.append(
            {
                "label": "blocked_by_missing_proof",
                "area": "Production-heavy positioning",
                "reason": "Roles requiring proven deployment or production ownership are risky until live proof exists.",
            }
        )
    if any(row["skill"] in {"Python", "RAG", "LLM", "monitoring"} for row in [*market_gaps, *weak_market]):
        zones.append(
            {
                "label": "blocked_by_missing_proof",
                "area": "AI/backend-heavy founding positioning",
                "reason": "Python/RAG/LLM/monitoring demands need stronger repo or production proof before being central positioning.",
            }
        )
    return zones
