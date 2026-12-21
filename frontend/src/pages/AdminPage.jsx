import { useEffect, useState } from "react";
import { Shield, RefreshCw, AlertTriangle } from "lucide-react";
import { adminRecomputeMatches, fetchAdminObjects, fetchAdminStats } from "../api/client";

export default function AdminPage() {
  const [stats, setStats] = useState(null);
  const [items, setItems] = useState([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function load() {
    setErr("");
    try {
      const [s, list] = await Promise.all([fetchAdminStats(), fetchAdminObjects()]);
      setStats(s);
      setItems(list);
    } catch (e) {
      setErr(e.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleRecompute() {
    setMsg("");
    setErr("");
    try {
      const res = await adminRecomputeMatches();
      setMsg(`Re-checked ${res.recomputed_for} open lost items; ${res.matches_updated} suggestion(s) updated.`);
      load();
    } catch (e) {
      setErr(e.message);
    }
  }

  if (err && !stats) {
    return (
      <div className="ui-card bg-surface dark:bg-surface-dark border border-mustard/40 p-6 text-sm text-ink dark:text-ink-dark flex items-center gap-2">
        <AlertTriangle className="w-5 h-5 text-mustard shrink-0" />
        {err}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="font-display text-2xl font-bold flex items-center gap-2 text-ink dark:text-ink-dark">
          <Shield className="w-6 h-6 text-terracotta" />
          Board Administration
        </h1>
        <button
          type="button"
          onClick={handleRecompute}
          className="inline-flex items-center gap-2 bg-terracotta hover:bg-terracotta-hover text-white text-xs font-semibold px-4 py-2 ui-ctrl"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Re-check all matches
        </button>
      </div>

      {msg && (
        <div className="text-xs bg-forest-soft dark:bg-forest/20 border border-forest/30 text-forest p-3 ui-ctrl">
          {msg}
        </div>
      )}

      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            ["People", stats.users],
            ["Total items", stats.objects_total],
            ["Lost open", stats.lost_open],
            ["Found open", stats.found_open],
            ["Returned", stats.resolved],
            ["Suggestions", stats.matches_total],
            ["Strong leads", stats.matches_strong],
            ["Pending notes", stats.claims_pending],
          ].map(([label, val]) => (
            <div key={label} className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-4">
              <div className="text-xs text-ink/60 dark:text-ink-dark/60">{label}</div>
              <div className="text-2xl font-display font-bold mt-1 text-terracotta">{val}</div>
            </div>
          ))}
        </div>
      )}

      <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-kraft/40 dark:bg-kraft-dark text-ink/70 dark:text-ink-dark/70 border-b border-kraft-line dark:border-[#443b31]">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Date</th>
            </tr>
          </thead>
          <tbody>
            {items.map((o) => (
              <tr key={o.id} className="border-b border-kraft-line/60 dark:border-[#443b31]/60 hover:bg-kraft/20">
                <td className="px-4 py-2.5 font-mono">#{o.id}</td>
                <td className="px-4 py-2.5">{o.type}</td>
                <td className="px-4 py-2.5 font-medium text-ink dark:text-ink-dark">{o.title}</td>
                <td className="px-4 py-2.5 text-ink/65 dark:text-ink-dark/65">{o.category_name}</td>
                <td className="px-4 py-2.5">{o.status === "resolved" ? "RETURNED" : o.status}</td>
                <td className="px-4 py-2.5 text-ink/65 dark:text-ink-dark/65">{o.event_date}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
