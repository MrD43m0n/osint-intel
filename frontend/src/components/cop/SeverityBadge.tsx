import { cn } from "../../utils/cn"
import type { Severity } from "../../types/cop"
import { SEVERITY_COLORS, SEVERITY_BG } from "../../types/cop"

interface Props {
  severity: Severity
  className?: string
}

const LABELS: Record<Severity, string> = {
  critico: "Crítico",
  alto: "Alto",
  medio: "Medio",
  bajo: "Bajo",
  informativo: "Info",
}

export function SeverityBadge({ severity, className }: Props) {
  return (
    <span
      className={cn("inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase tracking-wider", className)}
      style={{ backgroundColor: SEVERITY_BG[severity], color: SEVERITY_COLORS[severity] }}
    >
      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: SEVERITY_COLORS[severity] }} />
      {LABELS[severity]}
    </span>
  )
}
