import { useEffect, useState } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from 'recharts'
import { fetchAnalyticsSummary } from '../services/api'

export default function AnalyticsPage() {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetchAnalyticsSummary()
      .then(setSummary)
      .catch((err) => setError(err?.message || 'Failed to load analytics.'))
  }, [])

  if (error) {
    return (
      <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-sm text-rose-300">
        {error}
      </div>
    )
  }

  if (!summary) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-10 text-center text-sm text-slate-400">
        Loading analytics & benchmarks...
      </div>
    )
  }

  const db = summary.database_stats || {}
  const mlModels = summary.ml_benchmarks?.models
    ? Object.entries(summary.ml_benchmarks.models).map(([name, m]) => ({
        name: name.replaceAll('_', ' '),
        Accuracy: Number((m.test.accuracy * 100).toFixed(1)),
        F1: Number((m.test.f1_macro * 100).toFixed(1)),
      }))
    : []

  const ablation = (summary.ablation_study?.systems || []).map((sys) => ({
    name: sys.name.replace(/^\d+\.\s*/, ''),
    Accuracy: Number((sys.accuracy * 100).toFixed(1)),
    MacroF1: Number((sys.f1_macro * 100).toFixed(1)),
    LatencyMs: sys.avg_latency_ms,
  }))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Analytics & Research Benchmarks</h1>
        <p className="text-sm text-slate-400">
          Live database statistics alongside real LIAR ML comparison and SciFact ablation metrics.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {[
          { label: 'Total Claims', value: db.total_claims ?? 0 },
          { label: 'Verified Claims', value: db.total_verified ?? 0 },
          { label: 'Conflicts Flagged', value: db.conflict_count ?? 0 },
          { label: 'Avg Latency (ms)', value: db.avg_latency_ms ?? 0 },
        ].map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4"
          >
            <p className="text-xs text-slate-400">{stat.label}</p>
            <p className="mt-1 text-2xl font-bold text-white">{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
          <h2 className="text-base font-semibold text-white">
            Phase 3: ML Classifier Comparison (LIAR Test Set)
          </h2>
          <p className="mb-4 text-xs text-slate-400">
            Winner selected on validation macro-F1:{' '}
            <span className="font-semibold text-indigo-300">
              {summary.ml_benchmarks?.best_model || 'N/A'}
            </span>
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={mlModels}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 12 }} unit="%" />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#fff' }}
                />
                <Legend />
                <Bar dataKey="Accuracy" fill="#6366f1" radius={[6, 6, 0, 0]} />
                <Bar dataKey="F1" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
          <h2 className="text-base font-semibold text-white">
            Phase 9: Ablation Study (SciFact Held-Out Dev)
          </h2>
          <p className="mb-4 text-xs text-slate-400">
            Evaluated on {summary.ablation_study?.num_claims ?? 0} claims (top-K={summary.ablation_study?.top_k ?? 5})
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={ablation}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 12 }} unit="%" />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#fff' }}
                />
                <Legend />
                <Bar dataKey="Accuracy" fill="#38bdf8" radius={[6, 6, 0, 0]} />
                <Bar dataKey="MacroF1" fill="#f59e0b" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {summary.ablation_study?.systems && (
        <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-900/70">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">System</th>
                <th className="px-4 py-3">Accuracy</th>
                <th className="px-4 py-3">Macro P / R / F1</th>
                <th className="px-4 py-3">Recall@K</th>
                <th className="px-4 py-3">Avg Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80 text-slate-200">
              {summary.ablation_study.systems.map((sys) => (
                <tr key={sys.id}>
                  <td className="px-4 py-3 font-medium text-white">{sys.name}</td>
                  <td className="px-4 py-3">{(sys.accuracy * 100).toFixed(1)}%</td>
                  <td className="px-4 py-3">
                    {(sys.precision_macro * 100).toFixed(1)} / {(sys.recall_macro * 100).toFixed(1)} /{' '}
                    <span className="font-semibold text-indigo-300">
                      {(sys.f1_macro * 100).toFixed(1)}%
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {sys.recall_at_k != null ? `${(sys.recall_at_k * 100).toFixed(1)}%` : '—'}
                  </td>
                  <td className="px-4 py-3">{sys.avg_latency_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
