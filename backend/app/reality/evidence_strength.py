EVIDENCE_TYPE_TO_STATUS = {
    "readme_evidence": "repo_evidenced_weak",
    "metadata_evidence": "repo_evidenced_medium",
    "path_evidence": "repo_evidenced_medium",
    "dependency_evidence": "repo_evidenced_strong",
    "config_evidence": "repo_evidenced_strong",
}

STATUS_ORDER = {
    "not_present": 0,
    "claimed_only": 1,
    "repo_evidenced_weak": 2,
    "repo_evidenced_medium": 3,
    "repo_evidenced_strong": 4,
    "live_supported": 5,
}


def strength_from_evidence_type(evidence_type: str | None) -> str:
    return EVIDENCE_TYPE_TO_STATUS.get(str(evidence_type or ""), "repo_evidenced_weak")


def strongest_candidate_status(statuses: list[str] | set[str]) -> str:
    if not statuses:
        return "not_present"
    return max(statuses, key=lambda status: STATUS_ORDER.get(status, 0))


def stronger_status(left: str, right: str) -> str:
    return strongest_candidate_status([left, right])
