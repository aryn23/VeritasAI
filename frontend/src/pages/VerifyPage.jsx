import { useState } from 'react'
import { verifyClaim } from '../services/api'
import VerdictBadge from '../components/VerdictBadge'
import ConfidenceMeter from '../components/ConfidenceMeter'
import EvidenceCard from '../components/EvidenceCard'

const SAMPLE_CLAIMS = [
  'Aspirin increases survival in patients with colorectal cancer.',
  '1 in 5 million in UK have abnormal PrP positivity.',
  'Vitamin C prevents the common cold in the general population.',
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
      setError('Enter a statement of at least 5 characters before running verification.')
      return
    }
    setError('')
    setLoading(true)
    try {
      const data = await verifyClaim({ claim_text: trimmed, top_k: topK, use_llm: useLlm })
      setResult(data)
    } catch (err) {
      const detail = err?.response?.data?.detail || err.message || 'Verification request failed.'
      setError(String(detail))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-14">
      {/* Asymmetric 40/60 editorial opening */}
      <section className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
        <div className="space-y-5 lg:col-span-5">
          <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#1F4A36]">
            Evidence-First Review
          </p>
          <h1 className="font-serif text-4xl font-normal leading-[1.08] tracking-[-0.03em] text-[#121814] sm:text-5xl">
            Check a claim against primary literature.
          </h1>
          <p className="max-w-md text-[15px] leading-[1.65] text-[#3E4A42]">
            Built for students, researchers, and editors who want traceable citations instead of
            guesswork. VeritasAI retrieves matching abstracts from ChromaDB, scores stance with a
            DeBERTa NLI model, and writes a short summary tied strictly to the retrieved passages.
          </p>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2 border-t border-[#DFDDD4] pt-5 font-mono text-[11px] text-[#657268]">
            <div>
              <dt className="uppercase tracking-[0.08em]">Indexed Corpus</dt>
              <dd className="editorial-tabular mt-0.5 text-sm font-medium text-[#121814]">
                5,183 abstracts
              </dd>
            </div>
            <div>
              <dt className="uppercase tracking-[0.08em]">Decision Rule</dt>
              <dd className="mt-0.5 text-sm font-medium text-[#121814]">NLI over evidence</dd>
            </div>
          </dl>
        </div>

        <div className="border border-[#DFDDD4] bg-white p-6 sm:p-8 lg:col-span-7">
          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="space-y-2">
              <label
                htmlFor="claim-input"
                className="block font-mono text-[11px] uppercase tracking-[0.1em] text-[#3E4A42]"
              >
                Statement to verify
              </label>
              <textarea
                id="claim-input"
                rows={4}
                value={claimText}
                onChange={(e) => setClaimText(e.target.value)}
                placeholder="Paste a medical or scientific claim. Example: Aspirin increases survival in patients with colorectal cancer."
                className="w-full resize-y border border-[#C9C6BA] bg-[#FAF9F6] px-4 py-3 text-[15px] leading-relaxed text-[#121814] placeholder-[#8A948D] transition-colors duration-150 ease-out focus:border-[#1F4A36] focus:bg-white focus:outline-none"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-4 border-t border-[#EAE8E0] pt-4">
              <div className="flex flex-wrap items-center gap-6 text-xs text-[#3E4A42]">
                <label htmlFor="topk-select" className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.06em]">
                  <span className="text-[#657268]">Passages</span>
                  <select
                    id="topk-select"
                    value={topK}
                    onChange={(e) => setTopK(Number(e.target.value))}
                    className="border border-[#C9C6BA] bg-[#FAF9F6] px-2 py-1 text-xs text-[#121814] transition-colors duration-150 ease-out hover:border-[#1F4A36]"
                  >
                    {[3, 5, 8, 10].map((k) => (
                      <option key={k} value={k}>
                        {k}
                      </option>
                    ))}
                  </select>
                </label>

                <label htmlFor="llm-toggle" className="flex items-center gap-2 text-xs text-[#3E4A42]">
                  <input
                    id="llm-toggle"
                    type="checkbox"
                    checked={useLlm}
                    onChange={(e) => setUseLlm(e.target.checked)}
                    className="h-3.5 w-3.5 accent-[#1F4A36]"
                  />
                  <span>Include written explanation</span>
                </label>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="bg-[#1F4A36] px-6 py-2.5 text-sm font-medium text-[#FAF9F6] transition-colors duration-150 ease-out hover:bg-[#163627] disabled:cursor-not-allowed disabled:opacity-55"
              >
                {loading ? 'Checking sources...' : 'Run verification'}
              </button>
            </div>
          </form>

          <div className="mt-6 border-t border-[#EAE8E0] pt-4">
            <p className="mb-2.5 font-mono text-[10px] uppercase tracking-[0.1em] text-[#657268]">
              Sample claims from SciFact
            </p>
            <ul className="space-y-1.5">
              {SAMPLE_CLAIMS.map((sample) => (
                <li key={sample}>
                  <button
                    type="button"
                    onClick={() => setClaimText(sample)}
                    className="border-b border-transparent text-left text-[13px] text-[#1F4A36] transition-colors duration-150 ease-out hover:border-[#1F4A36]"
                  >
                    {sample}
                  </button>
                </li>
              ))}
            </ul>
          </div>

          {error && (
            <div
              role="alert"
              className="mt-5 border-l-2 border-[#121814] bg-[#F3F1EC] px-4 py-3 text-sm text-[#121814]"
            >
              {error}
            </div>
          )}
        </div>
      </section>

      {/* Verification report */}
      {result && (
        <section className="space-y-10 border-t-2 border-[#121814] pt-10">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
            {/* Left reading column */}
            <div className="space-y-6 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#DFDDD4] pb-4">
                <VerdictBadge verdict={result.verdict} hasConflict={result.has_conflict} />
                <span className="editorial-tabular font-mono text-[11px] uppercase tracking-[0.06em] text-[#657268]">
                  {result.latency_ms.toFixed(0)} ms · {result.evidence.length} sources reviewed
                </span>
              </div>

              <h2 className="font-serif text-3xl font-normal leading-[1.18] tracking-[-0.025em] text-[#121814]">
                “{result.claim_text}”
              </h2>

              <div className="max-w-2xl space-y-2.5 border-l-2 border-[#1F4A36] pl-5">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h3 className="font-mono text-[11px] uppercase tracking-[0.1em] text-[#1F4A36]">
                    Written Explanation
                  </h3>
                  <span className="font-mono text-[10px] text-[#657268]">
                    {result.explanation_provider}
                  </span>
                </div>
                <p className="text-[15.5px] leading-[1.7] text-[#242E27]">{result.explanation}</p>
              </div>
            </div>

            {/* Right compact ledger */}
            <aside className="lg:col-span-5">
              <div className="border-t border-[#DFDDD4] pt-4">
                <h3 className="mb-4 font-mono text-[11px] uppercase tracking-[0.1em] text-[#657268]">
                  Verification Ledger
                </h3>

                <div className="space-y-4 border-b border-[#DFDDD4] pb-5">
                  <ConfidenceMeter
                    label="NLI Verdict Confidence"
                    value={result.confidence}
                    tone={
                      result.verdict === 'SUPPORTS'
                        ? 'forest'
                        : result.verdict === 'REFUTES'
                          ? 'ink'
                          : 'muted'
                    }
                  />
                  <ConfidenceMeter
                    label={`LIAR Text Baseline (${result.ml_signal.label})`}
                    value={result.ml_signal.confidence}
                    tone="muted"
                  />
                </div>

                <table className="mt-4 w-full text-sm">
                  <tbody className="divide-y divide-[#EAE8E0]">
                    <tr>
                      <td className="py-2.5 text-[#3E4A42]">Passages supporting claim</td>
                      <td className="editorial-tabular py-2.5 text-right font-mono font-semibold text-[#1F4A36]">
                        {result.support_count}
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2.5 text-[#3E4A42]">Passages refuting claim</td>
                      <td className="editorial-tabular py-2.5 text-right font-mono font-semibold text-[#121814]">
                        {result.refute_count}
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2.5 text-[#3E4A42]">Neutral or insufficient</td>
                      <td className="editorial-tabular py-2.5 text-right font-mono text-[#657268]">
                        {result.nei_count}
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2.5 text-[#3E4A42]">Baseline model</td>
                      <td className="py-2.5 text-right font-mono text-xs text-[#657268]">
                        {result.ml_signal.model_name}
                      </td>
                    </tr>
                  </tbody>
                </table>

                <p className="mt-4 text-xs leading-relaxed text-[#657268]">
                  The text-only baseline reads phrasing patterns from the LIAR political dataset. It
                  never overrides the evidence verdict above.
                </p>
              </div>
            </aside>
          </div>

          {/* Evidence dossier list */}
          <div className="border-t border-[#DFDDD4] pt-8">
            <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
              <h2 className="font-serif text-2xl font-medium tracking-[-0.02em] text-[#121814]">
                Retrieved Sources
              </h2>
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#657268]">
                {result.evidence.length} passages above similarity threshold
              </span>
            </div>

            {result.evidence.length === 0 ? (
              <div className="border-y border-[#DFDDD4] bg-[#F3F1EC] px-6 py-8 text-sm text-[#3E4A42]">
                No abstracts in the indexed SciFact corpus passed the minimum relevance threshold.
                Everyday non-scientific claims require a broader evidence store such as Wikipedia.
              </div>
            ) : (
              <div className="divide-y divide-[#DFDDD4] border-y border-[#DFDDD4]">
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
