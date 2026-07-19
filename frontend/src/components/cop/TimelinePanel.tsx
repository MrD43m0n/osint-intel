import { useCopStore } from "../../store/useCopStore"

export function TimelinePanel() {
  const timeline = useCopStore((s) => s.timeline)

  if (timeline.length === 0) return null

  return (
    <div className="bg-bg-secondary border border-border rounded-xl p-3">
      <h3 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider mb-2">Línea de Tiempo</h3>
      <div className="flex gap-3 overflow-x-auto pb-1">
        {timeline.slice(0, 30).map((entry) => (
          <div key={entry.id} className="flex items-start gap-2 min-w-[180px] shrink-0">
            <div className="w-1.5 h-1.5 rounded-full bg-blue-500 mt-1.5 shrink-0" />
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] font-mono text-text-secondary">{new Date(entry.created_at).toLocaleTimeString("es-PE")}</span>
                {entry.operator && <span className="text-[9px] text-blue-400">@{entry.operator}</span>}
              </div>
              <p className="text-[10px] text-text-primary font-medium">{entry.action}</p>
              {entry.description && (
                <p className="text-[9px] text-text-secondary mt-0.5 line-clamp-2">{entry.description}</p>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
