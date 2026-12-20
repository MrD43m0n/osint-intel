import { useCopStore } from "../store/useCopStore"
import type { Severity } from "../types/cop"

interface ImportData {
  title: string
  description?: string
  incident_type: string
  severity: string
  lat: number
  lng: number
  location_text?: string
  source_url?: string
  external_id?: string
}

export async function importToCop(data: ImportData): Promise<boolean> {
  try {
    const store = useCopStore.getState()
    await store.createIncident({
      title: data.title,
      description: data.description || "",
      incident_type: data.incident_type,
      severity: data.severity as Severity,
      lat: data.lat,
      lng: data.lng,
      location_text: data.location_text || "",
      source_url: data.source_url || "",
      external_id: data.external_id || "",
      status: "nuevo",
    })
    return true
  } catch {
    return false
  }
}
