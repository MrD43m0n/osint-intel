import { useState } from "react"
import { studyService } from "../../services/study.service"
import type { StudyParticipant } from "../../services/study.service"
import { mensajeError } from "../../services/studyExecution"

const CODIGOS = Array.from({ length: 10 }, (_, i) => `P${String(i + 1).padStart(2, "0")}`)
const CAMPO = "bg-card-primary border border-border-primary rounded px-2 py-1"

/** Registro de participantes y su vínculo con el usuario de la plataforma que usarán en el postest. */
export function StudyParticipants({ participantes, onCambio }: {
  participantes: StudyParticipant[]
  onCambio: () => void
}) {
  const [codigo, setCodigo] = useState("")
  const [perfil, setPerfil] = useState<"operador" | "oficial">("operador")
  const [usuario, setUsuario] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [ocupado, setOcupado] = useState(false)
  const existente = participantes.find((p) => p.codigo === codigo)

  const guardar = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setOcupado(true)
    try {
      if (existente) await studyService.linkParticipant(codigo, usuario.trim())
      else await studyService.createParticipant({ codigo, perfil, usuario: usuario.trim() || undefined })
      setCodigo("")
      setUsuario("")
      onCambio()
    } catch (err) {
      setError(mensajeError(err, "No se pudo guardar el participante."))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <section aria-label="Participantes" className="space-y-3 max-w-xl">
      <h2 className="font-medium">Participantes</h2>
      <p className="text-sm text-text-secondary">
        Cada operador hace el postest con su propio usuario de la plataforma, con rol de analista. Aquí no se guardan nombres.
      </p>
      {participantes.length === 0 ? (
        <p className="text-sm text-text-secondary">No hay participantes registrados.</p>
      ) : (
        <ul className="text-sm space-y-1">
          {participantes.map((p) => (
            <li key={p.codigo}>{p.codigo} · {p.perfil} · {p.usuario ? `usuario ${p.usuario}` : "sin usuario vinculado"}</li>
          ))}
        </ul>
      )}
      {error && <div role="alert" className="text-sm text-red-400">{error}</div>}
      <form onSubmit={guardar} className="flex flex-wrap gap-3 items-end text-sm" aria-label="Registrar o vincular participante">
        <label className="grid gap-1">
          Código
          <select required value={codigo} onChange={(e) => setCodigo(e.target.value)} className={CAMPO}>
            <option value="">Seleccione</option>
            {CODIGOS.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        {!existente && (
          <label className="grid gap-1">
            Perfil
            <select value={perfil} onChange={(e) => setPerfil(e.target.value as "operador" | "oficial")} className={CAMPO}>
              <option value="operador">Operador</option>
              <option value="oficial">Oficial</option>
            </select>
          </label>
        )}
        <label className="grid gap-1">
          Usuario de la plataforma
          <input required={Boolean(existente)} value={usuario} onChange={(e) => setUsuario(e.target.value)} className={CAMPO} />
        </label>
        <button type="submit" disabled={ocupado} className="px-3 py-1.5 rounded bg-purple-600 text-white disabled:opacity-50">
          {existente ? "Vincular usuario" : "Registrar"}
        </button>
      </form>
    </section>
  )
}
