import { describe, it, expect, vi } from "vitest"
import { renderHook, waitFor, act } from "@testing-library/react"
import { useLoad } from "./useLoad"

describe("useLoad", () => {
  it("carga al montar y expone los datos cuando responde", async () => {
    const load = vi.fn().mockResolvedValue([1, 2])
    const { result } = renderHook(() => useLoad(load, ["a"]))

    expect(result.current.loading).toBe(true)
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.data).toEqual([1, 2])
    expect(load).toHaveBeenCalledTimes(1)
  })

  it("recarga cuando cambian las dependencias", async () => {
    const load = vi.fn((k: string) => Promise.resolve(`dato-${k}`))
    const { result, rerender } = renderHook(({ k }) => useLoad(() => load(k), [k]), {
      initialProps: { k: "x" },
    })
    await waitFor(() => expect(result.current.data).toBe("dato-x"))

    rerender({ k: "y" })
    expect(result.current.loading).toBe(true)
    await waitFor(() => expect(result.current.data).toBe("dato-y"))
    expect(load).toHaveBeenCalledTimes(2)
  })

  it("reload vuelve a pedir los datos con las mismas dependencias", async () => {
    const load = vi.fn().mockResolvedValueOnce("primero").mockResolvedValueOnce("segundo")
    const { result } = renderHook(() => useLoad(load, []))
    await waitFor(() => expect(result.current.data).toBe("primero"))

    act(() => result.current.reload())
    expect(result.current.loading).toBe(true)
    await waitFor(() => expect(result.current.data).toBe("segundo"))
    expect(load).toHaveBeenCalledTimes(2)
  })

  it("con enabled=false no pide nada y conserva los datos anteriores", async () => {
    const load = vi.fn().mockResolvedValue("ok")
    const { result, rerender } = renderHook(({ on }) => useLoad(load, [], on), {
      initialProps: { on: true },
    })
    await waitFor(() => expect(result.current.data).toBe("ok"))

    rerender({ on: false })
    expect(result.current.loading).toBe(false)
    expect(result.current.data).toBe("ok")
    expect(load).toHaveBeenCalledTimes(1)
  })

  it("expone el error y no deja datos cuando la petición falla", async () => {
    const error = { detail: "sin acceso" }
    const load = vi.fn().mockRejectedValue(error)
    const { result } = renderHook(() => useLoad(load, []))

    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.error).toBe(error)
    expect(result.current.data).toBeUndefined()
  })
})
