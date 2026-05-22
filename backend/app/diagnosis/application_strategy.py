from typing import Any

from app.diagnosis.diagnosis_rules import has_live_product_proof


def build_application_strategy(candidate: dict[str, Any], signal_matrix: list[dict[str, Any]]) -> list[dict[str, str]]:
    projects = candidate.get("project_credibility", [])
    repo_skills = {item.get("skill") for item in candidate.get("repo_evidenced_skills", [])}
    market_gaps = {row.get("skill") for row in signal_matrix if row.get("signal_state") in {"market_demand_not_claimed", "market_demand_claimed_but_not_evidenced", "weak_evidence_for_market_demand"}}
    strategy = []

    if repo_skills.intersection({"React", "Next.js", "TypeScript", "JavaScript", "HTML", "CSS"}):
        strategy.append(
            {
                "strategy_type": "target_roles",
                "recommendation": "Position as a product/frontend builder with repository proof. Prioritize roles where verified proof matches role expectations.",
                "reason": "The current evidence is strongest around repository-backed product/frontend work, not broad AI/backend production ownership.",
            }
        )

    if {"Python", "RAG", "LLM"}.intersection(market_gaps):
        strategy.append(
            {
                "strategy_type": "avoid_for_now",
                "recommendation": "Do not lead with AI/backend-heavy founding engineer claims until Python/RAG/LLM proof is visible.",
                "reason": "The selected market asks for these skills, but current proof is missing or weak.",
            }
        )

    if not has_live_product_proof(projects):
        strategy.append(
            {
                "strategy_type": "proof_improvement",
                "recommendation": "Deploy at least one strongest repo and add the live URL to GitHub and the resume.",
                "reason": "Repo proof exists, but live product proof is currently missing.",
            }
        )

    strategy.append(
        {
            "strategy_type": "resume_repositioning",
            "recommendation": "Position claims around verified proof first, then list developing areas as supporting context.",
            "reason": "TWOSOURCE found gaps between claimed skills, repo proof, and market demand.",
        }
    )
    strategy.append(
        {
            "strategy_type": "project_priority",
            "recommendation": "Improve the project that already has the clearest market-relevant proof before adding new projects.",
            "reason": "Strengthening existing evidence is faster than creating broad new claims.",
        }
    )
    return strategy


def build_proof_repair_plan(candidate: dict[str, Any], proof_gaps: list[dict[str, Any]]) -> list[dict[str, str]]:
    plan = []
    if not has_live_product_proof(candidate.get("project_credibility", [])):
        plan.append(
            {
                "action": "Deploy the strongest repo and add the live URL to GitHub homepage.",
                "reason": "All repos are verified, but live product proof is currently missing.",
                "source_gap": "missing_live_proof",
                "proof_outcome": "Upgrades project proof from repository-only to live-supported.",
            }
        )
    weak_skills = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") == "weak_repo_evidence"][:3]
    if weak_skills:
        plan.append(
            {
                "action": f"Make README-only skills verifiable in code/config: {', '.join(weak_skills)}.",
                "reason": "README-only evidence is weak proof.",
                "source_gap": "weak_repo_evidence",
                "proof_outcome": "Upgrades weak evidence toward dependency/config/source proof.",
            }
        )
    missing_skills = [gap["skill"] for gap in proof_gaps if gap.get("gap_type") in {"not_claimed", "claimed_but_not_evidenced"}][:3]
    if missing_skills:
        plan.append(
            {
                "action": f"Add visible proof for demanded missing skills: {', '.join(missing_skills)}.",
                "reason": "These skills appear in the selected market but are not proven strongly enough.",
                "source_gap": "not_claimed_or_claimed_but_not_evidenced",
                "proof_outcome": "Turns market gaps into inspectable proof.",
            }
        )
    if any(gap.get("skill") == "tests" for gap in proof_gaps):
        plan.append(
            {
                "action": "Add visible test files or test dependency proof.",
                "reason": "Tests are claimed or demanded but not visible in verified proof.",
                "source_gap": "missing_tests_or_production_proof",
                "proof_outcome": "Turns test claims into inspectable repository proof.",
            }
        )
    plan.append(
        {
            "action": "Update project READMEs with setup, proof links, dependencies, and deployment notes.",
            "reason": "Clear proof packaging helps the market understand what is real.",
            "source_gap": "proof_packaging",
            "proof_outcome": "Improves credibility without changing the core claims.",
        }
    )
    return plan


build_seven_day_plan = build_proof_repair_plan
