import { describe, it, expect, vi, beforeEach } from "vitest"
import { filesService } from "./files.service"
import { api, apiFetch } from "../utils/api"
import type { FileOut } from "./files.service"

vi.mock("../utils/api", () => ({
  API_BASE: "/api",
  api: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
  apiFetch: vi.fn(),
}))

// Solo lo que usa el servicio (ok, status, blob): no depende de cómo jsdom implementa Response.
function fakeResponse(status: number, body: Blob = new Blob()) {
  return { ok: status >= 200 && status < 300, status, blob: async () => body } as unknown as Response
}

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

  it("fetchBlob() descarga con el token (apiFetch) y devuelve el blob", async () => {
    const blob = new Blob(["x"], { type: "image/jpeg" })
    vi.mocked(apiFetch).mockResolvedValue(fakeResponse(200, blob))
    const result = await filesService.fetchBlob("file-1")
    expect(apiFetch).toHaveBeenCalledWith("/api/files/file-1/download")
    expect(result).toBeInstanceOf(Blob)
  })

  it("fetchBlob() lanza si el servidor responde error (p. ej. 401)", async () => {
    vi.mocked(apiFetch).mockResolvedValue(fakeResponse(401))
    await expect(filesService.fetchBlob("file-1")).rejects.toThrow("HTTP 401")
  })

  it("openFile() abre una URL de objeto local, no la ruta directa del backend", async () => {
    vi.mocked(apiFetch).mockResolvedValue(fakeResponse(200, new Blob(["x"])))
    const originalCreate = URL.createObjectURL
    const originalRevoke = URL.revokeObjectURL
    const createObjectURL = vi.fn(() => "blob:local-1")
    const revokeObjectURL = vi.fn()
    URL.createObjectURL = createObjectURL
    URL.revokeObjectURL = revokeObjectURL
    const open = vi.fn()
    vi.stubGlobal("open", open)
    vi.useFakeTimers()
    try {
      await filesService.openFile("file-1")
      expect(open).toHaveBeenCalledWith("blob:local-1", "_blank", "noopener,noreferrer")
      vi.advanceTimersByTime(60_000)
      expect(revokeObjectURL).toHaveBeenCalledWith("blob:local-1")
    } finally {
      vi.useRealTimers()
      vi.unstubAllGlobals()
      URL.createObjectURL = originalCreate
      URL.revokeObjectURL = originalRevoke
    }
  })
})
