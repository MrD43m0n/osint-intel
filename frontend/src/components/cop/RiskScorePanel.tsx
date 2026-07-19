import { useState } from "react"
import { useRiskStore } from "../../store/useRiskStore"

interface Props {
  incidentId: string
}

export function RiskScorePanel({ incidentId }: Props) {
  const { currentRisk, evaluateRisk, isLoading } = useRiskStore()
  const [showDetail, setShowDetail] = useState(false)

  const handleEvaluate = () => {
    evaluateRisk(incidentId)
  }

  const severityColor = (sev: string) => {
    switch (sev) {
      case "critico": return "text-red-400"
      case "alto": return "text-orange-400"
      case "medio": return "text-yellow-400"
      case "bajo": return "text-blue-400"
      default: return "text-gray-400"
    }
  }

  const severityBg = (sev: string) => {
    switch (sev) {
      case "critico": return "bg-red-500/10 border-red-500/30"
      case "alto": return "bg-orange-500/10 border-orange-500/30"
      case "medio": return "bg-yellow-500/10 border-yellow-500/30"
      case "bajo": return "bg-blue-500/10 border-blue-500/30"
      default: return "bg-gray-500/10 border-gray-500/30"
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
          Evaluación de Riesgo
        </h3>
        <button
          onClick={handleEvaluate}
          disabled={isLoading}
          className="text-[10px] px-2 py-1 bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 disabled:opacity-50 transition-colors"
        >
          {isLoading ? "Evaluando..." : "Evaluar"}
        </button>
      </div>

      {currentRisk && (
        <div className={`p-3 rounded-xl border ${severityBg(currentRisk.severity)}`}>
          <div className="flex items-center justify-between mb-2">
            <span className={`text-lg font-bold ${severityColor(currentRisk.severity)}`}>
              {currentRisk.risk_score}/100
            </span>
            <span className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${severityColor(currentRisk.severity)} bg-current/10`}>
              {currentRisk.severity.toUpperCase()}
            </span>
          </div>

          <div className="flex items-center gap-2 text-[10px] text-text-secondary mb-2">
            <div className="flex-1 bg-bg-primary rounded-full h-1.5">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{
                  width: `${currentRisk.confidence * 100}%`,
                  backgroundColor: currentRisk.confidence > 0.7 ? "#10B981" : currentRisk.confidence > 0.4 ? "#F59E0B" : "#EF4444",
                }}
              />
            </div>
            <span>Confianza: {Math.round(currentRisk.confidence * 100)}%</span>
          </div>

          <p className="text-xs text-text-secondary">{currentRisk.risk_summary}</p>

          {currentRisk.recommendation && (
            <div className="mt-2 p-2 bg-blue-500/5 rounded-lg text-xs text-blue-400">
              {currentRisk.recommendation}
            </div>
          )}

          <button
            onClick={() => setShowDetail(!showDetail)}
            className="mt-2 text-[10px] text-blue-400 hover:text-blue-300"
          >
            {showDetail ? "Ocultar señales" : "Ver señales"}
          </button>

          {showDetail && currentRisk.signals && (
            <div className="mt-2 space-y-1">
              {currentRisk.signals.map((sig, i) => (
                <div key={i} className="text-[10px] p-1.5 bg-bg-primary rounded-lg">
                  <div className="flex justify-between items-center">
                    <span className="text-text-primary font-medium">{sig.signal_name}</span>
                    <span className={`font-bold ${
                      sig.score >= 70 ? "text-red-400" : sig.score >= 50 ? "text-yellow-400" : "text-green-400"
                    }`}>
                      {sig.score}
                    </span>
                  </div>
                  <p className="text-text-secondary mt-0.5">{sig.reason}</p>
                  {sig.evidence.length > 0 && (
                    <ul className="list-disc list-inside text-text-secondary mt-0.5">
                      {sig.evidence.map((ev, j) => (
                        <li key={j}>{ev}</li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {!currentRisk && (
        <div className="p-3 bg-bg-primary rounded-lg text-[10px] text-text-secondary text-center">
          Presione "Evaluar" para calcular el riesgo
        </div>
      )}
    </div>
  )
}
