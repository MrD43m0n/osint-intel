import { Search, Bell, User, Globe, Moon, Sun } from "lucide-react"
import { useState, useEffect } from "react"
import { useStore } from "../../store/useStore"
import { useTheme } from "../../context/ThemeContext"
import { cn } from "../../utils/cn"
import { BasemapSwitcher } from "../map/BasemapSwitcher"

export function Header() {
  const { darkMode, toggleDark } = useTheme()
  const { searchQuery, setSearchQuery, alerts, fetchAlerts } = useStore()
  const [notifOpen, setNotifOpen] = useState(false)
  const activeAlerts = alerts.filter(a => a.status === "active")
  const notificationsCount = activeAlerts.length

  useEffect(() => {
    fetchAlerts()
    const interval = setInterval(fetchAlerts, 30000)
    return () => clearInterval(interval)
  }, [fetchAlerts])

  return (
    <header className="h-14 bg-bg-secondary border-b border-border px-4 flex items-center gap-4 sticky top-0 z-30">
      <div className="flex-1 relative max-w-xl">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-secondary" />
        <input
          type="text"
          placeholder="Buscar eventos, lugares, entidades..."
          aria-label="Buscar eventos, lugares, entidades"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full bg-bg-primary border border-border rounded-lg pl-10 pr-4 py-2 text-sm text-text-primary placeholder:text-text-secondary outline-none focus:border-blue-500/50 transition-colors"
        />
      </div>

      <div className="flex items-center gap-2">
        <BasemapSwitcher />
        <button
          onClick={toggleDark}
          className="p-2 rounded-lg hover:bg-card-primary text-text-secondary hover:text-text-primary transition-colors"
          aria-label="Alternar modo oscuro"
        >
          {darkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </button>

        <button className="p-2 rounded-lg hover:bg-card-primary text-text-secondary hover:text-text-primary transition-colors" aria-label="Idioma">
          <Globe className="w-4 h-4" aria-hidden="true" />
        </button>

        <div className="relative">
          <button
            onClick={() => setNotifOpen(!notifOpen)}
            className="p-2 rounded-lg hover:bg-card-primary text-text-secondary hover:text-text-primary transition-colors relative"
            aria-label="Notificaciones"
            aria-expanded="false"
          >
            <Bell className="w-4 h-4" />
            {notificationsCount > 0 && (
              <span className="absolute -top-0.5 -right-0.5 w-4 h-4 bg-risk-critical rounded-full text-[10px] text-white flex items-center justify-center font-bold">
                {notificationsCount}
              </span>
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 top-full mt-2 w-72 bg-card-secondary border border-border rounded-xl shadow-lg overflow-hidden">
              <div className="p-3 border-b border-border">
                <h3 className="text-sm font-semibold text-text-primary">Notificaciones</h3>
              </div>
              <div className="max-h-64 overflow-y-auto">
                {activeAlerts.length === 0 && (
                  <div className="px-3 py-4 text-center text-xs text-text-secondary">
                    No hay alertas activas
                  </div>
                )}
                {activeAlerts.slice(0, 10).map((alert) => (
                  <div key={alert.id} className="px-3 py-2 border-b border-border hover:bg-card-primary cursor-pointer">
                    <div className="flex items-center gap-2">
                      <div className={cn("w-2 h-2 rounded-full", {
                        "bg-risk-critical": alert.severity === "critico",
                        "bg-risk-high": alert.severity === "alto",
                        "bg-risk-moderate": alert.severity === "medio",
                      })} />
                      <p className="text-xs text-text-primary">{alert.message}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="w-8 h-8 rounded-full bg-blue-600/20 border border-blue-600/30 flex items-center justify-center ml-1">
          <User className="w-4 h-4 text-blue-400" />
        </div>
      </div>
    </header>
  )
}
