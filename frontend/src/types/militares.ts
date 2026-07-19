export interface NoticiaMilitar {
  id: string
  titulo: string
  fuente_original: string
  rama_principal: string
  ramas: string[]
  descripcion: string
  publicado: string
  enlace: string
  valor: number
}

export interface MilitaresResponse {
  noticias: NoticiaMilitar[]
}

export interface ResumenRama {
  total: number
  alto_valor: number
}

export interface MilitaresResumen {
  [rama: string]: ResumenRama
}
