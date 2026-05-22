"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { JobDescriptionInput } from "@/components/twosource/JobDescriptionInput";
import { ResumeInput } from "@/components/twosource/ResumeInput";
import { TargetRoleSelect } from "@/components/twosource/TargetRoleSelect";
import { twosourceApi } from "@/lib/api/twosourceApi";
import type { ProjectInput } from "@/lib/types/twosource";

const emptyProject: ProjectInput = {
  project_name: "",
  live_url: "",
  repo_url_override: "",
  reason: ""
};

export default function AnalyzePage() {
  const router = useRouter();
  const [targetRole, setTargetRole] = useState("");
  const [resumeText, setResumeText] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [linkedinText, setLinkedinText] = useState("");
  const [githubProfileUrl, setGithubProfileUrl] = useState("");
  const [extraProjects, setExtraProjects] = useState<ProjectInput[]>([]);
  const [jobDescriptions, setJobDescriptions] = useState([""]);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError("");

    try {
      const analysis = await twosourceApi.createAnalysis({ target_role: targetRole });
      await twosourceApi.saveSources(analysis.id, {
        target_role: targetRole,
        resume_text: resumeText,
        linkedin_url: linkedinUrl,
        linkedin_text: linkedinText,
        github_profile_url: githubProfileUrl,
        extra_projects: extraProjects,
        job_descriptions: jobDescriptions
      });
      await twosourceApi.verify(analysis.id);
      router.push(`/report/${analysis.id}`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Submission failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto grid max-w-5xl gap-8 px-6 py-8">
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-rust">Source Intake</p>
        <h1 className="mt-2 text-4xl font-semibold">Submit proof before diagnosis.</h1>
      </header>

      <form className="grid gap-6" onSubmit={submit}>
        <section className="panel grid gap-4">
          <h2 className="text-lg font-semibold">Candidate Source</h2>
          <p className="text-sm leading-6 text-stone-700">
            TWOSOURCE audits claims against proof. Add the sources that describe you, then the system verifies what it can.
          </p>
          <TargetRoleSelect value={targetRole} onChange={setTargetRole} />
          <ResumeInput value={resumeText} onChange={setResumeText} />
          <label className="grid gap-2">
            <span className="label">LinkedIn URL</span>
            <input className="field" value={linkedinUrl} onChange={(event) => setLinkedinUrl(event.target.value)} />
          </label>
          <label className="grid gap-2">
            <span className="label">Pasted LinkedIn text optional</span>
            <textarea className="field min-h-28" value={linkedinText} onChange={(event) => setLinkedinText(event.target.value)} />
          </label>
          <label className="grid gap-2">
            <span className="label">GitHub profile URL</span>
            <input className="field" value={githubProfileUrl} onChange={(event) => setGithubProfileUrl(event.target.value)} />
            <span className="text-xs leading-5 text-stone-600">
              TWOSOURCE will try to discover your public repos from GitHub. Add extra project proof only if something is private, under an organization, or not visible on this profile.
            </span>
          </label>
        </section>

        <section className="panel">
          <JobDescriptionInput values={jobDescriptions} onChange={setJobDescriptions} />
        </section>

        <details className="panel grid gap-4">
          <summary className="cursor-pointer text-lg font-semibold">Extra Proof, only if missing</summary>
          <div className="mt-4 grid gap-4">
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm leading-6 text-stone-700">
              Use this only for proof that GitHub profile discovery may miss.
            </p>
            <button type="button" className="border border-ink px-3 py-2 text-sm font-semibold" onClick={() => setExtraProjects([...extraProjects, { ...emptyProject }])}>
              Add extra proof
            </button>
          </div>
          {extraProjects.length === 0 ? (
            <p className="border border-line bg-paper p-3 text-sm text-stone-700">
              No extra proof added. TWOSOURCE will start from your resume, LinkedIn URL/text, GitHub profile, and job descriptions.
            </p>
          ) : null}
          {extraProjects.map((project, index) => (
            <div className="grid gap-3 border border-line p-3" key={index}>
              <input
                className="field"
                placeholder="Project name"
                value={project.project_name}
                onChange={(event) => {
                  const next = [...extraProjects];
                  next[index] = { ...project, project_name: event.target.value };
                  setExtraProjects(next);
                }}
              />
              <input
                className="field"
                placeholder="Live project URL"
                value={project.live_url}
                onChange={(event) => {
                  const next = [...extraProjects];
                  next[index] = { ...project, live_url: event.target.value };
                  setExtraProjects(next);
                }}
              />
              <input
                className="field"
                placeholder="Specific repo URL if different from GitHub profile repos"
                value={project.repo_url_override ?? ""}
                onChange={(event) => {
                  const next = [...extraProjects];
                  next[index] = { ...project, repo_url_override: event.target.value };
                  setExtraProjects(next);
                }}
              />
              <select
                className="field"
                value={project.reason ?? ""}
                onChange={(event) => {
                  const next = [...extraProjects];
                  next[index] = { ...project, reason: event.target.value };
                  setExtraProjects(next);
                }}
              >
                <option value="">Reason for extra proof</option>
                <option value="private repo">private repo</option>
                <option value="organization repo">organization repo</option>
                <option value="different GitHub account">different GitHub account</option>
                <option value="not on GitHub">not on GitHub</option>
                <option value="live URL missing from GitHub">live URL missing from GitHub</option>
              </select>
              <button type="button" className="w-fit text-sm font-semibold text-rust" onClick={() => setExtraProjects(extraProjects.filter((_, itemIndex) => itemIndex !== index))}>
                Remove extra proof
              </button>
            </div>
          ))}
          </div>
        </details>

        {error ? <p className="border border-rust bg-white p-3 text-sm text-rust">{error}</p> : null}
        <button className="bg-ink px-5 py-3 font-semibold text-white disabled:opacity-60" disabled={submitting} type="submit">
          {submitting ? "Verifying proof..." : "Run Day 0 verification"}
        </button>
      </form>
    </main>
  );
}
