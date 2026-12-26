import { useState, useMemo } from "react"
import { useLoad } from "../../hooks/useLoad"
import {
  Newspaper,
  Search,
  ExternalLink,
  Clock,
  MessageCircle,
  Tag,
  TrendingUp,
  Filter,
  ArrowUpDown,
} from "lucide-react"
import { cn } from "../../utils/cn"
import type { Noticia, NoticiasResponse, FuentesResponse } from "../../types/noticias"
import { AlertTriangle, X } from "lucide-react"
import { api } from "../../utils/api"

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

function formatFecha(iso: string): string {
  if (!iso) return ""
  try {
    const d = new Date(iso)
    return d.toLocaleString("es-PE", {
      day: "2-digit", month: "short", year: "numeric",
      hour: "2-digit", minute: "2-digit",
    })
  } catch {
    return iso
  }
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

export function NoticiasPage() {
  const [search, setSearch] = useState("")
  const [fuenteFilter, setFuenteFilter] = useState("")
  const [minValor, setMinValor] = useState(0)
  const [sortBy, setSortBy] = useState<"valor" | "fecha">("fecha")
  const [selected, setSelected] = useState<Noticia | null>(null)
  const [fechaDesde, setFechaDesde] = useState("")
  const [fechaHasta, setFechaHasta] = useState("")

  const { data: loaded, error: loadError, loading, reload: fetchData } = useLoad(async () => {
    const params = new URLSearchParams()
    if (fuenteFilter) params.set("fuente", fuenteFilter)
    if (minValor > 0) params.set("valor_min", String(minValor))
    if (search) params.set("busqueda", search)
    if (fechaDesde) params.set("desde", fechaDesde)
    if (fechaHasta) params.set("hasta", fechaHasta)
    const qs = params.toString()
    const [resN, resF] = await Promise.all([
      api.get<NoticiasResponse>(`/noticias/${qs ? `?${qs}` : ""}`),
      api.get<FuentesResponse>("/noticias/fuentes"),
    ])
    return { noticias: resN.noticias, fuentes: resF.fuentes }
  }, [fuenteFilter, minValor, search, fechaDesde, fechaHasta])
  const noticias: Noticia[] = useMemo(() => loaded?.noticias ?? [], [loaded])
  const fuentes: string[] = loaded?.fuentes ?? []
  // El banner se puede descartar; un error nuevo vuelve a mostrarse.
  const [dismissedError, setDismissedError] = useState<unknown>(null)
  const error = loadError && loadError !== dismissedError
    ? (loadError && typeof loadError === "object" && "detail" in loadError
      ? (loadError as { detail: string }).detail
      : "Error al cargar noticias")
    : null

  const sorted = useMemo(() => {
    const r = [...noticias]
    if (sortBy === "valor") {
      r.sort((a, b) => b.valor - a.valor || (b.publicado > a.publicado ? 1 : -1))
    } else {
      r.sort((a, b) => (b.publicado > a.publicado ? 1 : -1) || b.valor - a.valor)
    }
    return r
  }, [noticias, sortBy])

  const stats = useMemo(() => {
    const total = noticias.length
    const criticas = noticias.filter((n) => n.valor >= 100).length
    const altas = noticias.filter((n) => n.valor >= 50 && n.valor < 100).length
    return { total, criticas, altas }
  }, [noticias])

  const allTags = useMemo(() => {
    const tags = new Set<string>()
    noticias.forEach((n) => n.etiquetas?.forEach((t) => tags.add(t)))
    return Array.from(tags).sort()
  }, [noticias])

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            <Newspaper className="w-5 h-5 text-blue-500" />
            Noticias Perú - Google News
          </h1>
          <p className="text-xs text-text-secondary mt-0.5">
            Últimas noticias de fuentes peruanas
            <span className="ml-3 text-blue-400">{stats.total} noticias</span>
            {stats.criticas > 0 && (
              <span className="ml-2 text-red-400 font-medium">{stats.criticas} críticas</span>
            )}
            {stats.altas > 0 && (
              <span className="ml-2 text-orange-400">{stats.altas} alto valor</span>
            )}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 items-center">
        <div className="flex-1 min-w-48 relative">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-text-secondary" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por título, descripción..."
            className="w-full bg-card-primary border border-border rounded-xl pl-9 pr-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50 transition-colors"
            aria-label="Buscar noticias"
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
            value={fuenteFilter}
            onChange={(e) => setFuenteFilter(e.target.value)}
            className="bg-transparent text-sm text-text-primary outline-none cursor-pointer"
            aria-label="Filtrar por fuente"
          >
            <option value="">Fuente: Todas</option>
            {fuentes.map((f) => (
              <option key={f} value={f}>{f}</option>
            ))}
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
          className="px-4 py-2 rounded-xl text-sm font-medium bg-blue-700 text-white hover:bg-blue-600 disabled:opacity-50 transition-colors"
        >
          {loading ? "..." : "Actualizar"}
        </button>
      </div>

      {error && (
        <div className="flex items-start gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-xs text-red-400">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <span className="flex-1">{error}</span>
          <button onClick={() => setDismissedError(loadError)} className="shrink-0 hover:text-red-300" aria-label="Descartar error">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3 space-y-2 max-h-[calc(100vh-16rem)] overflow-y-auto pr-1">
          {loading ? (
            <div className="text-center text-text-secondary text-sm py-8">Cargando noticias...</div>
          ) : sorted.length === 0 ? (
            <div className="text-center text-text-secondary text-sm py-8">
              {fuenteFilter || search || minValor > 0 || fechaDesde || fechaHasta
                ? "No se encontraron noticias con los filtros seleccionados"
                : "No se encontraron noticias hoy"}
            </div>
          ) : (
            sorted.map((n) => (
              <button
                key={n.id}
                onClick={() => setSelected(selected?.id === n.id ? null : n)}
                className={cn(
                  "w-full text-left bg-card-primary border rounded-2xl p-4 transition-all",
                  selected?.id === n.id
                    ? "border-blue-500/40 shadow-lg shadow-blue-500/5"
                    : "border-border hover:border-blue-500/20"
                )}
              >
                <div className="flex items-start gap-3">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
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
                      <span className="text-[10px] text-text-secondary truncate">{n.fuente}</span>
                    </div>
                    <h3 className="text-sm font-semibold text-text-primary leading-snug">{n.titulo}</h3>
                    {n.etiquetas && n.etiquetas.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-1.5">
                        {n.etiquetas.map((tag) => (
                          <span
                            key={tag}
                            className="text-[9px] px-1.5 py-0.5 rounded-full bg-bg-primary text-text-secondary border border-border"
                          >
                            {tag}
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
                    style={{
                      background: `${getValorColor(n.valor)}15`,
                      color: getValorColor(n.valor),
                    }}
                  >
                    <TrendingUp className="w-3.5 h-3.5 mb-0.5" />
                    {n.valor}
                  </div>
                </div>
              </button>
            ))
          )}
        </div>

        <div className="space-y-3">
          {selected && (
            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Noticia seleccionada</h4>
              <div className="space-y-2 text-xs">
                <span
                  className={cn(
                    "inline-block text-[9px] px-1.5 py-0.5 rounded font-semibold uppercase tracking-wider",
                    selected.valor >= 100 && "bg-red-500/15 text-red-400",
                    selected.valor >= 50 && selected.valor < 100 && "bg-orange-500/15 text-orange-400",
                    selected.valor >= 25 && selected.valor < 50 && "bg-yellow-500/15 text-yellow-400",
                    selected.valor < 25 && "bg-gray-500/10 text-gray-400"
                  )}
                >
                  {getValorLabel(selected.valor)} ({selected.valor} pts)
                </span>
                <p className="text-text-primary font-semibold leading-snug">{selected.titulo}</p>
                <p className="text-text-secondary flex items-center gap-1">
                  <MessageCircle className="w-3 h-3 text-blue-400" /> {selected.fuente}
                </p>
                <p className="text-text-secondary flex items-center gap-1">
                  <Clock className="w-3 h-3 text-blue-400" /> {formatFecha(selected.publicado)}
                </p>
                {selected.etiquetas && selected.etiquetas.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {selected.etiquetas.map((tag) => (
                      <span
                        key={tag}
                        className="text-[9px] px-1.5 py-0.5 rounded-full bg-bg-primary text-text-secondary border border-border flex items-center gap-1"
                      >
                        <Tag className="w-2.5 h-2.5" /> {tag}
                      </span>
                    ))}
                  </div>
                )}
                <a
                  href={selected.enlace}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-blue-400 hover:text-blue-300"
                >
                  <ExternalLink className="w-3 h-3" /> Abrir en original
                </a>
              </div>
            </div>
          )}

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-2">Estadísticas</h4>
            <div className="space-y-1.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-text-secondary">Total</span>
                <span className="text-text-primary font-medium">{stats.total}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-red-500" />
                  <span className="text-text-secondary">Críticas</span>
                </span>
                <span className="text-red-400 font-medium">{stats.criticas}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-orange-500" />
                  <span className="text-text-secondary">Altas</span>
                </span>
                <span className="text-orange-400 font-medium">{stats.altas}</span>
              </div>
            </div>
          </div>

          {allTags.length > 0 && (
            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Categorías</h4>
              <div className="flex flex-wrap gap-1">
                {allTags.map((tag) => (
                  <span
                    key={tag}
                    className="text-[9px] px-1.5 py-0.5 rounded-full bg-bg-primary text-text-secondary border border-border"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
