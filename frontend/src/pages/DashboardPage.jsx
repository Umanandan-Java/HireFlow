import { useEffect, useMemo, useState } from "react";
import JobCard from "../components/JobCard";
import ResumeViewer from "../components/ResumeViewer";
import { getProfile } from "../api/profileApi";
import {
  fetchJobs,
  fetchSourceConfigs,
  fetchSources,
  parseJobUrl,
  searchJobs,
  updateSourceConfig
} from "../api/jobsApi";

export default function DashboardPage() {
  const [jobs, setJobs] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [manualUrl, setManualUrl] = useState("");
  const [selectedJob, setSelectedJob] = useState(null);
  const [profile, setProfile] = useState(null);
  const [sources, setSources] = useState([]);
  const [filters, setFilters] = useState({
    minScore: 0,
    source: "",
    location: "",
    jobType: ""
  });

  const loadJobs = async () => {
    setLoading(true);
    try {
      const data = await fetchJobs();
      setJobs(data);
    } finally {
      setLoading(false);
    }
  };

  const loadConfigs = async () => {
    const data = await fetchSourceConfigs();
    setSources(data);
  };

  useEffect(() => {
    loadJobs();
    loadConfigs();
    getProfile().then(setProfile).catch(() => setProfile(null));
  }, []);

  const handleCollect = async () => {
    setLoading(true);
    try {
      await fetchSources();
      await loadJobs();
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async () => {
    if (!search.trim()) {
      await loadJobs();
      return;
    }
    const results = await searchJobs(search);
    setJobs(results);
  };

  const handleParseUrl = async () => {
    if (!manualUrl.trim()) return;
    await parseJobUrl(manualUrl.trim());
    setManualUrl("");
    await loadJobs();
  };

  const handleSourceSave = async (sourceName, patch) => {
    await updateSourceConfig(sourceName, patch);
    await loadConfigs();
  };

  const filteredJobs = useMemo(() => {
    return jobs.filter((job) => {
      if (Number(job.match_score) < Number(filters.minScore)) return false;
      if (filters.source && job.source !== filters.source) return false;
      if (filters.location && !String(job.location || "").toLowerCase().includes(filters.location.toLowerCase())) return false;
      if (filters.jobType && !String(job.job_type || "").toLowerCase().includes(filters.jobType.toLowerCase())) return false;
      return true;
    });
  }, [jobs, filters]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        <button className="rounded bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700" onClick={handleCollect}>
          Fetch Jobs
        </button>
        <input
          className="min-w-64 rounded border border-slate-300 px-3 py-2 text-sm"
          placeholder="Search title/company/keyword"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button className="rounded bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500" onClick={handleSearch}>
          Search
        </button>
      </div>

      <section className="grid gap-2 rounded border border-slate-200 bg-white p-3 md:grid-cols-4">
        <input
          className="rounded border border-slate-300 px-2 py-1 text-sm"
          type="number"
          min={0}
          max={100}
          value={filters.minScore}
          onChange={(e) => setFilters((f) => ({ ...f, minScore: e.target.value }))}
          placeholder="Min score"
        />
        <input
          className="rounded border border-slate-300 px-2 py-1 text-sm"
          value={filters.source}
          onChange={(e) => setFilters((f) => ({ ...f, source: e.target.value }))}
          placeholder="Source"
        />
        <input
          className="rounded border border-slate-300 px-2 py-1 text-sm"
          value={filters.location}
          onChange={(e) => setFilters((f) => ({ ...f, location: e.target.value }))}
          placeholder="Location"
        />
        <input
          className="rounded border border-slate-300 px-2 py-1 text-sm"
          value={filters.jobType}
          onChange={(e) => setFilters((f) => ({ ...f, jobType: e.target.value }))}
          placeholder="Job Type"
        />
      </section>

      <section className="rounded border border-slate-200 bg-white p-3">
        <p className="mb-2 text-sm font-semibold text-slate-800">Manual Job URL Parser</p>
        <div className="flex flex-wrap gap-2">
          <input
            className="min-w-72 flex-1 rounded border border-slate-300 px-3 py-2 text-sm"
            placeholder="Paste job URL"
            value={manualUrl}
            onChange={(e) => setManualUrl(e.target.value)}
          />
          <button className="rounded bg-indigo-600 px-3 py-2 text-sm text-white hover:bg-indigo-500" onClick={handleParseUrl}>
            Parse URL
          </button>
        </div>
      </section>

      <section className="rounded border border-slate-200 bg-white p-3">
        <p className="mb-2 text-sm font-semibold text-slate-800">Source Config</p>
        <div className="space-y-2">
          {sources.map((s) => (
            <SourceConfigRow key={s.source_name} config={s} onSave={handleSourceSave} />
          ))}
        </div>
      </section>

      {loading && <p className="text-sm text-slate-600">Loading...</p>}
      <section className="grid gap-4">
        {filteredJobs.map((job) => (
          <JobCard key={job.id} job={job} onRefresh={loadJobs} onViewOutput={setSelectedJob} />
        ))}
      </section>

      <ResumeViewer selectedJob={selectedJob} originalResumeText={profile?.resume_text} />
    </div>
  );
}

function SourceConfigRow({ config, onSave }) {
  const [draft, setDraft] = useState({
    enabled: config.enabled ?? 1,
    keywords: config.keywords ?? "",
    location: config.location ?? ""
  });

  return (
    <div className="grid gap-2 rounded border border-slate-100 p-2 md:grid-cols-5">
      <input className="rounded border border-slate-300 px-2 py-1 text-sm" value={config.source_name} disabled />
      <select
        className="rounded border border-slate-300 px-2 py-1 text-sm"
        value={draft.enabled}
        onChange={(e) => setDraft((d) => ({ ...d, enabled: Number(e.target.value) }))}
      >
        <option value={1}>Enabled</option>
        <option value={0}>Disabled</option>
      </select>
      <input
        className="rounded border border-slate-300 px-2 py-1 text-sm"
        value={draft.keywords}
        onChange={(e) => setDraft((d) => ({ ...d, keywords: e.target.value }))}
      />
      <input
        className="rounded border border-slate-300 px-2 py-1 text-sm"
        value={draft.location}
        onChange={(e) => setDraft((d) => ({ ...d, location: e.target.value }))}
      />
      <button className="rounded bg-emerald-600 px-2 py-1 text-sm text-white" onClick={() => onSave(config.source_name, draft)}>
        Save
      </button>
    </div>
  );
}
