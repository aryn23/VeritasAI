import { BookOpen } from 'lucide-react'
import VerdictBadge from './VerdictBadge'
import ConfidenceMeter from './ConfidenceMeter'

export default function EvidenceCard({ item }) {
  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 transition hover:border-slate-700">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-start gap-2.5">
          <span className="mt-0.5 inline-flex shrink-0 items-center rounded-md bg-indigo-500/20 px-2 py-0.5 text-xs font-bold text-indigo-300 ring-1 ring-indigo-500/30">
            [{item.citation_id}]
          </span>
          <div>
            <h4 className="text-sm font-semibold leading-snug text-white">{item.title}</h4>
            <p className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-400">
              <BookOpen className="h-3.5 w-3.5" />
              Dataset: {item.dataset.toUpperCase()} • doc_id: {item.doc_id} • {item.source_type}
            </p>
          </div>
        </div>
        <VerdictBadge verdict={item.nli_label} size="sm" />
      </div>

      <p className="mb-4 text-sm leading-relaxed text-slate-300">{item.passage_text}</p>

      <div className="grid grid-cols-1 gap-3 border-t border-slate-800/80 pt-3 sm:grid-cols-2">
        <ConfidenceMeter
          label="Semantic Similarity (ChromaDB)"
          value={item.similarity_score}
          colorClass="bg-sky-500"
        />
        <ConfidenceMeter
          label="NLI Stance Confidence"
          value={item.nli_confidence}
          colorClass={
            item.nli_label === 'SUPPORTS'
              ? 'bg-emerald-500'
              : item.nli_label === 'REFUTES'
                ? 'bg-rose-500'
                : 'bg-amber-500'
          }
        />
      </div>
    </article>
  )
}
