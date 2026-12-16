// La API se llama en el mismo dominio del sitio (/api): Vercel la reenvía al backend y, en local, el proxy de Vite.
// La sesión es una cookie httpOnly que maneja el navegador; acá solo se guardan los datos para mostrar.
const CLAVE_USUARIO = 'cvd_usuario'
localStorage.removeItem('cvd_sesion') // sesiones viejas, que guardaban el token

export interface Usuario {
  id: string
  nombre: string
  apellido: string
  rol: 'usuario' | 'admin'
}
export interface Institucion {
  id: number
  nombre: string
  ciudad: string
  provincia: string
}
export type EstadoPublicacion = 'disponible' | 'reservado' | 'vendido' | 'baja' | 'pendiente_colegio' | 'borrador' | 'pausada'
export type Tipo = 'venta' | 'donacion'
export interface Publicacion {
  id: string
  vendedor_id: string
  institucion_id: number | null
  titulo: string
  descripcion: string | null
  categoria: string
  talle: string | null
  tipo: Tipo
  precio: string
  estado: EstadoPublicacion
  imagenes_urls: string[]
  aviso?: string | null
}
export interface PublicacionDetalle extends Publicacion {
  ventas_concretadas: number
  ventas_fallidas: number
}
export type EstadoPago = 'pendiente' | 'confirmado' | 'concretado' | 'cancelado' | 'reembolsado' | 'vencido' | 'no_vino' | 'en_reclamo' | 'arrepentido' | 'cancelo_vendedor'
export const MOTIVOS_RECLAMO = {
  vendedor_no_fue: 'El vendedor no fue al encuentro',
  no_responde: 'El vendedor no responde',
  no_era_lo_publicado: 'El artículo está roto o no es lo publicado',
  vendedor_cancelo: 'El vendedor canceló',
}
export type MotivoReclamo = keyof typeof MOTIVOS_RECLAMO
export interface Reclamo {
  motivo: MotivoReclamo
  detalle: string
  foto: string | null
  respuesta: string | null
  devuelta: boolean | null
  respondido: boolean
}
export interface ReclamoPendiente {
  id: string
  motivo: MotivoReclamo
  detalle: string
  foto: string | null
  reclamos_previos: number
  fallidas: number
  respuesta: string | null
  titulo: string
  comision_plataforma: string
  comprador: string
  comprador_email: string
  vendedor: string
  vendedor_email: string
}
export interface QrDeCobro {
  qr: string | null
  vence_el: string | null
  pagado: boolean
}
export interface Transaccion {
  id: string
  publicacion_id: string
  comprador_id: string
  vendedor_id: string
  monto: string
  comision_plataforma: string
  estado_pago: EstadoPago
  vence_el: string
  extendida: boolean
  contacto_visto: boolean
  reclamo: Reclamo | null
  puede_reclamar: boolean
  qr_token: string | null
  titulo: string | null
  tipo: Tipo | null
  imagen: string | null
}
export interface Contacto {
  nombre: string
  apellido: string
  email: string
  telefono: string | null
}
export interface AccionAdmin {
  id: string
  fecha: string
  accion: string
  detalle: string
  autor: string
}
export interface Solicitud {
  id: string
  nombre: string
  ciudad: string
  provincia: string
  publicacion_id: string
  publicacion_titulo: string
}

export function leerUsuario(): Usuario | null {
  const guardado = localStorage.getItem(CLAVE_USUARIO)
  return guardado ? (JSON.parse(guardado) as Usuario) : null
}

export function guardarUsuario(usuario: Usuario | null) {
  if (usuario) localStorage.setItem(CLAVE_USUARIO, JSON.stringify(usuario))
  else localStorage.removeItem(CLAVE_USUARIO)
}

export class ErrorApi extends Error {}

/** Llama a la API; el navegador agrega la cookie de sesión. Si la sesión venció, la cierra y lleva a ingresar. */
export async function api<T>(ruta: string, metodo = 'GET', cuerpo?: unknown): Promise<T> {
  let respuesta: Response
  try {
    respuesta = await fetch(ruta, {
      method: metodo,
      headers: cuerpo === undefined ? {} : { 'Content-Type': 'application/json' },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    })
  } catch {
    throw new ErrorApi('No pudimos conectarnos. Revisá tu internet y probá de nuevo.')
  }

  if (respuesta.status === 401 && leerUsuario()) {
    guardarUsuario(null)
    window.location.assign('/ingresar')
  }
  if (!respuesta.ok) {
    const error = await respuesta.json().catch(() => null)
    // FastAPI devuelve una lista cuando falla la validación de los datos
    throw new ErrorApi(typeof error?.detail === 'string' ? error.detail : 'Revisá los datos e intentá de nuevo.')
  }
  return respuesta.json() as Promise<T>
}

export function mensajeDe(error: unknown): string {
  return error instanceof ErrorApi ? error.message : 'Algo salió mal. Probá de nuevo.'
}
