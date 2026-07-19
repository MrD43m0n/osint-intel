import { useState } from "react"
import { useAuthStore } from "../../store/useAuthStore"
import { API_BASE } from "../../utils/api"
import { User, Mail, Lock, Eye, EyeOff, Loader2, CheckCircle, AlertCircle } from "lucide-react"

export function ProfilePage() {
  const { token, user } = useAuthStore()
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }

  const [username, setUsername] = useState(user?.username || "")
  const [email, setEmail] = useState(user?.email || "")
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState<{ ok: boolean; text: string } | null>(null)

  const [currentPassword, setCurrentPassword] = useState("")
  const [newPassword, setNewPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [showCurrent, setShowCurrent] = useState(false)
  const [showNew, setShowNew] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [changing, setChanging] = useState(false)
  const [changeMsg, setChangeMsg] = useState<{ ok: boolean; text: string } | null>(null)

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setSaveMsg(null)
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        method: "PUT",
        headers,
        body: JSON.stringify({ username, email }),
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || "Error al guardar")
      }
      const updated = await res.json()
      useAuthStore.setState({ user: updated })
      setSaveMsg({ ok: true, text: "Perfil actualizado" })
    } catch (e) {
      setSaveMsg({ ok: false, text: (e as Error).message })
    } finally {
      setSaving(false)
    }
  }

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    if (newPassword !== confirmPassword) {
      setChangeMsg({ ok: false, text: "Las contraseñas no coinciden" })
      return
    }
    if (newPassword.length < 6) {
      setChangeMsg({ ok: false, text: "La contraseña debe tener al menos 6 caracteres" })
      return
    }
    setChanging(true)
    setChangeMsg(null)
    try {
      const res = await fetch(`${API_BASE}/auth/me/password`, {
        method: "PUT",
        headers,
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || "Error al cambiar contraseña")
      }
      setChangeMsg({ ok: true, text: "Contraseña actualizada" })
      setCurrentPassword("")
      setNewPassword("")
      setConfirmPassword("")
    } catch (e) {
      setChangeMsg({ ok: false, text: (e as Error).message })
    } finally {
      setChanging(false)
    }
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h2 className="text-xl font-bold text-text-primary">Mi Perfil</h2>
        <p className="text-sm text-text-secondary mt-1">Gestioná tu información personal y contraseña</p>
      </div>

      <form onSubmit={handleSaveProfile} className="bg-card-primary border border-border rounded-2xl p-6 space-y-4">
        <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
          <User className="w-4 h-4" />
          Información Personal
        </h3>

        <div>
          <label className="text-xs text-text-secondary block mb-1">Usuario</label>
          <div className="relative">
            <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-secondary" />
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              aria-label="Nombre de usuario"
              className="w-full bg-bg-primary border border-border rounded-lg pl-10 pr-4 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
            />
          </div>
        </div>

        <div>
          <label className="text-xs text-text-secondary block mb-1">Email</label>
          <div className="relative">
            <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-secondary" />
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              aria-label="Correo electrónico"
              className="w-full bg-bg-primary border border-border rounded-lg pl-10 pr-4 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
            />
          </div>
        </div>

        {saveMsg && (
          <div className={`flex items-center gap-2 text-sm ${saveMsg.ok ? "text-risk-low" : "text-risk-critical"}`}>
            {saveMsg.ok ? <CheckCircle className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
            {saveMsg.text}
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg px-4 py-2 text-sm font-medium transition-colors flex items-center gap-2"
          >
            {saving && <Loader2 className="w-4 h-4 animate-spin" />}
            Guardar Cambios
          </button>
        </div>
      </form>

      <form onSubmit={handleChangePassword} className="bg-card-primary border border-border rounded-2xl p-6 space-y-4">
        <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
          <Lock className="w-4 h-4" />
          Cambiar Contraseña
        </h3>

        <div>
          <label className="text-xs text-text-secondary block mb-1">Contraseña Actual</label>
          <div className="relative">
            <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-secondary" />
            <input
              type={showCurrent ? "text" : "password"}
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
              aria-label="Contraseña actual"
              className="w-full bg-bg-primary border border-border rounded-lg pl-10 pr-10 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
            />
            <button type="button" onClick={() => setShowCurrent(!showCurrent)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-text-secondary hover:text-text-primary transition-colors"
              aria-label="Mostrar u ocultar contraseña actual">
              {showCurrent ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>

        <div>
          <label className="text-xs text-text-secondary block mb-1">Nueva Contraseña</label>
          <div className="relative">
            <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-secondary" />
            <input
              type={showNew ? "text" : "password"}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
              minLength={6}
              aria-label="Nueva contraseña"
              className="w-full bg-bg-primary border border-border rounded-lg pl-10 pr-10 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
            />
            <button type="button" onClick={() => setShowNew(!showNew)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-text-secondary hover:text-text-primary transition-colors"
              aria-label="Mostrar u ocultar nueva contraseña">
              {showNew ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>

        <div>
          <label className="text-xs text-text-secondary block mb-1">Confirmar Nueva Contraseña</label>
          <div className="relative">
            <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-secondary" />
            <input
              type={showConfirm ? "text" : "password"}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
              minLength={6}
              aria-label="Confirmar nueva contraseña"
              className="w-full bg-bg-primary border border-border rounded-lg pl-10 pr-10 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50"
            />
            <button type="button" onClick={() => setShowConfirm(!showConfirm)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-text-secondary hover:text-text-primary transition-colors"
              aria-label="Mostrar u ocultar confirmación de contraseña">
              {showConfirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>

        {changeMsg && (
          <div className={`flex items-center gap-2 text-sm ${changeMsg.ok ? "text-risk-low" : "text-risk-critical"}`}>
            {changeMsg.ok ? <CheckCircle className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
            {changeMsg.text}
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={changing}
            className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg px-4 py-2 text-sm font-medium transition-colors flex items-center gap-2"
          >
            {changing && <Loader2 className="w-4 h-4 animate-spin" />}
            Cambiar Contraseña
          </button>
        </div>
      </form>
    </div>
  )
}
