import { AlertTriangle } from "lucide-react"
import { cn } from "../../utils/cn"

interface ErrorBannerProps {
  message: string
  onRetry?: () => void
  className?: string
}

export function ErrorBanner({ message, onRetry, className }: ErrorBannerProps) {
  return (
    <div
      className={cn(
        "flex items-center gap-2 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-2 text-sm text-red-400",
        className,
      )}
      role="alert"
    >
      <AlertTriangle className="w-4 h-4 shrink-0" aria-hidden="true" />
      <span className="flex-1">{message}</span>
      {onRetry && (
        <button
          onClick={onRetry}
          className="ml-2 text-xs underline hover:text-red-300 transition-colors"
          aria-label="Reintentar"
        >
          Reintentar
        </button>
      )}
    </div>
  )
}
