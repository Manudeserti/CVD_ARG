import { useEffect, useState, type FormEvent } from 'react'
import { api, mensajeDe, type Transaccion } from '../api'
import { useSesion } from '../sesion'
import { claseBoton, claseCampo, claseEtiqueta, claseSecundario, claseTarjeta, Mensaje, precioTexto, Titulo } from '../ui'

/** Botón de arrepentimiento (Disposición 954/2025): sin iniciar sesión ni otro trámite. */
export default function Arrepentimiento() {
  const { usuario } = useSesion()
  const [propias, setPropias] = useState<Transaccion[]>([])
  const [pedido, setPedido] = useState({ email: '', detalle: '' })
  const [codigo, setCodigo] = useState('')
  const [aviso, setAviso] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  // Con sesión, las reservas que todavía admiten arrepentirse se cancelan acá mismo
  useEffect(() => {
    if (!usuario || usuario.rol === 'admin') return
    api<Transaccion[]>('/api/transacciones/mis-transacciones')
      .then((ops) => setPropias(ops.filter((t) => t.comprador_id === usuario.id && t.tipo === 'venta' && t.estado_pago === 'confirmado' && !t.contacto_visto)))
      .catch(() => {})
  }, [usuario])

  async function arrepentirme(t: Transaccion) {
    if (!window.confirm(`¿Cancelar la reserva de "${t.titulo}"? Te devolvemos la comisión.`)) return
    setError('')
    try {
      await api(`/api/transacciones/${t.id}/cancelar`, 'POST')
      setPropias(propias.filter((p) => p.id !== t.id))
      setAviso(`Cancelamos la reserva de "${t.titulo}" y te devolvimos ${precioTexto('venta', t.comision_plataforma)}.`)
    } catch (e) {
      setError(mensajeDe(e))
    }
  }

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      setCodigo((await api<{ codigo: string }>('/api/arrepentimientos/', 'POST', pedido)).codigo)
    } catch (err) {
      setError(mensajeDe(err))
    }
    setEnviando(false)
  }

  return (
    <>
      <Titulo>Botón de arrepentimiento</Titulo>
      <div className="flex max-w-2xl flex-col gap-3.5 leading-normal">
        <p>Si pagaste la comisión de una reserva y todavía no tocaste <strong>«Ver contacto»</strong>, podés arrepentirte y te devolvemos la comisión completa. Si no hacés nada, se devuelve sola a las 24 horas.</p>
        <p>Al tocar «Ver contacto» el servicio de la plataforma ya se usó: desde ahí la comisión solo se devuelve si falla el vendedor, con un reclamo desde la operación.</p>
        <Mensaje tipo="info">{aviso}</Mensaje>
        <Mensaje>{error}</Mensaje>

        {propias.map((t) => (
          <article key={t.id} className={`${claseTarjeta} flex flex-wrap items-center justify-between gap-3 p-4`}>
            <div>
              <p className="font-semibold">{t.titulo}</p>
              <p className="text-sm text-suave">Comisión pagada: {precioTexto('venta', t.comision_plataforma)}</p>
            </div>
            <button type="button" className={claseSecundario} onClick={() => arrepentirme(t)}>Me arrepiento</button>
          </article>
        ))}

        <section className={`${claseTarjeta} flex flex-col gap-3 p-4 md:p-6`}>
          <h2 className="font-mano text-[30px] leading-[1.1]">Pedido sin iniciar sesión</h2>
          {codigo ? (
            <Mensaje tipo="info">Registramos tu pedido con el código <strong>{codigo}</strong>. Guardalo: te respondemos al correo que indicaste.</Mensaje>
          ) : (
            <form className="flex flex-col gap-3" onSubmit={enviar}>
              <label className={claseEtiqueta}>Correo de tu cuenta<input className={claseCampo} type="email" autoComplete="email" required value={pedido.email} onChange={(e) => setPedido({ ...pedido, email: e.target.value })} /></label>
              <label className={claseEtiqueta}>¿De qué reserva te arrepentís?
                <textarea className={`${claseCampo} h-28 py-2.5`} required minLength={3} maxLength={1000} value={pedido.detalle} onChange={(e) => setPedido({ ...pedido, detalle: e.target.value })} placeholder="Por ejemplo: el buzo talle 10 que reservé ayer" />
              </label>
              <button className={claseBoton} disabled={enviando}>Enviar el pedido</button>
            </form>
          )}
        </section>
      </div>
    </>
  )
}
