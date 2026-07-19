import { useState, useEffect } from "react"
import { useAuthStore } from "../../store/useAuthStore"
import { Shield, Loader2 } from "lucide-react"

const API_BASE = "/api"

interface Log {
  id: number
  user_id: number | null
  username: string | null
  action: string
  resource: string | null
  detail: string | null
  ip_address: string | null
  created_at: string
}

export function AuditPage() {
  const { token, user: currentUser } = useAuthStore()
  const [logs, setLogs] = useState<Log[]>([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [actionFilter, setActionFilter] = useState("")

  const headers = {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }

  const fetchLogs = async () => {
    setLoading(true)
    try {
      let url = `${API_BASE}/audit?skip=${(page - 1) * 50}&limit=50`
      if (actionFilter) url += `&action=${actionFilter}`
      const res = await fetch(url, { headers })
      if (res.ok) {
        const data = await res.json()
        setLogs(data.logs || [])
        setTotal(data.total || 0)
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchLogs() }, [page, actionFilter])

  if (currentUser?.role !== "admin") {
    return (
      <div className="text-center py-12">
        <Shield className="w-12 h-12 text-text-secondary mx-auto mb-3" />
        <p className="text-text-secondary">Acceso restringido a administradores</p>
      </div>
    )
  }

  const totalPages = Math.ceil(total / 50)

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-text-primary">Auditoría de Accesos</h2>
          <p className="text-sm text-text-secondary mt-1">{total} registros</p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={actionFilter}
            onChange={(e) => { setActionFilter(e.target.value); setPage(1) }}
            aria-label="Filtrar por acción"
            className="bg-bg-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary outline-none"
          >
            <option value="">Todas las acciones</option>
            <option value="user.login">Login</option>
            <option value="user.register">Registro</option>
            <option value="user.create">Creación</option>
            <option value="user.update">Actualización</option>
            <option value="user.delete">Eliminación</option>
          </select>
        </div>
      </div>

      <div className="bg-card-primary border border-border rounded-2xl overflow-hidden">
        {loading ? (
          <div className="flex justify-center py-8"><Loader2 className="w-6 h-6 text-blue-400 animate-spin" /></div>
        ) : (
          <table className="w-full text-sm" aria-label="Registro de auditoría">
            <thead>
              <tr className="border-b border-border text-text-secondary text-xs uppercase tracking-wider">
                <th className="text-left px-4 py-3 font-medium">Fecha</th>
                <th className="text-left px-4 py-3 font-medium">Usuario</th>
                <th className="text-left px-4 py-3 font-medium">Acción</th>
                <th className="text-left px-4 py-3 font-medium">Detalle</th>
                <th className="text-left px-4 py-3 font-medium">IP</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.id} className="border-b border-border last:border-0 hover:bg-card-secondary/50">
                  <td className="px-4 py-3 text-text-secondary text-xs">{new Date(log.created_at).toLocaleString()}</td>
                  <td className="px-4 py-3 text-text-primary font-medium">{log.username || "-"}</td>
                  <td className="px-4 py-3">
                    <span className={`text-xs px-2 py-1 rounded-full ${
                      log.action.includes("login") ? "bg-blue-500/20 text-blue-400" :
                      log.action.includes("delete") ? "bg-risk-critical/20 text-risk-critical" :
                      log.action.includes("create") ? "bg-risk-low/20 text-risk-low" :
                      "bg-gray-500/20 text-gray-400"
                    }`}>{log.action}</span>
                  </td>
                  <td className="px-4 py-3 text-text-secondary text-xs max-w-xs truncate">{log.detail || "-"}</td>
                  <td className="px-4 py-3 text-text-secondary text-xs">{log.ip_address || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {totalPages > 1 && (
        <div className="flex justify-center gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
            aria-label="Página anterior"
            className="px-3 py-1 bg-card-primary border border-border rounded-lg text-xs text-text-secondary disabled:opacity-50 hover:text-text-primary transition-colors"
          >Anterior</button>
          <span className="px-3 py-1 text-xs text-text-secondary">Página {page} de {totalPages}</span>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage(page + 1)}
            aria-label="Página siguiente"
            className="px-3 py-1 bg-card-primary border border-border rounded-lg text-xs text-text-secondary disabled:opacity-50 hover:text-text-primary transition-colors"
          >Siguiente</button>
        </div>
      )}
    </div>
  )
}
