import { useEffect, useState, useCallback, useMemo } from "react"
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import {
  Route,
  Search,
  PlusCircle,
} from "lucide-react"
import { cn } from "../../utils/cn"
import type { SutranAlerta, SutranAlertasResponse } from "../../types/sutran"
import { API_BASE, authHeaders } from "../../utils/api"

const MOTIVO_CONFIG: Record<string, { label: string; icon: string; color: string }> = {
  HUMANO: { label: "Humano", icon: "👥", color: "#E65100" },
  CLIMATOLOGICO: { label: "Fenómenos Naturales", icon: "🌧️", color: "#1565C0" },
  ACCIDENTES: { label: "Accidentes", icon: "💥", color: "#D32F2F" },
  INFRAESTRUCTURA: { label: "Infraestructura", icon: "🌉", color: "#757575" },
}

const ESTADO_COLORS: Record<string, string> = {
  normal: "#22c55e",
  restringido: "#eab308",
  interrumpido: "#ef4444",
}

function createMarkerIcon(motivo: string, tipoEstado: string): L.DivIcon {
  const config = MOTIVO_CONFIG[motivo] || { label: "Otro", icon: "❓", color: "#9C27B0" }
  const borderColor = ESTADO_COLORS[tipoEstado] || "#666"
  return L.divIcon({
    html: `<div style="
      width: 32px; height: 32px;
      background: ${config.color};
      border: 3px solid ${borderColor};
      border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-size: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.3);
    ">${config.icon}</div>`,
    className: "",
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -18],
  })
}

function FitBounds({ items }: { items: SutranAlerta[] }) {
  const map = useMap()
  useEffect(() => {
    const valid = items.filter((a) => a.latitud && a.longitud)
    if (valid.length === 0) return
    const bounds = L.latLngBounds(valid.map((a) => [a.latitud, a.longitud]))
    map.fitBounds(bounds, { padding: [30, 30], maxZoom: 10 })
  }, [items, map])
  return null
}

const MOTIVOS = ["Todos", "HUMANO", "CLIMATOLOGICO", "ACCIDENTES", "INFRAESTRUCTURA"]

export function SutranPage() {
  const [data, setData] = useState<SutranAlertasResponse | null>(null)
  const [search, setSearch] = useState("")
  const [motivoFilter, setMotivoFilter] = useState("Todos")
  const [selected, setSelected] = useState<SutranAlerta | null>(null)
  const [loading, setLoading] = useState(true)
  const [importing, setImporting] = useState<number | null>(null)
  const [fechaDesde, setFechaDesde] = useState("")
  const [fechaHasta, setFechaHasta] = useState("")

  async function importToCop(alerta: SutranAlerta) {
    setImporting(alerta.id)
    try {
      await fetch(`${API_BASE}/c2/incidents`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
          title: `SUTRAN: ${alerta.evento} - ${alerta.nombre_carretera}`,
          description: alerta.evento,
          incident_type: "sutran",
          severity: alerta.tipo_estado === "interrumpido" ? "alto" : alerta.tipo_estado === "restringido" ? "medio" : "bajo",
          lat: alerta.latitud,
          lng: alerta.longitud,
          location_text: alerta.afectacion,
          external_id: alerta.id,
          status: "nuevo",
        }),
      })
    } catch { /* ignore */ }
    setImporting(null)
  }

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      if (fechaDesde) params.set("desde", fechaDesde)
      if (fechaHasta) params.set("hasta", fechaHasta)
      const qs = params.toString()
      const url = `${API_BASE}/sutran/alertas${qs ? `?${qs}` : ""}`
      const res = await fetch(url, { headers: authHeaders() })
      if (res.ok) {
        const d: SutranAlertasResponse = await res.json()
        setData(d)
      }
    } catch {
      /* ignore */
    }
    setLoading(false)
  }, [fechaDesde, fechaHasta])

  useEffect(() => { fetchData() }, [fetchData])

  const allAlertas = useMemo(() => {
    if (!data) return []
    return [...data.normal, ...data.restringido, ...data.interrumpido]
  }, [data])

  const filtered = useMemo(() => {
    let result = allAlertas
    if (search) {
      const q = search.toLowerCase()
      result = result.filter(
        (a) =>
          a.nombre_carretera.toLowerCase().includes(q) ||
          a.evento.toLowerCase().includes(q) ||
          a.ubigeo.toLowerCase().includes(q) ||
          a.codigo_via.toLowerCase().includes(q)
      )
    }
    if (motivoFilter !== "Todos") {
      result = result.filter((a) => a.motivo === motivoFilter)
    }
    return result
  }, [allAlertas, search, motivoFilter])

  const countsByMotivo: Record<string, { total: number; interrumpido: number }> = {}
  allAlertas.forEach((a) => {
    if (!countsByMotivo[a.motivo]) countsByMotivo[a.motivo] = { total: 0, interrumpido: 0 }
    countsByMotivo[a.motivo].total++
    if (a.tipo_estado === "interrumpido") countsByMotivo[a.motivo].interrumpido++
  })

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            <Route className="w-5 h-5 text-amber-500" />
            Alerta de Estado de Vía - SUTRAN
          </h1>
          <p className="text-xs text-text-secondary mt-0.5 flex items-center gap-2">
            <span>Centro de Gestión y Monitoreo (CGM)</span>
            {data?.fecha_hora_actualizacion && (
              <span className="text-blue-400">
                ↻ {data.fecha_hora_actualizacion}
              </span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs text-text-secondary">
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-green-500" />{data?.numeros.num_alertas_normal || 0}</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-yellow-500" />{data?.numeros.num_alertas_restringido || 0}</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-red-500" />{data?.numeros.num_alertas_interrumpido || 0}</span>
          <span className="font-semibold text-text-primary">{data?.total_alertas || 0} alertas</span>
        </div>
      </div>

      <div className="bg-card-primary border border-border rounded-2xl p-4">
        <div className="flex flex-wrap gap-3 items-end">
          <div className="flex-1 min-w-48">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1">
              <Search className="w-3 h-3" /> Buscar
            </label>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Carretera, evento, ubicación..."
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
              aria-label="Buscar alertas de vía"
            />
          </div>
          <div className="min-w-44">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Motivo</label>
            <select
              value={motivoFilter}
              onChange={(e) => setMotivoFilter(e.target.value)}
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
              aria-label="Filtrar por motivo"
            >
              {MOTIVOS.map((m) => (
                <option key={m} value={m}>
                  {m === "Todos" ? "Todos" : MOTIVO_CONFIG[m]?.label || m}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Fecha</label>
            <div className="flex items-center gap-1 bg-bg-primary border border-border rounded-md px-2 py-1.5">
              <input
                type="date"
                value={fechaDesde}
                onChange={(e) => setFechaDesde(e.target.value)}
                className="bg-transparent text-xs text-text-primary outline-none w-28"
                aria-label="Fecha desde"
              />
              <span className="text-text-secondary">→</span>
              <input
                type="date"
                value={fechaHasta}
                onChange={(e) => setFechaHasta(e.target.value)}
                className="bg-transparent text-xs text-text-primary outline-none w-28"
                aria-label="Fecha hasta"
              />
            </div>
          </div>
          <div>
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">&nbsp;</label>
            <button
              onClick={fetchData}
              disabled={loading}
              className="px-4 py-2 rounded-lg text-sm font-medium bg-amber-600 text-white hover:bg-amber-500 disabled:opacity-50"
            >
              {loading ? "Cargando..." : "Actualizar"}
            </button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3">
          <div className="bg-card-primary border border-border rounded-2xl overflow-hidden h-[calc(100vh-18rem)]">
            <MapContainer
              center={[-9.7, -75.0]}
              zoom={6}
              className="w-full h-full"
              zoomControl={true}
              scrollWheelZoom={true}
            >
              <TileLayer
                url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>'
              />
              <FitBounds items={filtered} />
              {filtered.map((alerta) => (
                <Marker
                  key={alerta.id}
                  position={[alerta.latitud, alerta.longitud]}
                  icon={createMarkerIcon(alerta.motivo, alerta.tipo_estado)}
                  eventHandlers={{ click: () => setSelected(alerta) }}
                >
                  <Popup className="!bg-card-primary !border-border">
                    <div className="text-xs min-w-64">
                      <div className="flex items-center justify-between mb-2">
                        <span className={cn(
                          "text-[10px] px-2 py-0.5 rounded-full font-medium",
                          alerta.tipo_estado === "interrumpido" ? "bg-red-500/20 text-red-400" :
                          alerta.tipo_estado === "restringido" ? "bg-yellow-500/20 text-yellow-400" :
                          "bg-green-500/20 text-green-400"
                        )}>
                          {alerta.tipo_estado === "interrumpido" ? "🔴 INTERRUMPIDO" :
                           alerta.tipo_estado === "restringido" ? "🟡 RESTRINGIDO" :
                           "🟢 NORMAL"}
                        </span>
                        <span className="text-[10px] text-text-secondary">#{alerta.id}</span>
                      </div>
                      <p className="font-semibold text-text-primary mb-1">
                        {MOTIVO_CONFIG[alerta.motivo]?.icon} {alerta.motivo}
                      </p>
                      <p className="text-text-secondary text-[10px] mb-2">{alerta.evento}</p>
                      <p className="text-text-secondary">
                        <span className="font-medium">Vía:</span> {alerta.nombre_carretera}
                      </p>
                      <p className="text-text-secondary">
                        <span className="font-medium">Código:</span> {alerta.codigo_via}
                      </p>
                      <p className="text-text-secondary">
                        <span className="font-medium">Ubicación:</span> {alerta.afectacion}
                      </p>
                      <p className="text-text-secondary">
                        <span className="font-medium">Ubigeo:</span> {alerta.ubigeo}
                      </p>
                      <p className="text-text-secondary mt-1">
                        <span className="font-medium">Fuente:</span> {alerta.fuente}
                      </p>
                      <p className="text-text-secondary">
                        <span className="font-medium">Fecha evento:</span> {alerta.fecha_evento}
                      </p>
                      {(alerta.cant_pasajeros > 0 || alerta.cant_mercancias > 0) && (
                        <div className="mt-2 text-[10px]">
                          {alerta.cant_pasajeros > 0 && (
                            <span className="inline-block px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-400 mr-1">
                              🚌 {alerta.cant_pasajeros} pasajeros
                            </span>
                          )}
                          {alerta.cant_mercancias > 0 && (
                            <span className="inline-block px-1.5 py-0.5 rounded bg-orange-500/10 text-orange-400">
                              🚛 {alerta.cant_mercancias} mercancías
                            </span>
                          )}
                        </div>
                      )}
                      <button
                        onClick={() => importToCop(alerta)}
                        disabled={importing === alerta.id}
                        className="mt-2 w-full flex items-center justify-center gap-1 py-1 text-[10px] font-medium bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 disabled:opacity-50 transition-colors"
                      >
                        <PlusCircle className="w-3 h-3" />
                        {importing === alerta.id ? "Importando..." : "Importar a COP"}
                      </button>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>
        </div>

        <div className="space-y-3 overflow-y-auto max-h-[calc(100vh-18rem)]">
          {selected && (
            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Alerta seleccionada</h4>
              <div className="space-y-1.5 text-xs text-text-secondary">
                <p>
                  <span className={cn(
                    "inline-block text-[10px] px-2 py-0.5 rounded-full",
                    selected.tipo_estado === "interrumpido" ? "bg-red-500/20 text-red-400" :
                    selected.tipo_estado === "restringido" ? "bg-yellow-500/20 text-yellow-400" :
                    "bg-green-500/20 text-green-400"
                  )}>{selected.estado}</span>
                </p>
                <p className="text-text-primary font-medium mt-1">
                  {MOTIVO_CONFIG[selected.motivo]?.icon} {MOTIVO_CONFIG[selected.motivo]?.label}
                </p>
                <p>{selected.evento}</p>
                <p><span className="text-text-primary">Vía:</span> {selected.nombre_carretera}</p>
                <p><span className="text-text-primary">Código:</span> {selected.codigo_via}</p>
                <p><span className="text-text-primary">Km:</span> {selected.afectacion}</p>
                <p><span className="text-text-primary">Ubicación:</span> {selected.ubigeo}</p>
                <p><span className="text-text-primary">Fuente:</span> {selected.fuente}</p>
                <p><span className="text-text-primary">Fecha:</span> {selected.fecha_evento}</p>
                <p><span className="text-text-primary">Actualización:</span> {selected.fecha_actualizacion}</p>
              </div>
            </div>
          )}

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-2">Resumen por motivo</h4>
            <div className="space-y-1.5">
              {Object.entries(MOTIVO_CONFIG).map(([key, cfg]) => (
                <div key={key} className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5">
                    <span>{cfg.icon}</span>
                    <span className="text-text-secondary">{cfg.label}</span>
                  </span>
                  <div className="flex items-center gap-2">
                    {countsByMotivo[key]?.interrumpido > 0 && (
                      <span className="text-red-400 text-[10px]">{countsByMotivo[key].interrumpido} int.</span>
                    )}
                    <span className="text-text-primary font-medium">{countsByMotivo[key]?.total || 0}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-2">Alertas recientes</h4>
            <div className="space-y-1 max-h-60 overflow-y-auto">
              {filtered.slice(0, 20).map((a) => (
                <button
                  key={a.id}
                  onClick={() => setSelected(a)}
                  className={cn(
                    "w-full text-left p-2 rounded-lg text-xs transition-all",
                    selected?.id === a.id
                      ? "bg-amber-600/10 border border-amber-600/20"
                      : "hover:bg-bg-primary"
                  )}
                >
                  <div className="flex items-center gap-1.5">
                    <span>{MOTIVO_CONFIG[a.motivo]?.icon || "❓"}</span>
                    <span className="text-text-primary truncate flex-1">{a.codigo_via}</span>
                    <span className={cn(
                      "text-[8px] px-1 py-0.5 rounded",
                      a.tipo_estado === "interrumpido" ? "bg-red-500/10 text-red-400" :
                      a.tipo_estado === "restringido" ? "bg-yellow-500/10 text-yellow-400" :
                      "bg-green-500/10 text-green-400"
                    )}>
                      {a.tipo_estado === "interrumpido" ? "INT" : a.tipo_estado === "restringido" ? "RES" : "NOR"}
                    </span>
                  </div>
                  <p className="text-text-secondary truncate mt-0.5">{a.evento}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
