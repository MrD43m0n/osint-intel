import { useEffect, useState } from "react"
import { useLocation, useNavigate } from "react-router-dom"
import { useAuthStore } from "../../store/useAuthStore"
import { studyService } from "../../services/study.service"
import { DATACRIM_ENABLED, DEFAULT_PAGE } from "../../config/features"
import { cn } from "../../utils/cn"
import {
  Settings, Shield, ClipboardList, LogOut, UserCircle,
  Truck, Route, Newspaper, Activity, Crosshair, Monitor,
  BarChart3, FileText, Target, CheckSquare,
} from "lucide-react"

const navItems = [
  { icon: Monitor, label: "COP - Puesto de Comando", id: "cop" },
  { icon: BarChart3, label: "Analítica de Riesgo", id: "risk" },
  { icon: FileText, label: "SITREP", id: "sitrep" },
  { icon: Target, label: "Recursos", id: "resources" },
  { icon: CheckSquare, label: "Tareas", id: "tasks" },
  { icon: Crosshair, label: "Mapa del Delito", id: "mapadelito" },
  { icon: Truck, label: "Bomberos - 24h", id: "bomberos" },
  { icon: Activity, label: "Sismos y Tsunamis", id: "sismos" },
  { icon: Newspaper, label: "Noticias Perú", id: "noticias" },
  { icon: Shield, label: "Noticias Militares", id: "militares" },
  { icon: Route, label: "SUTRAN - Alertas Viales", id: "sutran" },
]

const adminNavItems = [
  { icon: UserCircle, label: "Usuarios", id: "users" },
  { icon: ClipboardList, label: "Auditoría", id: "audit" },
]

export function Sidebar() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const location = useLocation()
  const activePage = location.pathname.replace("/", "") || DEFAULT_PAGE
  const isAdmin = user?.role === "admin"
  const [studyEnabled, setStudyEnabled] = useState(false)

  // Estudio: solo se muestra si el servidor tiene el módulo activo. La captura es solo del administrador.
  useEffect(() => {
    studyService.status().then((s) => setStudyEnabled(s.enabled)).catch(() => setStudyEnabled(false))
  }, [])

  // Ejecutar ejercicios: personal de análisis y observador.
  const puedeEjecutarEstudio = studyEnabled && (user?.role === "analyst" || isAdmin)
  // Indicadores: lectura para cualquier usuario cuando el módulo está activo.
  const studyNavItems = [
    ...(puedeEjecutarEstudio ? [{ icon: CheckSquare, label: "Ejecutar ejercicio", id: "estudio-ejecutar" }] : []),
    ...(studyEnabled ? [{ icon: BarChart3, label: "Indicadores del estudio", id: "indicadores" }] : []),
  ]

  const adminItems = studyEnabled
    ? [...adminNavItems, { icon: CheckSquare, label: "Ejercicios del estudio", id: "estudio-ejercicios" }, { icon: CheckSquare, label: "Captura de fichas", id: "estudio-captura" }]
    : adminNavItems

  const handleNav = (id: string) => navigate(`/${id}`)

  return (
    <aside
      className="w-64 bg-bg-secondary border-r border-border flex flex-col h-screen sticky top-0"
      aria-label="Navegación principal"
    >
      <div className="p-4 border-b border-border">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center">
            <Shield className="w-5 h-5 text-white" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-text-primary tracking-wider">OSINT INTEL</h1>
            <p className="text-[10px] text-text-secondary">Intelligence Platform</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto" aria-label="Secciones">
        {[...navItems.filter((item) => DATACRIM_ENABLED || item.id !== "mapadelito"), ...studyNavItems].map((item) => (
          <button
            key={item.id}
            onClick={() => handleNav(item.id)}
            aria-current={activePage === item.id ? "page" : undefined}
            aria-label={item.label}
            className={cn(
              "w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-all duration-200",
              activePage === item.id
                ? "bg-blue-600/10 text-blue-400 border border-blue-600/20"
                : "text-text-secondary hover:bg-card-primary hover:text-text-primary",
            )}
          >
            <item.icon className="w-4 h-4" aria-hidden="true" />
            {item.label}
          </button>
        ))}

        {isAdmin && (
          <>
            <div className="pt-3 pb-1">
              <p className="text-[10px] text-text-secondary uppercase tracking-wider px-3">Administración</p>
            </div>
            {adminItems.map((item) => (
              <button
                key={item.id}
                onClick={() => handleNav(item.id)}
                aria-current={activePage === item.id ? "page" : undefined}
                aria-label={item.label}
                className={cn(
                  "w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-all duration-200",
                  activePage === item.id
                    ? "bg-purple-600/10 text-purple-400 border border-purple-600/20"
                    : "text-text-secondary hover:bg-card-primary hover:text-text-primary",
                )}
              >
                <item.icon className="w-4 h-4" aria-hidden="true" />
                {item.label}
              </button>
            ))}
          </>
        )}
      </nav>

      <div className="p-3 border-t border-border space-y-1 flex-shrink-0">
        {user && (
          <button
            onClick={() => handleNav("profile")}
            className="w-full flex items-center justify-between px-3 py-2 text-xs text-text-secondary truncate hover:bg-card-primary rounded-lg transition-colors"
            aria-label={`Perfil de ${user.username}`}
          >
            <span className="text-text-primary font-medium">{user.username}</span>
            <span className="ml-2 text-[10px] px-1.5 py-0.5 rounded-full bg-blue-600/10 text-blue-400">{user.role}</span>
          </button>
        )}
        <div className="flex gap-1">
          <button
            onClick={() => handleNav("config")}
            className="flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm text-text-secondary hover:bg-card-primary hover:text-text-primary transition-all"
            aria-label="Configuración"
          >
            <Settings className="w-4 h-4" aria-hidden="true" />
          </button>
          <button
            onClick={logout}
            className="flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm text-text-secondary hover:bg-risk-critical/10 hover:text-risk-critical transition-all"
            aria-label="Cerrar sesión"
          >
            <LogOut className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </aside>
  )
}
