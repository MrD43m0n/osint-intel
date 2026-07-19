import { useEffect, useState } from "react"
import { useCopStore } from "../../store/useCopStore"
import { useWebSocketStore } from "../../store/useWebSocketStore"
import { CopMap } from "../cop/CopMap"
import { LayerControlPanel } from "../cop/LayerControlPanel"
import { IncidentDetailDrawer } from "../cop/IncidentDetailDrawer"
import { TimelinePanel } from "../cop/TimelinePanel"
import { ResourcesPanel } from "../cop/ResourcesPanel"
import { CopToolbar } from "../cop/CopToolbar"
import { LiveAlertToast } from "../cop/LiveAlertToast"
import { CommandKpiCards } from "../cop/CommandKpiCards"
import { RiskScorePanel } from "../cop/RiskScorePanel"
import { CorrelationPanel } from "../cop/CorrelationPanel"
import { DecisionLogPanel } from "../cop/DecisionLogPanel"
import { CriticalAssetManager } from "../cop/CriticalAssetManager"
import type { CopCriticalAsset } from "../../types/cop"

export function CopPage() {
  const {
    incidents, fetchAll, fetchIncidents, kpis, wsConnected, selectedIncident,
  } = useCopStore()
  const wsConnect = useWebSocketStore((s) => s.connect)
  const wsDisconnect = useWebSocketStore((s) => s.disconnect)

  const [isFullscreen, setIsFullscreen] = useState(false)
  const [showRightPanel, setShowRightPanel] = useState<"detail" | "risk" | "correlation" | "decisions">("detail")
  const [showAssetManager, setShowAssetManager] = useState(false)
  const [editAsset, setEditAsset] = useState<CopCriticalAsset | null>(null)

  useEffect(() => {
    fetchAll()
    wsConnect()
    const interval = setInterval(() => {
      fetchIncidents()
    }, 30000)
    return () => {
      clearInterval(interval)
      wsDisconnect()
    }
  }, [])

  const mapHeight = isFullscreen ? "calc(100vh - 0px)" : undefined

  const rightPanelContent = () => {
    if (!selectedIncident) {
      return (
        <div className="space-y-4">
          <CorrelationPanel />
        </div>
      )
    }

    switch (showRightPanel) {
      case "risk":
        return <RiskScorePanel incidentId={selectedIncident.id} />
      case "decisions":
        return <DecisionLogPanel incidentId={selectedIncident.id} />
      case "correlation":
        return <CorrelationPanel />
      default:
        return <IncidentDetailDrawer />
    }
  }

  return (
    <div className={isFullscreen ? "fixed inset-0 z-50 bg-bg-primary flex flex-col" : "flex flex-col gap-2 pb-4"}>
      <LiveAlertToast />

      {!isFullscreen && <CommandKpiCards kpis={kpis} />}

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <h2 className="text-sm font-bold text-text-primary uppercase tracking-wider">Puesto de Comando — COP</h2>
          <div className="flex items-center gap-1 px-2 py-0.5 rounded-full text-[9px] border"
            style={{
              backgroundColor: wsConnected ? "#10B98120" : "#EF444420",
              borderColor: wsConnected ? "#10B98140" : "#EF444440",
              color: wsConnected ? "#10B981" : "#EF4444",
            }}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${wsConnected ? "bg-green-500" : "bg-red-500"} ${wsConnected ? "animate-pulse" : ""}`} />
            {wsConnected ? "En vivo" : "Desconectado"}
          </div>
          <span className="text-[10px] text-text-secondary ml-1">{incidents.length} incidentes activos</span>
        </div>
      </div>

      <CopToolbar onToggleFullscreen={() => setIsFullscreen(!isFullscreen)} isFullscreen={isFullscreen} />

      <div className="flex gap-2">
        <div className="w-56 shrink-0 space-y-2">
          <LayerControlPanel />
          <button
            onClick={() => { setEditAsset(null); setShowAssetManager(true) }}
            className="w-full flex items-center justify-center gap-1.5 px-3 py-2 text-[10px] font-medium bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 transition-colors"
          >
            Gestionar Activos Críticos
          </button>
        </div>

        <div className="flex-1 flex flex-col gap-2 min-w-0">
          <div className="rounded-xl overflow-hidden border border-border relative" style={{ height: mapHeight || '55vh', isolation: 'isolate' }}>
            <CopMap incidents={incidents} onEditAsset={(a) => { setEditAsset(a); setShowAssetManager(true) }} />
          </div>
          {!isFullscreen && <TimelinePanel />}
          {!isFullscreen && <ResourcesPanel />}
        </div>

        <CriticalAssetManager
          open={showAssetManager}
          onClose={() => { setShowAssetManager(false); setEditAsset(null) }}
          initialEditAsset={editAsset}
        />

        <div className="w-80 shrink-0 space-y-2">
          {selectedIncident && (
            <div className="flex gap-1 bg-card-primary p-1 rounded-lg border border-border">
              {(["detail", "risk", "decisions", "correlation"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setShowRightPanel(tab)}
                  aria-label={tab === "detail" ? "Detalle" : tab === "risk" ? "Riesgo" : tab === "decisions" ? "Log" : "Corr"}
                  className={`flex-1 text-[9px] py-1 px-1.5 rounded-md transition-colors uppercase tracking-wider font-medium ${
                    showRightPanel === tab
                      ? "bg-blue-600/20 text-blue-400"
                      : "text-text-secondary hover:text-text-primary"
                  }`}
                >
                  {tab === "detail" ? "Detalle" : tab === "risk" ? "Riesgo" : tab === "decisions" ? "Log" : "Corr"}
                </button>
              ))}
            </div>
          )}
          <div className="max-h-[calc(55vh+20px)] overflow-y-auto">
            {rightPanelContent()}
          </div>
        </div>
      </div>
    </div>
  )
}
