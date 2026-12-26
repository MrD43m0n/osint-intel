import { useState, useEffect } from "react"
import { useAuthStore } from "../../store/useAuthStore"
import { Shield, UserPlus, Loader2 } from "lucide-react"

const API_BASE = "/api"

interface User {
  id: number
  username: string
  email: string
  role: string
  is_active: boolean
  created_at: string
  last_login_at: string | null
}

export function UsersPage() {
  const { token, user: currentUser } = useAuthStore()
  const [users, setUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ username: "", email: "", password: "", role: "viewer" })

  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }

  const fetchUsers = async () => {
    try {
      const res = await fetch(`${API_BASE}/users`, { headers })
      if (res.ok) {
        const data = await res.json()
        setUsers(data.users || [])
      }
    } finally {
      setLoading(false)
    }
  }

  // Carga al montar; el token no cambia mientras se muestra la pantalla.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { fetchUsers() }, [])

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault()
    const res = await fetch(`${API_BASE}/users`, {
      method: "POST",
      headers,
      body: JSON.stringify(form),
    })
    if (res.ok) {
      setShowForm(false)
      setForm({ username: "", email: "", password: "", role: "viewer" })
      fetchUsers()
    }
  }

  const toggleActive = async (user: User) => {
    await fetch(`${API_BASE}/users/${user.id}`, {
      method: "PATCH",
      headers,
      body: JSON.stringify({ is_active: !user.is_active }),
    })
    fetchUsers()
  }

  if (currentUser?.role !== "admin") {
    return (
      <div className="text-center py-12">
        <Shield className="w-12 h-12 text-text-secondary mx-auto mb-3" />
        <p className="text-text-secondary">Acceso restringido a administradores</p>
      </div>
    )
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-6 h-6 text-blue-400 animate-spin" />
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-text-primary">Usuarios</h2>
          <p className="text-sm text-text-secondary mt-1">{users.length} usuarios registrados</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg px-4 py-2 text-sm font-medium transition-colors"
        >
          <UserPlus className="w-4 h-4" />
          Nuevo Usuario
        </button>
      </div>

      {showForm && (
        <form onSubmit={createUser} className="bg-card-primary border border-border rounded-2xl p-4 space-y-3">
          <div className="grid grid-cols-4 gap-3">
            <input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })}
              placeholder="Usuario" required
              aria-label="Nombre de usuario"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <input value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })}
              placeholder="Email" type="email" required
              aria-label="Correo electrónico"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <input value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })}
              placeholder="Contraseña" type="password" required
              aria-label="Contraseña"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}
              aria-label="Rol del usuario"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50">
              <option value="viewer">Viewer</option>
              <option value="analyst">Analyst</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={() => setShowForm(false)}
              className="px-3 py-1.5 text-sm text-text-secondary hover:text-text-primary transition-colors">Cancelar</button>
            <button type="submit"
              className="bg-blue-600 hover:bg-blue-700 text-white rounded-lg px-4 py-1.5 text-sm font-medium transition-colors">Crear</button>
          </div>
        </form>
      )}

      <div className="bg-card-primary border border-border rounded-2xl overflow-hidden">
        <table className="w-full text-sm" aria-label="Lista de usuarios">
          <thead>
            <tr className="border-b border-border text-text-secondary text-xs uppercase tracking-wider">
              <th className="text-left px-4 py-3 font-medium">Usuario</th>
              <th className="text-left px-4 py-3 font-medium">Email</th>
              <th className="text-left px-4 py-3 font-medium">Rol</th>
              <th className="text-left px-4 py-3 font-medium">Estado</th>
              <th className="text-left px-4 py-3 font-medium">Último Acceso</th>
              <th className="text-left px-4 py-3 font-medium">Acción</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-b border-border last:border-0 hover:bg-card-secondary/50">
                <td className="px-4 py-3 text-text-primary font-medium">{u.username}</td>
                <td className="px-4 py-3 text-text-secondary">{u.email}</td>
                <td className="px-4 py-3">
                  <span className={`text-xs px-2 py-1 rounded-full ${
                    u.role === "admin" ? "bg-purple-500/20 text-purple-400" :
                    u.role === "analyst" ? "bg-blue-500/20 text-blue-400" :
                    "bg-gray-500/20 text-gray-400"
                  }`}>{u.role}</span>
                </td>
                <td className="px-4 py-3">
                  <span className={`text-xs ${u.is_active ? "text-risk-low" : "text-risk-critical"}`}>
                    {u.is_active ? "Activo" : "Inactivo"}
                  </span>
                </td>
                <td className="px-4 py-3 text-text-secondary text-xs">
                  {u.last_login_at ? new Date(u.last_login_at).toLocaleString() : "Nunca"}
                </td>
                <td className="px-4 py-3">
                  {currentUser?.id !== u.id && (
                    <button
                      onClick={() => toggleActive(u)}
                      className={`text-xs px-2 py-1 rounded ${
                        u.is_active ? "bg-risk-critical/20 text-risk-critical hover:bg-risk-critical/30" : "bg-risk-low/20 text-risk-low hover:bg-risk-low/30"
                      } transition-colors`}
                    >
                      {u.is_active ? "Desactivar" : "Activar"}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
