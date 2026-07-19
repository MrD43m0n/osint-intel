import { Inbox } from "lucide-react"
import { cn } from "../../utils/cn"

interface EmptyStateProps {
  message: string
  icon?: React.ComponentType<{ className?: string }>
  className?: string
}

export function EmptyState({ message, icon: Icon = Inbox, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center py-12 text-text-secondary",
        className,
      )}
    >
      <Icon className="w-10 h-10 mb-3 opacity-50" aria-hidden="true" />
      <p className="text-sm">{message}</p>
    </div>
  )
}
