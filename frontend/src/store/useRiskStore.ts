import { create } from "zustand"
import type { RiskDetailResponse, Hotzone, CampaignDetection } from "../services/risk.service"
import { riskService } from "../services/risk.service"

interface RiskFilters {
  minRisk: number
  region: string
  eventType: string
  dateRange: string
}

interface RiskState {
  currentRisk: RiskDetailResponse | null
  hotzones: Hotzone[]
  campaigns: CampaignDetection[]
  filters: RiskFilters
  isLoading: boolean
  error: string | null
  lastUpdated: string | null

  evaluateRisk: (incidentId: string) => Promise<void>
  fetchHotzones: (minRisk?: number) => Promise<void>
  fetchCampaigns: () => Promise<void>
  runCorrelation: (timeWindowMinutes?: number, distanceKm?: number) => Promise<boolean>
  setFilter: (key: keyof RiskFilters, value: string | number) => void
  clearRisk: () => void
  reset: () => void
}

const initialState = {
  currentRisk: null,
  hotzones: [],
  campaigns: [],
  filters: { minRisk: 30, region: "", eventType: "", dateRange: "" },
  isLoading: false,
  error: null,
  lastUpdated: null,
}

export const useRiskStore = create<RiskState>((set, get) => ({
  ...initialState,

  evaluateRisk: async (incidentId: string) => {
    set({ isLoading: true, error: null })
    try {
      const result = await riskService.evaluateRisk(incidentId)
      set({
        currentRisk: {
          incident_id: result.incident_id,
          risk_score: result.risk_score,
          severity: result.severity,
          confidence: result.confidence,
          risk_summary: result.risk_summary,
          recommendation: result.recommendation,
          components: {},
          signals: Object.entries(result.signals).map(([name, sig]) => ({
            signal_name: name,
            score: sig.score,
            weight: sig.weight,
            reason: sig.reason,
            evidence: sig.evidence,
          })),
          updated_at: new Date().toISOString(),
        },
        isLoading: false,
        lastUpdated: new Date().toISOString(),
      })
    } catch (e) {
      set({ error: (e as { detail?: string }).detail || (e as Error).message, isLoading: false })
    }
  },

  fetchHotzones: async (minRisk?: number) => {
    try {
      const risk = minRisk ?? get().filters.minRisk
      const hotzones = await riskService.getHotzones(risk)
      set({ hotzones, lastUpdated: new Date().toISOString() })
    } catch {
      /* ignore */
    }
  },

  fetchCampaigns: async () => {
    try {
      const campaigns = await riskService.listCampaigns()
      set({ campaigns, lastUpdated: new Date().toISOString() })
    } catch {
      /* ignore */
    }
  },

  runCorrelation: async (timeWindowMinutes = 120, distanceKm = 10) => {
    try {
      await riskService.runCorrelation(timeWindowMinutes, distanceKm)
      set({ lastUpdated: new Date().toISOString() })
      return true
    } catch {
      return false
    }
  },

  setFilter: (key, value) => {
    set((state) => ({ filters: { ...state.filters, [key]: value } }))
  },

  clearRisk: () => set({ currentRisk: null }),

  reset: () => set({ ...initialState }),
}))
