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
      .catch((err) => setError(err?.message || 'Could not load benchmark report.'))
  }, [])

  if (error) {
    return (
      <div role="alert" className="border-l-2 border-[#121814] bg-[#F3F1EC] px-4 py-3 text-sm text-[#121814]">
        {error}
      </div>
    )
  }

  if (!summary) {
    return (
      <p className="py-12 font-mono text-xs uppercase tracking-[0.1em] text-[#657268]">
        Loading evaluation benchmarks...
      </p>
    )
  }

  const db = summary.database_stats || {}
  const mlModels = summary.ml_benchmarks?.models
    ? Object.entries(summary.ml_benchmarks.models).map(([name, m]) => ({
        name: name.replaceAll('_', ' '),
        Accuracy: Number((m.test.accuracy * 100).toFixed(1)),
        MacroF1: Number((m.test.f1_macro * 100).toFixed(1)),
      }))
    : []

  const ablation = (summary.ablation_study?.systems || []).map((sys) => ({
    name: sys.name.replace(/^\d+\.\s*/, ''),
    Accuracy: Number((sys.accuracy * 100).toFixed(1)),
    MacroF1: Number((sys.f1_macro * 100).toFixed(1)),
  }))

  return (
    <div className="space-y-14">
      {/* Narrow editorial intro + horizontal hairline summary */}
      <section className="space-y-8">
        <div className="max-w-2xl space-y-3">
          <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#1F4A36]">
            Measured Results
          </p>
          <h1 className="font-serif text-4xl font-normal tracking-[-0.03em] text-[#121814] sm:text-5xl">
            Evaluation &amp; Ablation Report
          </h1>
          <p className="text-[15px] leading-[1.65] text-[#3E4A42]">
            All figures on this page come directly from saved evaluation runs on held-out LIAR and
            SciFact splits. No estimates are included.
          </p>
        </div>

        <dl className="grid grid-cols-2 divide-y divide-[#DFDDD4] border-y border-[#DFDDD4] sm:grid-cols-4 sm:divide-x sm:divide-y-0">
          {[
            { label: 'Claims Logged', value: db.total_claims ?? 0 },
            { label: 'Claims Verified', value: db.total_verified ?? 0 },
            { label: 'Conflicts Flagged', value: db.conflict_count ?? 0 },
            { label: 'Mean Latency', value: `${db.avg_latency_ms ?? 0} ms` },
          ].map((stat) => (
            <div key={stat.label} className="px-4 py-5 first:pl-0 sm:px-6">
              <dt className="font-mono text-[10px] uppercase tracking-[0.1em] text-[#657268]">
                {stat.label}
              </dt>
              <dd className="editorial-tabular mt-1.5 font-serif text-3xl font-normal text-[#121814]">
                {stat.value}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      {/* Wide ablation study chart + narrative */}
      <section className="grid grid-cols-1 gap-8 border-t border-[#DFDDD4] pt-10 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-4">
          <p className="font-mono text-[10px] uppercase tracking-[0.1em] text-[#657268]">
            SciFact Dev · n = {summary.ablation_study?.num_claims ?? 0}
          </p>
          <h2 className="font-serif text-2xl font-medium tracking-[-0.02em] text-[#121814]">
            Why NLI matters after retrieval
          </h2>
          <p className="text-sm leading-[1.68] text-[#3E4A42]">
            A political text-only classifier drops to 22.5% Macro-F1 on scientific claims. Adding
            ChromaDB retrieval finds a cited paper 75.7% of the time, but similarity alone cannot
            tell support from contradiction. Adding DeBERTa NLI raises Macro-F1 to 54.7%.
          </p>
        </div>

        <div className="border border-[#DFDDD4] bg-white p-5 lg:col-span-8">
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={ablation} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="2 4" stroke="#E4E2DA" vertical={false} />
                <XAxis
                  dataKey="name"
                  tick={{ fill: '#3E4A42', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                  axisLine={{ stroke: '#DFDDD4' }}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#657268', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                  axisLine={false}
                  tickLine={false}
                  unit="%"
                />
                <Tooltip
                  cursor={{ fill: '#F3F1EC' }}
                  contentStyle={{
                    backgroundColor: '#FAF9F6',
                    border: '1px solid #121814',
                    borderRadius: 0,
                    fontFamily: 'IBM Plex Mono',
                    fontSize: 12,
                    color: '#121814',
                  }}
                />
                <Legend
                  wrapperStyle={{ fontFamily: 'IBM Plex Mono', fontSize: 11, color: '#3E4A42' }}
                />
                <Bar dataKey="Accuracy" fill="#7D9687" />
                <Bar dataKey="MacroF1" name="Macro F1" fill="#1F4A36" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Dense academic ablation table */}
      {summary.ablation_study?.systems && (
        <section className="space-y-4">
          <h3 className="font-mono text-[11px] uppercase tracking-[0.1em] text-[#657268]">
            System-by-System Breakdown (Top-K = {summary.ablation_study.top_k})
          </h3>
          <div className="overflow-x-auto border-y border-[#121814]">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#DFDDD4] bg-[#F3F1EC] font-mono text-[10px] uppercase tracking-[0.1em] text-[#657268]">
                <tr>
                  <th className="px-4 py-3 font-medium">Configuration</th>
                  <th className="px-4 py-3 text-right font-medium">Accuracy</th>
                  <th className="px-4 py-3 text-right font-medium">Precision</th>
                  <th className="px-4 py-3 text-right font-medium">Recall</th>
                  <th className="px-4 py-3 text-right font-medium">Macro F1</th>
                  <th className="px-4 py-3 text-right font-medium">Recall@5</th>
                  <th className="px-4 py-3 text-right font-medium">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DFDDD4] bg-white">
                {summary.ablation_study.systems.map((sys) => (
                  <tr key={sys.id} className="transition-colors duration-150 hover:bg-[#FAF9F6]">
                    <td className="px-4 py-3 font-medium text-[#121814]">{sys.name}</td>
                    <td className="editorial-tabular px-4 py-3 text-right font-mono text-xs text-[#3E4A42]">
                      {(sys.accuracy * 100).toFixed(1)}%
                    </td>
                    <td className="editorial-tabular px-4 py-3 text-right font-mono text-xs text-[#3E4A42]">
                      {(sys.precision_macro * 100).toFixed(1)}%
                    </td>
                    <td className="editorial-tabular px-4 py-3 text-right font-mono text-xs text-[#3E4A42]">
                      {(sys.recall_macro * 100).toFixed(1)}%
                    </td>
                    <td className="editorial-tabular px-4 py-3 text-right font-mono text-xs font-semibold text-[#1F4A36]">
                      {(sys.f1_macro * 100).toFixed(1)}%
                    </td>
                    <td className="editorial-tabular px-4 py-3 text-right font-mono text-xs text-[#3E4A42]">
                      {sys.recall_at_k != null ? `${(sys.recall_at_k * 100).toFixed(1)}%` : '—'}
                    </td>
                    <td className="editorial-tabular px-4 py-3 text-right font-mono text-xs text-[#657268]">
                      {sys.avg_latency_ms} ms
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Classical ML comparison (reversed 60/40 rhythm) */}
      <section className="grid grid-cols-1 gap-8 border-t border-[#DFDDD4] pt-10 lg:grid-cols-12">
        <div className="border border-[#DFDDD4] bg-white p-5 lg:col-span-7">
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={mlModels} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="2 4" stroke="#E4E2DA" vertical={false} />
                <XAxis
                  dataKey="name"
                  tick={{ fill: '#3E4A42', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                  axisLine={{ stroke: '#DFDDD4' }}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#657268', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                  axisLine={false}
                  tickLine={false}
                  unit="%"
                />
                <Tooltip
                  cursor={{ fill: '#F3F1EC' }}
                  contentStyle={{
                    backgroundColor: '#FAF9F6',
                    border: '1px solid #121814',
                    borderRadius: 0,
                    fontFamily: 'IBM Plex Mono',
                    fontSize: 12,
                    color: '#121814',
                  }}
                />
                <Legend
                  wrapperStyle={{ fontFamily: 'IBM Plex Mono', fontSize: 11, color: '#3E4A42' }}
                />
                <Bar dataKey="Accuracy" fill="#121814" />
                <Bar dataKey="MacroF1" name="Macro F1" fill="#1F4A36" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="space-y-3 lg:col-span-5">
          <p className="font-mono text-[10px] uppercase tracking-[0.1em] text-[#657268]">
            LIAR Binary Test Set · Leak-Free
          </p>
          <h2 className="font-serif text-2xl font-medium tracking-[-0.02em] text-[#121814]">
            Classical ML baseline comparison
          </h2>
          <p className="text-sm leading-[1.68] text-[#3E4A42]">
            Three TF-IDF classifiers were trained after removing duplicate statements and
            cross-split overlaps from the LIAR training set. Model selection used validation
            Macro-F1, which chose{' '}
            <span className="font-mono text-xs text-[#1F4A36]">
              {summary.ml_benchmarks?.best_model || 'N/A'}
            </span>
            . Speaker history counts were excluded because new user claims do not carry them.
          </p>
        </div>
      </section>
    </div>
  )
}
