import { applyToJob, downloadResumeUrl, tailorResume } from "../api/jobsApi";

function toArraySafe(input) {
  if (Array.isArray(input)) return input;
  if (!input) return [];
  try {
    return JSON.parse(input);
  } catch {
    return [];
  }
}

export default function JobCard({ job, onRefresh, onViewOutput }) {
  const handleTailor = async () => {
    await tailorResume(job.id);
    onRefresh();
    onViewOutput?.(job);
  };

  const handleApply = async () => {
    await applyToJob(job.id);
    onRefresh();
  };

  return (
    <article className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-2 flex items-start justify-between gap-2">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">{job.title}</h3>
          <p className="text-sm text-slate-600">
            {job.company} | {job.location}
          </p>
        </div>
        <span className="rounded bg-emerald-100 px-2 py-1 text-xs font-semibold text-emerald-800">
          {job.match_score}%
        </span>
      </div>
      <p className="mb-2 line-clamp-3 text-sm text-slate-700">{job.description}</p>
      <p className="mb-3 text-xs uppercase tracking-wide text-slate-500">
        Source: {job.source}
      </p>
      <div className="mb-3">
        <p className="text-xs font-semibold text-slate-700">Matched Skills</p>
        <p className="text-xs text-emerald-700">{toArraySafe(job.matched_skills).slice(0, 6).join(", ") || "-"}</p>
        <p className="mt-1 text-xs font-semibold text-slate-700">Missing Skills</p>
        <p className="text-xs text-amber-700">{toArraySafe(job.missing_skills).slice(0, 6).join(", ") || "-"}</p>
      </div>
      <div className="flex flex-wrap gap-2">
        <button className="rounded bg-blue-600 px-3 py-1 text-sm text-white hover:bg-blue-500" onClick={handleTailor}>
          Tailor Resume
        </button>
        <button className="rounded bg-indigo-600 px-3 py-1 text-sm text-white hover:bg-indigo-500" onClick={() => onViewOutput?.(job)}>
          View AI Output
        </button>
        <a
          className="rounded bg-slate-800 px-3 py-1 text-sm text-white hover:bg-slate-700"
          href={downloadResumeUrl(job.id)}
          target="_blank"
          rel="noreferrer"
        >
          Download PDF
        </a>
        <button className="rounded bg-emerald-600 px-3 py-1 text-sm text-white hover:bg-emerald-500" onClick={handleApply}>
          Mark Applied
        </button>
      </div>
    </article>
  );
}
