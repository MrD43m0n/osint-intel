import { create } from "zustand"
import { sitrepService } from "../services/sitrep.service"
import type { SitrepReport } from "../services/sitrep.service"

interface SitrepState {
  sitreps: SitrepReport[]
  selectedReport: SitrepReport | null
  reportText: string
  isLoading: boolean
  error: string | null
  lastUpdated: string | null

  fetchSitreps: () => Promise<void>
  getReport: (id: string) => Promise<void>
  getReportText: (id: string) => Promise<void>
  generateSitrep: (scope: string, region?: string, threatType?: string, incidentId?: string) => Promise<boolean>
  downloadPdf: (id: string) => Promise<void>
  clearSelection: () => void
  reset: () => void
}

const initialState = {
  sitreps: [],
  selectedReport: null,
  reportText: "",
  isLoading: false,
  error: null,
  lastUpdated: null,
}

export const useSitrepStore = create<SitrepState>((set, get) => ({
  ...initialState,

  fetchSitreps: async () => {
    set({ isLoading: true, error: null })
    try {
      const sitreps = await sitrepService.listReports()
      set({ sitreps, isLoading: false, lastUpdated: new Date().toISOString() })
    } catch (e) {
      set({ error: (e as { detail?: string }).detail || (e as Error).message, isLoading: false })
    }
  },

  getReport: async (id: string) => {
    set({ isLoading: true, error: null })
    try {
      const selectedReport = await sitrepService.getReport(id)
      set({ selectedReport, isLoading: false })
    } catch (e) {
      set({ error: (e as { detail?: string }).detail || (e as Error).message, isLoading: false })
    }
  },

  getReportText: async (id: string) => {
    try {
      const result = await sitrepService.getReportText(id)
      set({ reportText: result.text })
    } catch {
      /* ignore */
    }
  },

  generateSitrep: async (scope, region, threatType, incidentId) => {
    try {
      await sitrepService.generate(scope, region, threatType, incidentId)
      get().fetchSitreps()
      return true
    } catch {
      return false
    }
  },

  downloadPdf: async (id: string) => {
    try {
      await sitrepService.downloadPdf(id)
    } catch {
      /* ignore */
    }
  },

  clearSelection: () => set({ selectedReport: null, reportText: "" }),

  reset: () => set({ ...initialState }),
}))
