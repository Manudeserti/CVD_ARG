import { useCallback, useEffect, useState } from 'react'
import { api, MOTIVOS_RECLAMO, mensajeDe, type ReclamoPendiente } from '../api'
import { Cargando, claseCampo, claseSecundario, claseTarjeta, Mensaje, precioTexto, Titulo } from '../ui'

interface PedidoArrepentimiento { id: string; codigo: string; email: string; detalle: string; fecha: string }

export default function Reclamos() {
  const [items, setItems] = useState<ReclamoPendiente[] | null>(null)
  const [error, setError] = useState('')

  const [pedidos, setPedidos] = useState<PedidoArrepentimiento[]>([])
  const [respuestas, setRespuestas] = useState<Record<string, string>>({})

  const cargar = useCallback(() => {
    api<ReclamoPendiente[]>('/api/reclamos/').then(setItems).catch((e) => setError(mensajeDe(e)))
    api<PedidoArrepentimiento[]>('/api/arrepentimientos/').then(setPedidos).catch((e) => setError(mensajeDe(e)))
  }, [])

  async function atender(p: PedidoArrepentimiento) {
    setError('')
    try {
      await api(`/api/arrepentimientos/${p.id}/atender`, 'POST', { respuesta: respuestas[p.id] ?? '' })
      cargar()
    } catch (e) {
      setError(mensajeDe(e))
    }
  }

  useEffect(cargar, [cargar])

  async function resolver(r: ReclamoPendiente, devolver: boolean) {
    if (!window.confirm(devolver ? '¿Devolver la comisión al comprador?' : '¿Rechazar el reclamo? La comisión no se devuelve.')) return
    setError('')
    try {
      await api(`/api/reclamos/${r.id}/resolver`, 'POST', { devolver })
      cargar()
    } catch (e) {
      setError(mensajeDe(e))
    }
  }

  return (
    <>
      <Titulo>Reclamos</Titulo>
      <Mensaje>{error}</Mensaje>
      {items === null && !error && <Cargando />}
      {items?.length === 0 && <p className="py-8 text-center text-suave">No hay reclamos para resolver.</p>}
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {items?.map((r) => (
          <article key={r.id} className={`${claseTarjeta} flex flex-col gap-2 p-4`}>
            <h2 className="font-mano text-[28px] leading-[1.1]">{r.titulo}</h2>
            <p className="text-sm text-suave">Comisión: {precioTexto('venta', r.comision_plataforma)}</p>
            <p className="font-semibold">{MOTIVOS_RECLAMO[r.motivo]}</p>
            <p className="leading-normal whitespace-pre-line"><strong>{r.comprador}</strong> (comprador): {r.detalle}</p>
            {r.foto && <a href={r.foto} target="_blank" rel="noreferrer"><img src={r.foto} alt="Foto del reclamo" className="max-h-60 w-full rounded-2xl object-cover" /></a>}
            <p className="leading-normal whitespace-pre-line"><strong>{r.vendedor}</strong> (vendedor): {r.respuesta}</p>
            <p className="text-sm"><strong>Antecedentes:</strong> {r.reclamos_previos === 0 ? 'primer reclamo del comprador' : `el comprador ya reclamó ${r.reclamos_previos} ${r.reclamos_previos === 1 ? 'vez' : 'veces'}`} · ventas fallidas del vendedor: {r.fallidas}</p>
            <p className="text-sm text-suave">
              <a className="underline" href={`mailto:${r.comprador_email}`}>{r.comprador_email}</a> · <a className="underline" href={`mailto:${r.vendedor_email}`}>{r.vendedor_email}</a>
            </p>
            <div className="mt-auto flex flex-wrap gap-2">
              <button type="button" className={`${claseSecundario} bg-menta! text-sm`} onClick={() => resolver(r, true)}>Devolver la comisión</button>
              <button type="button" className={`${claseSecundario} text-sm`} onClick={() => resolver(r, false)}>Rechazar el reclamo</button>
            </div>
          </article>
        ))}
      </div>

      {pedidos.length > 0 && (
        <>
          <h2 className="resaltado mt-4 w-fit px-2 font-mano text-[32px] leading-[1.1]">Pedidos de arrepentimiento</h2>
          <p className="max-w-2xl text-sm leading-normal text-suave">Llegan por el botón de arrepentimiento, sin sesión. Si la comisión está pagada y el comprador no vio el contacto, se devuelve sola a las 24 horas. Respondé por correo y anotá acá qué se respondió.</p>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {pedidos.map((p) => (
              <article key={p.id} className={`${claseTarjeta} flex flex-col gap-2 p-4`}>
                <p className="font-semibold">{p.codigo} · {new Date(p.fecha).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' })}</p>
                <a className="text-sm underline" href={`mailto:${p.email}?subject=Pedido ${p.codigo}`}>{p.email}</a>
                <p className="leading-normal whitespace-pre-line">{p.detalle}</p>
                <input className={claseCampo} aria-label={`Respuesta al pedido ${p.codigo}`} placeholder="Qué se respondió" value={respuestas[p.id] ?? ''} onChange={(e) => setRespuestas({ ...respuestas, [p.id]: e.target.value })} />
                <button type="button" className={`${claseSecundario} text-sm`} onClick={() => atender(p)}>Marcar atendido</button>
              </article>
            ))}
          </div>
        </>
      )}
    </>
  )
}
