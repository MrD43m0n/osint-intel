import { describe, it, expect, vi, beforeEach } from "vitest"
import { filesService } from "./files.service"
import { api } from "../utils/api"
import type { FileOut } from "./files.service"

vi.mock("../utils/api", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
}))

const mockFile: FileOut = {
  id: "file-1",
  original_filename: "foto.jpg",
  mime_type: "image/jpeg",
  size_bytes: 1024,
  thumbnail_url: null,
  storage_path: "/uploads/foto.jpg",
  uploaded_by_id: 1,
  incident_id: "inc-1",
  event_id: null,
  description: "Evidencia fotográfica",
  created_at: "2026-12-01T00:00:00Z",
}

describe("filesService", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("upload() construye un FormData con el archivo y llama POST /files/upload", async () => {
    vi.mocked(api.post).mockResolvedValue(mockFile)
    const file = new File(["contenido"], "foto.jpg", { type: "image/jpeg" })

    await filesService.upload(file, "inc-1", "Evidencia fotográfica")

    expect(api.post).toHaveBeenCalledWith("/files/upload", expect.any(FormData))
    const formData = vi.mocked(api.post).mock.calls[0][1] as FormData
    expect(formData.get("file")).toBe(file)
    expect(formData.get("incident_id")).toBe("inc-1")
    expect(formData.get("description")).toBe("Evidencia fotográfica")
  })

  it("upload() sin incidentId ni description no los incluye en el FormData", async () => {
    vi.mocked(api.post).mockResolvedValue(mockFile)
    const file = new File(["contenido"], "foto.jpg", { type: "image/jpeg" })

    await filesService.upload(file)

    const formData = vi.mocked(api.post).mock.calls[0][1] as FormData
    expect(formData.get("incident_id")).toBeNull()
    expect(formData.get("description")).toBeNull()
  })

  it("list() sin incidentId llama GET /files sin query string", () => {
    filesService.list()
    expect(api.get).toHaveBeenCalledWith("/files")
  })

  it("list() con incidentId agrega el filtro", () => {
    filesService.list("inc-1")
    expect(api.get).toHaveBeenCalledWith("/files?incident_id=inc-1")
  })

  it("delete() llama DELETE /files/:id", () => {
    filesService.delete("file-1")
    expect(api.delete).toHaveBeenCalledWith("/files/file-1")
  })

  it("downloadUrl() devuelve la ruta de descarga esperada", () => {
    expect(filesService.downloadUrl("file-1")).toBe("/api/files/file-1/download")
  })

  it("getThumbnailUrl() devuelve thumbnail_url cuando existe", () => {
    const fileConThumb: FileOut = { ...mockFile, thumbnail_url: "/thumbs/file-1.jpg" }
    expect(filesService.getThumbnailUrl(fileConThumb)).toBe("/thumbs/file-1.jpg")
  })

  it("getThumbnailUrl() sin thumbnail pero con mime image/* usa la ruta de descarga", () => {
    expect(filesService.getThumbnailUrl(mockFile)).toBe("/api/files/file-1/download")
  })

  it("getThumbnailUrl() devuelve null para archivos no-imagen sin thumbnail", () => {
    const pdfFile: FileOut = { ...mockFile, mime_type: "application/pdf" }
    expect(filesService.getThumbnailUrl(pdfFile)).toBeNull()
  })
})
