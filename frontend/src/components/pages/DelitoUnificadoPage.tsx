import { useEffect, useRef, useState } from "react"
import { useDelitoStore } from "../../store/useDelitoStore"
import { DelitoMap } from "../map/DelitoMap"
import { CrimeHeatmap } from "../map/CrimeHeatmap"
import { cn } from "../../utils/cn"
import { Map, CalendarDays, MapPin, RefreshCw, Shield, Database, Clock, Info, Flame } from "lucide-react"

const AUTO_REFRESH_MS = 60000

type ViewMode = "icons" | "heatmap"

export function DelitoUnificadoPage() {
  const {
    points, total, crimeTypes, years, departments,
    provinces, districts, isLoading, updateInfo, lastUpdatedAt, error,
    selectedYear, selectedCrimeType, selectedDepartment,
    selectedProvince, selectedDistrict,
    fetchCrimeTypes, fetchYears, fetchDepartments,
    fetchUpdateInfo, fetchProvinces, fetchPoints,
    setYear, setCrimeType, setDepartment,
    setProvince, setDistrict,
  } = useDelitoStore()

  const [viewMode, setViewMode] = useState<ViewMode>("icons")

  const autoRefreshRef = useRef<ReturnType<typeof setInterval> | null>(null)

  useEffect(() => {
    fetchCrimeTypes()
    fetchYears()
    fetchDepartments()
    fetchUpdateInfo()
  }, [fetchCrimeTypes, fetchYears, fetchDepartments, fetchUpdateInfo])

  useEffect(() => {
    fetchPoints(selectedYear, selectedCrimeType)
    fetchProvinces()
    // Carga inicial a proposito: los cambios de filtro los atiende el suscriptor de abajo; sin esto se duplicarian peticiones.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    autoRefreshRef.current = setInterval(() => {
      fetchUpdateInfo()
      const st = useDelitoStore.getState()
      fetchPoints(
        st.selectedYear,
        st.selectedCrimeType,
        st.selectedDepartment || undefined,
        st.selectedProvince || undefined,
        st.selectedDistrict || undefined,
      )
    }, AUTO_REFRESH_MS)
    return () => {
      if (autoRefreshRef.current) clearInterval(autoRefreshRef.current)
    }
  }, [fetchUpdateInfo, fetchPoints])

  const handleUpdate = () => {
    fetchPoints(
      selectedYear,
      selectedCrimeType,
      selectedDepartment || undefined,
      selectedProvince || undefined,
      selectedDistrict || undefined,
    )
    fetchUpdateInfo()
  }

  const handleDepartmentChange = (dept: string) => {
    setDepartment(dept)
    if (dept) {
      fetchProvinces(dept)
    }
  }

  const lastArcGISYear = updateInfo?.arcgis?.latest_year
  const sidpolEnd = updateInfo?.sidpol?.end

  return (
    <div className="space-y-4">
      {error && (
        <div role="alert" className="rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
          {error}
        </div>
      )}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            <Map className="w-5 h-5 text-red-500" />
            Mapa del Delito
          </h1>
          <p className="text-xs text-text-secondary mt-0.5 flex items-center gap-2">
            <Database className="w-3 h-3" />
            Denuncias PNP georreferenciadas · Fuente: INEI DataCrim / MININTER
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs text-text-secondary">
          {updateInfo && (
            <div className="flex items-center gap-3">
              <span className="flex items-center gap-1">
                <Info className="w-3 h-3 text-blue-400" />
                ArcGIS: {lastArcGISYear || "N/A"} · SIDPOL: {sidpolEnd || "N/A"}
              </span>
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3 text-green-400" />
                {lastUpdatedAt
                  ? new Date(lastUpdatedAt).toLocaleTimeString("es-PE", { hour: "2-digit", minute: "2-digit" })
                  : "—"}
              </span>
            </div>
          )}
          <span className="flex items-center gap-1">
            <Shield className="w-4 h-4" />
            {total.toLocaleString("es-PE")} denuncias
          </span>
        </div>
      </div>

      <div className="bg-card-primary border border-border rounded-2xl p-4">
        <div className="flex flex-wrap gap-3 items-end">
          <div className="min-w-36">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1">
              <CalendarDays className="w-3 h-3" /> Año
            </label>
            <select
              value={selectedYear}
              onChange={(e) => setYear(Number(e.target.value))}
              aria-label="Seleccionar año"
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-red-500/50"
            >
              {years.map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
          </div>

          <div className="min-w-44">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1">
              <MapPin className="w-3 h-3" /> Tipo de Delito
            </label>
            <select
              value={selectedCrimeType}
              onChange={(e) => setCrimeType(e.target.value)}
              aria-label="Seleccionar tipo de delito"
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-red-500/50"
            >
              {crimeTypes.map((ct) => (
                <option key={ct.id} value={ct.id}>{ct.name}</option>
              ))}
            </select>
          </div>

          <div className="min-w-40">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1">
              <MapPin className="w-3 h-3" /> Departamento
            </label>
            <select
              value={selectedDepartment}
              onChange={(e) => handleDepartmentChange(e.target.value)}
              aria-label="Seleccionar departamento"
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-red-500/50"
            >
              <option value="">Todos</option>
              {departments.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          <div className="min-w-40">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1">
              <MapPin className="w-3 h-3" /> Provincia
            </label>
            <select
              value={selectedProvince}
              onChange={(e) => setProvince(e.target.value)}
              aria-label="Seleccionar provincia"
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-red-500/50"
              disabled={!selectedDepartment}
            >
              <option value="">Todas</option>
              {provinces.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>

          <div className="min-w-40">
            <label className="text-[10px] text-text-secondary uppercase tracking-wider mb-1 block flex items-center gap-1">
              <MapPin className="w-3 h-3" /> Distrito
            </label>
            <select
              value={selectedDistrict}
              onChange={(e) => setDistrict(e.target.value)}
              aria-label="Seleccionar distrito"
              className="w-full bg-bg-primary border border-border rounded-md px-3 py-2 text-sm text-text-primary outline-none focus:border-red-500/50"
              disabled={!selectedProvince}
            >
              <option value="">Todos</option>
              {districts.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          <button
            onClick={handleUpdate}
            disabled={isLoading}
            className={cn(
              "flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-medium transition-all",
              "bg-red-600 text-white hover:bg-red-500",
              "disabled:opacity-50 disabled:cursor-not-allowed"
            )}
          >
            <RefreshCw className={cn("w-4 h-4", isLoading && "animate-spin")} />
            {isLoading ? "Cargando..." : "Actualizar"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3">
          {viewMode === "icons" ? (
            <DelitoMap
              points={points}
              total={total}
              containerClassName="h-[calc(100vh-20rem)]"
            />
          ) : (
            <CrimeHeatmap
              points={points}
              total={total}
              containerClassName="h-[calc(100vh-20rem)]"
            />
          )}
        </div>

        <div className="space-y-3">
          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-3">Vista</h4>
            <div className="flex gap-2">
              <button
                onClick={() => setViewMode("icons")}
                aria-label="Vista de iconos"
                aria-pressed={viewMode === "icons"}
                className={cn(
                  "flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all",
                  viewMode === "icons"
                    ? "bg-red-600/10 text-red-400 border border-red-600/20"
                    : "text-text-secondary hover:bg-bg-primary hover:text-text-primary bg-bg-primary/50"
                )}
              >
                <MapPin className="w-3.5 h-3.5" />
                Iconos
              </button>
              <button
                onClick={() => setViewMode("heatmap")}
                aria-label="Vista de mapa de calor"
                aria-pressed={viewMode === "heatmap"}
                className={cn(
                  "flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all",
                  viewMode === "heatmap"
                    ? "bg-orange-600/10 text-orange-400 border border-orange-600/20"
                    : "text-text-secondary hover:bg-bg-primary hover:text-text-primary bg-bg-primary/50"
                )}
              >
                <Flame className="w-3.5 h-3.5" />
                Calor
              </button>
            </div>
          </div>

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-3 flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5 text-red-500" />
              Tipos de delito
            </h4>
            <div className="space-y-1 max-h-72 overflow-y-auto">
              {crimeTypes.map((ct) => (
                <button
                  key={ct.id}
                  onClick={() => setCrimeType(ct.id)}
                  className={cn(
                    "w-full text-left px-3 py-1.5 rounded-lg text-xs transition-all",
                    selectedCrimeType === ct.id
                      ? "bg-red-600/10 text-red-400 border border-red-600/20"
                      : "text-text-secondary hover:bg-bg-primary hover:text-text-primary"
                  )}
                >
                  {ct.name}
                </button>
              ))}
            </div>
          </div>

          <div className="bg-card-primary border border-border rounded-2xl p-4">
            <h4 className="text-xs font-semibold text-text-primary mb-2">Actualización</h4>
            <div className="space-y-2 text-[10px] text-text-secondary">
              <div className="flex items-center gap-2">
                <Database className="w-3 h-3 text-blue-400" />
                <span>ArcGIS INEI: <strong className="text-text-primary">{lastArcGISYear || "—"}</strong></span>
              </div>
              <div className="flex items-center gap-2">
                <Database className="w-3 h-3 text-green-400" />
                <span>SIDPOL: <strong className="text-text-primary">{sidpolEnd || "—"}</strong></span>
              </div>
              <div className="flex items-center gap-2">
                <Clock className="w-3 h-3" />
                <span>Última consulta: <strong className="text-text-primary">
                  {lastUpdatedAt
                    ? new Date(lastUpdatedAt).toLocaleString("es-PE")
                    : "—"}
                </strong></span>
              </div>
              <div className="flex items-center gap-2">
                <RefreshCw className="w-3 h-3" />
                <span>Auto-actualiza cada 60s</span>
              </div>
            </div>
          </div>

          {viewMode === "icons" ? (
            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Leyenda</h4>
              <div className="space-y-2 text-xs text-text-secondary">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#ef4444" }} />
                  <span>Robo / Hurto</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#7f1d1d" }} />
                  <span>Homicidio</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#a855f7" }} />
                  <span>Drogas</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#3b82f6" }} />
                  <span>Estafas</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#6b7280" }} />
                  <span>Otros</span>
                </div>
                <div className="pt-2 text-[10px] text-text-secondary border-t border-border mt-2">
                  <p>Fuente: INEI DataCrim</p>
                  <p>Datos abiertos del MININTER</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="bg-card-primary border border-border rounded-2xl p-4">
              <h4 className="text-xs font-semibold text-text-primary mb-2">Leyenda</h4>
              <div className="space-y-2 text-xs text-text-secondary">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#4575b4" }} />
                  <span>Baja densidad</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#fee090" }} />
                  <span>Media densidad</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded" style={{ background: "#d73027" }} />
                  <span>Alta densidad</span>
                </div>
                <div className="pt-2 text-[10px] text-text-secondary border-t border-border mt-2">
                  <p>Fuente: INEI DataCrim</p>
                  <p>Datos de denuncias registradas por la PNP</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
