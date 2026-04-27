import { useEffect, useState } from "react";
import KanbanBoard from "../components/KanbanBoard";
import { getRejectionAnalysis, getReminders, getStats, listApplications, updateStatus } from "../api/trackerApi";

export default function TrackerPage() {
  const [apps, setApps] = useState([]);
  const [stats, setStats] = useState(null);
  const [reminders, setReminders] = useState([]);
  const [rejections, setRejections] = useState(null);

  const load = async () => {
    const [appData, statsData, reminderData, rejectionData] = await Promise.all([
      listApplications(),
      getStats(),
      getReminders(),
      getRejectionAnalysis()
    ]);
    setApps(appData);
    setStats(statsData);
    setReminders(reminderData);
    setRejections(rejectionData);
  };

  useEffect(() => {
    load();
  }, []);

  const handleMove = async (jobId, status) => {
    await updateStatus(jobId, status);
    await load();
  };

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 text-lg font-semibold">Weekly Stats</h2>
        <div className="grid gap-3 md:grid-cols-6">
          <StatCard label="Applications" value={stats?.last_7_days_total_applications ?? 0} />
          <StatCard label="Interviews" value={stats?.interviews ?? 0} />
          <StatCard label="Offers" value={stats?.offers ?? 0} />
          <StatCard label="Response %" value={stats?.response_rate_percent ?? 0} />
          <StatCard label="Follow-ups Due" value={reminders?.length ?? 0} />
          <StatCard label="Avg Match" value={stats?.average_match_score ?? 0} />
        </div>
      </section>
      <section className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-2 text-lg font-semibold">Follow-up Reminders</h2>
          {reminders?.length ? (
            <div className="space-y-2">
              {reminders.map((item) => (
                <div key={item.job_id} className="rounded border border-slate-100 bg-slate-50 p-3">
                  <p className="text-sm font-semibold text-slate-900">{item.title}</p>
                  <p className="text-xs text-slate-600">{item.company}</p>
                  <p className="mt-1 text-xs text-amber-700">Follow up by {item.follow_up_date}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-600">No reminders due right now.</p>
          )}
        </div>
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-2 text-lg font-semibold">Applications by Source</h2>
          <pre className="max-h-44 overflow-auto whitespace-pre-wrap rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-700">
            {JSON.stringify(stats?.applications_by_source || {}, null, 2)}
          </pre>
        </div>
      </section>
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-2 text-lg font-semibold">Rejection Analysis</h2>
        <p className="mb-2 text-sm text-slate-700">Total rejections: {rejections?.total_rejections ?? 0}</p>
        <pre className="max-h-44 overflow-auto whitespace-pre-wrap rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-700">
          By Role: {JSON.stringify(rejections?.by_role || {}, null, 2)}
          {"\n\n"}
          By Source: {JSON.stringify(rejections?.by_source || {}, null, 2)}
        </pre>
      </section>
      <KanbanBoard items={apps} onMove={handleMove} />
    </div>
  );
}

function StatCard({ label, value }) {
  return (
    <div className="rounded border border-slate-100 bg-slate-50 p-3">
      <p className="text-xs uppercase tracking-wide text-slate-600">{label}</p>
      <p className="text-2xl font-bold text-slate-900">{value}</p>
    </div>
  );
}
