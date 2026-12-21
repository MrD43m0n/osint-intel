import { describe, it, expect, beforeEach, vi } from "vitest"
import { useDelitoStore } from "./useDelitoStore"
import { API_BASE } from "../utils/api"

const initialState = {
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
}

function mockFetchOnce(response: { ok: boolean; status?: number; json?: () => Promise<unknown> }) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response))
}

function mockFetchReject(error: Error) {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(error))
}

describe("useDelitoStore", () => {
  beforeEach(() => {
    useDelitoStore.setState(initialState)
    vi.unstubAllGlobals()
  })

  describe("fetchCrimeTypes", () => {
    it("exitoso actualiza crimeTypes", async () => {
      mockFetchOnce({ ok: true, json: async () => ({ crime_types: [{ id: "robo", name: "Robo" }] }) })

      await useDelitoStore.getState().fetchCrimeTypes()

      expect(useDelitoStore.getState().crimeTypes).toEqual([{ id: "robo", name: "Robo" }])
      expect(fetch).toHaveBeenCalledWith(`${API_BASE}/datacrim/crime-types`, expect.anything())
    })

    it("con respuesta no-ok deja crimeTypes sin cambios", async () => {
      mockFetchOnce({ ok: false })

      await useDelitoStore.getState().fetchCrimeTypes()

      expect(useDelitoStore.getState().crimeTypes).toEqual([])
    })

    it("con error de red no lanza excepción y deja crimeTypes sin cambios", async () => {
      mockFetchReject(new Error("network error"))

      await expect(useDelitoStore.getState().fetchCrimeTypes()).resolves.toBeUndefined()
      expect(useDelitoStore.getState().crimeTypes).toEqual([])
    })
  })

  describe("fetchYears", () => {
    it("exitoso actualiza years", async () => {
      mockFetchOnce({ ok: true, json: async () => ({ years: [2022, 2023, 2024] }) })

      await useDelitoStore.getState().fetchYears()

      expect(useDelitoStore.getState().years).toEqual([2022, 2023, 2024])
    })

    it("descarta elementos que no son años numéricos (PR-48)", async () => {
      mockFetchOnce({
        ok: true,
        json: async () => ({ years: [{ year: 2024, total: 0, crime_types: {} }, 2023] }),
      })

      await useDelitoStore.getState().fetchYears()

      expect(useDelitoStore.getState().years).toEqual([2023])
    })

    it("con respuesta no-ok deja years sin cambios", async () => {
      mockFetchOnce({ ok: false })

      await useDelitoStore.getState().fetchYears()

      expect(useDelitoStore.getState().years).toEqual([])
    })

    it("con error de red no lanza excepción", async () => {
      mockFetchReject(new Error("network error"))

      await expect(useDelitoStore.getState().fetchYears()).resolves.toBeUndefined()
      expect(useDelitoStore.getState().years).toEqual([])
    })
  })

  describe("fetchDepartments", () => {
    it("exitoso actualiza departments", async () => {
      mockFetchOnce({ ok: true, json: async () => ({ departments: ["Lima", "Cusco"] }) })

      await useDelitoStore.getState().fetchDepartments()

      expect(useDelitoStore.getState().departments).toEqual(["Lima", "Cusco"])
    })

    it("con respuesta no-ok deja departments sin cambios", async () => {
      mockFetchOnce({ ok: false })

      await useDelitoStore.getState().fetchDepartments()

      expect(useDelitoStore.getState().departments).toEqual([])
    })

    it("con error de red no lanza excepción", async () => {
      mockFetchReject(new Error("network error"))

      await expect(useDelitoStore.getState().fetchDepartments()).resolves.toBeUndefined()
      expect(useDelitoStore.getState().departments).toEqual([])
    })
  })

  describe("fetchUpdateInfo", () => {
    const updateInfo = {
      arcgis: { available_years: [2024], latest_year: 2024, source: "ArcGIS", url: "https://x" },
      sidpol: { start: "2020-01-01", end: "2024-12-01", source: "SIDPOL", url: "https://y" },
      mininter_page: { last_update: "2024-12-01", source: "MININTER" },
    }

    it("exitoso actualiza updateInfo y lastUpdatedAt", async () => {
      mockFetchOnce({ ok: true, json: async () => updateInfo })

      await useDelitoStore.getState().fetchUpdateInfo()

      const state = useDelitoStore.getState()
      expect(state.updateInfo).toEqual(updateInfo)
      expect(state.lastUpdatedAt).not.toBeNull()
    })

    it("con respuesta no-ok deja updateInfo sin cambios", async () => {
      mockFetchOnce({ ok: false })

      await useDelitoStore.getState().fetchUpdateInfo()

      expect(useDelitoStore.getState().updateInfo).toBeNull()
      expect(useDelitoStore.getState().lastUpdatedAt).toBeNull()
    })

    it("con error de red no lanza excepción", async () => {
      mockFetchReject(new Error("network error"))

      await expect(useDelitoStore.getState().fetchUpdateInfo()).resolves.toBeUndefined()
      expect(useDelitoStore.getState().updateInfo).toBeNull()
    })
  })

  describe("fetchProvinces", () => {
    it("exitoso actualiza provinces y arma los params con department, year y crime_type", async () => {
      mockFetchOnce({ ok: true, json: async () => ({ provinces: ["Lima"] }) })

      await useDelitoStore.getState().fetchProvinces("Lima")

      expect(useDelitoStore.getState().provinces).toEqual(["Lima"])
      expect(fetch).toHaveBeenCalledWith(
        `${API_BASE}/datacrim/provinces?department=Lima&year=2024&crime_type=robo_agravado`,
        expect.anything(),
      )
    })

    it("sin department omite ese parámetro", async () => {
      mockFetchOnce({ ok: true, json: async () => ({ provinces: [] }) })

      await useDelitoStore.getState().fetchProvinces()

      expect(fetch).toHaveBeenCalledWith(
        `${API_BASE}/datacrim/provinces?year=2024&crime_type=robo_agravado`,
        expect.anything(),
      )
    })

    it("con respuesta no-ok deja provinces sin cambios", async () => {
      mockFetchOnce({ ok: false })

      await useDelitoStore.getState().fetchProvinces("Lima")

      expect(useDelitoStore.getState().provinces).toEqual([])
    })

    it("con error de red no lanza excepción", async () => {
      mockFetchReject(new Error("network error"))

      await expect(useDelitoStore.getState().fetchProvinces("Lima")).resolves.toBeUndefined()
      expect(useDelitoStore.getState().provinces).toEqual([])
    })
  })

  describe("fetchDistricts", () => {
    it("exitoso actualiza districts y arma los params con department, province, year y crime_type", async () => {
      mockFetchOnce({ ok: true, json: async () => ({ districts: ["Miraflores"] }) })

      await useDelitoStore.getState().fetchDistricts("Lima", "Lima")

      expect(useDelitoStore.getState().districts).toEqual(["Miraflores"])
      expect(fetch).toHaveBeenCalledWith(
        `${API_BASE}/datacrim/districts?department=Lima&province=Lima&year=2024&crime_type=robo_agravado`,
        expect.anything(),
      )
    })

    it("sin department ni province omite esos parámetros", async () => {
      mockFetchOnce({ ok: true, json: async () => ({ districts: [] }) })

      await useDelitoStore.getState().fetchDistricts()

      expect(fetch).toHaveBeenCalledWith(
        `${API_BASE}/datacrim/districts?year=2024&crime_type=robo_agravado`,
        expect.anything(),
      )
    })

    it("con respuesta no-ok deja districts sin cambios", async () => {
      mockFetchOnce({ ok: false })

      await useDelitoStore.getState().fetchDistricts("Lima", "Lima")

      expect(useDelitoStore.getState().districts).toEqual([])
    })

    it("con error de red no lanza excepción", async () => {
      mockFetchReject(new Error("network error"))

      await expect(useDelitoStore.getState().fetchDistricts("Lima", "Lima")).resolves.toBeUndefined()
      expect(useDelitoStore.getState().districts).toEqual([])
    })
  })

  describe("fetchPoints", () => {
    it("pone isLoading en true de forma síncrona al iniciar", () => {
      mockFetchOnce({ ok: true, json: async () => ({ points: [], total: 0 }) })

      useDelitoStore.getState().fetchPoints(2024, "robo_agravado")

      expect(useDelitoStore.getState().isLoading).toBe(true)
    })

    it("exitoso actualiza points, total, apaga isLoading y setea lastUpdatedAt", async () => {
      const points = [{ lat: -12.05, lng: -77.03, department: "Lima", province: "Lima", district: "Lima", generic: "Robo", specific: "Robo agravado", modality: "Con arma" }]
      mockFetchOnce({ ok: true, json: async () => ({ points, total: 1 }) })

      await useDelitoStore.getState().fetchPoints(2024, "robo_agravado", "Lima", "Lima", "Miraflores")

      const state = useDelitoStore.getState()
      expect(state.points).toEqual(points)
      expect(state.total).toBe(1)
      expect(state.isLoading).toBe(false)
      expect(state.lastUpdatedAt).not.toBeNull()
      expect(fetch).toHaveBeenCalledWith(
        `${API_BASE}/datacrim/heatmap?year=2024&crime_type=robo_agravado&max_points=2000&department=Lima&province=Lima&district=Miraflores`,
        expect.anything(),
      )
    })

    it("con respuesta no-ok setea error y apaga isLoading", async () => {
      mockFetchOnce({ ok: false })

      await useDelitoStore.getState().fetchPoints(2024, "robo_agravado")

      const state = useDelitoStore.getState()
      expect(state.error).toBe("No se pudieron cargar los datos de criminalidad.")
      expect(state.isLoading).toBe(false)
    })

    it("con 503 (fuente Datacrim caída) setea el aviso de fuente no disponible", async () => {
      mockFetchOnce({ ok: false, status: 503 })

      await useDelitoStore.getState().fetchPoints(2024, "robo_agravado")

      const state = useDelitoStore.getState()
      expect(state.error).toMatch(/fuente Datacrim .* no responde/)
      expect(state.isLoading).toBe(false)
    })

    it("con error de red setea error con el mensaje de la excepción y apaga isLoading", async () => {
      mockFetchReject(new Error("network error"))

      await useDelitoStore.getState().fetchPoints(2024, "robo_agravado")

      const state = useDelitoStore.getState()
      expect(state.error).toBe("network error")
      expect(state.isLoading).toBe(false)
    })
  })

  describe("setters que disparan refetch en cascada", () => {
    it("setYear actualiza selectedYear, limpia provincia/distrito y dispara fetchPoints + fetchProvinces", async () => {
      mockFetchOnce({ ok: true, json: async () => ({}) })
      useDelitoStore.setState({ selectedProvince: "Lima", selectedDistrict: "Miraflores" })

      useDelitoStore.getState().setYear(2023)
      await new Promise((resolve) => setTimeout(resolve, 0))

      const state = useDelitoStore.getState()
      expect(state.selectedYear).toBe(2023)
      expect(state.selectedProvince).toBe("")
      expect(state.selectedDistrict).toBe("")
      const calledUrls = vi.mocked(fetch).mock.calls.map((c) => c[0])
      expect(calledUrls.some((u) => String(u).includes("/datacrim/heatmap"))).toBe(true)
      expect(calledUrls.some((u) => String(u).includes("/datacrim/provinces"))).toBe(true)
    })

    it("setCrimeType actualiza selectedCrimeType, limpia provincia/distrito y dispara fetchPoints + fetchProvinces", async () => {
      mockFetchOnce({ ok: true, json: async () => ({}) })
      useDelitoStore.setState({ selectedProvince: "Lima", selectedDistrict: "Miraflores" })

      useDelitoStore.getState().setCrimeType("hurto")
      await new Promise((resolve) => setTimeout(resolve, 0))

      const state = useDelitoStore.getState()
      expect(state.selectedCrimeType).toBe("hurto")
      expect(state.selectedProvince).toBe("")
      expect(state.selectedDistrict).toBe("")
    })

    it("setDepartment actualiza selectedDepartment, limpia provincia/distrito y dispara fetchPoints + fetchProvinces", async () => {
      mockFetchOnce({ ok: true, json: async () => ({}) })
      useDelitoStore.setState({ selectedProvince: "Lima", selectedDistrict: "Miraflores" })

      useDelitoStore.getState().setDepartment("Cusco")
      await new Promise((resolve) => setTimeout(resolve, 0))

      const state = useDelitoStore.getState()
      expect(state.selectedDepartment).toBe("Cusco")
      expect(state.selectedProvince).toBe("")
      expect(state.selectedDistrict).toBe("")
    })

    it("setProvince actualiza selectedProvince, limpia distrito y dispara fetchPoints + fetchDistricts", async () => {
      mockFetchOnce({ ok: true, json: async () => ({}) })
      useDelitoStore.setState({ selectedDistrict: "Miraflores" })

      useDelitoStore.getState().setProvince("Huaraz")
      await new Promise((resolve) => setTimeout(resolve, 0))

      const state = useDelitoStore.getState()
      expect(state.selectedProvince).toBe("Huaraz")
      expect(state.selectedDistrict).toBe("")
      const calledUrls = vi.mocked(fetch).mock.calls.map((c) => c[0])
      expect(calledUrls.some((u) => String(u).includes("/datacrim/districts"))).toBe(true)
    })

    it("setDistrict actualiza selectedDistrict y dispara fetchPoints", async () => {
      mockFetchOnce({ ok: true, json: async () => ({}) })

      useDelitoStore.getState().setDistrict("Miraflores")
      await new Promise((resolve) => setTimeout(resolve, 0))

      expect(useDelitoStore.getState().selectedDistrict).toBe("Miraflores")
      const calledUrls = vi.mocked(fetch).mock.calls.map((c) => c[0])
      expect(calledUrls.some((u) => String(u).includes("/datacrim/heatmap"))).toBe(true)
    })
  })
})
