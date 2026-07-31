import { useCopStore } from "../../store/useCopStore"
import { cn } from "../../utils/cn"
import { CheckCircle, XCircle } from "lucide-react"

export function RecommendationsPanel() {
  const recommendations = useCopStore((s) => s.recommendations)
  const selectedIncident = useCopStore((s) => s.selectedIncident)
  const dismissRecommendation = useCopStore((s) => s.dismissRecommendation)

  if (!selectedIncident || recommendations.length === 0) return null

  return (
    <div className="bg-bg-secondary border border-border rounded-xl p-3">
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider">Recomendaciones</h3>
        <span className="text-[9px] text-text-secondary">{recommendations.filter((r) => !r.is_applied).length} pendientes</span>
      </div>
      <div className="space-y-1">
        {recommendations.map((rec) => (
          <div
            key={rec.id}
            className={cn(
              "p-2 rounded-lg border text-xs transition-all",
              rec.priority === "alta" ? "border-risk-critical/30 bg-risk-critical/5" : "border-border bg-card-primary",
              rec.is_applied && "opacity-50"
            )}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className={cn(
                  "w-1.5 h-1.5 rounded-full shrink-0",
                  rec.priority === "alta" ? "bg-risk-critical" : rec.priority === "media" ? "bg-yellow-500" : "bg-text-secondary"
                )} />
                <span className={cn("font-medium text-text-primary", rec.is_applied && "line-through")}>{rec.title}</span>
              </div>
              {rec.is_applied ? (
                <CheckCircle className="w-3 h-3 text-green-500 shrink-0" />
              ) : (
                <button onClick={() => dismissRecommendation(rec.id)} className="text-text-secondary hover:text-text-primary" aria-label="Descartar recomendación">
                  <XCircle className="w-3 h-3" />
                </button>
              )}
            </div>
            <p className="text-[10px] text-text-secondary mt-1">{rec.description}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
