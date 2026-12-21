import { create } from "zustand"
import type { DelitoPoint, DelitoCrimeType } from "../types/delito"
import { API_BASE, authHeaders } from "../utils/api"

interface UpdateInfo {
  // available: false cuando el ArcGIS del INEI no responde (PR-16).
  arcgis: { available?: boolean; available_years: number[]; latest_year: number | null; source: string; url: string }
  sidpol: { start: string; end: string; source: string; url: string }
  mininter_page: { last_update: string; source: string }
}

interface DelitoState {
  points: DelitoPoint[]
  total: number
  crimeTypes: DelitoCrimeType[]
  years: number[]
  departments: string[]
  provinces: string[]
  districts: string[]
  isLoading: boolean
  error: string | null
  updateInfo: UpdateInfo | null
  lastUpdatedAt: string | null

  selectedYear: number
  selectedCrimeType: string
  selectedDepartment: string
  selectedProvince: string
  selectedDistrict: string

  fetchCrimeTypes: () => Promise<void>
  fetchYears: () => Promise<void>
  fetchDepartments: () => Promise<void>
  fetchUpdateInfo: () => Promise<void>
  fetchProvinces: (department?: string) => Promise<void>
  fetchDistricts: (department?: string, province?: string) => Promise<void>
  fetchPoints: (year: number, crimeType: string, department?: string, province?: string, district?: string) => Promise<void>

  setYear: (year: number) => void
  setCrimeType: (type: string) => void
  setDepartment: (dept: string) => void
  setProvince: (prov: string) => void
  setDistrict: (dist: string) => void
}

export const useDelitoStore = create<DelitoState>((set, get) => ({
  points: [],
  total: 0,
  crimeTypes: [],
  years: [],
  departments: [],
  provinces: [],
  districts: [],
  isLoading: false,
  error: null,
  updateInfo: null,
  lastUpdatedAt: null,

  selectedYear: 2024,
  selectedCrimeType: "robo_agravado",
  selectedDepartment: "",
  selectedProvince: "",
  selectedDistrict: "",

  fetchCrimeTypes: async () => {
    try {
      const res = await fetch(`${API_BASE}/datacrim/crime-types`, { headers: authHeaders() })
      if (!res.ok) return
      const data = await res.json()
      set({ crimeTypes: data.crime_types || [] })
    } catch { /* ignore */ }
  },

  fetchYears: async () => {
    try {
      const res = await fetch(`${API_BASE}/datacrim/years`, { headers: authHeaders() })
      if (!res.ok) return
      const data = await res.json()
      // Solo años numéricos: un objeto aquí hacía caer la pantalla de inicio (PR-48).
      const years = Array.isArray(data.years)
        ? data.years.filter((y: unknown): y is number => typeof y === "number")
        : []
      set({ years })
    } catch { /* ignore */ }
  },

  fetchDepartments: async () => {
    try {
      const res = await fetch(`${API_BASE}/datacrim/departments`, { headers: authHeaders() })
      if (!res.ok) return
      const data = await res.json()
      set({ departments: data.departments || [] })
    } catch { /* ignore */ }
  },

  fetchUpdateInfo: async () => {
    try {
      const res = await fetch(`${API_BASE}/datacrim/update-info`, { headers: authHeaders() })
      if (!res.ok) return
      const data = await res.json()
      set({
        updateInfo: data,
        lastUpdatedAt: new Date().toISOString(),
      })
    } catch { /* ignore */ }
  },

  fetchProvinces: async (department?: string) => {
    try {
      const params = new URLSearchParams()
      if (department) params.set("department", department)
      params.set("year", String(get().selectedYear))
      params.set("crime_type", get().selectedCrimeType)
      const res = await fetch(`${API_BASE}/datacrim/provinces?${params}`, { headers: authHeaders() })
      if (!res.ok) return
      const data = await res.json()
      set({ provinces: data.provinces || [] })
    } catch { /* ignore */ }
  },

  fetchDistricts: async (department?: string, province?: string) => {
    try {
      const params = new URLSearchParams()
      if (department) params.set("department", department)
      if (province) params.set("province", province)
      params.set("year", String(get().selectedYear))
      params.set("crime_type", get().selectedCrimeType)
      const res = await fetch(`${API_BASE}/datacrim/districts?${params}`, { headers: authHeaders() })
      if (!res.ok) return
      const data = await res.json()
      set({ districts: data.districts || [] })
    } catch { /* ignore */ }
  },

  fetchPoints: async (year, crimeType, department?, province?, district?) => {
    set({ isLoading: true, error: null })
    try {
      const params = new URLSearchParams({
        year: String(year),
        crime_type: crimeType,
        max_points: "2000",
      })
      if (department) params.set("department", department)
      if (province) params.set("province", province)
      if (district) params.set("district", district)

      const res = await fetch(`${API_BASE}/datacrim/heatmap?${params}`, { headers: authHeaders() })
      if (res.status === 503) {
        throw new Error("La fuente Datacrim (INEI) no responde. Los datos mostrados pueden no corresponder al filtro actual.")
      }
      if (!res.ok) throw new Error("No se pudieron cargar los datos de criminalidad.")
      const data = await res.json()
      set({
        points: data.points || [],
        total: data.total || 0,
        isLoading: false,
        lastUpdatedAt: new Date().toISOString(),
      })
    } catch (e) {
      set({ error: (e as Error).message, isLoading: false })
    }
  },

  setYear: (year) => {
    set({ selectedYear: year, selectedProvince: "", selectedDistrict: "" })
    const { selectedCrimeType, selectedDepartment } = get()
    get().fetchPoints(year, selectedCrimeType, selectedDepartment)
    get().fetchProvinces(selectedDepartment || undefined)
  },

  setCrimeType: (type) => {
    set({ selectedCrimeType: type, selectedProvince: "", selectedDistrict: "" })
    const { selectedYear, selectedDepartment } = get()
    get().fetchPoints(selectedYear, type, selectedDepartment)
    get().fetchProvinces(selectedDepartment || undefined)
  },

  setDepartment: (dept) => {
    set({ selectedDepartment: dept, selectedProvince: "", selectedDistrict: "" })
    const { selectedYear, selectedCrimeType } = get()
    get().fetchPoints(selectedYear, selectedCrimeType, dept || undefined)
    get().fetchProvinces(dept || undefined)
  },

  setProvince: (prov) => {
    set({ selectedProvince: prov, selectedDistrict: "" })
    const { selectedYear, selectedCrimeType, selectedDepartment } = get()
    get().fetchPoints(selectedYear, selectedCrimeType, selectedDepartment || undefined, prov || undefined)
    get().fetchDistricts(selectedDepartment || undefined, prov || undefined)
  },

  setDistrict: (dist) => {
    set({ selectedDistrict: dist })
    const { selectedYear, selectedCrimeType, selectedDepartment, selectedProvince } = get()
    get().fetchPoints(selectedYear, selectedCrimeType, selectedDepartment || undefined, selectedProvince || undefined, dist || undefined)
  },
}))
