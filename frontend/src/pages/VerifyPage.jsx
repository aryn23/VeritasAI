import { useState } from 'react'
import { Loader2, SearchCheck, Sparkles, AlertCircle, Clock, Cpu } from 'lucide-react'
import { verifyClaim } from '../services/api'
import VerdictBadge from '../components/VerdictBadge'
import ConfidenceMeter from '../components/ConfidenceMeter'
import EvidenceCard from '../components/EvidenceCard'

const SAMPLE_CLAIMS = [
  'Vitamin C prevents the common cold in the general population.',
  '1 in 5 million in UK have abnormal PrP positivity.',
  'Aspirin increases survival in patients with colorectal cancer.',
  'Eating chocolate cures Alzheimer disease completely.',
]

export default function VerifyPage() {
  const [claimText, setClaimText] = useState('')
  const [topK, setTopK] = useState(5)
  const [useLlm, setUseLlm] = useState(true)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    const trimmed = claimText.trim()
    if (trimmed.length < 5) {
      setError('Please enter a claim of at least 5 characters.')
      return
    }
    setError('')
    setLoading(true)
    try {
      const data = await verifyClaim({ claim_text: trimmed, top_k: topK, use_llm: useLlm })
      setResult(data)
    } catch (err) {
      const detail = err?.response?.data?.detail || err.message || 'Verification failed.'
      setError(String(detail))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-3xl border border-slate-800 bg-gradient-to-br from-slate-900 via-slate-900 to-indigo-950/40 p-6 shadow-xl">
        <h1 className="text-2xl font-bold tracking-tight text-white">Verify a Claim</h1>
        <p className="mt-1 text-sm text-slate-400">
          VeritasAI combines a classical ML classifier, persistent ChromaDB evidence search,
          DeBERTa NLI stance inference, and grounded Groq explanations.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <textarea
            rows={3}
            value={claimText}
            onChange={(e) => setClaimText(e.target.value)}
            placeholder="Paste a scientific or news claim to verify against retrieved evidence..."
            className="w-full rounded-2xl border border-slate-700 bg-slate-950/80 p-4 text-sm text-white placeholder-slate-500 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/30"
          />

          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex flex-wrap items-center gap-4 text-xs text-slate-300">
              <label className="flex items-center gap-2">
                <span>Top-K Evidence</span>
                <select
                  value={topK}
                  onChange={(e) => setTopK(Number(e.target.value))}
                  className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-white"
                >
                  {[3, 5, 8, 10].map((k) => (
                    <option key={k} value={k}>
                      {k}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input
                  type="checkbox"
                  checked={useLlm}
                  onChange={(e) => setUseLlm(e.target.checked)}
                  className="h-4 w-4 accent-indigo-500"
                />
                <span>Generate Grounded Explanation</span>
              </label>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <SearchCheck className="h-4 w-4" />}
              {loading ? 'Verifying...' : 'Verify Claim'}
            </button>
          </div>
        </form>

        <div className="mt-4 flex flex-wrap gap-2">
          <span className="text-xs text-slate-500">Try:</span>
          {SAMPLE_CLAIMS.map((sample) => (
            <button
              key={sample}
              type="button"
              onClick={() => setClaimText(sample)}
              className="rounded-full border border-slate-800 bg-slate-950/60 px-3 py-1 text-xs text-slate-300 transition hover:border-indigo-500/50 hover:text-white"
            >
              {sample}
            </button>
          ))}
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-sm text-rose-300">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </section>

      {result && (
        <section className="space-y-5">
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-2">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <VerdictBadge verdict={result.verdict} hasConflict={result.has_conflict} />
                <span className="flex items-center gap-1.5 text-xs text-slate-400">
                  <Clock className="h-3.5 w-3.5" />
                  {result.latency_ms.toFixed(0)} ms
                </span>
              </div>
              <p className="mb-4 text-base font-medium text-white">“{result.claim_text}”</p>

              <div className="rounded-xl border border-indigo-500/20 bg-indigo-950/20 p-4">
                <div className="mb-1.5 flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5 font-semibold text-indigo-300">
                    <Sparkles className="h-3.5 w-3.5" />
                    Grounded Explanation
                  </span>
                  <span className="text-slate-400">Provider: {result.explanation_provider}</span>
                </div>
                <p className="text-sm leading-relaxed text-slate-200">{result.explanation}</p>
              </div>
            </div>

            <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
                <Cpu className="h-4 w-4 text-indigo-400" />
                Signal Breakdown
              </h3>
              <ConfidenceMeter
                label="Final NLI Verification Confidence"
                value={result.confidence}
                colorClass={
                  result.verdict === 'SUPPORTS'
                    ? 'bg-emerald-500'
                    : result.verdict === 'REFUTES'
                      ? 'bg-rose-500'
                      : 'bg-amber-500'
                }
              />
              <ConfidenceMeter
                label={`ML Baseline (${result.ml_signal.model_name}: ${result.ml_signal.label})`}
                value={result.ml_signal.confidence}
                colorClass="bg-violet-500"
              />
              <div className="grid grid-cols-3 gap-2 pt-2 text-center text-xs">
                <div className="rounded-xl bg-emerald-500/10 p-2 ring-1 ring-emerald-500/20">
                  <p className="text-lg font-bold text-emerald-300">{result.support_count}</p>
                  <p className="text-slate-400">Supports</p>
                </div>
                <div className="rounded-xl bg-rose-500/10 p-2 ring-1 ring-rose-500/20">
                  <p className="text-lg font-bold text-rose-300">{result.refute_count}</p>
                  <p className="text-slate-400">Refutes</p>
                </div>
                <div className="rounded-xl bg-amber-500/10 p-2 ring-1 ring-amber-500/20">
                  <p className="text-lg font-bold text-amber-300">{result.nei_count}</p>
                  <p className="text-slate-400">Neutral</p>
                </div>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-500">
                Note: The ML classifier analyzes wording patterns only (trained on LIAR).
                The final verdict is strictly governed by retrieved evidence + NLI stance.
              </p>
            </div>
          </div>

          <div>
            <h2 className="mb-3 text-lg font-semibold text-white">
              Retrieved Evidence ({result.evidence.length})
            </h2>
            {result.evidence.length === 0 ? (
              <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6 text-center text-sm text-slate-400">
                No evidence passages passed the minimum relevance threshold.
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-4">
                {result.evidence.map((item) => (
                  <EvidenceCard key={item.evidence_id} item={item} />
                ))}
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  )
}
