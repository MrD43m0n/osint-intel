import { useCallback, useEffect, useState } from "react"
import { useCopStore } from "../../store/useCopStore"
import { useWebSocketStore } from "../../store/useWebSocketStore"
import { useAuthStore } from "../../store/useAuthStore"
import { ResizeHandle } from "../cop/ResizeHandle"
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
import { CreateIncidentModal } from "../cop/CreateIncidentModal"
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
  const [showCreateIncident, setShowCreateIncident] = useState(false)
  const rolUsuario = useAuthStore((s) => s.user?.role)
  const puedeCrearIncidente = rolUsuario === "admin" || rolUsuario === "analyst"

  const layoutKey = useCallback(
    () => `cop-layout-${useAuthStore.getState().user?.username ?? "anon"}`,
    []
  )
  const loadLayout = useCallback(
    (key: string, fallback: number): number => {
      try {
        const raw = localStorage.getItem(layoutKey())
        if (!raw) return fallback
        const v = JSON.parse(raw)[key]
        return typeof v === "number" && v > 0 ? v : fallback
      } catch {
        return fallback
      }
    },
    [layoutKey]
  )

  const [leftWidth, setLeftWidth] = useState(() => loadLayout("leftWidth", 224))
  const [rightWidth, setRightWidth] = useState(() => loadLayout("rightWidth", 320))
  const [mapHeight, setMapHeight] = useState(() =>
    loadLayout("mapHeight", Math.round(window.innerHeight * 0.55) || 440)
  )

  useEffect(() => {
    const key = layoutKey()
    const value = { leftWidth, rightWidth, mapHeight }
    try {
      localStorage.setItem(key, JSON.stringify(value))
    } catch {
      // storage unavailable — ignore
    }
  }, [leftWidth, rightWidth, mapHeight, layoutKey])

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
  }, [fetchAll, fetchIncidents, wsConnect, wsDisconnect])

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

  const rightPanelScrollHeight = isFullscreen
    ? "calc(100vh - 180px)"
    : `calc(${mapHeight}px + 20px)`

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
        <div className="shrink-0 space-y-2" style={{ width: leftWidth }}>
          <LayerControlPanel />
          <button
            onClick={() => { setEditAsset(null); setShowAssetManager(true) }}
            className="w-full flex items-center justify-center gap-1.5 px-3 py-2 text-[10px] font-medium bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 transition-colors"
          >
            Gestionar Activos Críticos
          </button>
          {puedeCrearIncidente && (
            <button
              onClick={() => setShowCreateIncident(true)}
              className="w-full flex items-center justify-center gap-1.5 px-3 py-2 text-[10px] font-medium bg-purple-600/20 text-purple-400 rounded-lg hover:bg-purple-600/30 transition-colors"
            >
              Nuevo incidente
            </button>
          )}
        </div>

        <ResizeHandle
          direction="vertical"
          initialSize={leftWidth}
          onResize={setLeftWidth}
          min={160}
          max={420}
        />

        <div className="flex-1 flex flex-col gap-2 min-w-0">
          <div
            className="rounded-xl overflow-hidden border border-border relative"
            style={{ height: isFullscreen ? "calc(100vh - 0px)" : mapHeight, isolation: "isolate" }}
          >
            <CopMap incidents={incidents} onEditAsset={(a) => { setEditAsset(a); setShowAssetManager(true) }} />
          </div>
          {!isFullscreen && (
            <ResizeHandle
              direction="horizontal"
              initialSize={mapHeight}
              onResize={setMapHeight}
              min={220}
              max={Math.max(320, window.innerHeight - 240)}
            />
          )}
          {!isFullscreen && <TimelinePanel />}
          {!isFullscreen && <ResourcesPanel />}
        </div>

        <CriticalAssetManager
          open={showAssetManager}
          onClose={() => { setShowAssetManager(false); setEditAsset(null) }}
          initialEditAsset={editAsset}
        />

        {showCreateIncident && (
          <CreateIncidentModal onClose={() => setShowCreateIncident(false)} />
        )}

        <ResizeHandle
          direction="vertical"
          initialSize={rightWidth}
          onResize={setRightWidth}
          min={260}
          max={560}
        />

        <div className="shrink-0 space-y-2" style={{ width: rightWidth }}>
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
          <div className="overflow-y-auto" style={{ maxHeight: rightPanelScrollHeight }}>
            {rightPanelContent()}
          </div>
        </div>
      </div>
    </div>
  )
}
