import { useEffect, useState } from 'react'
import { Search, ChevronDown, ChevronUp } from 'lucide-react'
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
      setError(err?.message || 'Failed to load claim history.')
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
        // Claim may have been stored without verification
      }
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Verification History</h1>
          <p className="text-sm text-slate-400">Browse claims stored in PostgreSQL / SQLAlchemy.</p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            loadHistory()
          }}
          className="flex flex-wrap items-center gap-2"
        >
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search claims..."
              className="rounded-xl border border-slate-700 bg-slate-900 py-2 pl-9 pr-3 text-sm text-white placeholder-slate-500 outline-none focus:border-indigo-500"
            />
          </div>
          <select
            value={verdict}
            onChange={(e) => setVerdict(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
          >
            <option value="">All Verdicts</option>
            <option value="SUPPORTS">Supports</option>
            <option value="REFUTES">Refutes</option>
            <option value="NOT_ENOUGH_INFO">Not Enough Info</option>
          </select>
          <button
            type="submit"
            className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
          >
            Search
          </button>
        </form>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-10 text-center text-sm text-slate-400">
          Loading claim history...
        </div>
      ) : claims.length === 0 ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-10 text-center text-sm text-slate-400">
          No claims found yet. Verify a claim on the first tab to populate history!
        </div>
      ) : (
        <div className="space-y-3">
          {claims.map((claim) => {
            const isOpen = expandedId === claim.id
            const detail = details[claim.id]
            return (
              <div
                key={claim.id}
                className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/70"
              >
                <button
                  type="button"
                  onClick={() => toggleExpand(claim.id)}
                  className="flex w-full items-center justify-between gap-4 p-4 text-left transition hover:bg-slate-800/40"
                >
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <p className="truncate text-sm font-medium text-white">{claim.claim_text}</p>
                    <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
                      <span>{new Date(claim.created_at).toLocaleString()}</span>
                      <span>Evidence: {claim.evidence_count}</span>
                      {claim.confidence != null && (
                        <span>Confidence: {Math.round(claim.confidence * 100)}%</span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    {claim.verdict && (
                      <VerdictBadge verdict={claim.verdict} hasConflict={claim.has_conflict} size="sm" />
                    )}
                    {isOpen ? (
                      <ChevronUp className="h-4 w-4 text-slate-400" />
                    ) : (
                      <ChevronDown className="h-4 w-4 text-slate-400" />
                    )}
                  </div>
                </button>

                {isOpen && detail && (
                  <div className="space-y-4 border-t border-slate-800 bg-slate-950/50 p-4">
                    <p className="text-sm leading-relaxed text-slate-300">{detail.explanation}</p>
                    <div className="grid grid-cols-1 gap-3">
                      {detail.evidence.map((item) => (
                        <EvidenceCard key={item.evidence_id} item={item} />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
