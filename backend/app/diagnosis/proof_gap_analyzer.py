from typing import Any

from app.diagnosis.diagnosis_rules import is_claimed_but_unproven, is_market_gap, is_weak_evidence_for_market


def build_proof_gaps(signal_matrix: list[dict[str, Any]], project_credibility: list[dict[str, Any]]) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    for row in signal_matrix:
        if is_market_gap(row):
            gaps.append(
                gap(
                    row,
                    "not_claimed",
                    f"{row['skill']} appears in the selected market, but it is not visible in candidate proof.",
                    f"Add visible project, repo, dependency, or project notes proving {row['skill']} if this market remains a target.",
                )
            )
        elif is_claimed_but_unproven(row):
            gaps.append(
                gap(
                    row,
                    "claimed_but_not_evidenced",
                    f"{row['skill']} appears in the profile, but inspected repos do not prove usage.",
                    suggested_proof(row["skill"]),
                )
            )
        elif is_weak_evidence_for_market(row):
            gaps.append(
                gap(
                    row,
                    "weak_repo_evidence",
                    f"{row['skill']} has weak repo evidence only; README-level proof is not enough for this market demand.",
                    f"Make {row['skill']} visible through dependencies, config, implementation files, tests, or a deployed project.",
                )
            )

    if not any(project.get("credibility_level") == "repository_plus_live_product" for project in project_credibility):
        gaps.append(
            {
                "skill": "deployment",
                "market_demand": "market dependent",
                "current_candidate_proof": "repository proof without verified live product",
                "gap_type": "missing_live_proof",
                "explanation": "Repos are verified, but no project currently has working live product proof.",
                "suggested_proof_to_add": "Deploy the strongest repo and add the live URL to GitHub homepage and the resume.",
            }
        )

    return gaps


def gap(row: dict[str, Any], gap_type: str, explanation: str, suggested_proof: str) -> dict[str, Any]:
    return {
        "skill": row["skill"],
        "market_demand": row["market_demand"],
        "current_candidate_proof": row["candidate_status"],
        "gap_type": gap_type,
        "explanation": explanation,
        "suggested_proof_to_add": suggested_proof,
    }


def suggested_proof(skill: str) -> str:
    if skill in {"Python", "FastAPI"}:
        return "Add or expose a Python/FastAPI repo, dependency file, API route, or deployed backend."
    if skill in {"RAG", "LLM", "OpenAI", "embeddings"}:
        return "Add visible repo proof showing model/API usage, retrieval flow, evaluation, or structured AI workflow code."
    if skill == "monitoring":
        return "Add logs, observability notes, monitoring config, or a dashboard surface proving operational awareness."
    return f"Add dependency, config, source, tests, or live product proof for {skill}."
