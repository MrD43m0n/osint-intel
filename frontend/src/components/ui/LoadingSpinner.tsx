import { Loader2 } from "lucide-react"
import { cn } from "../../utils/cn"

interface LoadingSpinnerProps {
  message?: string
  fullPage?: boolean
  size?: "sm" | "md" | "lg"
  className?: string
}

const sizeMap = { sm: "w-4 h-4", md: "w-6 h-6", lg: "w-8 h-8" }

export function LoadingSpinner({ message, fullPage, size = "md", className }: LoadingSpinnerProps) {
  const spinner = (
    <div className={cn("flex flex-col items-center justify-center gap-3", fullPage && "min-h-screen", className)}>
      <Loader2 className={cn("animate-spin text-blue-400", sizeMap[size])} />
      {message && <p className="text-sm text-text-secondary">{message}</p>}
    </div>
  )
  if (fullPage) {
    return <div className="min-h-screen bg-bg-primary flex items-center justify-center">{spinner}</div>
  }
  return spinner
}
