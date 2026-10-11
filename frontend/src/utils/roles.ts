import { useAuthStore } from "../store/useAuthStore"

const LEVELS: Record<string, number> = { admin: 3, analyst: 2, viewer: 1 }

export function roleLevel(role?: string | null): number {
  return LEVELS[role || ""] || 0
}

export function canMutate(role?: string | null): boolean {
  return roleLevel(role) >= LEVELS.analyst
}

export function useCanMutate(): boolean {
  const role = useAuthStore((s) => s.user?.role)
  return canMutate(role)
}
