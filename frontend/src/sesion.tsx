import { createContext, useContext, useState, type ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { api, guardarUsuario, leerUsuario, type Usuario } from './api'

interface ContextoSesion {
  usuario: Usuario | null
  ingresar: (email: string, password: string) => Promise<void>
  salir: () => void
}

const Contexto = createContext<ContextoSesion | null>(null)

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(leerUsuario)

  async function ingresar(email: string, password: string) {
    const r = await api<{ usuario: Usuario }>('/api/usuarios/login', 'POST', { email, password })
    guardarUsuario(r.usuario)
    setUsuario(r.usuario)
  }

  function salir() {
    guardarUsuario(null)
    setUsuario(null)
    api('/api/usuarios/logout', 'POST').catch(() => {}) // la cookie es httpOnly: solo el backend puede borrarla
  }

  return <Contexto.Provider value={{ usuario, ingresar, salir }}>{children}</Contexto.Provider>
}

export function useSesion() {
  const contexto = useContext(Contexto)
  if (!contexto) throw new Error('useSesion necesita ProveedorSesion')
  return contexto
}

/** Pide ingresar solo cuando hace falta, y al terminar vuelve a esta misma pantalla. */
export function Privada({ children, motivo, soloAdmin }: { children: ReactNode; motivo: string; soloAdmin?: boolean }) {
  const { usuario } = useSesion()
  const ubicacion = useLocation()
  if (!usuario) return <Navigate to="/ingresar" replace state={{ desde: ubicacion.pathname, motivo }} />
  if (soloAdmin && usuario.rol !== 'admin') return <Navigate to="/" replace />
  return children
}

/** Las cuentas de administrador solo gestionan: lo que es de compra y venta las manda a su panel. */
export function SinAdmin() {
  const { usuario } = useSesion()
  return usuario?.rol === 'admin' ? <Navigate to="/admin/solicitudes" replace /> : <Outlet />
}
