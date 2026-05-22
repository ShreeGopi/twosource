"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState, useTransition } from "react";
import { twosourceApi } from "@/lib/api/twosourceApi";
import type { AnalysisReport, RealityProfile } from "@/lib/types/twosource";

const AUDIT_STAGES = [
  {
    title: "Reading submitted sources",
    detail: "Resume, LinkedIn text, GitHub profile, and job descriptions are loaded from saved proof.",
  },
  {
    title: "Inspecting GitHub repositories",
    detail: "Verified public repos are checked through GitHub for safe files and paths.",
  },
  {
    title: "Checking repo content evidence",
    detail: "Dependencies, config files, README evidence, and repo paths are converted into proof strength.",
  },
  {
    title: "Comparing proof with market demand",
    detail: "Claimed skills, repo evidence, and repeated job-description demands are compared deterministically.",
  },
  {
    title: "Building proof gaps",
    detail: "TWOSOURCE separates supported skills, weak proof, claimed-only skills, and missing market proof.",
  },
  {
    title: "Saving Reality Evaluation",
    detail: "The candidate reality profile, market profile, and signal matrix are persisted for diagnosis.",
  },
];

type Props = {
  analysisId: string;
  report: AnalysisReport;
};

export function RealityEvaluation({ analysisId, report }: Props) {
  const router = useRouter();
  const [profile, setProfile] = useState<RealityProfile | null>(null);
  const [error, setError] = useState("");
  const [stageIndex, setStageIndex] = useState(0);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [isPending, startTransition] = useTransition();
  const isReady = report.analysis.diagnosis_status !== "not_started";
  const auditContext = useMemo(() => buildAuditContext(report), [report]);

  useEffect(() => {
    if (!isPending) {
      setStageIndex(0);
      setElapsedSeconds(0);
      return;
    }

    const startedAt = Date.now();
    const timer = window.setInterval(() => {
      const nextElapsed = Math.max(1, Math.floor((Date.now() - startedAt) / 1000));
      setElapsedSeconds(nextElapsed);
      setStageIndex(Math.min(AUDIT_STAGES.length - 1, Math.floor(nextElapsed / 4)));
    }, 500);

    return () => window.clearInterval(timer);
  }, [isPending]);

  useEffect(() => {
    if (!isReady) {
      return;
    }
    twosourceApi
      .reality(analysisId)
      .then(setProfile)
      .catch(() => setError("Reality Evaluation is marked ready, but the saved profile could not be loaded."));
  }, [analysisId, isReady]);

  function runReality() {
    setError("");
    startTransition(async () => {
      try {
        const nextProfile = await twosourceApi.runReality(analysisId);
        setProfile(nextProfile);
        window.dispatchEvent(new Event("twosource:reality-ready"));
        router.refresh();
      } catch {
        setError("Reality Evaluation failed. Check the internal dashboard and backend logs.");
      }
    });
  }

  return (
    <section className="panel">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-rust">Reality Evaluation</p>
          <h2 className="mt-2 text-2xl font-semibold">Deterministic signal layer</h2>
          <p className="mt-2 text-sm leading-6 text-stone-700">Deterministic signal layer - not final diagnosis.</p>
        </div>
        {!profile ? (
          <button
            className="min-w-48 border border-ink px-4 py-2 font-semibold disabled:cursor-wait disabled:border-line disabled:text-stone-600"
            disabled={isPending}
            onClick={runReality}
            type="button"
          >
            {isPending ? AUDIT_STAGES[stageIndex].title : "Run Reality Evaluation"}
          </button>
        ) : null}
      </div>

      {error ? <p className="mt-4 border border-rust bg-white p-3 text-sm text-rust">{error}</p> : null}

      {isPending ? <RealityAuditLoader context={auditContext} elapsedSeconds={elapsedSeconds} stageIndex={stageIndex} /> : null}

      {!profile ? (
        !isPending ? (
          <p className="mt-4 text-sm leading-6 text-stone-700">
            Reality Evaluation has not run yet. It will structure claimed skills, repo evidence, market demand, proof gaps,
            and project credibility without generating final role advice.
          </p>
        ) : null
      ) : (
        <div className="mt-5 grid gap-5">
          <SummaryList title="Claimed skills" items={profile.candidate_reality_profile.claimed_skills.map((item) => item.skill)} empty="No claimed-only skills found." />
          <SummaryList title="Repo-evidenced skills" items={profile.candidate_reality_profile.repo_evidenced_skills.map((item) => item.skill)} empty="No repo-evidenced skills found." />
          <SummaryList title="Repeated market demands" items={profile.market_reality_profile.repeated_demands.map((item) => `${item.skill} (${item.demand_level})`)} empty="No repeated market demands found." />
          <SummaryList title="Missing proof" items={profile.candidate_reality_profile.missing_proof} empty="No missing proof detected yet." />

          <div>
            <h3 className="font-semibold">Repo Content Evidence</h3>
            <div className="mt-3 grid gap-2">
              {profile.candidate_reality_profile.repo_content_evidence.length ? (
                profile.candidate_reality_profile.repo_content_evidence.map((repo) => (
                  <div className="border border-line p-3 text-sm" key={repo.repo_name || repo.repo_url || "repo"}>
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <strong>{repo.repo_name || "Unknown repo"}</strong>
                      {repo.warnings.length ? <span className="text-rust">{repo.warnings.join(", ")}</span> : null}
                    </div>
                    <p className="mt-2 text-stone-700">
                      Files checked: {repo.files_checked.length ? repo.files_checked.join(", ") : "none"}.
                    </p>
                    <p className="mt-1 text-stone-700">
                      Paths found: {repo.paths_checked.length ? repo.paths_checked.join(", ") : "none"}.
                    </p>
                    <p className="mt-1 text-stone-700">
                      Capabilities: {repo.detected_capabilities.length ? repo.detected_capabilities.join(", ") : "none detected"}.
                    </p>
                    {repo.detected_skills.length ? (
                      <div className="mt-3 grid gap-2">
                        {summarizeRepoSkills(repo.detected_skills).map((skill) => (
                          <div className="border border-line bg-white px-3 py-2" key={`${repo.repo_name}-${skill.skill}`}>
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <strong>{skill.skill}</strong>
                              <span className={confidenceClassName(skill.confidence)}>{skill.confidence} evidence</span>
                            </div>
                            <p className="mt-1 text-stone-700">{skill.summary}</p>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="mt-2 text-stone-700">No repo-content skills detected.</p>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-sm text-stone-700">Repo content evidence has not been collected yet.</p>
              )}
            </div>
          </div>

          <div>
            <h3 className="font-semibold">Project credibility summary</h3>
            <div className="mt-3 grid gap-2">
              {profile.candidate_reality_profile.project_credibility.map((project) => (
                <div className="border border-line p-3 text-sm" key={project.repo_name}>
                  <strong>{project.repo_name}</strong>
                  <p className="mt-1 text-stone-700">{project.credibility_level}: {project.explanation}</p>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="font-semibold">Signal matrix preview</h3>
            <p className="mt-2 text-sm leading-6 text-stone-700">
              Signal Matrix compares what the candidate claims, what the repos prove, and what the selected market
              demands. This is still deterministic signal analysis, not final diagnosis.
            </p>
            <div className="mt-3 grid gap-2">
              {profile.signal_matrix
                .filter((row) => row.signal_state !== "irrelevant_or_absent")
                .sort(compareSignalRows)
                .slice(0, 8)
                .map((row) => (
                  <div className="border border-line p-3 text-sm" key={row.skill}>
                    <strong>{row.skill}</strong>
                    <div className="mt-2 grid gap-2 md:grid-cols-3">
                      <MatrixField label="Candidate proof" value={candidateStatusLabel(row.candidate_status)} />
                      <MatrixField label="Market demand" value={marketDemandLabel(row.market_demand)} />
                      <MatrixField label="Interpretation" value={signalStateLabel(row.signal_state)} />
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

function MatrixField({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs uppercase tracking-wide text-stone-600">{label}</p>
      <p className="mt-1 font-semibold text-ink">{value}</p>
    </div>
  );
}

function candidateStatusLabel(status: string) {
  const labels: Record<string, string> = {
    not_present: "Not shown",
    claimed_only: "Claimed only",
    repo_evidenced_weak: "Weak repo evidence",
    repo_evidenced_medium: "Medium repo evidence",
    repo_evidenced_strong: "Strong repo evidence",
    live_supported: "Live product proof"
  };
  return labels[status] ?? status;
}

function marketDemandLabel(demand: string) {
  const labels: Record<string, string> = {
    none: "No market signal",
    low_demand: "Low demand",
    moderate_demand: "Moderate demand",
    high_demand: "High demand"
  };
  return labels[demand] ?? demand;
}

function signalStateLabel(state: string) {
  const labels: Record<string, string> = {
    irrelevant_or_absent: "No relevant signal",
    claimed_no_market_signal: "Claimed skill, low/no signal in selected market",
    market_demand_not_claimed: "Market wants this, but candidate does not show it",
    market_demand_claimed_but_not_evidenced: "Market wants this, but proof is missing",
    weak_evidence_for_market_demand: "Weak proof for market demand",
    medium_evidence_for_market_demand: "Some proof for market demand",
    strong_evidence_for_market_demand: "Strong proof for market demand",
    live_supported_market_skill: "Live product proof supports market demand"
  };
  return labels[state] ?? state;
}

const demandRank: Record<string, number> = {
  high_demand: 4,
  moderate_demand: 3,
  low_demand: 2,
  none: 1
};

const signalRiskRank: Record<string, number> = {
  market_demand_claimed_but_not_evidenced: 5,
  market_demand_not_claimed: 5,
  weak_evidence_for_market_demand: 4,
  medium_evidence_for_market_demand: 3,
  strong_evidence_for_market_demand: 2,
  live_supported_market_skill: 1,
  claimed_no_market_signal: 0,
  irrelevant_or_absent: 0
};

function compareSignalRows(left: RealityProfile["signal_matrix"][number], right: RealityProfile["signal_matrix"][number]) {
  const demandDifference = (demandRank[right.market_demand] ?? 0) - (demandRank[left.market_demand] ?? 0);
  if (demandDifference !== 0) {
    return demandDifference;
  }

  const riskDifference = (signalRiskRank[right.signal_state] ?? 0) - (signalRiskRank[left.signal_state] ?? 0);
  if (riskDifference !== 0) {
    return riskDifference;
  }

  return left.skill.localeCompare(right.skill);
}

type RepoSkillSummary = {
  skill: string;
  confidence: "strong" | "medium" | "weak";
  summary: string;
};

const confidenceRank: Record<RepoSkillSummary["confidence"], number> = {
  strong: 3,
  medium: 2,
  weak: 1
};

function summarizeRepoSkills(skills: RealityProfile["candidate_reality_profile"]["repo_content_evidence"][number]["detected_skills"]): RepoSkillSummary[] {
  const bySkill = new Map<string, RepoSkillSummary>();

  for (const skill of skills) {
    const existing = bySkill.get(skill.skill);
    if (existing && confidenceRank[existing.confidence] >= confidenceRank[skill.confidence]) {
      continue;
    }

    bySkill.set(skill.skill, {
      skill: skill.skill,
      confidence: skill.confidence,
      summary: evidenceSummary(skill.evidence_type, skill.evidence_source)
    });
  }

  return Array.from(bySkill.values()).sort((left, right) => {
    const confidenceDifference = confidenceRank[right.confidence] - confidenceRank[left.confidence];
    return confidenceDifference || left.skill.localeCompare(right.skill);
  });
}

function evidenceSummary(evidenceType: string, source: string) {
  if (evidenceType === "dependency_evidence") {
    return `Found in dependency file: ${source}.`;
  }
  if (evidenceType === "config_evidence") {
    return `Found through config file: ${source}.`;
  }
  if (evidenceType === "path_evidence") {
    return `Found through repo path: ${source}/.`;
  }
  if (evidenceType === "readme_evidence") {
    return `README mention only. Useful signal, but weaker than dependency or config proof.`;
  }
  return "Found in GitHub repo metadata.";
}

function confidenceClassName(confidence: RepoSkillSummary["confidence"]) {
  if (confidence === "strong") {
    return "text-ink";
  }
  if (confidence === "medium") {
    return "text-steel";
  }
  return "text-rust";
}

function RealityAuditLoader({
  context,
  elapsedSeconds,
  stageIndex
}: {
  context: AuditContext;
  elapsedSeconds: number;
  stageIndex: number;
}) {
  const activeStage = AUDIT_STAGES[stageIndex];
  const progress = Math.min(94, Math.max(8, ((stageIndex + 0.65) / AUDIT_STAGES.length) * 100));

  return (
    <div className="mt-5 border border-line bg-paper px-4 py-3" role="status" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <span className="relative flex h-3 w-3 shrink-0">
            <span className="absolute inline-flex h-full w-full animate-ping border border-rust opacity-40" />
            <span className="relative inline-flex h-3 w-3 border border-rust bg-white" />
          </span>
          <div className="min-w-0">
            <p className="text-sm font-semibold text-ink">Auditing proof</p>
            <p className="mt-0.5 text-sm text-stone-700">
              <span className="font-semibold text-rust">{activeStage.title}</span>
              <span className="hidden sm:inline"> - {activeStage.detail}</span>
            </p>
          </div>
        </div>
        <p className="shrink-0 text-xs uppercase tracking-wide text-stone-600">{elapsedSeconds || 1}s elapsed</p>
      </div>

      <div className="mt-3 grid gap-2 text-xs sm:grid-cols-3">
        <AuditFact label="Repos" value={String(context.repoCount)} />
        <AuditFact label="Job descriptions" value={String(context.jobDescriptionCount)} />
        <AuditFact label="Live URLs" value={`${context.liveVerified} verified / ${context.liveRejected} invalid`} />
      </div>

      <div className="mt-3 h-1.5 overflow-hidden border border-line bg-white">
        <div className="h-full bg-rust transition-all duration-700 ease-out" style={{ width: `${progress}%` }} />
      </div>

      <ol className="mt-3 grid grid-cols-6 gap-1">
        {AUDIT_STAGES.map((stage, index) => {
          const status = index < stageIndex ? "done" : index === stageIndex ? "active" : "pending";
          return (
            <li className="min-w-0" key={stage.title}>
              <div className={auditPillClassName(status)}>
                <span className="hidden truncate md:inline">{stage.title}</span>
                <span className="md:hidden">{index + 1}</span>
              </div>
            </li>
          );
        })}
      </ol>

      <p className="mt-3 text-xs uppercase tracking-wide text-stone-600">
        Deterministic checks only. No AI diagnosis. Exact completion appears when the backend returns.
      </p>
    </div>
  );
}

function AuditFact({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-2 border border-line bg-white px-2.5 py-1.5">
      <p className="text-xs uppercase tracking-wide text-stone-600">{label}</p>
      <p className="font-semibold text-ink">{value}</p>
    </div>
  );
}

function auditPillClassName(status: "done" | "active" | "pending") {
  if (status === "done") {
    return "h-7 truncate border border-steel bg-steel px-2 py-1 text-center text-xs font-semibold text-white";
  }
  if (status === "active") {
    return "h-7 truncate border border-rust bg-white px-2 py-1 text-center text-xs font-semibold text-rust";
  }
  return "h-7 truncate border border-line bg-white px-2 py-1 text-center text-xs text-stone-500";
}

type AuditContext = {
  repoCount: number;
  jobDescriptionCount: number;
  liveVerified: number;
  liveRejected: number;
};

function buildAuditContext(report: AnalysisReport): AuditContext {
  const repos = report.github_proof_summaries ?? [];
  const jobDescriptionCount = report.sources.filter((source) => source.source_type === "job_description").length;
  return {
    repoCount: repos.length,
    jobDescriptionCount,
    liveVerified: repos.filter((repo) => repo.live_url_status === "verified").length,
    liveRejected: repos.filter((repo) => repo.live_url_status === "failed").length
  };
}

function SummaryList({ title, items, empty }: { title: string; items: string[]; empty: string }) {
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      {items.length ? (
        <div className="mt-2 flex flex-wrap gap-2">
          {items.map((item) => (
            <span className="border border-line bg-paper px-3 py-1 text-sm" key={item}>
              {item}
            </span>
          ))}
        </div>
      ) : (
        <p className="mt-2 text-sm text-stone-700">{empty}</p>
      )}
    </div>
  );
}
