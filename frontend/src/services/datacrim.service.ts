import { api } from "../utils/api"

export const datacrimService = {
  getStats: () => api.get("/datacrim/stats"),
  getHeatmap: (params?: { year?: number; month?: number; crime_type?: string; region?: string }) => {
    const qs = new URLSearchParams()
    if (params?.year) qs.set("year", String(params.year))
    if (params?.month) qs.set("month", String(params.month))
    if (params?.crime_type) qs.set("crime_type", params.crime_type)
    if (params?.region) qs.set("region", params.region)
    return api.get(`/datacrim/heatmap${qs.toString() ? `?${qs}` : ""}`)
  },
}
