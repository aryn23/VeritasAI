export default function ConfidenceMeter({ label, value, tone = 'forest' }) {
  const pct = Math.max(0, Math.min(100, Math.round((value || 0) * 100)))
  const barColor =
    tone === 'ink'
      ? 'bg-[#121814]'
      : tone === 'muted'
        ? 'bg-[#7A8C80]'
        : 'bg-[#1F4A36]'

  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-4">
        <span className="font-mono text-[11px] uppercase tracking-[0.06em] text-[#657268]">
          {label}
        </span>
        <span className="editorial-tabular font-mono text-xs font-medium text-[#121814]">
          {pct}%
        </span>
      </div>
      <div className="h-[3px] w-full bg-[#E4E2DA]">
        <div
          className={`h-full transition-all duration-300 ease-out ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}
