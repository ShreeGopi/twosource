from dataclasses import dataclass
import re


@dataclass(frozen=True)
class TaxonomySkill:
    canonical_name: str
    aliases: tuple[str, ...]
    category: str
    weight: int


TAXONOMY: tuple[TaxonomySkill, ...] = (
    TaxonomySkill("React", ("react", "react.js", "reactjs"), "Frontend", 3),
    TaxonomySkill("Next.js", ("next.js", "nextjs", "next"), "Frontend", 3),
    TaxonomySkill("TypeScript", ("typescript", "ts"), "Frontend", 3),
    TaxonomySkill("JavaScript", ("javascript", "js"), "Frontend", 2),
    TaxonomySkill("Tailwind", ("tailwind", "tailwind css"), "Frontend", 2),
    TaxonomySkill("HTML", ("html",), "Frontend", 1),
    TaxonomySkill("CSS", ("css",), "Frontend", 1),
    TaxonomySkill("Node.js", ("node.js", "nodejs", "node"), "Backend", 3),
    TaxonomySkill("Python", ("python",), "Backend", 3),
    TaxonomySkill("FastAPI", ("fastapi",), "Backend", 3),
    TaxonomySkill("Express", ("express", "express.js"), "Backend", 2),
    TaxonomySkill("REST API", ("rest api", "restful api", "api routes"), "Backend", 3),
    TaxonomySkill("PostgreSQL", ("postgresql", "postgres"), "Backend", 3),
    TaxonomySkill("Supabase", ("supabase",), "Backend", 3),
    TaxonomySkill("OpenAI", ("openai",), "AI/Data", 3),
    TaxonomySkill("LLM", ("llm", "large language model"), "AI/Data", 3),
    TaxonomySkill("RAG", ("rag", "retrieval augmented generation"), "AI/Data", 3),
    TaxonomySkill("embeddings", ("embeddings", "embedding"), "AI/Data", 2),
    TaxonomySkill("vector database", ("vector database", "pgvector", "vector db"), "AI/Data", 3),
    TaxonomySkill("deployment", ("deployment", "deployed", "production"), "Production", 3),
    TaxonomySkill("auth", ("auth", "authentication", "authorization"), "Production", 3),
    TaxonomySkill("database", ("database", "db"), "Production", 2),
    TaxonomySkill("tests", ("tests", "testing", "unit tests"), "Production", 2),
    TaxonomySkill("monitoring", ("monitoring", "logs", "observability"), "Production", 2),
    TaxonomySkill("security", ("security", "rls", "row level security"), "Production", 2),
)


def find_skill_mentions(text: str, taxonomy: tuple[TaxonomySkill, ...] = TAXONOMY) -> set[str]:
    found: set[str] = set()
    normalized = text.lower()
    for skill in taxonomy:
        if any(alias_matches(normalized, alias) for alias in skill.aliases):
            found.add(skill.canonical_name)
    return found


def get_skill(skill_name: str, taxonomy: tuple[TaxonomySkill, ...] = TAXONOMY) -> TaxonomySkill:
    for skill in taxonomy:
        if skill.canonical_name == skill_name:
            return skill
    raise KeyError(skill_name)


def alias_matches(text: str, alias: str) -> bool:
    escaped = re.escape(alias.lower())
    return re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", text) is not None
