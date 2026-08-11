import { useRef } from "react"

interface ResizeHandleProps {
  direction: "vertical" | "horizontal"
  initialSize: number
  onResize: (next: number) => void
  min?: number
  max?: number
  className?: string
}

export function ResizeHandle({
  direction,
  initialSize,
  onResize,
  min,
  max,
  className = "",
}: ResizeHandleProps) {
  const startPos = useRef(0)
  const startSize = useRef(0)

  const handleMouseDown = (e: React.MouseEvent) => {
    e.preventDefault()
    startPos.current = direction === "vertical" ? e.clientX : e.clientY
    startSize.current = initialSize
    document.body.style.userSelect = "none"
    document.body.style.cursor = direction === "vertical" ? "col-resize" : "row-resize"

    const onMove = (ev: MouseEvent) => {
      const cur = direction === "vertical" ? ev.clientX : ev.clientY
      let next = startSize.current + (cur - startPos.current)
      if (min != null) next = Math.max(next, min)
      if (max != null) next = Math.min(next, max)
      onResize(next)
    }
    const onUp = () => {
      document.body.style.userSelect = ""
      document.body.style.cursor = ""
      window.removeEventListener("mousemove", onMove)
      window.removeEventListener("mouseup", onUp)
    }
    window.addEventListener("mousemove", onMove)
    window.addEventListener("mouseup", onUp)
  }

  if (direction === "vertical") {
    return (
      <div
        role="separator"
        aria-orientation="vertical"
        title="Arrastrar para ajustar ancho"
        onMouseDown={handleMouseDown}
        style={{ touchAction: "none" }}
        className={`group flex items-center justify-center w-2 shrink-0 cursor-col-resize transition-colors ${className}`}
      >
        <div className="h-10 w-1 rounded-full bg-border group-hover:bg-blue-500/60 group-active:bg-blue-500" />
      </div>
    )
  }
  return (
    <div
      role="separator"
      aria-orientation="horizontal"
      title="Arrastrar para ajustar alto"
      onMouseDown={handleMouseDown}
      style={{ touchAction: "none" }}
      className={`group flex items-center justify-center h-2 shrink-0 cursor-row-resize transition-colors ${className}`}
    >
      <div className="w-10 h-1 rounded-full bg-border group-hover:bg-blue-500/60 group-active:bg-blue-500" />
    </div>
  )
}
