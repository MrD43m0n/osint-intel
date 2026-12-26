import { useState, useMemo } from "react"
import { useLoad } from "../../hooks/useLoad"
import {
  Shield,
  Search,
  ExternalLink,
  Clock,
  Filter,
  TrendingUp,
  Crosshair,
  Anchor,
  Plane,
  Building2,
  Swords,
  ArrowUpDown,
} from "lucide-react"
import { cn } from "../../utils/cn"
import type { NoticiaMilitar, MilitaresResponse, MilitaresResumen } from "../../types/militares"
import { API_BASE, authHeaders } from "../../utils/api"

const RAMA_ICONS: Record<string, typeof Shield> = {
  FAP: Plane,
  "Ejército": Crosshair,
  "Marina": Anchor,
  "Mindef": Building2,
  "CCFFAA": Swords,
}

const RAMA_COLORS: Record<string, string> = {
  FAP: "#3b82f6",
  "Ejército": "#22c55e",
  "Marina": "#06b6d4",
  "Mindef": "#8b5cf6",
  "CCFFAA": "#f97316",
}

const RAMA_LABELS: Record<string, string> = {
  FAP: "FAP",
  "Ejército": "Ejército",
  "Marina": "Marina",
  "Mindef": "Mindef",
  "CCFFAA": "CCFFAA",
}

function getValorColor(valor: number): string {
  if (valor >= 100) return "#ef4444"
  if (valor >= 50) return "#f97316"
  if (valor >= 25) return "#eab308"
  if (valor >= 10) return "#22c55e"
  return "#6b7280"
}

function getValorLabel(valor: number): string {
  if (valor >= 100) return "Crítico"
  if (valor >= 50) return "Alto"
  if (valor >= 25) return "Medio"
  if (valor >= 10) return "Bajo"
  return "Informativo"
}

function timeAgo(iso: string): string {
  if (!iso) return ""
  try {
    const diff = Date.now() - new Date(iso).getTime()
    const mins = Math.floor(diff / 60000)
    if (mins < 60) return `${mins}m`
    const hrs = Math.floor(mins / 60)
    if (hrs < 24) return `${hrs}h`
    const days = Math.floor(hrs / 24)
    return `${days}d`
  } catch {
    return ""
  }
}

const RAMAS = ["FAP", "Ejército", "Marina", "Mindef", "CCFFAA"]
// Tamaño de página de la lista. Se pide con limit y "Cargar más" sube el límite (PR-33).
const PAGE_NOTICIAS = 50

export function MilitaresPage() {
  const [search, setSearch] = useState("")
  const [ramaFilter, setRamaFilter] = useState("")
  const [minValor, setMinValor] = useState(0)
  const [sortBy, setSortBy] = useState<"valor" | "fecha">("fecha")
  const [selected, setSelected] = useState<NoticiaMilitar | null>(null)
  const [fechaDesde, setFechaDesde] = useState("")
  const [fechaHasta, setFechaHasta] = useState("")
  const [limite, setLimite] = useState(PAGE_NOTICIAS)

  const { data: loaded, loading, reload: fetchData } = useLoad<{ noticias: NoticiaMilitar[]; resumen: MilitaresResumen }>(
    async () => {
      const params = new URLSearchParams()
      if (ramaFilter) params.set("rama", ramaFilter)
      if (minValor > 0) params.set("valor_min", String(minValor))
      if (search) params.set("busqueda", search)
      if (fechaDesde) params.set("desde", fechaDesde)
      if (fechaHasta) params.set("hasta", fechaHasta)
      params.set("limit", String(limite))
      const [resN, resR] = await Promise.all([
        fetch(`${API_BASE}/militares/?${params}`, { headers: authHeaders() }),
        fetch(`${API_BASE}/militares/resumen`, { headers: authHeaders() }),
      ])
      const noticias: NoticiaMilitar[] = resN.ok ? ((await resN.json()) as MilitaresResponse).noticias : []
      const resumen: MilitaresResumen = resR.ok ? await resR.json() : {}
      return { noticias, resumen }
    },
    [ramaFilter, minValor, search, fechaDesde, fechaHasta, limite],
  )
  const noticias = useMemo(() => loaded?.noticias ?? [], [loaded])
  const resumen = loaded?.resumen ?? {}

  const sorted = useMemo(() => {
    let r = [...noticias]
    if (ramaFilter) {
      r = r.filter((n) => n.rama_principal === ramaFilter)
    }
    if (sortBy === "valor") {
      r.sort((a, b) => b.valor - a.valor || (b.publicado > a.publicado ? 1 : -1))
    } else {
      r.sort((a, b) => (b.publicado > a.publicado ? 1 : -1) || b.valor - a.valor)
    }
    return r
  }, [noticias, sortBy, ramaFilter])

  const totalNoticias = useMemo(
    () => noticias.length,
    [noticias]
  )
  const hayMas = noticias.length >= limite

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            <Shield className="w-5 h-5 text-green-500" />
            Noticias Militares - Perú
          </h1>
          <p className="text-xs text-text-secondary mt-0.5">
            FAP · Ejército · Marina · Mindef · CCFFAA
            <span className="ml-3 text-green-400">{totalNoticias}{hayMas ? "+" : ""} noticias</span>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-5 gap-2">
        {RAMAS.map((r) => {
          const info = resumen[r]
          const Icon = RAMA_ICONS[r]
          const color = RAMA_COLORS[r]
          return (
            <button
              key={r}
              onClick={() => setRamaFilter(ramaFilter === r ? "" : r)}
              className={cn(
                "bg-card-primary border rounded-xl p-3 text-center transition-all",
                ramaFilter === r
                  ? "border-green-500/40 shadow-sm shadow-green-500/10"
                  : "border-border hover:border-green-500/20"
              )}
              aria-label={`Filtrar por ${RAMA_LABELS[r]}`}
              aria-pressed={ramaFilter === r}
            >
              <Icon className="w-4 h-4 mx-auto mb-1" style={{ color }} />
              <div className="text-[10px] font-medium text-text-primary">{RAMA_LABELS[r]}</div>
              {info && (
                <div className="text-[9px] text-text-secondary mt-0.5">
                  {info.total}
                  {info.alto_valor > 0 && (
                    <span className="text-orange-400 ml-1">· {info.alto_valor}!</span>
                  )}
                </div>
              )}
            </button>
          )
        })}
      </div>

      <div className="flex flex-wrap gap-2 items-center">
        <div className="flex-1 min-w-48 relative">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-text-secondary" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por título, descripción..."
            className="w-full bg-card-primary border border-border rounded-xl pl-9 pr-3 py-2 text-sm text-text-primary outline-none focus:border-green-500/50 transition-colors"
            aria-label="Buscar noticias militares"
          />
        </div>
        <div className="flex items-center gap-1.5 bg-card-primary border border-border rounded-xl px-3 py-2">
          <ArrowUpDown className="w-3.5 h-3.5 text-text-secondary" />
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as "valor" | "fecha")}
            className="bg-transparent text-sm text-text-primary outline-none cursor-pointer"
            aria-label="Ordenar por"
          >
            <option value="fecha">Más recientes</option>
            <option value="valor">Mayor valor</option>
          </select>
        </div>
        <div className="flex items-center gap-1.5 bg-card-primary border border-border rounded-xl px-3 py-2">
          <Filter className="w-3.5 h-3.5 text-text-secondary" />
          <select
            value={minValor}
            onChange={(e) => setMinValor(Number(e.target.value))}
            className="bg-transparent text-sm text-text-primary outline-none cursor-pointer"
            aria-label="Filtrar por valor mínimo"
          >
            <option value={0}>Valor: Todos</option>
            <option value={10}>Valor: ≥ Bajo</option>
            <option value={25}>Valor: ≥ Medio</option>
            <option value={50}>Valor: ≥ Alto</option>
            <option value={100}>Valor: ≥ Crítico</option>
          </select>
        </div>
        <div className="flex items-center gap-1.5 bg-card-primary border border-border rounded-xl px-3 py-2">
          <input
            type="date"
            value={fechaDesde}
            onChange={(e) => setFechaDesde(e.target.value)}
            className="bg-transparent text-sm text-text-primary outline-none cursor-pointer w-32"
            aria-label="Fecha desde"
          />
          <span className="text-text-secondary">→</span>
          <input
            type="date"
            value={fechaHasta}
            onChange={(e) => setFechaHasta(e.target.value)}
            className="bg-transparent text-sm text-text-primary outline-none cursor-pointer w-32"
            aria-label="Fecha hasta"
          />
        </div>
        <button
          onClick={fetchData}
          disabled={loading}
          className="px-4 py-2 rounded-xl text-sm font-medium bg-green-700 text-white hover:bg-green-600 disabled:opacity-50 transition-colors"
        >
          {loading ? "..." : "Actualizar"}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3 space-y-2 max-h-[calc(100vh-22rem)] overflow-y-auto pr-1">
          {loading ? (
            <div className="text-center text-text-secondary text-sm py-8">Cargando noticias militares...</div>
          ) : sorted.length === 0 ? (
            <div className="text-center text-text-secondary text-sm py-8">
              {ramaFilter || search || minValor > 0 || fechaDesde || fechaHasta
                ? "No se encontraron noticias con los filtros seleccionados"
                : "No se encontraron noticias hoy"}
            </div>
          ) : (
            sorted.map((n) => {
              const Icon = RAMA_ICONS[n.rama_principal] || Shield
              const color = RAMA_COLORS[n.rama_principal] || "#6b7280"
              return (
                <button
                  key={n.id}
                  onClick={() => setSelected(selected?.id === n.id ? null : n)}
                  className={cn(
                    "w-full text-left bg-card-primary border rounded-2xl p-4 transition-all",
                    selected?.id === n.id
                      ? "border-green-500/40 shadow-lg shadow-green-500/5"
                      : "border-border hover:border-green-500/20"
                  )}
                >
                  <div className="flex items-start gap-3">
                    <div
                      className="shrink-0 w-8 h-8 rounded-lg flex items-center justify-center"
                      style={{ background: `${color}15` }}
                    >
                      <Icon className="w-4 h-4" style={{ color }} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <span
                          className="text-[9px] px-1.5 py-0.5 rounded font-semibold"
                          style={{ background: `${color}15`, color }}
                        >
                          {RAMA_LABELS[n.rama_principal] || n.rama_principal}
                        </span>
                        <span
                          className={cn(
                            "text-[9px] px-1.5 py-0.5 rounded font-semibold uppercase tracking-wider",
                            n.valor >= 100 && "bg-red-500/15 text-red-400",
                            n.valor >= 50 && n.valor < 100 && "bg-orange-500/15 text-orange-400",
                            n.valor >= 25 && n.valor < 50 && "bg-yellow-500/15 text-yellow-400",
                            n.valor >= 10 && n.valor < 25 && "bg-green-500/15 text-green-400",
                            n.valor < 10 && "bg-gray-500/10 text-gray-400"
                          )}
                        >
                          {getValorLabel(n.valor)}
                        </span>
                        <span className="text-[10px] text-text-secondary truncate">{n.fuente_original}</span>
                      </div>
                      <h3 className="text-sm font-semibold text-text-primary leading-snug">{n.titulo}</h3>
                      {n.ramas && n.ramas.length > 1 && (
                        <div className="flex flex-wrap gap-1 mt-1.5">
                          {n.ramas.filter((r) => r !== n.rama_principal).map((r) => (
                            <span
                              key={r}
                              className="text-[9px] px-1.5 py-0.5 rounded-full bg-bg-primary text-text-secondary border border-border"
                            >
                              {RAMA_LABELS[r] || r}
                            </span>
                          ))}
                        </div>
                      )}
                      <div className="flex items-center gap-3 mt-2">
                        <span className="text-[10px] text-text-tertiary flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {timeAgo(n.publicado)}
                        </span>
                        <a
                          href={n.enlace}
                          target="_blank"
                          rel="noopener noreferrer"
                          onClick={(e) => e.stopPropagation()}
                          className="text-[10px] text-blue-400 hover:text-blue-300 flex items-center gap-1"
                        >
                          <ExternalLink className="w-3 h-3" /> Abrir
                        </a>
                      </div>
                    </div>
                    <div
                      className="shrink-0 w-10 h-10 rounded-xl flex flex-col items-center justify-center text-[10px] font-bold"
                      style={{ background: `${getValorColor(n.valor)}15`, color: getValorColor(n.valor) }}
                    >
                      <TrendingUp className="w-3.5 h-3.5 mb-0.5" />
                      {n.valor}
                    </div>
                  </div>
                </button>
              )
            })
          )}
          {!loading && hayMas && (
            <button
              type="button"
              onClick={() => setLimite((l) => l + PAGE_NOTICIAS)}
              className="w-full text-xs text-text-secondary hover:text-text-primary py-2 border border-border rounded-xl"
            >
              Cargar más
            </button>
          )}
        </div>

        <div className="space-y-3">
          {selected && (
            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Noticia seleccionada</h4>
              <div className="space-y-2 text-xs">
                <div className="flex items-center gap-2">
                  <span
                    className="text-[9px] px-1.5 py-0.5 rounded font-semibold"
                    style={{
                      background: `${RAMA_COLORS[selected.rama_principal] || "#6b7280"}15`,
                      color: RAMA_COLORS[selected.rama_principal] || "#6b7280",
                    }}
                  >
                    {RAMA_LABELS[selected.rama_principal] || selected.rama_principal}
                  </span>
                  <span
                    className={cn(
                      "text-[9px] px-1.5 py-0.5 rounded font-semibold uppercase tracking-wider",
                      selected.valor >= 100 && "bg-red-500/15 text-red-400",
                      selected.valor >= 50 && selected.valor < 100 && "bg-orange-500/15 text-orange-400",
                      selected.valor >= 25 && selected.valor < 50 && "bg-yellow-500/15 text-yellow-400",
                      selected.valor < 25 && "bg-gray-500/10 text-gray-400"
                    )}
                  >
                    {getValorLabel(selected.valor)} ({selected.valor} pts)
                  </span>
                </div>
                <p className="text-text-primary font-semibold leading-snug">{selected.titulo}</p>
                <p className="text-text-secondary">{selected.fuente_original}</p>
                {selected.ramas && selected.ramas.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {selected.ramas.map((r) => (
                      <span
                        key={r}
                        className="text-[9px] px-1.5 py-0.5 rounded-full bg-bg-primary text-text-secondary border border-border"
                      >
                        {RAMA_LABELS[r] || r}
                      </span>
                    ))}
                  </div>
                )}
                <p className="text-text-secondary flex items-center gap-1">
                  <Clock className="w-3 h-3 text-green-400" />
                  {selected.publicado ? new Date(selected.publicado).toLocaleString("es-PE") : "-"}
                </p>
                <a
                  href={selected.enlace}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-blue-400 hover:text-blue-300"
                >
                  <ExternalLink className="w-3 h-3" /> Abrir original
                </a>
              </div>
            </div>
          )}

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-2">Resumen por rama</h4>
            <div className="space-y-1.5 text-xs">
              {RAMAS.map((r) => {
                const info = resumen[r]
                const color = RAMA_COLORS[r]
                if (!info) return null
                return (
                  <div key={r} className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full" style={{ background: color }} />
                      <span className="text-text-secondary">{RAMA_LABELS[r]}</span>
                    </span>
                    <span className="text-text-primary font-medium">
                      {info.total}
                      {info.alto_valor > 0 && (
                        <span className="text-orange-400 ml-1">({info.alto_valor})</span>
                      )}
                    </span>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
