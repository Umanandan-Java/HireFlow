import { useEffect, useState } from "react";
import { getCoverLetter, getJobAnalysis, getJobDescription, getKeywordDensity, getTailoredResume, updateCoverLetter } from "../api/jobsApi";

export default function ResumeViewer({ selectedJob, originalResumeText }) {
  const [tailored, setTailored] = useState(null);
  const [coverLetter, setCoverLetter] = useState("");
  const [draftCoverLetter, setDraftCoverLetter] = useState("");
  const [jobDescription, setJobDescription] = useState(null);
  const [jobAnalysis, setJobAnalysis] = useState(null);
  const [keywordDensity, setKeywordDensity] = useState(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!selectedJob) {
      setTailored(null);
      setCoverLetter("");
      setDraftCoverLetter("");
      setJobDescription(null);
      setJobAnalysis(null);
      setKeywordDensity(null);
      setMessage("");
      return;
    }
    setError("");
    setMessage("");
    Promise.all([
      getTailoredResume(selectedJob.id),
      getCoverLetter(selectedJob.id),
      getKeywordDensity(selectedJob.id),
      getJobDescription(selectedJob.id),
      getJobAnalysis(selectedJob.id)
    ])
      .then(([resumeRes, coverRes, keywordRes, jdRes, analysisRes]) => {
        setTailored(resumeRes);
        setCoverLetter(coverRes.cover_letter || "");
        setDraftCoverLetter(coverRes.cover_letter || "");
        setKeywordDensity(keywordRes);
        setJobDescription(jdRes);
        setJobAnalysis(analysisRes);
      })
      .catch((err) => {
        setTailored(null);
        setCoverLetter("");
        setDraftCoverLetter("");
        setKeywordDensity(null);
        setJobDescription(null);
        setJobAnalysis(null);
        setError(err?.response?.data?.detail || "Generate tailored resume for this job first.");
      });
  }, [selectedJob]);

  const handleSaveCoverLetter = async () => {
    if (!selectedJob) return;
    setSaving(true);
    setMessage("");
    try {
      const res = await updateCoverLetter(selectedJob.id, draftCoverLetter);
      setCoverLetter(res.cover_letter || draftCoverLetter);
      setDraftCoverLetter(res.cover_letter || draftCoverLetter);
      setMessage("Cover letter saved.");
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to save cover letter.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold text-slate-700">Resume Comparison + Cover Letter</h3>
      {!selectedJob && <p className="text-xs text-slate-600">Pick a job and click `View AI Output`.</p>}
      {error && <p className="text-xs text-red-600">{error}</p>}
      {message && <p className="text-xs text-emerald-700">{message}</p>}
      {selectedJob && (
        <div className="grid gap-3 md:grid-cols-2">
          <div>
            <p className="mb-1 text-xs font-semibold text-slate-700">Original Resume (snippet)</p>
            <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-700">
              {(originalResumeText || "Upload resume first.").slice(0, 1400)}
            </pre>
          </div>
          <div>
            <p className="mb-1 text-xs font-semibold text-slate-700">Tailored Output</p>
            <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-700">
              {tailored
                ? `Summary:\n${tailored.summary}\n\nSkills:\n${(tailored.skills || []).join(", ")}\n\nExperience bullets:\n${(tailored.experience || [])
                    .flatMap((item) => item.bullets || [])
                    .slice(0, 8)
                    .join("\n- ")}`
                : "No tailored output yet."}
            </pre>
          </div>
          <div>
            <p className="mb-1 text-xs font-semibold text-slate-700">Job Description</p>
            <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-700">
              {jobDescription?.description || "No job description loaded."}
            </pre>
          </div>
          <div>
            <p className="mb-1 text-xs font-semibold text-slate-700">Match Breakdown</p>
            <div className="space-y-2 rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-700">
              <p>
                Keyword density: <span className="font-semibold text-slate-900">{keywordDensity?.density ?? tailored?.keyword_density ?? 0}%</span>
              </p>
              <p>
                Matched keywords: {(keywordDensity?.matched_keywords || []).slice(0, 12).join(", ") || "-"}
              </p>
              <p>
                Missing keywords: {(keywordDensity?.missing_keywords || []).slice(0, 12).join(", ") || "-"}
              </p>
              <p>
                Must-have skills: {(jobAnalysis?.must_have_skills || []).slice(0, 10).join(", ") || "-"}
              </p>
              <p>
                Responsibilities: {(jobAnalysis?.responsibilities || []).slice(0, 4).join(" | ") || "-"}
              </p>
            </div>
          </div>
          <div className="md:col-span-2">
            <div className="mb-1 flex items-center justify-between gap-2">
              <p className="text-xs font-semibold text-slate-700">Cover Letter</p>
              <button
                className="rounded bg-emerald-600 px-3 py-1 text-xs font-semibold text-white hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-60"
                onClick={handleSaveCoverLetter}
                disabled={saving}
              >
                {saving ? "Saving..." : "Save Cover Letter"}
              </button>
            </div>
            <textarea
              className="min-h-56 w-full rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-700"
              value={draftCoverLetter}
              onChange={(e) => setDraftCoverLetter(e.target.value)}
              placeholder={coverLetter || "No cover letter generated yet."}
            />
          </div>
        </div>
      )}
    </div>
  );
}
