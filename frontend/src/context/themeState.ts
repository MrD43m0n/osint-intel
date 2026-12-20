import { createContext } from "react"

export interface ThemeContextValue {
  darkMode: boolean
  toggleDark: () => void
}

// Objeto de contexto separado del proveedor para que ThemeContext.tsx exporte solo componentes (PR-34).
export const ThemeContext = createContext<ThemeContextValue | null>(null)
