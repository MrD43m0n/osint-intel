import { create } from "zustand"
import { resourcesService } from "../services/resources.service"
import type { Resource } from "../services/resources.service"

interface ResourceFilters {
  status: string
  unitType: string
  search: string
  showDeleted: boolean
}

interface ResourceState {
  resources: Resource[]
  nearbyResources: Resource[]
  filters: ResourceFilters
  isLoading: boolean
  error: string | null
  lastUpdated: string | null

  fetchResources: () => Promise<void>
  fetchNearby: (lat: number, lng: number, radiusKm?: number, unitType?: string) => Promise<void>
  createResource: (data: Partial<Resource>) => Promise<boolean>
  updateResource: (id: string, data: Partial<Resource>) => Promise<boolean>
  deleteResource: (id: string) => Promise<boolean>
  restoreResource: (id: string) => Promise<boolean>
  assignResource: (resourceId: string, incidentId: string) => Promise<boolean>
  setFilter: (key: keyof ResourceFilters, value: string | boolean) => void
  reset: () => void
}

const initialState = {
  resources: [],
  nearbyResources: [],
  filters: { status: "", unitType: "", search: "", showDeleted: false },
  isLoading: false,
  error: null,
  lastUpdated: null,
}

export const useResourceStore = create<ResourceState>((set, get) => ({
  ...initialState,

  fetchResources: async () => {
    set({ isLoading: true, error: null })
    try {
      const { filters } = get()
      const resources = await resourcesService.list({
        status: filters.status || undefined,
        unit_type: filters.unitType || undefined,
        include_deleted: filters.showDeleted || undefined,
      })
      const search = filters.search.trim().toLowerCase()
      set({
        resources: search
          ? resources.filter((r) =>
              [r.name, r.call_sign, r.region, r.operator_name]
                .filter(Boolean)
                .some((v) => v!.toLowerCase().includes(search)),
            )
          : resources,
        isLoading: false,
        lastUpdated: new Date().toISOString(),
      })
    } catch (e) {
      set({
        error: (e as { detail?: string }).detail || (e as Error).message,
        isLoading: false,
      })
    }
  },

  fetchNearby: async (lat, lng, radiusKm = 10, unitType) => {
    try {
      const nearbyResources = await resourcesService.getNearby(lat, lng, radiusKm, unitType) as Resource[]
      set({ nearbyResources })
    } catch {
      /* ignore */
    }
  },

  createResource: async (data) => {
    try {
      await resourcesService.create(data)
      get().fetchResources()
      return true
    } catch {
      return false
    }
  },

  updateResource: async (id, data) => {
    try {
      await resourcesService.update(id, data)
      get().fetchResources()
      return true
    } catch {
      return false
    }
  },

  deleteResource: async (id) => {
    try {
      await resourcesService.remove(id)
      await get().fetchResources()
      return true
    } catch {
      set({ error: "No se pudo eliminar el recurso" })
      return false
    }
  },

  restoreResource: async (id) => {
    try {
      await resourcesService.restore(id)
      await get().fetchResources()
      return true
    } catch {
      set({ error: "No se pudo restaurar el recurso" })
      return false
    }
  },

  assignResource: async (resourceId, incidentId) => {
    try {
      const result = await resourcesService.assign(resourceId, incidentId)
      if (result.ok) {
        get().fetchResources()
        return true
      }
      return false
    } catch {
      return false
    }
  },

  setFilter: (key, value) => {
    set((state) => ({ filters: { ...state.filters, [key]: value } as ResourceFilters }))
  },

  reset: () => set({ ...initialState }),
}))
