import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, cleanup } from "@testing-library/react"
import { CopPage } from "./CopPage"
import { useCopStore } from "../../store/useCopStore"
import { useWebSocketStore } from "../../store/useWebSocketStore"
import { useAuthStore } from "../../store/useAuthStore"

// CopPage orquesta muchos paneles (incluido un mapa Leaflet real). Para un test de
// render/integración aislado, se mockean los paneles hijos y se deja sólo la lógica
// de montaje/orquestación de CopPage bajo prueba.
vi.mock("../cop/CopMap", () => ({ CopMap: () => <div data-testid="cop-map" /> }))
vi.mock("../cop/LayerControlPanel", () => ({ LayerControlPanel: () => <div data-testid="layer-control" /> }))
vi.mock("../cop/IncidentDetailDrawer", () => ({ IncidentDetailDrawer: () => <div data-testid="incident-detail" /> }))
vi.mock("../cop/TimelinePanel", () => ({ TimelinePanel: () => <div data-testid="timeline" /> }))
vi.mock("../cop/ResourcesPanel", () => ({ ResourcesPanel: () => <div data-testid="resources-panel" /> }))
vi.mock("../cop/CopToolbar", () => ({ CopToolbar: () => <div data-testid="cop-toolbar" /> }))
vi.mock("../cop/LiveAlertToast", () => ({ LiveAlertToast: () => <div data-testid="live-alert-toast" /> }))
vi.mock("../cop/CommandKpiCards", () => ({ CommandKpiCards: () => <div data-testid="command-kpi-cards" /> }))
vi.mock("../cop/RiskScorePanel", () => ({ RiskScorePanel: () => <div data-testid="risk-score-panel" /> }))
vi.mock("../cop/CorrelationPanel", () => ({ CorrelationPanel: () => <div data-testid="correlation-panel" /> }))
vi.mock("../cop/DecisionLogPanel", () => ({ DecisionLogPanel: () => <div data-testid="decision-log-panel" /> }))
vi.mock("../cop/CriticalAssetManager", () => ({ CriticalAssetManager: () => <div data-testid="critical-asset-manager" /> }))
vi.mock("../cop/ResizeHandle", () => ({ ResizeHandle: () => <div data-testid="resize-handle" /> }))

const copInitialState = {
  incidents: [],
  selectedIncident: null,
  kpis: null,
  wsConnected: false,
}

describe("CopPage", () => {
  beforeEach(() => {
    useCopStore.setState({ ...copInitialState })
    useAuthStore.setState({ user: null, token: null, refreshToken: null })
    vi.restoreAllMocks()
  })

  it("renderiza el encabezado del puesto de comando y el estado de conexión", () => {
    render(<CopPage />)
    expect(screen.getByText("Puesto de Comando — COP")).toBeInTheDocument()
    expect(screen.getByText("Desconectado")).toBeInTheDocument()
    expect(screen.getByText("0 incidentes activos")).toBeInTheDocument()
  })

  it("al montar llama a fetchAll() del store COP y a connect() del store de WebSocket", () => {
    const fetchAllSpy = vi.fn().mockResolvedValue(undefined)
    const connectSpy = vi.fn()
    useCopStore.setState({ fetchAll: fetchAllSpy })
    useWebSocketStore.setState({ connect: connectSpy })

    render(<CopPage />)

    expect(fetchAllSpy).toHaveBeenCalledTimes(1)
    expect(connectSpy).toHaveBeenCalledTimes(1)
  })

  it("al desmontar llama a disconnect() del store de WebSocket", () => {
    const disconnectSpy = vi.fn()
    useWebSocketStore.setState({ connect: vi.fn(), disconnect: disconnectSpy })

    const { unmount } = render(<CopPage />)
    unmount()

    expect(disconnectSpy).toHaveBeenCalledTimes(1)
  })

  it("muestra el contador de incidentes activos según el store", () => {
    useCopStore.setState({ incidents: [{ id: "1" }, { id: "2" }] as never })
    render(<CopPage />)
    expect(screen.getByText("2 incidentes activos")).toBeInTheDocument()
    cleanup()
  })
})
