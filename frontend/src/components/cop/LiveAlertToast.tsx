import { useEffect, useState } from "react"
import { useWebSocketStore } from "../../store/useWebSocketStore"
import { X, AlertTriangle, AlertCircle, Info } from "lucide-react"

interface AlertToast {
  id: string
  type: string
  title: string
  message: string
  severity: string
  timestamp: number
}

export function LiveAlertToast() {
  const [alerts, setAlerts] = useState<AlertToast[]>([])

  // Suscripción al store: cada evento nuevo se convierte en aviso sin copiar estado en el cuerpo del efecto (PR-34).
  // A diferencia del efecto anterior, un evento ya existente al montar no genera un aviso.
  useEffect(() => useWebSocketStore.subscribe((state, prev) => {
    const lastEvent = state.lastEvent
    if (!lastEvent || lastEvent === prev.lastEvent) return

    // Solo avisos que piden atención: alertas de riesgo alto o crítico y nuevos incidentes.
    // new_alert trae sus campos en la raíz del mensaje (PR-77).
    const isAlert = lastEvent.type === "new_alert" && (lastEvent.severity === "alto" || lastEvent.severity === "critico")
    if (!isAlert && lastEvent.type !== "new_incident") return

    const data: Record<string, unknown> = lastEvent.type === "new_alert" ? lastEvent : (lastEvent.data ?? {})
    const newAlert: AlertToast = {
      id: `alert-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      type: lastEvent.type,
      title: (data.title as string) || lastEvent.type.replace(/_/g, " "),
      message: (data.message as string) || "",
      severity: (data.severity as string) || "info",
      timestamp: Date.now(),
    }
    setAlerts((prev) => [newAlert, ...prev].slice(0, 5))
  }), [])

  const dismissAlert = (id: string) => {
    setAlerts((prev) => prev.filter((a) => a.id !== id))
  }

  const iconForSeverity = (sev: string) => {
    switch (sev) {
      case "critico":
        return <AlertTriangle className="w-4 h-4 text-red-400" />
      case "alto":
        return <AlertCircle className="w-4 h-4 text-orange-400" />
      default:
        return <Info className="w-4 h-4 text-blue-400" />
    }
  }

  if (alerts.length === 0) return null

  return (
    <div className="fixed bottom-4 right-4 z-[9999] space-y-2 max-w-sm">
      {alerts.map((alert) => (
        <div
          key={alert.id}
          className={`p-3 rounded-xl border shadow-lg backdrop-blur-lg animate-in slide-in-from-right ${
            alert.severity === "critico"
              ? "bg-red-900/80 border-red-500/50"
              : alert.severity === "alto"
              ? "bg-orange-900/80 border-orange-500/50"
              : "bg-blue-900/80 border-blue-500/50"
          }`}
        >
          <div className="flex items-start gap-2">
            {iconForSeverity(alert.severity)}
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-text-primary">{alert.title}</p>
              {alert.message && (
                <p className="text-[10px] text-text-secondary mt-0.5 line-clamp-2">{alert.message}</p>
              )}
            </div>
            <button
              onClick={() => dismissAlert(alert.id)}
              className="shrink-0 text-text-secondary hover:text-text-primary"
              aria-label="Descartar alerta"
            >
              <X className="w-3 h-3" />
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}
