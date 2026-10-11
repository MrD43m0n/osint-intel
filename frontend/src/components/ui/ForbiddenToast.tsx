import { useEffect, useState } from "react"
import { ShieldAlert, X } from "lucide-react"
import { FORBIDDEN_EVENT } from "../../utils/api"

export function ForbiddenToast() {
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => {
    const handler = (event: Event) => {
      const detail = (event as CustomEvent<string>).detail
      setMessage(detail || "No tienes permisos para realizar esta acción.")
    }
    window.addEventListener(FORBIDDEN_EVENT, handler)
    return () => window.removeEventListener(FORBIDDEN_EVENT, handler)
  }, [])

  useEffect(() => {
    if (!message) return
    const timer = setTimeout(() => setMessage(null), 5000)
    return () => clearTimeout(timer)
  }, [message])

  if (!message) return null

  return (
    <div className="fixed top-4 right-4 z-[9999] max-w-sm">
      <div className="flex items-start gap-2 rounded-xl border border-amber-500/50 bg-amber-900/80 p-3 shadow-lg backdrop-blur-lg">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-300" />
        <p className="flex-1 text-xs text-text-primary">{message}</p>
        <button
          onClick={() => setMessage(null)}
          className="shrink-0 text-text-secondary hover:text-text-primary"
          aria-label="Descartar aviso"
        >
          <X className="w-3 h-3" />
        </button>
      </div>
    </div>
  )
}
