import type { AnalysisReport, ProofStatus } from "@/lib/types/twosource";

type Props = {
  report: AnalysisReport;
};

type SummaryItem = {
  label: string;
  value: string;
  status?: ProofStatus;
};

const statusTone: Record<ProofStatus, string> = {
  verified: "text-moss",
  partial: "text-steel",
  unverified: "text-rust",
  failed: "text-rust"
};

export function ProofSummary({ report }: Props) {
  const candidate = buildCandidateSummary(report);
  const github = buildGithubSummary(report);
  const market = buildMarketSummary(report);

  return (
    <section className="panel">
      <h2 className="text-xl font-semibold">Proof Summary</h2>
      <div className="mt-4 grid gap-4 md:grid-cols-3">
        <SummaryGroup title="Candidate Source" items={candidate} />
        <SummaryGroup title="GitHub Proof" items={github} />
        <SummaryGroup title="Market Source" items={market} />
      </div>
    </section>
  );
}

function SummaryGroup({ title, items }: { title: string; items: SummaryItem[] }) {
  return (
    <div className="border border-line p-3">
      <h3 className="font-semibold">{title}</h3>
      <div className="mt-3 grid gap-2 text-sm text-stone-700">
        {items.map((item) => (
          <div className="flex items-center justify-between gap-3" key={item.label}>
            <span>{item.label}</span>
            <strong className={item.status ? statusTone[item.status] : "text-ink"}>{item.value}</strong>
          </div>
        ))}
      </div>
    </div>
  );
}

function buildCandidateSummary(report: AnalysisReport): SummaryItem[] {
  const resume = report.sources.find((source) => source.source_type === "resume");
  const linkedin = report.proof_checks.find((check) => check.check_type === "linkedin_url_valid");
  const githubProfile = report.proof_checks.find((check) => check.check_type === "github_profile_url_valid");

  return [
    {
      label: "Resume",
      value: resume?.verification_status === "verified" ? "provided" : "missing",
      status: resume?.verification_status ?? "unverified"
    },
    {
      label: "LinkedIn URL",
      value: statusLabel(linkedin?.status),
      status: linkedin?.status ?? "unverified"
    },
    {
      label: "GitHub profile",
      value: statusLabel(githubProfile?.status),
      status: githubProfile?.status ?? "unverified"
    }
  ];
}

function buildGithubSummary(report: AnalysisReport): SummaryItem[] {
  const repos = report.github_proof_summaries ?? [];
  const discoveredCheck = report.proof_checks.find((check) => check.check_type === "github_profile_repos_discovered");
  const discoveredCount = Number(discoveredCheck?.result.repo_count ?? repos.length);
  const verifiedRepos = repos.filter((repo) => repo.proof_status === "verified" || repo.proof_status === "partial").length;
  const liveVerified = repos.filter((repo) => repo.live_url_status === "verified").length;
  const invalidLive = repos.filter((repo) => repo.live_url_status === "failed").length;
  const missingLive = repos.filter((repo) => !repo.live_url_status || repo.live_url_status === "unverified" || repo.live_url_status === "partial").length;

  return [
    { label: "Repos discovered", value: String(discoveredCount) },
    { label: "Repos verified", value: String(verifiedRepos) },
    { label: "With live product proof", value: String(liveVerified) },
    { label: "Missing live proof", value: String(missingLive) },
    { label: "Invalid or localhost live URL", value: String(invalidLive), status: invalidLive > 0 ? "failed" : "verified" }
  ];
}

function buildMarketSummary(report: AnalysisReport): SummaryItem[] {
  const jobDescriptions = report.sources.filter((source) => source.source_type === "job_description");

  return [
    {
      label: "Job descriptions",
      value: String(jobDescriptions.length),
      status: jobDescriptions.length > 0 ? "verified" : "unverified"
    }
  ];
}

function statusLabel(status?: ProofStatus): string {
  if (status === "verified") {
    return "valid";
  }
  if (status === "failed") {
    return "invalid";
  }
  if (status === "partial") {
    return "partial";
  }
  return "missing";
}
