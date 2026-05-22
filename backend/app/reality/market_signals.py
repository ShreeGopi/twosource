from typing import Any

from app.models.api import SourceRecord, SourceType
from app.reality.taxonomy import TAXONOMY, find_skill_mentions, get_skill


def build_market_signals(sources: list[SourceRecord]) -> dict[str, Any]:
    job_descriptions = [source for source in sources if source.source_type == SourceType.job_description]
    frequency: dict[str, int] = {}
    for source in job_descriptions:
        for skill in find_skill_mentions(source.raw_text or ""):
            frequency[skill] = frequency.get(skill, 0) + 1

    job_count = len(job_descriptions)
    skill_frequency = [
        {
            "skill": skill,
            "category": get_skill(skill).category,
            "job_description_mentions": count,
            "demand_level": demand_level(count, job_count, source_texts=[source.raw_text or "" for source in job_descriptions], skill=skill),
        }
        for skill, count in sorted(frequency.items())
    ]
    repeated_demands = [item for item in skill_frequency if item["demand_level"] in {"high_demand", "moderate_demand"}]

    return {
        "job_description_count": job_count,
        "skill_frequency": skill_frequency,
        "repeated_demands": repeated_demands,
        "required_skill_candidates": repeated_demands,
        "demand_levels": skill_frequency,
    }


def demand_level(count: int, job_count: int, *, source_texts: list[str] | None = None, skill: str = "") -> str:
    if job_count <= 0:
        return "none"
    if job_count == 1:
        if source_texts and skill and strong_single_jd_repeat(source_texts[0], skill):
            return "moderate_demand"
        return "low_demand"
    if job_count == 2:
        return "high_demand" if count == 2 else "moderate_demand"

    ratio = count / job_count
    if ratio >= 0.7:
        return "high_demand"
    if ratio >= 0.4:
        return "moderate_demand"
    return "low_demand"


def strong_single_jd_repeat(text: str, skill: str) -> bool:
    taxonomy_skill = get_skill(skill, TAXONOMY)
    lowered = text.lower()
    return sum(lowered.count(alias) for alias in taxonomy_skill.aliases) >= 3
