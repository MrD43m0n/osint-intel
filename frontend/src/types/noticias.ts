export interface Noticia {
  id: string
  titulo: string
  fuente: string
  descripcion: string
  publicado: string
  enlace: string
  valor: number
  etiquetas: string[]
}

export interface NoticiasResponse {
  noticias: Noticia[]
}

export interface FuentesResponse {
  fuentes: string[]
}
