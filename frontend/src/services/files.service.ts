import { api, API_BASE, apiFetch } from "../utils/api"

export interface FileOut {
  id: string
  original_filename: string
  mime_type: string
  size_bytes: number
  thumbnail_url: string | null
  storage_path: string
  uploaded_by_id: number | null
  incident_id: string | null
  event_id: number | null
  description: string | null
  created_at: string
}

export interface FileListResponse {
  files: FileOut[]
  total: number
}

export const filesService = {
  async upload(file: File, incidentId?: string, description?: string): Promise<FileOut> {
    const formData = new FormData()
    formData.append("file", file)
    if (incidentId) formData.append("incident_id", incidentId)
    if (description) formData.append("description", description)
    return api.post<FileOut>("/files/upload", formData)
  },

  list(incidentId?: string): Promise<FileListResponse> {
    const params = incidentId ? `?incident_id=${incidentId}` : ""
    return api.get<FileListResponse>(`/files${params}`)
  },

  delete(id: string): Promise<void> {
    return api.delete<void>(`/files/${id}`)
  },

  // <a href> e <img src> no envían el header Authorization (PR-35): el archivo se descarga con
  // el token y se expone como URL de objeto local.
  async fetchBlob(id: string): Promise<Blob> {
    const res = await apiFetch(`${API_BASE}/files/${id}/download`)
    if (!res.ok) throw new Error(`No se pudo obtener el archivo (HTTP ${res.status})`)
    return res.blob()
  },

  async openFile(id: string): Promise<void> {
    const url = URL.createObjectURL(await filesService.fetchBlob(id))
    window.open(url, "_blank", "noopener,noreferrer")
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
  },
}
