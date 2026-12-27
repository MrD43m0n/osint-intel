import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { CreateIncidentModal } from "./CreateIncidentModal"
import { c2Service } from "../../services/c2.service"

vi.mock("../../services/c2.service", () => ({
  c2Service: { createIncident: vi.fn() },
}))

const fetchIncidents = vi.fn().mockResolvedValue(undefined)
vi.mock("../../store/useCopStore", () => ({
  useCopStore: (selector: (s: { fetchIncidents: () => Promise<void> }) => unknown) => selector({ fetchIncidents }),
}))

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(c2Service.createIncident).mockResolvedValue({ id: "abc-123" } as never)
})

describe("CreateIncidentModal", () => {
  it("crea un incidente con los datos del formulario y avisa del ID creado", async () => {
    const onCreated = vi.fn()
    const onClose = vi.fn()
    render(<CreateIncidentModal onClose={onClose} onCreated={onCreated} />)
    const user = userEvent.setup()

    await user.selectOptions(screen.getByRole("combobox", { name: "Tipo de incidente" }), "via_cerrada")
    await user.selectOptions(screen.getByRole("combobox", { name: "Severidad del incidente" }), "alto")
    await user.type(screen.getByRole("textbox", { name: "Título del incidente" }), "Carretera Central cerrada")
    await user.type(screen.getByRole("textbox", { name: "Región del incidente" }), "Lima")
    await user.click(screen.getByRole("button", { name: "Crear incidente" }))

    await waitFor(() => expect(c2Service.createIncident).toHaveBeenCalledWith(expect.objectContaining({
      incident_type: "via_cerrada", severity: "alto", title: "Carretera Central cerrada", region: "Lima", lat: null, lng: null,
    })))
    await waitFor(() => expect(onCreated).toHaveBeenCalledWith("abc-123"))
    expect(onClose).toHaveBeenCalled()
    expect(fetchIncidents).toHaveBeenCalled()
  })

  it("no permite crear sin título", () => {
    render(<CreateIncidentModal onClose={vi.fn()} />)
    expect(screen.getByRole("button", { name: "Crear incidente" })).toBeDisabled()
  })
})
