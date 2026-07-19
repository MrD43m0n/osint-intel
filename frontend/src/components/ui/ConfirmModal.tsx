import { AlertTriangle, X } from "lucide-react"

interface ConfirmModalProps {
  open: boolean
  title: string
  message: string
  confirmLabel?: string
  cancelLabel?: string
  variant?: "danger" | "warning" | "info"
  onConfirm: () => void
  onCancel: () => void
  isLoading?: boolean
}

const variantStyles = {
  danger: { icon: "text-red-400", bg: "bg-red-500/10", border: "border-red-500/20", button: "bg-red-600 hover:bg-red-700" },
  warning: { icon: "text-yellow-400", bg: "bg-yellow-500/10", border: "border-yellow-500/20", button: "bg-yellow-600 hover:bg-yellow-700" },
  info: { icon: "text-blue-400", bg: "bg-blue-500/10", border: "border-blue-500/20", button: "bg-blue-600 hover:bg-blue-700" },
}

export function ConfirmModal({
  open, title, message, confirmLabel = "Confirmar", cancelLabel = "Cancelar",
  variant = "danger", onConfirm, onCancel, isLoading = false,
}: ConfirmModalProps) {
  if (!open) return null

  const styles = variantStyles[variant]

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-card-primary border border-border rounded-2xl p-6 max-w-md w-full mx-4 shadow-2xl">
        <div className="flex items-start gap-4">
          <div className={`p-2 rounded-full ${styles.bg}`}>
            <AlertTriangle className={`w-5 h-5 ${styles.icon}`} />
          </div>
          <div className="flex-1">
            <h3 className="text-sm font-semibold text-text-primary">{title}</h3>
            <p className="text-xs text-text-secondary mt-1">{message}</p>
          </div>
          <button onClick={onCancel} className="text-text-secondary hover:text-text-primary" aria-label="Cancelar">
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="flex justify-end gap-2 mt-6">
          <button
            onClick={onCancel}
            disabled={isLoading}
            className="px-4 py-1.5 text-sm text-text-secondary hover:text-text-primary transition-colors"
          >
            {cancelLabel}
          </button>
          <button
            onClick={onConfirm}
            disabled={isLoading}
            className={`px-4 py-1.5 text-sm text-white rounded-lg transition-colors disabled:opacity-50 ${styles.button}`}
          >
            {isLoading ? "Procesando..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
