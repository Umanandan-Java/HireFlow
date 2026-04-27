const STATUSES = ["Applied", "Waiting", "Interview Scheduled", "Rejected", "Offer Received"];

export default function KanbanBoard({ items, onMove }) {
  return (
    <div className="grid gap-4 md:grid-cols-5">
      {STATUSES.map((status) => (
        <section key={status} className="rounded-lg border border-slate-200 bg-white p-3">
          <h3 className="mb-3 text-sm font-bold text-slate-700">{status}</h3>
          <div className="space-y-2">
            {items
              .filter((i) => i.status === status)
              .map((item) => (
                <div key={item.job_id} className="rounded border border-slate-100 bg-slate-50 p-2">
                  <p className="text-sm font-semibold text-slate-900">{item.title}</p>
                  <p className="text-xs text-slate-600">{item.company}</p>
                  <select
                    className="mt-2 w-full rounded border border-slate-300 bg-white p-1 text-xs"
                    value={item.status}
                    onChange={(e) => onMove(item.job_id, e.target.value)}
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
          </div>
        </section>
      ))}
    </div>
  );
}
