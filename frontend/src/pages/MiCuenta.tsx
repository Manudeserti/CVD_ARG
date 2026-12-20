import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, mensajeDe } from '../api'
import { useSesion } from '../sesion'
import { Cargando, claseBoton, claseCampo, claseEtiqueta, claseSecundario, claseTarjeta, Mensaje, Titulo } from '../ui'

interface Datos { email: string; nombre: string; apellido: string; telefono: string | null }

/** Formulario que muestra el error o el aviso de éxito del último envío. */
function Seccion({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <section className={`${claseTarjeta} flex flex-col gap-3 p-4 md:p-6`}>
      <h2 className="font-mano text-[30px] leading-[1.1]">{titulo}</h2>
      {children}
    </section>
  )
}

function useEnvio() {
  const [estado, setEstado] = useState<{ error?: string; ok?: string; enviando?: boolean }>({})
  async function enviar(e: FormEvent, accion: () => Promise<unknown>, ok: string) {
    e.preventDefault()
    setEstado({ enviando: true })
    try {
      await accion()
      setEstado({ ok })
    } catch (err) {
      setEstado({ error: mensajeDe(err) })
    }
  }
  const avisos = <><Mensaje>{estado.error}</Mensaje><Mensaje tipo="info">{estado.ok}</Mensaje></>
  return { enviar, avisos, enviando: !!estado.enviando }
}

export default function MiCuenta() {
  const { usuario, salir } = useSesion()
  const navegar = useNavigate()
  const [datos, setDatos] = useState<Datos | null>(null)
  const [error, setError] = useState('')
  const [claves, setClaves] = useState({ actual: '', nueva: '' })
  const [confirmacion, setConfirmacion] = useState('')
  const guardado = useEnvio()
  const cambio = useEnvio()
  const borrado = useEnvio()

  useEffect(() => {
    api<Datos>('/api/usuarios/mi-cuenta').then(setDatos).catch((e) => setError(mensajeDe(e)))
  }, [])

  if (!datos) return <><Titulo>Mi cuenta</Titulo><Mensaje>{error}</Mensaje>{!error && <Cargando />}</>

  const campo = (nombre: 'nombre' | 'apellido' | 'telefono') => ({
    value: datos[nombre] ?? '',
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => setDatos({ ...datos, [nombre]: e.target.value }),
    className: claseCampo,
  })

  return (
    <>
      <Titulo>Mi cuenta</Titulo>
      <div className="grid items-start gap-3.5 md:grid-cols-2 md:gap-5">
        <Seccion titulo="Tus datos">
          <form className="flex flex-col gap-3" onSubmit={(e) => guardado.enviar(e, () => api('/api/usuarios/mi-cuenta', 'PUT', { ...datos, telefono: datos.telefono || null }), 'Guardamos tus datos.')}>
            <p className="text-sm"><span className="text-suave">Correo:</span> <strong>{datos.email}</strong></p>
            <div className="grid grid-cols-2 gap-2.5">
              <label className={claseEtiqueta}>Nombre<input {...campo('nombre')} autoComplete="given-name" required minLength={2} /></label>
              <label className={claseEtiqueta}>Apellido<input {...campo('apellido')} autoComplete="family-name" required minLength={2} /></label>
            </div>
            <label className={claseEtiqueta}>Teléfono (opcional)<input {...campo('telefono')} type="tel" autoComplete="tel" maxLength={20} /></label>
            <p className="text-sm text-suave">La otra parte de una operación ve estos datos y tu correo para coordinar el encuentro.</p>
            {guardado.avisos}
            <button className={claseBoton} disabled={guardado.enviando}>Guardar</button>
          </form>
        </Seccion>

        <Seccion titulo="Contraseña">
          <form className="flex flex-col gap-3" onSubmit={(e) => cambio.enviar(e, async () => { await api('/api/usuarios/mi-cuenta/password', 'POST', claves); setClaves({ actual: '', nueva: '' }) }, 'Cambiamos tu contraseña.')}>
            <label className={claseEtiqueta}>Contraseña actual<input className={claseCampo} type="password" autoComplete="current-password" required value={claves.actual} onChange={(e) => setClaves({ ...claves, actual: e.target.value })} /></label>
            <label className={claseEtiqueta}>Contraseña nueva (8 caracteres o más)<input className={claseCampo} type="password" autoComplete="new-password" required minLength={8} value={claves.nueva} onChange={(e) => setClaves({ ...claves, nueva: e.target.value })} /></label>
            {cambio.avisos}
            <button className={claseSecundario} disabled={cambio.enviando}>Cambiar la contraseña</button>
          </form>
        </Seccion>

        {usuario?.rol !== 'admin' && (
          <Seccion titulo="Borrar la cuenta">
            <form
              className="flex flex-col gap-3"
              onSubmit={(e) => borrado.enviar(e, async () => {
                if (!window.confirm('¿Borrar tu cuenta? No se puede deshacer.')) return
                await api('/api/usuarios/mi-cuenta/borrar', 'POST', { password: confirmacion })
                salir()
                navegar('/', { replace: true })
              }, '')}
            >
              <p className="text-sm leading-normal">Se borran tu nombre, tu correo y tu teléfono, tus artículos salen del catálogo y se desvincula tu cuenta de Mercado Pago. Las operaciones cerradas se conservan sin tus datos, como registro de los pagos. Si tenés una operación o un reclamo en curso, vas a poder borrarla cuando se cierre.</p>
              <label className={claseEtiqueta}>Tu contraseña, para confirmar<input className={claseCampo} type="password" autoComplete="current-password" required value={confirmacion} onChange={(e) => setConfirmacion(e.target.value)} /></label>
              {borrado.avisos}
              <button className={`${claseSecundario} bg-rosa!`} disabled={borrado.enviando}>Borrar mi cuenta</button>
            </form>
          </Seccion>
        )}
      </div>
      <p className="text-sm"><Link to="/privacidad" className="underline">Cómo tratamos tus datos</Link></p>
    </>
  )
}
