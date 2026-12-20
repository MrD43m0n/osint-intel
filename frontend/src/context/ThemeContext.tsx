import { useEffect, useState, type ReactNode } from "react"
import { ThemeContext } from "./themeState"

function getInitialTheme(): boolean {
  const stored = localStorage.getItem("theme")
  if (stored === "light") return false
  if (stored === "dark") return true
  return window.matchMedia("(prefers-color-scheme: dark)").matches
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [darkMode, setDarkMode] = useState(getInitialTheme)

  const toggleDark = () => setDarkMode((prev) => !prev)

  useEffect(() => {
    const theme = darkMode ? "dark" : "light"
    document.documentElement.setAttribute("data-theme", theme)
    localStorage.setItem("theme", theme)
  }, [darkMode])

  return (
    <ThemeContext.Provider value={{ darkMode, toggleDark }}>
      {children}
    </ThemeContext.Provider>
  )
}
