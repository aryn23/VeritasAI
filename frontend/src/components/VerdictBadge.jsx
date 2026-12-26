const STYLES = {
  SUPPORTS: {
    label: 'SUPPORTS',
    classes: 'bg-[#1F4A36] text-[#FAF9F6] border border-[#1F4A36]',
  },
  REFUTES: {
    label: 'REFUTES',
    classes: 'bg-[#121814] text-[#FAF9F6] border border-[#121814]',
  },
  NOT_ENOUGH_INFO: {
    label: 'NOT ENOUGH INFO',
    classes: 'bg-[#F3F1EC] text-[#3E4A42] border border-[#C6C3B8]',
  },
}

export default function VerdictBadge({ verdict, hasConflict = false, size = 'md' }) {
  const cfg = STYLES[verdict] || STYLES.NOT_ENOUGH_INFO
  const sizing =
    size === 'sm'
      ? 'px-2 py-0.5 text-[10px] tracking-[0.08em]'
      : 'px-2.5 py-1 text-[11px] tracking-[0.09em]'

  return (
    <div className="flex flex-wrap items-center gap-2">
      <span
        className={`inline-flex items-center font-mono font-medium uppercase ${sizing} ${cfg.classes}`}
      >
        {cfg.label}
      </span>
      {hasConflict && (
        <span className="inline-flex items-center border border-[#1F4A36] bg-transparent px-2 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.08em] text-[#1F4A36]">
          Conflicting Sources
        </span>
      )}
    </div>
  )
}
