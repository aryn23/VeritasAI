import { CheckCircle2, XCircle, HelpCircle, AlertTriangle } from 'lucide-react'

const STYLES = {
  SUPPORTS: {
    label: 'SUPPORTS',
    classes: 'bg-emerald-500/15 text-emerald-300 ring-emerald-500/30',
    Icon: CheckCircle2,
  },
  REFUTES: {
    label: 'REFUTES',
    classes: 'bg-rose-500/15 text-rose-300 ring-rose-500/30',
    Icon: XCircle,
  },
  NOT_ENOUGH_INFO: {
    label: 'NOT ENOUGH INFO',
    classes: 'bg-amber-500/15 text-amber-300 ring-amber-500/30',
    Icon: HelpCircle,
  },
}

export default function VerdictBadge({ verdict, hasConflict = false, size = 'md' }) {
  const cfg = STYLES[verdict] || STYLES.NOT_ENOUGH_INFO
  const Icon = cfg.Icon
  const sizing = size === 'sm' ? 'px-2 py-0.5 text-xs gap-1' : 'px-3 py-1 text-sm gap-1.5'

  return (
    <div className="flex flex-wrap items-center gap-2">
      <span
        className={`inline-flex items-center rounded-full font-semibold ring-1 ${sizing} ${cfg.classes}`}
      >
        <Icon className={size === 'sm' ? 'h-3.5 w-3.5' : 'h-4 w-4'} />
        {cfg.label}
      </span>
      {hasConflict && (
        <span className="inline-flex items-center gap-1 rounded-full bg-orange-500/15 px-2.5 py-0.5 text-xs font-medium text-orange-300 ring-1 ring-orange-500/30">
          <AlertTriangle className="h-3.5 w-3.5" />
          Conflicting Evidence
        </span>
      )}
    </div>
  )
}
