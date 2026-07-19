import { useEffect, useState } from "react"
import { useAuthStore } from "../store/useAuthStore"
import { LoginPage } from "./pages/LoginPage"
import { Loader2 } from "lucide-react"

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { token, checkAuth } = useAuthStore()
  const [checking, setChecking] = useState(true)
  const [valid, setValid] = useState(false)

  useEffect(() => {
    const verify = async () => {
      if (!token) {
        setValid(false)
        setChecking(false)
        return
      }
      const ok = await checkAuth()
      setValid(ok)
      setChecking(false)
    }
    verify()
  }, [token, checkAuth])

  if (checking) {
    return (
      <div className="min-h-screen bg-bg-primary flex items-center justify-center">
        <Loader2 className="w-6 h-6 text-blue-400 animate-spin" />
      </div>
    )
  }

  if (!valid) {
    return <LoginPage />
  }

  return <>{children}</>
}
