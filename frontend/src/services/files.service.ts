import { api } from "../utils/api"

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

  async open(fileId: string, variant?: "thumb"): Promise<void> {
    const params = variant === "thumb" ? "?variant=thumb" : ""
    return api.downloadFile(`/files/${fileId}/download${params}`)
  },

  getThumbnailUrl(file: FileOut): string | null {
    if (file.thumbnail_url) {
      return file.thumbnail_url.startsWith("http") ? file.thumbnail_url : file.thumbnail_url
    }
    if (file.mime_type.startsWith("image/")) {
      return `/api/files/${file.id}/download`
    }
    return null
  },
}
