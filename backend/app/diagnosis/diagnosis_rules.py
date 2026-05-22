from typing import Any


MARKET_DEMANDS = {"high_demand", "moderate_demand"}


def is_market_gap(signal_row: dict[str, Any]) -> bool:
    return signal_row.get("market_demand") in MARKET_DEMANDS and signal_row.get("candidate_status") == "not_present"


def is_claimed_but_unproven(signal_row: dict[str, Any]) -> bool:
    return signal_row.get("market_demand") in MARKET_DEMANDS and signal_row.get("candidate_status") == "claimed_only"


def is_weak_evidence_for_market(signal_row: dict[str, Any]) -> bool:
    return signal_row.get("market_demand") in MARKET_DEMANDS and signal_row.get("candidate_status") == "repo_evidenced_weak"


def is_strong_evidence_for_market(signal_row: dict[str, Any]) -> bool:
    return signal_row.get("market_demand") in MARKET_DEMANDS and signal_row.get("candidate_status") in {
        "repo_evidenced_strong",
        "live_supported",
    }


def has_live_product_proof(project_credibility: list[dict[str, Any]]) -> bool:
    return any(project.get("credibility_level") == "repository_plus_live_product" for project in project_credibility)


def has_repo_proof(project_credibility: list[dict[str, Any]]) -> bool:
    return any(project.get("repo_exists") for project in project_credibility)


def has_deployment_gap(project_credibility: list[dict[str, Any]], signal_matrix: list[dict[str, Any]]) -> bool:
    deployment_demanded = any(row.get("skill") == "deployment" and row.get("market_demand") in MARKET_DEMANDS for row in signal_matrix)
    return deployment_demanded and not has_live_product_proof(project_credibility)
