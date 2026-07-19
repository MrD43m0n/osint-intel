import { useEffect, useState, useCallback, useMemo } from "react"
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import {
  Activity, Waves, Search, MapPin, Clock, Compass, ArrowUpFromLine,
  ExternalLink, Globe, Droplets, PlusCircle,
} from "lucide-react"
import { cn } from "../../utils/cn"
import type { SismoReporte, SismoUltimo, SismoReportesResponse } from "../../types/sismos"
import type { CnatEvento, CnatEventosResponse } from "../../types/cnat"
import { API_BASE, authHeaders } from "../../utils/api"

type ViewMode = "sismos" | "tsunamis"

function getMagColor(mag: number): string {
  if (mag >= 7) return "#ef4444"
  if (mag >= 6) return "#f97316"
  if (mag >= 5) return "#eab308"
  if (mag >= 4) return "#22c55e"
  if (mag >= 3) return "#3b82f6"
  return "#8b5cf6"
}

function getMagLabel(mag: number): string {
  if (mag >= 8) return "Gran"
  if (mag >= 7) return "Mayor"
  if (mag >= 6) return "Fuerte"
  if (mag >= 5) return "Moderado"
  if (mag >= 4) return "Ligero"
  if (mag >= 3) return "Menor"
  return "Micro"
}

function getTsunamiColor(evalText: string): string {
  const up = (evalText || "").toUpperCase()
  if (up.includes("ALARMA")) return "#ef4444"
  if (up.includes("ALERTA")) return "#f97316"
  if (up.includes("CANCELACI")) return "#22c55e"
  return "#3b82f6"
}

function getTsunamiLabel(evalText: string): string {
  const up = (evalText || "").toUpperCase()
  if (up.includes("ALARMA")) return "ALARMA"
  if (up.includes("ALERTA")) return "ALERTA"
  if (up.includes("CANCELACI")) return "Cancelada"
  return "Información"
}

function createSismoIcon(mag: number): L.DivIcon {
  const color = getMagColor(mag)
  const size = Math.max(20, Math.min(48, 16 + mag * 4))
  const rippleCount = Math.min(3, Math.max(1, Math.floor(mag / 2)))
  const ripples = Array.from({ length: rippleCount }, (_, i) => {
    const rSize = size + (i + 1) * 14
    return `<div style="position:absolute;top:50%;left:50%;width:${rSize}px;height:${rSize}px;margin:${-rSize / 2}px 0 0 ${-rSize / 2}px;border-radius:50%;border:2px solid ${color}44;animation:sismo-ripple ${1.5 + i * 0.5}s ease-out infinite;animation-delay:${i * 0.3}s;pointer-events:none"></div>`
  }).join("")
  return L.divIcon({
    html: `<div style="position:relative;width:${size}px;height:${size}px">${ripples}<div style="position:absolute;top:50%;left:50%;width:${size}px;height:${size}px;margin:${-size / 2}px 0 0 ${-size / 2}px;border-radius:50%;background:radial-gradient(circle,${color}dd 0%,${color}66 60%,transparent 100%);border:2px solid ${color};box-shadow:0 0 ${6 + mag * 2}px ${color}88;display:flex;align-items:center;justify-content:center;font-size:${Math.max(8, size * 0.28)}px;font-weight:700;color:white;text-shadow:0 0 4px rgba(0,0,0,0.5)">${mag.toFixed(1)}</div></div>`,
    className: "",
    iconSize: [size + 40, size + 40],
    iconAnchor: [(size + 40) / 2, (size + 40) / 2],
    popupAnchor: [0, -(size + 40) / 2 - 10],
  })
}

function createTsunamiIcon(evento: CnatEvento): L.DivIcon {
  const color = getTsunamiColor(evento.evaluacion)
  const mag = evento.magnitud
  const size = Math.max(20, Math.min(44, 14 + mag * 3))
  const waveCount = Math.min(4, Math.max(2, Math.floor(mag / 1.5)))
  const waves = Array.from({ length: waveCount }, (_, i) => {
    const wSize = size + (i + 1) * 16
    const delay = i * 0.4
    const dur = 2 + i * 0.3
    return `<div style="position:absolute;top:50%;left:50%;width:${wSize}px;height:${wSize}px;margin:${-wSize / 2}px 0 0 ${-wSize / 2}px;border-radius:50%;border:2.5px solid ${color}66;animation:tsunami-wave ${dur}s ease-out infinite;animation-delay:${delay}s;pointer-events:none;opacity:${1 - i * 0.15}"></div>`
  }).join("")
  return L.divIcon({
    html: `<div style="position:relative;width:${size + 60}px;height:${size + 60}px">${waves}<div style="position:absolute;top:50%;left:50%;width:${size}px;height:${size}px;margin:${-size / 2}px 0 0 ${-size / 2}px;border-radius:50%;background:radial-gradient(circle at 40% 40%,${color}cc 0%,${color}44 70%,transparent 100%);border:2.5px solid ${color};box-shadow:0 0 ${8 + mag * 2}px ${color}66,inset 0 0 ${4 + mag}px ${color}44;display:flex;align-items:center;justify-content:center;font-size:${Math.max(8, size * 0.26)}px;font-weight:700;color:white;text-shadow:0 0 6px rgba(0,0,0,0.6)"><span style="background:rgba(0,0,0,0.3);padding:0 3px;border-radius:3px">${mag.toFixed(1)}</span></div></div>`,
    className: "",
    iconSize: [size + 60, size + 60],
    iconAnchor: [(size + 60) / 2, (size + 60) / 2],
    popupAnchor: [0, -(size + 60) / 2 - 8],
  })
}

const rippleStyle = document.createElement("style")
rippleStyle.textContent = `@keyframes sismo-ripple{0%{transform:scale(0.5);opacity:0.8}100%{transform:scale(2);opacity:0}}@keyframes tsunami-wave{0%{transform:scale(0.3);opacity:0.9}50%{transform:scale(1.2);opacity:0.4}100%{transform:scale(2.2);opacity:0}}`
document.head.appendChild(rippleStyle)

function FitBounds({ items }: { items: Array<{ latitud: number; longitud: number }> }) {
  const map = useMap()
  useEffect(() => {
    const valid = items.filter((a) => a.latitud && a.longitud)
    if (valid.length === 0) return
    const bounds = L.latLngBounds(valid.map((a) => [a.latitud, a.longitud]))
    map.fitBounds(bounds, { padding: [40, 40], maxZoom: 7 })
  }, [items, map])
  return null
}

function formatTime(isoStr: string): string {
  if (!isoStr) return "-"
  try {
    return new Date(isoStr).toLocaleString("es-PE", {
      year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit",
      timeZone: "America/Lima",
    })
  } catch { return isoStr }
}

const YEARS = Array.from({ length: 10 }, (_, i) => 2026 - i)

function todayStr(): string {
  const d = new Date()
  return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0")
}

const HOY = todayStr()

export function SismosCnatUnificadoPage() {
  const [viewMode, setViewMode] = useState<ViewMode>("sismos")

  // Sismos state
  const [reportes, setReportes] = useState<SismoReporte[]>([])
  const [ultimo, setUltimo] = useState<SismoUltimo | null>(null)
  const [searchS, setSearchS] = useState("")
  const [year, setYear] = useState(2026)
  const [minMagS, setMinMagS] = useState(0)
  const [fechaDesde, setFechaDesde] = useState(HOY)
  const [fechaHasta, setFechaHasta] = useState(HOY)
  const [selectedS, setSelectedS] = useState<SismoReporte | null>(null)
  const [loadingS, setLoadingS] = useState(true)

  // Tsunamis state
  const [eventos, setEventos] = useState<CnatEvento[]>([])
  const [searchT, setSearchT] = useState("")
  const [minMagT, setMinMagT] = useState(0)
  const [soloPeru, setSoloPeru] = useState(true)
  const [fechaDesdeT, setFechaDesdeT] = useState(HOY)
  const [fechaHastaT, setFechaHastaT] = useState(HOY)
  const [selectedT, setSelectedT] = useState<CnatEvento | null>(null)
  const [loadingT, setLoadingT] = useState(true)
  const [importing, setImporting] = useState<string | null>(null)

  async function importToCop(data: { title: string; desc: string; type: string; severity: string; lat: number; lng: number; loc: string; eid: string }) {
    setImporting(data.eid)
    try {
      await fetch(`${API_BASE}/c2/incidents`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
          title: data.title,
          description: data.desc,
          incident_type: data.type,
          severity: data.severity,
          lat: data.lat,
          lng: data.lng,
          location_text: data.loc,
          external_id: data.eid,
          status: "nuevo",
        }),
      })
    } catch { /* ignore */ }
    setImporting(null)
  }

  function importSismo(s: SismoReporte) {
    importToCop({
      title: `Sismo M${s.magnitud} - ${s.referencia}`,
      desc: `Magnitud ${s.magnitud}, profundidad ${s.profundidad} km`,
      type: "sismo",
      severity: s.magnitud >= 6 ? "critico" : s.magnitud >= 5 ? "alto" : s.magnitud >= 4 ? "medio" : "bajo",
      lat: s.latitud, lng: s.longitud,
      loc: s.referencia,
      eid: s.codigo,
    })
  }

  function importTsunami(t: CnatEvento) {
    importToCop({
      title: `Tsunami M${t.magnitud} - ${t.region}`,
      desc: `Magnitud ${t.magnitud}, evaluación: ${t.evaluacion}`,
      type: "tsunami",
      severity: t.magnitud >= 7 ? "critico" : t.magnitud >= 6 ? "alto" : "medio",
      lat: t.latitud, lng: t.longitud,
      loc: t.region,
      eid: `${t.codigo || t.id}`,
    })
  }

  const fetchSismos = useCallback(async (y: number, fd: string, fh: string) => {
    setLoadingS(true)
    try {
      const params = new URLSearchParams({ year: String(y) })
      if (fd) params.set("fecha_desde", fd)
      if (fh) params.set("fecha_hasta", fh)
      const [resR, resU] = await Promise.all([
        fetch(`${API_BASE}/sismos/reportes?${params}`, { headers: authHeaders() }),
        fetch(`${API_BASE}/sismos/ultimo`, { headers: authHeaders() }),
      ])
      if (resR.ok) {
        const d: SismoReportesResponse = await resR.json()
        setReportes(d.reportes.filter((s) => s.latitud && s.longitud))
      }
      if (resU.ok) {
        const u: SismoUltimo = await resU.json()
        setUltimo(u)
      }
    } catch { /* ignore */ }
    setLoadingS(false)
  }, [])

  const fetchTsunamis = useCallback(async (peru: boolean, fd: string, fh: string) => {
    setLoadingT(true)
    try {
      const params = new URLSearchParams({ solo_peru: String(peru) })
      if (fd) params.set("fecha_desde", fd)
      if (fh) params.set("fecha_hasta", fh)
      if (minMagT > 0) params.set("magnitud_min", String(minMagT))
      const res = await fetch(`${API_BASE}/cnat/eventos?${params}`, { headers: authHeaders() })
      if (res.ok) {
        const d: CnatEventosResponse = await res.json()
        setEventos(d.eventos.filter((e) => e.latitud && e.longitud))
      }
    } catch { /* ignore */ }
    setLoadingT(false)
  }, [minMagT])

  useEffect(() => {
    if (viewMode === "sismos") fetchSismos(year, fechaDesde, fechaHasta)
  }, [fetchSismos, viewMode, year, fechaDesde, fechaHasta])

  useEffect(() => {
    if (viewMode === "tsunamis") fetchTsunamis(soloPeru, fechaDesdeT, fechaHastaT)
  }, [fetchTsunamis, viewMode, soloPeru, fechaDesdeT, fechaHastaT])

  const filteredS = useMemo(() => {
    let result = reportes
    if (searchS) {
      const q = searchS.toLowerCase()
      result = result.filter(
        (s) => s.referencia.toLowerCase().includes(q) || s.codigo.toLowerCase().includes(q) || s.intensidad.toLowerCase().includes(q)
      )
    }
    if (minMagS > 0) result = result.filter((s) => s.magnitud >= minMagS)
    return result.sort((a, b) => b.magnitud - a.magnitud)
  }, [reportes, searchS, minMagS])

  const filteredT = useMemo(() => {
    let result = eventos
    if (searchT) {
      const q = searchT.toLowerCase()
      result = result.filter(
        (e) => e.referencia.toLowerCase().includes(q) || e.codigo.toLowerCase().includes(q) || e.evaluacion.toLowerCase().includes(q) || e.fuente.toLowerCase().includes(q)
      )
    }
    return result.sort((a, b) => b.magnitud - a.magnitud)
  }, [eventos, searchT])

  const magBuckets = useMemo(() => {
    const b: Record<string, number> = {}
    reportes.forEach((s) => { const l = getMagLabel(s.magnitud); b[l] = (b[l] || 0) + 1 })
    return b
  }, [reportes])

  const alertCounts = useMemo(() => {
    const c: Record<string, number> = {}
    eventos.forEach((e) => { const l = getTsunamiLabel(e.evaluacion); c[l] = (c[l] || 0) + 1 })
    return c
  }, [eventos])

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            {viewMode === "sismos" ? (
              <><Activity className="w-5 h-5 text-orange-500" /> Sismos - Reportes del CENSIS</>
            ) : (
              <><Waves className="w-5 h-5 text-cyan-500" /> CNAT - Alerta de Tsunamis</>
            )}
          </h1>
          <p className="text-xs text-text-secondary mt-0.5">
            {viewMode === "sismos"
              ? `Centro Sismológico Nacional · Instituto Geofísico del Perú${ultimo ? ` · Último: M${ultimo.magnitud} - ${ultimo.referencia}` : ""}`
              : "Dirección de Hidrografía y Navegación · Marina de Guerra del Perú"
            }
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewMode("sismos")}
            aria-label="Ver sismos"
            aria-pressed={viewMode === "sismos"}
            className={cn(
              "flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all",
              viewMode === "sismos"
                ? "bg-orange-600 text-white"
                : "bg-card-primary border border-border text-text-secondary hover:text-text-primary"
            )}
          >
            <Activity className="w-4 h-4" />
            Sismos
          </button>
          <button
            onClick={() => setViewMode("tsunamis")}
            aria-label="Ver tsunamis"
            aria-pressed={viewMode === "tsunamis"}
            className={cn(
              "flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all",
              viewMode === "tsunamis"
                ? "bg-cyan-700 text-white"
                : "bg-card-primary border border-border text-text-secondary hover:text-text-primary"
            )}
          >
            <Waves className="w-4 h-4" />
            Tsunamis
          </button>
        </div>
      </div>

      {/* Shared filters bar */}
      <div className="bg-card-primary border border-border rounded-2xl p-4">
        {viewMode === "sismos" ? (
          <div className="flex flex-wrap gap-3 items-end">
            <div className="flex-1 min-w-48">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1"><Search className="w-3 h-3" /> Buscar</label>
              <input type="text" value={searchS} onChange={(e) => setSearchS(e.target.value)} placeholder="Referencia, código..." aria-label="Buscar sismos por referencia o código" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-orange-500/50" />
            </div>
            <div className="min-w-24">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Año</label>
              <select value={year} onChange={(e) => setYear(Number(e.target.value))} aria-label="Seleccionar año" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-orange-500/50">
                {YEARS.map((y) => <option key={y} value={y}>{y}</option>)}
              </select>
            </div>
            <div className="min-w-28">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Desde</label>
              <input type="date" value={fechaDesde} onChange={(e) => setFechaDesde(e.target.value)} aria-label="Fecha desde (sismos)" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-orange-500/50 [color-scheme:dark]" />
            </div>
            <div className="min-w-28">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Hasta</label>
              <input type="date" value={fechaHasta} onChange={(e) => setFechaHasta(e.target.value)} aria-label="Fecha hasta (sismos)" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-orange-500/50 [color-scheme:dark]" />
            </div>
            <div className="min-w-20">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Mag. mín.</label>
              <select value={minMagS} onChange={(e) => setMinMagS(Number(e.target.value))} aria-label="Magnitud mínima" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-orange-500/50">
                <option value={0}>Todas</option>
                <option value={3}>≥ 3.0</option>
                <option value={4}>≥ 4.0</option>
                <option value={5}>≥ 5.0</option>
                <option value={6}>≥ 6.0</option>
              </select>
            </div>
            <div>
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">&nbsp;</label>
              <button onClick={() => fetchSismos(year, fechaDesde, fechaHasta)} disabled={loadingS} className="px-4 py-2 rounded-lg text-sm font-medium bg-orange-600 text-white hover:bg-orange-500 disabled:opacity-50">
                {loadingS ? "Cargando..." : "Actualizar"}
              </button>
            </div>
          </div>
        ) : (
          <div className="flex flex-wrap gap-3 items-end">
            <div className="flex-1 min-w-48">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1"><Search className="w-3 h-3" /> Buscar</label>
              <input type="text" value={searchT} onChange={(e) => setSearchT(e.target.value)} placeholder="Referencia, código, evaluación..." aria-label="Buscar tsunamis" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-cyan-500/50" />
            </div>
            <div className="min-w-28">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Desde</label>
              <input type="date" value={fechaDesdeT} onChange={(e) => setFechaDesdeT(e.target.value)} aria-label="Fecha desde (tsunamis)" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-cyan-500/50 [color-scheme:dark]" />
            </div>
            <div className="min-w-28">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Hasta</label>
              <input type="date" value={fechaHastaT} onChange={(e) => setFechaHastaT(e.target.value)} aria-label="Fecha hasta (tsunamis)" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-cyan-500/50 [color-scheme:dark]" />
            </div>
            <div className="min-w-20">
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">Mag. mín.</label>
              <select value={minMagT} onChange={(e) => setMinMagT(Number(e.target.value))} aria-label="Magnitud mínima (tsunamis)" className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-cyan-500/50">
                <option value={0}>Todas</option>
                <option value={4}>≥ 4.0</option>
                <option value={5}>≥ 5.0</option>
                <option value={6}>≥ 6.0</option>
                <option value={7}>≥ 7.0</option>
              </select>
            </div>
            <div className="flex items-center gap-2 mb-1">
              <label className="flex items-center gap-1.5 cursor-pointer">
                <input type="checkbox" checked={soloPeru} onChange={(e) => setSoloPeru(e.target.checked)} aria-label="Solo Perú" className="rounded border-border bg-bg-primary text-cyan-500 focus:ring-cyan-500/30" />
                <span className="text-xs text-text-secondary">Solo Perú</span>
              </label>
            </div>
            <div>
              <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block">&nbsp;</label>
              <button onClick={() => fetchTsunamis(soloPeru, fechaDesdeT, fechaHastaT)} disabled={loadingT} className="px-4 py-2 rounded-lg text-sm font-medium bg-cyan-700 text-white hover:bg-cyan-600 disabled:opacity-50">
                {loadingT ? "Cargando..." : "Actualizar"}
              </button>
            </div>
          </div>
        )}
      </div>

      {viewMode === "sismos" ? (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
          <div className="lg:col-span-3">
            <div className="bg-card-primary border border-border rounded-2xl overflow-hidden h-[calc(100vh-18rem)]">
              <MapContainer center={[-9.7, -75.0]} zoom={5} className="w-full h-full" zoomControl={true} scrollWheelZoom={true}>
                <TileLayer url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>' />
                <FitBounds items={filteredS} />
                {filteredS.map((sismo) => (
                  <Marker key={sismo.codigo} position={[sismo.latitud, sismo.longitud]} icon={createSismoIcon(sismo.magnitud)} eventHandlers={{ click: () => setSelectedS(sismo) }}>
                    <Popup className="!bg-card-primary !border-border">
                      <div className="text-xs min-w-64">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-[10px] px-2 py-0.5 rounded-full font-medium" style={{ background: `${getMagColor(sismo.magnitud)}22`, color: getMagColor(sismo.magnitud) }}>M {sismo.magnitud.toFixed(1)} · {getMagLabel(sismo.magnitud)}</span>
                          <span className="text-[10px] text-text-secondary font-mono">{sismo.codigo}</span>
                        </div>
                        <p className="text-text-primary font-semibold mb-1">{sismo.referencia}</p>
                        <div className="space-y-1 text-text-secondary">
                          <p className="flex items-center gap-1"><MapPin className="w-3 h-3 text-orange-400" />{sismo.latitud.toFixed(3)}, {sismo.longitud.toFixed(3)}</p>
                          <p className="flex items-center gap-1"><ArrowUpFromLine className="w-3 h-3 text-orange-400" />Profundidad: {sismo.profundidad} km</p>
                          <p className="flex items-center gap-1"><Clock className="w-3 h-3 text-orange-400" />{formatTime(sismo.fecha_local)}</p>
                          {sismo.intensidad && <p className="flex items-center gap-1"><Compass className="w-3 h-3 text-orange-400" />Intensidad: {sismo.intensidad}</p>}
                          {sismo.tipomagnitud && <p className="text-[10px] text-text-secondary">Tipo: {sismo.tipomagnitud}</p>}
                        </div>
                        {sismo.mapa_url && <a href={sismo.mapa_url} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex items-center gap-1 text-[10px] text-blue-400 hover:text-blue-300"><ExternalLink className="w-3 h-3" /> Ver mapa sísmico</a>}
                        <button
                          onClick={() => importSismo(sismo)}
                          disabled={importing === sismo.codigo}
                          className="mt-2 w-full flex items-center justify-center gap-1 py-1 text-[10px] font-medium bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 disabled:opacity-50 transition-colors"
                        >
                          <PlusCircle className="w-3 h-3" />
                          {importing === sismo.codigo ? "Importando..." : "Importar a COP"}
                        </button>
                      </div>
                    </Popup>
                  </Marker>
                ))}
              </MapContainer>
            </div>
          </div>

          <div className="space-y-3 overflow-y-auto max-h-[calc(100vh-18rem)]">
            {selectedS && (
              <div className="bg-card-primary border border-border rounded-2xl p-4">
                <h4 className="text-xs font-semibold text-text-primary mb-2">Sismo seleccionado</h4>
                <div className="space-y-1.5 text-xs">
                  <p className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-medium" style={{ background: `${getMagColor(selectedS.magnitud)}22`, color: getMagColor(selectedS.magnitud) }}>M {selectedS.magnitud.toFixed(1)}</span>
                    <span className="font-mono text-text-secondary">{selectedS.codigo}</span>
                  </p>
                  <p className="text-text-primary font-medium">{selectedS.referencia}</p>
                  <p className="text-text-secondary"><span className="text-text-primary">Latitud:</span> {selectedS.latitud.toFixed(4)}</p>
                  <p className="text-text-secondary"><span className="text-text-primary">Longitud:</span> {selectedS.longitud.toFixed(4)}</p>
                  <p className="text-text-secondary"><span className="text-text-primary">Profundidad:</span> {selectedS.profundidad} km</p>
                  <p className="text-text-secondary"><span className="text-text-primary">Intensidad:</span> {selectedS.intensidad || "-"}</p>
                  <p className="text-text-secondary"><span className="text-text-primary">Fecha local:</span> {formatTime(selectedS.fecha_local)}</p>
                  {selectedS.tipomagnitud && <p className="text-text-secondary"><span className="text-text-primary">Tipo magnitud:</span> {selectedS.tipomagnitud}</p>}
                  {selectedS.mapa_url && <a href={selectedS.mapa_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-blue-400 hover:text-blue-300 mt-1"><ExternalLink className="w-3 h-3" /> Mapa sísmico</a>}
                </div>
              </div>
            )}

            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Distribución</h4>
              <div className="space-y-1.5">
                {Object.entries(magBuckets).map(([label, count]) => {
                  const color = getMagColor(label === "Gran" ? 8 : label === "Mayor" ? 7 : label === "Fuerte" ? 6 : label === "Moderado" ? 5 : label === "Ligero" ? 4 : label === "Menor" ? 3 : 2)
                  return (
                    <div key={label} className="flex items-center justify-between text-xs">
                      <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full" style={{ background: color }} /><span className="text-text-secondary">{label}</span></span>
                      <span className="text-text-primary font-medium">{count}</span>
                    </div>
                  )
                })}
              </div>
            </div>

            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Sismos recientes</h4>
              <div className="space-y-1 max-h-60 overflow-y-auto">
                {filteredS.slice(0, 30).map((s) => (
                  <button key={s.codigo} onClick={() => setSelectedS(s)} className={cn("w-full text-left p-2 rounded-lg text-xs transition-all", selectedS?.codigo === s.codigo ? "bg-orange-600/10 border border-orange-600/20" : "hover:bg-bg-primary")}>
                    <div className="flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full shrink-0" style={{ background: getMagColor(s.magnitud) }} />
                      <span className="font-medium" style={{ color: getMagColor(s.magnitud) }}>M{s.magnitud.toFixed(1)}</span>
                      <span className="text-text-secondary truncate flex-1">{s.referencia}</span>
                      <span className="text-text-secondary text-[9px]">{s.profundidad}km</span>
                    </div>
                    <p className="text-text-tertiary text-[9px] mt-0.5">{s.codigo}</p>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
            <div className="lg:col-span-3">
              <div className="bg-card-primary border border-border rounded-2xl overflow-hidden h-[calc(100vh-18rem)]">
                <MapContainer center={[-12, -77]} zoom={5} className="w-full h-full" zoomControl={true} scrollWheelZoom={true}>
                  <TileLayer url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>' />
                  <FitBounds items={filteredT} />
                  {filteredT.map((evento) => (
                    <Marker key={evento.id} position={[evento.latitud, evento.longitud]} icon={createTsunamiIcon(evento)} eventHandlers={{ click: () => setSelectedT(evento) }}>
                      <Popup className="!bg-card-primary !border-border">
                        <div className="text-xs min-w-64">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-[10px] px-2 py-0.5 rounded-full font-medium" style={{ background: `${getTsunamiColor(evento.evaluacion)}22`, color: getTsunamiColor(evento.evaluacion) }}>M {evento.magnitud.toFixed(1)} · {getTsunamiLabel(evento.evaluacion)}</span>
                            <span className="text-[10px] text-text-secondary font-mono">{evento.codigo}</span>
                          </div>
                          <p className="text-text-primary font-semibold mb-1">{evento.referencia}</p>
                          <div className="space-y-1 text-text-secondary">
                            <p className="flex items-center gap-1"><MapPin className="w-3 h-3 text-cyan-400" />{evento.latitud.toFixed(3)}, {evento.longitud.toFixed(3)}</p>
                            {evento.profundidad != null && <p className="flex items-center gap-1"><ArrowUpFromLine className="w-3 h-3 text-cyan-400" />Profundidad: {evento.profundidad} km</p>}
                            <p className="flex items-center gap-1"><Clock className="w-3 h-3 text-cyan-400" />{formatTime(evento.fecha)}</p>
                            <p className="flex items-center gap-1"><Globe className="w-3 h-3 text-cyan-400" />{evento.tipo} · {evento.fuente}</p>
                          </div>
                          <div className="mt-2 px-2 py-1 rounded-lg text-[10px] font-medium" style={{ background: `${getTsunamiColor(evento.evaluacion)}15`, color: getTsunamiColor(evento.evaluacion) }}>
                            <Droplets className="w-3 h-3 inline mr-1" />{evento.evaluacion}
                          </div>
                          {evento.imagen && <a href={evento.imagen} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex items-center gap-1 text-[10px] text-blue-400 hover:text-blue-300"><ExternalLink className="w-3 h-3" /> Ver mapa</a>}
                          <button
                            onClick={() => importTsunami(evento)}
                            disabled={importing === `${evento.codigo || evento.id}`}
                            className="mt-2 w-full flex items-center justify-center gap-1 py-1 text-[10px] font-medium bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 disabled:opacity-50 transition-colors"
                          >
                            <PlusCircle className="w-3 h-3" />
                            {importing === `${evento.codigo || evento.id}` ? "Importando..." : "Importar a COP"}
                          </button>
                        </div>
                      </Popup>
                    </Marker>
                  ))}
                </MapContainer>
              </div>
            </div>

            <div className="space-y-3 overflow-y-auto max-h-[calc(100vh-18rem)]">
              {selectedT && (
                <div className="bg-card-primary border border-border rounded-2xl p-4">
                  <h4 className="text-xs font-semibold text-text-primary mb-2">Evento seleccionado</h4>
                  <div className="space-y-1.5 text-xs">
                    <p className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-medium" style={{ background: `${getTsunamiColor(selectedT.evaluacion)}22`, color: getTsunamiColor(selectedT.evaluacion) }}>M {selectedT.magnitud.toFixed(1)}</span>
                      <span className="font-mono text-text-secondary">{selectedT.codigo}</span>
                    </p>
                    <p className="text-text-primary font-medium">{selectedT.referencia}</p>
                    <p className="text-text-secondary"><span className="text-text-primary">Latitud:</span> {selectedT.latitud.toFixed(4)}</p>
                    <p className="text-text-secondary"><span className="text-text-primary">Longitud:</span> {selectedT.longitud.toFixed(4)}</p>
                    {selectedT.profundidad != null && <p className="text-text-secondary"><span className="text-text-primary">Profundidad:</span> {selectedT.profundidad} km</p>}
                    <p className="text-text-secondary"><span className="text-text-primary">Fuente:</span> {selectedT.fuente}</p>
                    <p className="text-text-secondary"><span className="text-text-primary">Tipo:</span> {selectedT.tipo}</p>
                    <p className="text-text-secondary"><span className="text-text-primary">Fecha:</span> {formatTime(selectedT.fecha)}</p>
                    <div className="px-2 py-1 rounded-lg text-[10px] font-medium mt-2" style={{ background: `${getTsunamiColor(selectedT.evaluacion)}15`, color: getTsunamiColor(selectedT.evaluacion) }}>
                      <Droplets className="w-3 h-3 inline mr-1" />{selectedT.evaluacion}
                    </div>
                    {selectedT.imagen && <a href={selectedT.imagen} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-blue-400 hover:text-blue-300 mt-1"><ExternalLink className="w-3 h-3" /> Ver mapa sísmico</a>}
                  </div>
                </div>
              )}

              <div className="bg-card-primary border border-border rounded-2xl p-4">
                <h4 className="text-xs font-semibold text-text-primary mb-2">Evaluaciones</h4>
                <div className="space-y-1.5">
                  {Object.entries(alertCounts).map(([label, count]) => {
                    const color = label === "ALARMA" ? "#ef4444" : label === "ALERTA" ? "#f97316" : label === "Cancelada" ? "#22c55e" : "#3b82f6"
                    return (
                      <div key={label} className="flex items-center justify-between text-xs">
                        <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full" style={{ background: color }} /><span className="text-text-secondary">{label}</span></span>
                        <span className="text-text-primary font-medium">{count}</span>
                      </div>
                    )
                  })}
                </div>
              </div>

              <div className="bg-card-primary border border-border rounded-2xl p-4">
                <h4 className="text-xs font-semibold text-text-primary mb-2">Eventos recientes</h4>
                <div className="space-y-1 max-h-60 overflow-y-auto">
                  {filteredT.slice(0, 30).map((e) => (
                    <button key={e.id} onClick={() => setSelectedT(e)} className={cn("w-full text-left p-2 rounded-lg text-xs transition-all", selectedT?.id === e.id ? "bg-cyan-600/10 border border-cyan-600/20" : "hover:bg-bg-primary")}>
                      <div className="flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full shrink-0" style={{ background: getTsunamiColor(e.evaluacion) }} />
                        <span className="font-medium" style={{ color: getTsunamiColor(e.evaluacion) }}>M{e.magnitud.toFixed(1)}</span>
                        <span className="text-text-secondary truncate flex-1">{e.referencia}</span>
                        {e.profundidad != null && <span className="text-text-tertiary text-[9px]">{e.profundidad}km</span>}
                      </div>
                      <p className="text-text-tertiary text-[9px] mt-0.5 flex items-center gap-1"><span>{e.codigo}</span><span>·</span><span>{e.fuente}</span></p>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
      )}
    </div>
  )
}
