import { useEffect, useState } from 'react'
import { fetchClaims, fetchClaimDetail } from '../services/api'
import VerdictBadge from '../components/VerdictBadge'
import EvidenceCard from '../components/EvidenceCard'

export default function HistoryPage() {
  const [claims, setClaims] = useState([])
  const [search, setSearch] = useState('')
  const [verdict, setVerdict] = useState('')
  const [loading, setLoading] = useState(true)
  const [expandedId, setExpandedId] = useState(null)
  const [details, setDetails] = useState({})
  const [error, setError] = useState('')

  async function loadHistory() {
    setLoading(true)
    setError('')
    try {
      const data = await fetchClaims({ search, verdict })
      setClaims(data)
    } catch (err) {
      setError(err?.message || 'Could not retrieve claim log.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadHistory()
  }, [verdict])

  async function toggleExpand(claimId) {
    if (expandedId === claimId) {
      setExpandedId(null)
      return
    }
    setExpandedId(claimId)
    if (!details[claimId]) {
      try {
        const detail = await fetchClaimDetail(claimId)
        setDetails((prev) => ({ ...prev, [claimId]: detail }))
      } catch {
        // Claim record exists without an attached verification run
      }
    }
  }

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-1 items-end gap-6 border-b border-[#DFDDD4] pb-6 lg:grid-cols-12">
        <div className="space-y-2 lg:col-span-6">
          <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#1F4A36]">
            Saved Log
          </p>
          <h1 className="font-serif text-4xl font-normal tracking-[-0.03em] text-[#121814]">
            Verification History
          </h1>
          <p className="max-w-lg text-sm leading-relaxed text-[#3E4A42]">
            Every claim checked through this workspace is logged with its verdict, confidence score,
            and matched abstract citations. Select any row to inspect the full record.
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            loadHistory()
          }}
          className="flex flex-wrap items-center gap-2.5 lg:col-span-6 lg:justify-end"
        >
          <input
            aria-label="Filter claims by keyword"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by keyword..."
            className="w-56 border border-[#C9C6BA] bg-white px-3 py-2 text-sm text-[#121814] placeholder-[#8A948D] transition-colors duration-150 ease-out focus:border-[#1F4A36] focus:outline-none"
          />
          <select
            aria-label="Filter by verdict"
            value={verdict}
            onChange={(e) => setVerdict(e.target.value)}
            className="border border-[#C9C6BA] bg-white px-3 py-2 text-sm text-[#121814] transition-colors duration-150 ease-out hover:border-[#1F4A36]"
          >
            <option value="">All verdicts</option>
            <option value="SUPPORTS">Supports</option>
            <option value="REFUTES">Refutes</option>
            <option value="NOT_ENOUGH_INFO">Not enough info</option>
          </select>
          <button
            type="submit"
            className="bg-[#1F4A36] px-4 py-2 text-sm font-medium text-[#FAF9F6] transition-colors duration-150 ease-out hover:bg-[#163627]"
          >
            Apply
          </button>
        </form>
      </div>

      {error && (
        <div role="alert" className="border-l-2 border-[#121814] bg-[#F3F1EC] px-4 py-3 text-sm text-[#121814]">
          {error}
        </div>
      )}

      {loading ? (
        <p className="py-12 font-mono text-xs uppercase tracking-[0.1em] text-[#657268]">
          Loading verification log...
        </p>
      ) : claims.length === 0 ? (
        <div className="border-y border-[#DFDDD4] bg-[#F3F1EC] px-6 py-10 text-sm text-[#3E4A42]">
          No recorded claims match this filter. Submit a statement on the Verify page to begin a
          log.
        </div>
      ) : (
        <div className="border-y border-[#DFDDD4]">
          <div className="hidden grid-cols-12 gap-4 border-b border-[#DFDDD4] bg-[#F3F1EC] px-4 py-2.5 font-mono text-[10px] uppercase tracking-[0.1em] text-[#657268] md:grid">
            <span className="col-span-6">Claim</span>
            <span className="col-span-2">Verdict</span>
            <span className="col-span-2 text-right">Confidence</span>
            <span className="col-span-2 text-right">Logged</span>
          </div>

          <div className="divide-y divide-[#DFDDD4]">
            {claims.map((claim) => {
              const isOpen = expandedId === claim.id
              const detail = details[claim.id]
              return (
                <div key={claim.id} className={isOpen ? 'bg-white' : 'bg-transparent'}>
                  <button
                    type="button"
                    onClick={() => toggleExpand(claim.id)}
                    className="grid w-full grid-cols-1 items-center gap-3 px-4 py-4 text-left transition-colors duration-150 ease-out hover:bg-[#F3F1EC]/80 md:grid-cols-12 md:gap-4"
                  >
                    <div className="md:col-span-6">
                      <p className="font-serif text-[17px] leading-snug text-[#121814]">
                        {claim.claim_text}
                      </p>
                      <p className="mt-1 font-mono text-[11px] text-[#657268]">
                        {claim.evidence_count} sources · {isOpen ? 'Hide record' : 'Inspect record'}
                      </p>
                    </div>

                    <div className="md:col-span-2">
                      {claim.verdict && (
                        <VerdictBadge
                          verdict={claim.verdict}
                          hasConflict={claim.has_conflict}
                          size="sm"
                        />
                      )}
                    </div>

                    <div className="editorial-tabular font-mono text-xs text-[#121814] md:col-span-2 md:text-right">
                      {claim.confidence != null ? `${Math.round(claim.confidence * 100)}%` : '—'}
                    </div>

                    <div className="editorial-tabular font-mono text-[11px] text-[#657268] md:col-span-2 md:text-right">
                      {new Date(claim.created_at).toLocaleDateString()}
                    </div>
                  </button>

                  {isOpen && detail && (
                    <div className="space-y-6 border-t border-[#EAE8E0] bg-[#FAF9F6] px-4 py-6 sm:px-6">
                      <div className="max-w-2xl border-l-2 border-[#1F4A36] pl-4">
                        <p className="mb-1 font-mono text-[10px] uppercase tracking-[0.1em] text-[#1F4A36]">
                          Explanation · {detail.explanation_provider}
                        </p>
                        <p className="text-sm leading-[1.68] text-[#242E27]">
                          {detail.explanation}
                        </p>
                      </div>

                      {detail.evidence.length > 0 && (
                        <div className="divide-y divide-[#DFDDD4] border-t border-[#DFDDD4]">
                          {detail.evidence.map((item) => (
                            <EvidenceCard key={item.evidence_id} item={item} />
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
