import type { AnalysisReport, GithubProofSummary as GithubProofSummaryType, ProofStatus } from "@/lib/types/twosource";

type Props = {
  report: AnalysisReport;
};

const statusTone: Record<ProofStatus, string> = {
  verified: "text-moss",
  partial: "text-steel",
  unverified: "text-rust",
  failed: "text-rust"
};

type ProofCopy = {
  repositoryProof: "verified" | "unverified";
  liveProof: "verified" | "missing" | "invalid" | "localhost rejected";
  overall: string;
};

export function GithubProofSummary({ report }: Props) {
  const repos = report.github_proof_summaries ?? [];

  if (repos.length === 0) {
    return (
      <section className="panel">
        <h2 className="text-xl font-semibold">Discovered GitHub Proof</h2>
        <p className="mt-2 text-sm leading-6 text-stone-700">
          No public repositories were discovered yet. Check the GitHub profile URL or token if this looks wrong.
        </p>
      </section>
    );
  }

  return (
    <section className="panel">
      <h2 className="text-xl font-semibold">Discovered GitHub Proof</h2>
      <p className="mt-2 text-sm leading-6 text-stone-700">
        Repo proof means the project exists in GitHub. Live proof means the project is deployed and accessible. A repo
        without a working live URL is still evidence, but not full product proof.
      </p>
      <div className="mt-4 grid gap-3">
        {repos.map((repo) => {
          const proof = getProofCopy(repo);
          return (
            <div className="grid gap-3 border border-line p-3 text-sm" key={repo.repo_url}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <a className="font-semibold text-steel underline" href={repo.repo_url} rel="noreferrer" target="_blank">
                  {repo.repo_name}
                </a>
                <span className={statusTone[repo.proof_status]}>{proof.overall}</span>
              </div>
              {repo.description ? <p className="leading-6 text-stone-700">{repo.description}</p> : null}
              <div className="grid gap-2 text-stone-700 md:grid-cols-2">
                <span>Repository proof: {proof.repositoryProof}</span>
                <span>Live product proof: {proof.liveProof}</span>
                <span>Language: {repo.language ?? "unknown"}</span>
                <span>Updated: {repo.updated_at ?? "unknown"}</span>
                <span>Homepage: {formatHomepage(repo.homepage)}</span>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function getProofCopy(repo: GithubProofSummaryType): ProofCopy {
  if (repo.proof_status === "unverified" || repo.proof_status === "failed") {
    return {
      repositoryProof: "unverified",
      liveProof: getLiveProofState(repo),
      overall: "Repository proof could not be verified."
    };
  }

  if (repo.live_url_status === "verified") {
    return {
      repositoryProof: "verified",
      liveProof: "verified",
      overall: "Repository and live product are both verified."
    };
  }

  if (isLocalhostHomepage(repo.homepage)) {
    return {
      repositoryProof: "verified",
      liveProof: "localhost rejected",
      overall: "Repository verified. Live URL points to localhost, so it does not count as production proof."
    };
  }

  if (repo.live_url_status === "failed") {
    return {
      repositoryProof: "verified",
      liveProof: "invalid",
      overall: "Repository verified. Live URL is invalid or unreachable."
    };
  }

  return {
    repositoryProof: "verified",
    liveProof: "missing",
    overall: "Repository verified. Live product proof is missing."
  };
}

function getLiveProofState(repo: GithubProofSummaryType): ProofCopy["liveProof"] {
  if (repo.live_url_status === "verified") {
    return "verified";
  }
  if (isLocalhostHomepage(repo.homepage)) {
    return "localhost rejected";
  }
  if (repo.live_url_status === "failed") {
    return "invalid";
  }
  return "missing";
}

function isLocalhostHomepage(homepage?: string | null): boolean {
  const value = (homepage ?? "").toLowerCase();
  return value.includes("localhost") || value.includes("127.0.0.1") || value.includes("0.0.0.0");
}

function formatHomepage(homepage?: string | null): string {
  const value = homepage?.trim();
  return value ? value : "missing";
}
