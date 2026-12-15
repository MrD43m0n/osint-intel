import { describe, it, expect, vi, beforeEach } from "vitest"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { SitrepGenerator } from "./SitrepGenerator"
import { useSitrepStore } from "../../store/useSitrepStore"

describe("SitrepGenerator", () => {
  beforeEach(() => {
    useSitrepStore.setState(useSitrepStore.getInitialState())
  })

  it("renderiza el selector de alcance con 'general' por defecto y sin campos adicionales", () => {
    render(<SitrepGenerator />)

    expect(screen.getByText("Generar SITREP", { selector: "h3" })).toBeInTheDocument()
    expect(screen.getByText("Generar SITREP", { selector: "button" })).toBeInTheDocument()
    expect(screen.getByLabelText("Alcance del SITREP")).toHaveValue("general")
    expect(screen.queryByLabelText("Región para SITREP")).not.toBeInTheDocument()
    expect(screen.queryByLabelText("Tipo de amenaza para SITREP")).not.toBeInTheDocument()
  })

  it("muestra el campo de región solo cuando el alcance es 'region'", async () => {
    const user = userEvent.setup()
    render(<SitrepGenerator />)

    await user.selectOptions(screen.getByLabelText("Alcance del SITREP"), "region")

    expect(screen.getByLabelText("Región para SITREP")).toBeInTheDocument()
    expect(screen.queryByLabelText("Tipo de amenaza para SITREP")).not.toBeInTheDocument()
  })

  it("muestra el campo de tipo de amenaza solo cuando el alcance es 'threat'", async () => {
    const user = userEvent.setup()
    render(<SitrepGenerator />)

    await user.selectOptions(screen.getByLabelText("Alcance del SITREP"), "threat")

    expect(screen.getByLabelText("Tipo de amenaza para SITREP")).toBeInTheDocument()
    expect(screen.queryByLabelText("Región para SITREP")).not.toBeInTheDocument()
  })

  it("al generar con alcance general llama a generateSitrep sin región ni tipo de amenaza", async () => {
    const generateSitrep = vi.fn().mockResolvedValue(true)
    useSitrepStore.setState({ generateSitrep })
    const user = userEvent.setup()
    render(<SitrepGenerator />)

    await user.click(screen.getByText("Generar SITREP", { selector: "button" }))

    expect(generateSitrep).toHaveBeenCalledWith("general", undefined, undefined)
  })

  it("al generar con alcance 'region' envía la región ingresada", async () => {
    const generateSitrep = vi.fn().mockResolvedValue(true)
    useSitrepStore.setState({ generateSitrep })
    const user = userEvent.setup()
    render(<SitrepGenerator />)

    await user.selectOptions(screen.getByLabelText("Alcance del SITREP"), "region")
    await user.type(screen.getByLabelText("Región para SITREP"), "Lima")
    await user.click(screen.getByText("Generar SITREP", { selector: "button" }))

    expect(generateSitrep).toHaveBeenCalledWith("region", "Lima", undefined)
  })

  it("al generar con alcance 'threat' envía el tipo de amenaza ingresado", async () => {
    const generateSitrep = vi.fn().mockResolvedValue(true)
    useSitrepStore.setState({ generateSitrep })
    const user = userEvent.setup()
    render(<SitrepGenerator />)

    await user.selectOptions(screen.getByLabelText("Alcance del SITREP"), "threat")
    await user.type(screen.getByLabelText("Tipo de amenaza para SITREP"), "bloqueo_vial")
    await user.click(screen.getByText("Generar SITREP", { selector: "button" }))

    expect(generateSitrep).toHaveBeenCalledWith("threat", undefined, "bloqueo_vial")
  })

  it("llama a onGenerated cuando generateSitrep resuelve true", async () => {
    const generateSitrep = vi.fn().mockResolvedValue(true)
    useSitrepStore.setState({ generateSitrep })
    const onGenerated = vi.fn()
    const user = userEvent.setup()
    render(<SitrepGenerator onGenerated={onGenerated} />)

    await user.click(screen.getByText("Generar SITREP", { selector: "button" }))

    expect(onGenerated).toHaveBeenCalledTimes(1)
  })

  it("no llama a onGenerated cuando generateSitrep resuelve false", async () => {
    const generateSitrep = vi.fn().mockResolvedValue(false)
    useSitrepStore.setState({ generateSitrep })
    const onGenerated = vi.fn()
    const user = userEvent.setup()
    render(<SitrepGenerator onGenerated={onGenerated} />)

    await user.click(screen.getByText("Generar SITREP", { selector: "button" }))

    expect(onGenerated).not.toHaveBeenCalled()
  })

  it("muestra 'Generando...' y deshabilita el botón mientras se genera el reporte", async () => {
    let resolvePromise: (value: boolean) => void = () => {}
    const generateSitrep = vi.fn(
      () =>
        new Promise<boolean>((resolve) => {
          resolvePromise = resolve
        })
    )
    useSitrepStore.setState({ generateSitrep })
    const user = userEvent.setup()
    render(<SitrepGenerator />)

    await user.click(screen.getByText("Generar SITREP", { selector: "button" }))

    const button = screen.getByText("Generando...") as HTMLButtonElement
    expect(button).toBeDisabled()

    resolvePromise(true)
    await screen.findByText("Generar SITREP")
  })
})
