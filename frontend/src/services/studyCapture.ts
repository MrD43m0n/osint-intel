import type { ManualCapturePayload, StudySessionView } from "./study.service"

// Estado del formulario de fichas de un pretest. Lógica pura: sin React ni red.

export type Respuesta = "" | "si" | "no"

export interface TareaFila {
  orden: number
  etiqueta: string
  inicio: string   // valor de <input type="datetime-local">: "AAAA-MM-DDTHH:mm[:ss]"
  fin: string
  correcta: Respuesta
}

export interface RegistroFila {
  clave: string
  etiqueta: string
  integrado: Respuesta
}

export interface InformacionFila {
  clave: string
  etiqueta: string
  plazoMin: number
  minuto: string        // minutos desde el inicio, como texto del campo
  noDisponible: boolean
}

export interface FichaForm {
  tareas: TareaFila[]
  registros: RegistroFila[]
  informaciones: InformacionFila[]
}

export function formularioVacio(sesion: StudySessionView): FichaForm {
  return {
    tareas: (sesion.tareas ?? [])
      .slice()
      .sort((a, b) => a.orden - b.orden)
      .map((t) => ({
        orden: t.orden,
        etiqueta: `${t.tipo} (${t.perfil})`,
        inicio: "",
        fin: "",
        correcta: "",
      })),
    registros: (sesion.registros ?? []).map((r) => ({
      clave: r.clave,
      etiqueta: r.descripcion,
      integrado: "",
    })),
    informaciones: (sesion.infos ?? []).map((i) => ({
      clave: i.clave,
      etiqueta: i.descripcion,
      plazoMin: i.plazo_min,
      minuto: "",
      noDisponible: false,
    })),
  }
}

/** Convierte el valor de datetime-local a la forma ISO que espera el backend (con segundos). */
export function aIsoLocal(valor: string): string {
  return valor.length === 16 ? `${valor}:00` : valor
}

function milisegundos(valor: string): number {
  return new Date(aIsoLocal(valor)).getTime()
}

/** Devuelve los errores en español. Lista vacía = el formulario puede enviarse. */
export function validarFicha(form: FichaForm): string[] {
  const errores: string[] = []

  for (const t of form.tareas) {
    if (!t.inicio || !t.fin) {
      errores.push(`Tarea ${t.orden}: falta la hora de inicio o de fin.`)
    } else if (!(milisegundos(t.fin) > milisegundos(t.inicio))) {
      errores.push(`Tarea ${t.orden}: la hora de fin debe ser posterior a la de inicio.`)
    }
    if (t.correcta === "") errores.push(`Tarea ${t.orden}: indique si fue correcta.`)
  }

  for (const r of form.registros) {
    if (r.integrado === "") errores.push(`Registro ${r.clave}: indique si fue integrado.`)
  }

  for (const i of form.informaciones) {
    if (i.noDisponible) continue
    const texto = i.minuto.trim()
    if (texto === "") {
      errores.push(`Información ${i.clave}: indique el minuto de disponibilidad o marque "No disponible".`)
      continue
    }
    const n = Number(texto)
    if (!Number.isFinite(n) || n < 0) {
      errores.push(`Información ${i.clave}: el minuto debe ser un número mayor o igual que cero.`)
    }
  }

  return errores
}

/** Construye el cuerpo de POST /study/sessions/{id}/manual. Supone que el formulario ya validó. */
export function construirPayload(form: FichaForm): ManualCapturePayload {
  return {
    tareas: form.tareas.map((t) => ({
      orden: t.orden,
      inicio: aIsoLocal(t.inicio),
      fin: aIsoLocal(t.fin),
      correcta: t.correcta === "si",
    })),
    registros: form.registros.map((r) => ({
      clave: r.clave,
      integrado: r.integrado === "si",
    })),
    informaciones: form.informaciones.map((i) => ({
      clave: i.clave,
      minuto_disponible: i.noDisponible ? null : Number(i.minuto.trim()),
    })),
  }
}
