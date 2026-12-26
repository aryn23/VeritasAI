import VerdictBadge from './VerdictBadge'
import ConfidenceMeter from './ConfidenceMeter'

export default function EvidenceCard({ item }) {
  const meterTone =
    item.nli_label === 'SUPPORTS'
      ? 'forest'
      : item.nli_label === 'REFUTES'
        ? 'ink'
        : 'muted'

  return (
    <article className="py-6 first:pt-2 last:pb-0">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-12">
        <div className="md:col-span-2">
          <p className="font-mono text-xs font-semibold text-[#1F4A36]">
            [{item.citation_id}]
          </p>
          <p className="mt-1 font-mono text-[11px] text-[#657268]">
            DOC {item.doc_id}
          </p>
          <p className="mt-0.5 font-mono text-[10px] uppercase tracking-[0.08em] text-[#657268]">
            {item.dataset}
          </p>
        </div>

        <div className="space-y-3 md:col-span-10">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <h4 className="max-w-2xl font-serif text-lg font-medium leading-snug tracking-[-0.01em] text-[#121814]">
              {item.title}
            </h4>
            <VerdictBadge verdict={item.nli_label} size="sm" />
          </div>

          <p className="max-w-2xl text-[14.5px] leading-[1.65] text-[#3E4A42]">
            {item.passage_text}
          </p>

          <div className="grid max-w-xl grid-cols-1 gap-5 pt-2 sm:grid-cols-2">
            <ConfidenceMeter
              label="Retrieval Similarity"
              value={item.similarity_score}
              tone="muted"
            />
            <ConfidenceMeter
              label="NLI Stance Score"
              value={item.nli_confidence}
              tone={meterTone}
            />
          </div>

          <p className="font-mono text-[10px] text-[#657268]">
            Source record: {item.source_type}
          </p>
        </div>
      </div>
    </article>
  )
}
