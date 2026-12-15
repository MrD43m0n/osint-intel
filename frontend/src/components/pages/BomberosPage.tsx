import { useEffect, useState, useCallback } from "react"
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import { Flame, Search, PlusCircle } from "lucide-react"
import { cn } from "../../utils/cn"
import type { BomberoIncident, BomberoResponse } from "../../types/bomberos"
import { API_BASE, authHeaders } from "../../utils/api"

const TYPE_ICONS: Record<string, { icon: string; color: string; bg: string }> = {
  "Emergencia Médica": { icon: "🚑", color: "#1565C0", bg: "#1565C020" },
  "Accidente Vehicular": { icon: "🚗", color: "#E65100", bg: "#E6510020" },
  "Incendio": { icon: "🔥", color: "#D32F2F", bg: "#D32F2F20" },
  "Materiales Peligrosos": { icon: "☣️", color: "#757575", bg: "#75757520" },
  "Rescate": { icon: "🦺", color: "#FFD600", bg: "#FFD60020" },
  "Servicio Especial": { icon: "⭐", color: "#40C4FF", bg: "#40C4FF20" },
}

function createMarkerIcon(type: string): L.DivIcon {
  const info = TYPE_ICONS[type] || { icon: "🆘", color: "#9C27B0", bg: "#9C27B020" }
  return L.divIcon({
    html: `<div style="
      width: 36px; height: 36px;
      background: ${info.color};
      border: 3px solid white;
      border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-size: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.3);
    ">${info.icon}</div>`,
    className: "",
    iconSize: [36, 36],
    iconAnchor: [18, 18],
    popupAnchor: [0, -20],
  })
}

function FitBounds({ incidents }: { incidents: BomberoIncident[] }) {
  const map = useMap()
  useEffect(() => {
    const valid = incidents.filter((i) => i.lat && i.lng)
    if (valid.length === 0) return
    const bounds = L.latLngBounds(valid.map((i) => [i.lat!, i.lng!]))
    map.fitBounds(bounds, { padding: [30, 30], maxZoom: 12 })
  }, [incidents, map])
  return null
}

const STATUS_OPTIONS = ["Todos", "ATENDIENDO", "CERRADO"]
const TYPE_OPTIONS = ["Todos", ...Object.keys(TYPE_ICONS)]

export function BomberosPage() {
  const [incidents, setIncidents] = useState<BomberoIncident[]>([])
  const [filtered, setFiltered] = useState<BomberoIncident[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState("")
  const [statusFilter, setStatusFilter] = useState("Todos")
  const [typeFilter, setTypeFilter] = useState("Todos")
  const [selected, setSelected] = useState<BomberoIncident | null>(null)
  const [fechaDesde, setFechaDesde] = useState("")
  const [fechaHasta, setFechaHasta] = useState("")

  const [importing, setImporting] = useState<string | null>(null)

  async function importToCop(inc: BomberoIncident) {
    setImporting(inc.id)
    try {
      await fetch(`${API_BASE}/c2/incidents`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
          title: `${inc.tipo} - ${inc.distrito}`,
          description: inc.detalle,
          incident_type: "bomberos",
          severity: inc.estado === "ATENDIENDO" ? "alto" : "medio",
          lat: inc.lat,
          lng: inc.lng,
          location_text: `${inc.direccion}, ${inc.distrito}`,
          source_url: "",
          external_id: inc.id,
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
      params.set("min_coords", "true")
      params.set("limit", "500")
      if (fechaDesde) params.set("desde", fechaDesde)
      if (fechaHasta) params.set("hasta", fechaHasta)
      const res = await fetch(`${API_BASE}/bomberos/incidents?${params}`, { headers: authHeaders() })
      if (!res.ok) throw new Error("Error fetching data")
      const data: BomberoResponse = await res.json()
      setIncidents(data.incidents)
    } catch {
      setIncidents([])
    }
    setLoading(false)
  }, [fechaDesde, fechaHasta])

  useEffect(() => { fetchData() }, [fetchData])

  useEffect(() => {
    let result = [...incidents]
    if (search) {
      const q = search.toLowerCase()
      result = result.filter(
        (i) =>
          i.direccion.toLowerCase().includes(q) ||
          i.distrito.toLowerCase().includes(q) ||
          i.detalle.toLowerCase().includes(q) ||
          i.id.includes(q)
      )
    }
    if (statusFilter !== "Todos") {
      result = result.filter((i) => i.estado === statusFilter)
    }
    if (typeFilter !== "Todos") {
      result = result.filter((i) => i.tipo === typeFilter)
    }
    setFiltered(result)
  }, [incidents, search, statusFilter, typeFilter])

  const typeCounts: Record<string, number> = {}
  const statusCounts: Record<string, number> = {}
  incidents.forEach((i) => {
    typeCounts[i.tipo] = (typeCounts[i.tipo] || 0) + 1
    statusCounts[i.estado] = (statusCounts[i.estado] || 0) + 1
  })

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            <Flame className="w-5 h-5 text-red-500" />
            Emergencias Bomberos - Últimas 24h
          </h1>
          <p className="text-xs text-text-secondary mt-0.5">
            Cuerpo General de Bomberos Voluntarios del Perú · Datos en tiempo real
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs text-text-secondary">
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-red-500" />{statusCounts["ATENDIENDO"] || 0} activas</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-gray-500" />{statusCounts["CERRADO"] || 0} cerradas</span>
          <span className="font-semibold text-text-primary">{incidents.length} incidentes</span>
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
              placeholder="Dirección, distrito, ID..."
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
              aria-label="Buscar incidentes de bomberos"
            />
          </div>
          <div className="min-w-36">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Estado</label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
              aria-label="Filtrar por estado"
            >
              {STATUS_OPTIONS.map((o) => (
                <option key={o} value={o}>{o}</option>
              ))}
            </select>
          </div>
          <div className="min-w-44">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Tipo</label>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
              aria-label="Filtrar por tipo"
            >
              {TYPE_OPTIONS.map((o) => (
                <option key={o} value={o}>{o}</option>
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
              className="px-4 py-2 rounded-lg text-sm font-medium bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-50"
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
              center={[-12.05, -77.05]}
              zoom={11}
              className="w-full h-full"
              zoomControl={true}
              scrollWheelZoom={true}
            >
              <TileLayer
                url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>'
              />
              <FitBounds incidents={filtered} />
              {filtered.filter((inc) => inc.lat && inc.lng).map((inc) => (
                <Marker
                  key={inc.id}
                  position={[inc.lat!, inc.lng!]}
                  icon={createMarkerIcon(inc.tipo)}
                  eventHandlers={{ click: () => setSelected(inc) }}
                >
                  <Popup className="!bg-card-primary !border-border">
                    <div className="text-xs min-w-64">
                      <div className="flex items-center justify-between mb-2">
                        <span className={cn(
                          "text-[10px] px-2 py-0.5 rounded-full font-medium",
                          inc.estado === "ATENDIENDO" ? "bg-red-500/20 text-red-400" : "bg-gray-500/20 text-gray-400"
                        )}>
                          {inc.estado === "ATENDIENDO" ? "🔄 ATENDIENDO" : "✅ CERRADO"}
                        </span>
                        <span className="text-[10px] text-text-secondary font-mono">#{inc.id}</span>
                      </div>
                      <p className="font-semibold text-text-primary mb-1">{inc.tipo}</p>
                      <p className="text-text-secondary text-[10px] mb-2">{inc.detalle}</p>
                      <p className="text-text-secondary"><span className="font-medium">Dir:</span> {inc.direccion}</p>
                      <p className="text-text-secondary"><span className="font-medium">Distrito:</span> {inc.distrito}</p>
                      <p className="text-text-secondary mt-1"><span className="font-medium">Hora:</span> {inc.fecha}</p>
                      {inc.maquinas.length > 0 && (
                        <div className="mt-2">
                          <p className="text-[10px] text-text-secondary font-medium mb-1">🚒 Unidades:</p>
                          <div className="flex flex-wrap gap-1">
                            {inc.maquinas.map((m) => (
                              <span key={m} className="text-[10px] px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-400">{m}</span>
                            ))}
                          </div>
                        </div>
                      )}
                      <button
                        onClick={() => importToCop(inc)}
                        disabled={importing === inc.id}
                        className="mt-2 w-full flex items-center justify-center gap-1 py-1 text-[10px] font-medium bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 disabled:opacity-50 transition-colors"
                      >
                        <PlusCircle className="w-3 h-3" />
                        {importing === inc.id ? "Importando..." : "Importar a COP"}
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
              <h4 className="text-xs font-semibold text-text-primary mb-2">Incidente seleccionado</h4>
              <div className="space-y-1.5 text-xs text-text-secondary">
                <p><span className="text-text-primary font-medium">#{selected.id}</span></p>
                <p className={cn(
                  "inline-block text-[10px] px-2 py-0.5 rounded-full",
                  selected.estado === "ATENDIENDO" ? "bg-red-500/20 text-red-400" : "bg-gray-500/20 text-gray-400"
                )}>{selected.estado}</p>
                <p className="text-text-primary font-medium mt-1">{selected.tipo}</p>
                <p>{selected.detalle}</p>
                <p><span className="text-text-primary">Dir:</span> {selected.direccion}</p>
                <p><span className="text-text-primary">Distrito:</span> {selected.distrito}</p>
                <p><span className="text-text-primary">Hora:</span> {selected.fecha}</p>
                {selected.maquinas.length > 0 && (
                  <>
                    <p className="text-text-primary mt-1">Unidades:</p>
                    {selected.maquinas.map((m) => (
                      <p key={m} className="pl-2">🚒 {m}</p>
                    ))}
                  </>
                )}
              </div>
            </div>
          )}

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-2">Resumen por tipo</h4>
            <div className="space-y-1.5">
              {Object.entries(TYPE_ICONS).map(([t, info]) => (
                <div key={t} className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5">
                    <span>{info.icon}</span>
                    <span className="text-text-secondary">{t}</span>
                  </span>
                  <span className="text-text-primary font-medium">{typeCounts[t] || 0}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-2">Incidentes recientes</h4>
            <div className="space-y-1 max-h-60 overflow-y-auto">
              {filtered.slice(0, 20).map((inc) => (
                <button
                  key={inc.id}
                  onClick={() => setSelected(inc)}
                  className={cn(
                    "w-full text-left p-2 rounded-lg text-xs transition-all",
                    selected?.id === inc.id
                      ? "bg-blue-600/10 border border-blue-600/20"
                      : "hover:bg-bg-primary"
                  )}
                >
                  <div className="flex items-center gap-1.5">
                    <span>{TYPE_ICONS[inc.tipo]?.icon || "🆘"}</span>
                    <span className="text-text-primary truncate flex-1">{inc.distrito}</span>
                    <span className={cn(
                      "text-[8px] px-1 py-0.5 rounded",
                      inc.estado === "ATENDIENDO" ? "bg-red-500/10 text-red-400" : "bg-gray-500/10 text-gray-400"
                    )}>{inc.estado === "ATENDIENDO" ? "ACT" : "CER"}</span>
                  </div>
                  <p className="text-text-secondary truncate mt-0.5">{inc.tipo}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
