"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, useTransition } from "react";
import { twosourceApi } from "@/lib/api/twosourceApi";
import type { AnalysisReport, DiagnosisItem, MarketFitDiagnosis } from "@/lib/types/twosource";

type Props = {
  report: AnalysisReport;
};

export function DiagnosisReport({ report }: Props) {
  const router = useRouter();
  const [diagnosis, setDiagnosis] = useState<MarketFitDiagnosis>(report.diagnosis);
  const [error, setError] = useState("");
  const [isPending, startTransition] = useTransition();

  useEffect(() => {
    setDiagnosis(report.diagnosis);
  }, [report.diagnosis]);

  useEffect(() => {
    refreshDiagnosis();
    window.addEventListener("twosource:reality-ready", refreshDiagnosis);
    return () => window.removeEventListener("twosource:reality-ready", refreshDiagnosis);
  }, [report.analysis.id]);

  function refreshDiagnosis() {
    twosourceApi
      .diagnosis(report.analysis.id)
      .then(setDiagnosis)
      .catch(() => {
        // The report already carries the safe fallback state.
      });
  }

  function runDiagnosis() {
    setError("");
    startTransition(async () => {
      try {
        const nextDiagnosis = await twosourceApi.runDiagnosis(report.analysis.id);
        setDiagnosis(nextDiagnosis);
        router.refresh();
      } catch {
        setError("Market Fit Diagnosis failed. Reality Evaluation must run first.");
      }
    });
  }

  const isReady = diagnosis.diagnosis_status === "diagnosis_ready";

  return (
    <section className="grid gap-4">
      <div className="panel">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-rust">Market Fit Diagnosis</p>
            <h2 className="mt-2 text-2xl font-semibold">{isReady ? "Deterministic diagnosis" : `diagnosis_status: ${diagnosis.diagnosis_status}`}</h2>
            <p className="mt-2 text-sm text-stone-700">
              {isReady ? "Deterministic diagnosis - based on verified proof and selected job descriptions." : diagnosis.message}
            </p>
          </div>
          {diagnosis.diagnosis_status === "reality_evaluation_ready" ? (
            <button className="border border-ink px-4 py-2 font-semibold disabled:opacity-60" disabled={isPending} onClick={runDiagnosis} type="button">
              {isPending ? "Generating..." : "Generate Market Fit Diagnosis"}
            </button>
          ) : null}
        </div>

        {error ? <p className="mt-4 border border-rust bg-white p-3 text-sm text-rust">{error}</p> : null}

        {diagnosis.diagnosis_status === "not_started" ? <p className="mt-4 text-sm text-stone-700">Run Reality Evaluation first.</p> : null}

        {isReady ? (
          <div className="mt-5 grid gap-5">
            {diagnosis.target_role_reality_check ? (
              <>
                <div>
                  <h3 className="font-semibold">Target Role Reality Check</h3>
                  <p className="mt-2 text-sm leading-6 text-stone-700">{diagnosis.target_role_reality_check}</p>
                </div>
                <DiagnosisList title="Currently Supported Positioning" items={diagnosis.supported_positioning ?? []} />
                <DiagnosisList title="Risky or Unsupported Positioning" items={diagnosis.risky_positioning ?? []} />
                <DiagnosisList title="Market Demands Without Proof" items={diagnosis.market_demands_without_proof ?? []} />
                <DiagnosisList title="Proof Bottlenecks" items={diagnosis.proof_bottlenecks ?? []} />
                <SummaryList title="Evidence Basis" items={diagnosis.evidence_basis ?? []} />
                <details className="border border-line p-3">
                  <summary className="cursor-pointer font-semibold">Optional Proof Repairs</summary>
                  <p className="mt-2 text-sm leading-6 text-stone-700">
                    These suggestions are downstream from detected proof gaps. They are not the diagnosis itself.
                  </p>
                  <DiagnosisList title="" items={diagnosis.optional_proof_repairs ?? []} />
                </details>
              </>
            ) : (
              <>
                <div>
                  <h3 className="font-semibold">Current Market Position</h3>
                  <p className="mt-2 text-sm leading-6 text-stone-700">{diagnosis.current_market_position}</p>
                </div>
                <DiagnosisList title="Strong Zone" items={diagnosis.strong_zone ?? []} />
                <DiagnosisList title="Weak Zone" items={diagnosis.weak_zone ?? []} />
                <DiagnosisList title="Blocked Zone" items={diagnosis.blocked_zone ?? []} />
                <DiagnosisList title="Missing Proof" items={diagnosis.missing_proof ?? []} />
                <DiagnosisList title="Project Credibility Warning" items={diagnosis.project_credibility_warning ?? []} />
                <SummaryList title="Evidence Basis" items={diagnosis.evidence_basis ?? []} />
              </>
            )}
          </div>
        ) : null}
      </div>
    </section>
  );
}

function DiagnosisList({ title, items }: { title: string; items: Array<DiagnosisItem | string> }) {
  if (!items.length) {
    return null;
  }
  return (
    <div>
      {title ? <h3 className="font-semibold">{title}</h3> : null}
      <div className="mt-3 grid gap-2">
        {items.map((item, index) => (
          <div className="border border-line p-3 text-sm" key={`${title}-${index}`}>
            {typeof item === "string" ? <p>{item}</p> : <DiagnosisObject item={item} />}
          </div>
        ))}
      </div>
    </div>
  );
}

function DiagnosisObject({ item }: { item: DiagnosisItem }) {
  return (
    <div className="grid gap-1">
      {Object.entries(item).map(([key, value]) =>
        value === undefined || value === null || value === "" ? null : (
          <p className="text-stone-700" key={key}>
            <span className="font-semibold text-ink">{humanizeKey(key)}:</span> {humanizeValue(value)}
          </p>
        )
      )}
    </div>
  );
}

function SummaryList({ title, items }: { title: string; items: string[] }) {
  if (!items.length) {
    return null;
  }
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      <div className="mt-2 flex flex-wrap gap-2">
        {items.map((item) => (
          <span className="border border-line bg-paper px-3 py-1 text-sm" key={item}>
            {item}
          </span>
        ))}
      </div>
    </div>
  );
}

function humanizeKey(key: string) {
  const labels: Record<string, string> = {
    area: "Area",
    label: "Status",
    reason: "Why",
    claim: "Claim",
    proof_level: "Proof Level",
    evidence: "Evidence",
    why_it_is_supportable: "Why It Is Supportable",
    claim_or_area: "Claim / Area",
    current_proof: "Current Proof",
    risk: "Risk",
    why: "Why",
    demand_level: "Demand Level",
    candidate_proof: "Candidate Proof",
    gap: "Gap",
    bottleneck: "Bottleneck",
    why_it_matters: "Why It Matters",
    skill: "Skill",
    gap_type: "Gap Type",
    suggested_proof_to_add: "Proof to Add",
    current_candidate_proof: "Current Proof",
    market_demand: "Market Demand",
    warning_type: "Warning Type",
    strategy_type: "Strategy Type",
    proof_outcome: "Proof Outcome",
    source_gap: "Source Gap",
    action: "Action",
    recommendation: "Recommendation",
    direction: "Direction",
    summary: "Summary",
    skills: "Skills",
  };
  return labels[key] ?? key.replaceAll("_", " ");
}

function humanizeValue(value: string | number | boolean | null | undefined) {
  const text = String(value);
  const labels: Record<string, string> = {
    not_started: "Not started",
    reality_evaluation_ready: "Reality Evaluation ready",
    diagnosis_ready: "Diagnosis ready",
    failed: "Failed",
    not_present: "Not shown",
    claimed_only: "Claimed only",
    repo_evidenced_weak: "Weak repo evidence",
    repo_evidenced_medium: "Medium repo evidence",
    repo_evidenced_strong: "Strong repo evidence",
    live_supported: "Live product proof",
    high_demand: "High demand",
    moderate_demand: "Moderate demand",
    low_demand: "Low demand",
    none: "No market signal",
    not_claimed: "Not claimed",
    claimed_but_not_evidenced: "Claimed but not evidenced",
    weak_repo_evidence: "Weak repo evidence",
    missing_live_proof: "Missing live proof",
    invalid_live_url: "Invalid live URL",
    deployment_gap: "Deployment gap",
    limited_but_real: "Limited but real",
    developing: "Developing",
    strong: "Strong",
    blocked_by_missing_proof: "Blocked by missing proof",
  };
  return labels[text] ?? text;
}
