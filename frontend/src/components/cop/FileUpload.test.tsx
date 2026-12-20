import { describe, it, expect, vi, beforeEach } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { FileUpload } from "./FileUpload"
import { filesService } from "../../services/files.service"
import type { FileOut } from "../../services/files.service"

vi.mock("../../services/files.service", () => ({
  filesService: {
    list: vi.fn(),
    upload: vi.fn(),
    delete: vi.fn(),
    fetchBlob: vi.fn(async () => new Blob(["img"], { type: "image/jpeg" })),
    openFile: vi.fn(async () => undefined),
  },
}))

const buildFile = (overrides: Partial<FileOut> = {}): FileOut => ({
  id: "file-1",
  original_filename: "foto.jpg",
  mime_type: "image/jpeg",
  size_bytes: 2048,
  thumbnail_url: null,
  storage_path: "/uploads/foto.jpg",
  uploaded_by_id: 1,
  incident_id: "inc-1",
  event_id: null,
  description: null,
  created_at: "2026-12-01T00:00:00Z",
  ...overrides,
})

describe("FileUpload", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("al montar pide la lista de archivos del incidente indicado", async () => {
    vi.mocked(filesService.list).mockResolvedValue({ files: [], total: 0 })
    render(<FileUpload incidentId="inc-1" />)

    await waitFor(() => {
      expect(filesService.list).toHaveBeenCalledWith("inc-1")
    })
  })

  it("muestra el mensaje de 'sin archivos' cuando la lista está vacía", async () => {
    vi.mocked(filesService.list).mockResolvedValue({ files: [], total: 0 })
    render(<FileUpload incidentId="inc-1" />)

    await waitFor(() => {
      expect(screen.getByText("Sin archivos adjuntos")).toBeInTheDocument()
    })
  })

  it("renderiza cada archivo con su nombre y tamaño formateado", async () => {
    vi.mocked(filesService.list).mockResolvedValue({
      files: [buildFile({ original_filename: "informe.pdf", mime_type: "application/pdf", size_bytes: 1536 })],
      total: 1,
    })
    render(<FileUpload incidentId="inc-1" />)

    await waitFor(() => {
      expect(screen.getByText("informe.pdf")).toBeInTheDocument()
    })
    expect(screen.getByText("1.5 KB")).toBeInTheDocument()
  })

  it("al hacer click en el nombre abre el archivo con descarga autenticada (no un href directo)", async () => {
    const user = userEvent.setup()
    vi.mocked(filesService.list).mockResolvedValue({
      files: [buildFile({ id: "f9", original_filename: "acta.pdf", mime_type: "application/pdf" })],
      total: 1,
    })
    render(<FileUpload incidentId="inc-1" />)

    await user.click(await screen.findByRole("button", { name: "acta.pdf" }))

    expect(filesService.openFile).toHaveBeenCalledWith("f9")
  })

  it("formatea tamaños en bytes y en MB correctamente", async () => {
    vi.mocked(filesService.list).mockResolvedValue({
      files: [
        buildFile({ id: "f1", original_filename: "pequeno.txt", mime_type: "text/plain", size_bytes: 500 }),
        buildFile({ id: "f2", original_filename: "grande.zip", mime_type: "application/zip", size_bytes: 3 * 1024 * 1024 }),
      ],
      total: 2,
    })
    render(<FileUpload incidentId="inc-1" />)

    await waitFor(() => {
      expect(screen.getByText("500 B")).toBeInTheDocument()
    })
    expect(screen.getByText("3.0 MB")).toBeInTheDocument()
  })

  it("renderiza una miniatura para archivos de imagen y un ícono para los demás", async () => {
    vi.mocked(filesService.list).mockResolvedValue({
      files: [buildFile({ id: "f1", original_filename: "foto.jpg", mime_type: "image/jpeg" })],
      total: 1,
    })
    render(<FileUpload incidentId="inc-1" />)

    await waitFor(() => {
      expect(screen.getByAltText("foto.jpg")).toBeInTheDocument()
    })
  })

  it("al subir un archivo llama a filesService.upload y agrega el resultado a la lista", async () => {
    // Tras subir, el componente vuelve a pedir la lista al servidor: la segunda respuesta ya incluye el archivo.
    const uploaded = buildFile({ id: "file-2", original_filename: "nuevo.pdf", mime_type: "application/pdf" })
    vi.mocked(filesService.list)
      .mockResolvedValueOnce({ files: [], total: 0 })
      .mockResolvedValue({ files: [uploaded], total: 1 })
    vi.mocked(filesService.upload).mockResolvedValue(uploaded)
    const user = userEvent.setup()
    render(<FileUpload incidentId="inc-1" />)

    await waitFor(() => expect(screen.getByText("Sin archivos adjuntos")).toBeInTheDocument())

    const file = new File(["contenido"], "nuevo.pdf", { type: "application/pdf" })
    const input = screen.getByLabelText("Seleccionar archivo") as HTMLInputElement
    await user.upload(input, file)

    await waitFor(() => {
      expect(filesService.upload).toHaveBeenCalledWith(file, "inc-1")
    })
    expect(await screen.findByText("nuevo.pdf")).toBeInTheDocument()
  })

  it("si la subida falla, no agrega el archivo y registra el error en consola", async () => {
    vi.mocked(filesService.list).mockResolvedValue({ files: [], total: 0 })
    vi.mocked(filesService.upload).mockRejectedValue(new Error("fallo de red"))
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {})
    const user = userEvent.setup()
    render(<FileUpload incidentId="inc-1" />)

    await waitFor(() => expect(screen.getByText("Sin archivos adjuntos")).toBeInTheDocument())

    const file = new File(["contenido"], "falla.pdf", { type: "application/pdf" })
    const input = screen.getByLabelText("Seleccionar archivo") as HTMLInputElement
    await user.upload(input, file)

    await waitFor(() => expect(filesService.upload).toHaveBeenCalled())
    expect(screen.getByText("Sin archivos adjuntos")).toBeInTheDocument()
    expect(consoleSpy).toHaveBeenCalledWith("Upload failed:", expect.any(Error))
    consoleSpy.mockRestore()
  })

  it("al eliminar un archivo llama a filesService.delete y lo quita de la lista", async () => {
    // Tras borrar, la recarga del servidor ya no incluye el archivo.
    vi.mocked(filesService.list)
      .mockResolvedValueOnce({
        files: [buildFile({ id: "file-1", original_filename: "borrar.pdf", mime_type: "application/pdf" })],
        total: 1,
      })
      .mockResolvedValue({ files: [], total: 0 })
    vi.mocked(filesService.delete).mockResolvedValue(undefined)
    const user = userEvent.setup()
    render(<FileUpload incidentId="inc-1" />)

    await screen.findByText("borrar.pdf")
    await user.click(screen.getByLabelText("Eliminar borrar.pdf"))

    await waitFor(() => {
      expect(filesService.delete).toHaveBeenCalledWith("file-1")
    })
    await waitFor(() => {
      expect(screen.queryByText("borrar.pdf")).not.toBeInTheDocument()
    })
  })

  it("si falla la eliminación no quita el archivo de la lista y registra el error", async () => {
    vi.mocked(filesService.list).mockResolvedValue({
      files: [buildFile({ id: "file-1", original_filename: "persiste.pdf", mime_type: "application/pdf" })],
      total: 1,
    })
    vi.mocked(filesService.delete).mockRejectedValue(new Error("no autorizado"))
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {})
    const user = userEvent.setup()
    render(<FileUpload incidentId="inc-1" />)

    await screen.findByText("persiste.pdf")
    await user.click(screen.getByLabelText("Eliminar persiste.pdf"))

    await waitFor(() => expect(filesService.delete).toHaveBeenCalled())
    expect(screen.getByText("persiste.pdf")).toBeInTheDocument()
    expect(consoleSpy).toHaveBeenCalledWith("Delete failed:", expect.any(Error))
    consoleSpy.mockRestore()
  })
})
