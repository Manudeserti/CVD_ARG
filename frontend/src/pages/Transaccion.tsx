import { QRCodeSVG } from 'qrcode.react'
import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { api, MOTIVOS_RECLAMO, mensajeDe, type Contacto, type EstadoPago, type MotivoReclamo, type QrDeCobro, type Transaccion as Operacion } from '../api'
import { useSesion } from '../sesion'
import { AvisoComision, Cargando, claseBoton, claseCampo, claseEtiqueta, claseSecundario, claseTarjeta, Mensaje, Panel, precioTexto, TarjetaArticulo, Titulo } from '../ui'

const REINTENTOS_PAGO = 10
const ESPERA_PAGO_MS = 3000
const ESPERA_CIERRE_MS = 5000
const claseTexto = 'min-h-24 rounded-2xl border border-linea bg-white px-3.5 py-3 text-[15px]'

const fecha = (iso: string) => new Date(iso).toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long' })
const hora = (iso: string) => new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit', hour12: false })

function Pasos({ op }: { op: Operacion }) {
  const pasos = op.tipo === 'donacion' ? ['Reservado', 'Entregado'] : ['Reservado', 'Comisión pagada', 'Entregado']
  const actual = op.estado_pago === 'concretado' ? pasos.length - 1 : op.estado_pago === 'confirmado' ? 1 : 0
  return (
    <ol aria-label="Estado de la operación" className="grid gap-1.5" style={{ gridTemplateColumns: `repeat(${pasos.length}, minmax(0, 1fr))` }}>
      {pasos.map((paso, i) => (
        <li key={paso} aria-current={i === actual ? 'step' : undefined} className={`flex flex-col gap-1.5 text-[13px] ${i === actual ? 'font-bold' : i > actual ? 'text-suave' : ''}`}>
          <div className={`h-2 rounded ${i <= actual ? 'bg-naranja' : 'bg-linea'}`} />
          {paso}
        </li>
      ))}
    </ol>
  )
}

function textoCierre(op: Operacion, esComprador: boolean): string | null {
  const textos: Partial<Record<EstadoPago, string>> = {
    concretado: op.tipo === 'venta' ? '¡Pago recibido! La venta quedó cerrada.' : '¡Entrega confirmada! La operación quedó cerrada.',
    cancelado: op.reclamo ? 'El reclamo se resolvió: la comisión no se devuelve.' : 'La operación se canceló.',
    reembolsado: 'La operación se canceló y la comisión se devolvió al comprador.',
    vencido: 'Venció el plazo para encontrarse. La comisión no se devuelve.',
    no_vino: esComprador ? 'El vendedor avisó que no fuiste al encuentro. La comisión no se devuelve.' : 'Avisaste que el comprador no fue. El artículo volvió al catálogo.',
  }
  return textos[op.estado_pago] ?? null
}

/** Cobra el precio con un QR de Mercado Pago de la cuenta del vendedor. Solo lo ve el vendedor. */
function Cobro({ op, alCobrar }: { op: Operacion; alCobrar: () => void }) {
  const [qr, setQr] = useState<QrDeCobro | null>(null)
  const [vencido, setVencido] = useState(false)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    if (!qr?.vence_el) return
    const reloj = setTimeout(() => setVencido(true), new Date(qr.vence_el).getTime() - Date.now())
    return () => clearTimeout(reloj)
  }, [qr])

  async function generar() {
    setEnviando(true)
    setError('')
    try {
      const nuevo = await api<QrDeCobro>(`/api/transacciones/${op.id}/qr`, 'POST')
      setVencido(false)
      setQr(nuevo)
      if (nuevo.pagado) alCobrar()
    } catch (e) {
      setError(mensajeDe(e))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <section className={`${claseTarjeta} flex flex-col items-center gap-3 p-4`}>
      <h2 className="font-mano text-[32px] leading-[1.1]">Cobrá en el encuentro</h2>
      {qr?.qr && !vencido ? (
        <>
          <QRCodeSVG value={qr.qr} size={230} title="Código QR para cobrar" />
          <p className="text-center font-semibold">{precioTexto(op.tipo, op.monto)}</p>
          <p className="text-center text-sm text-suave italic">Mostráselo al comprador cuando haya revisado el artículo. Vale hasta las {hora(qr.vence_el!)}.</p>
          <p role="status" className="text-center text-sm">Cuando pague, esta pantalla te avisa.</p>
        </>
      ) : (
        <>
          <p className="text-center leading-normal">{vencido ? 'El código venció. Podés generar otro.' : 'Cuando estén juntos, generá el código. El comprador lo escanea y la plata va directo a tu cuenta de Mercado Pago.'}</p>
          <button type="button" className={claseBoton} disabled={enviando} onClick={generar}>{vencido ? 'Generar otro código' : 'Generar código de cobro'}</button>
        </>
      )}
      <Mensaje>{error}</Mensaje>
    </section>
  )
}

export default function Transaccion() {
  const { id } = useParams()
  const { usuario } = useSesion()
  const [volvioDePagar] = useSearchParams()
  const [op, setOp] = useState<Operacion | null>(null)
  const [contacto, setContacto] = useState<Contacto | null>(null)
  const [cargada, setCargada] = useState(false)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [reclamando, setReclamando] = useState(false)
  const [motivo, setMotivo] = useState<MotivoReclamo>('vendedor_no_fue')
  const [texto, setTexto] = useState('')

  const cargar = useCallback(async () => {
    const todas = await api<Operacion[]>('/api/transacciones/mis-transacciones')
    setOp(todas.find((t) => t.id === id) ?? null)
    setCargada(true)
  }, [id])

  useEffect(() => {
    cargar().catch((e) => {
      setError(mensajeDe(e))
      setCargada(true)
    })
  }, [cargar])

  const estado = op?.estado_pago
  const esVenta = op?.tipo === 'venta'
  const esComprador = op?.comprador_id === usuario?.id
  // Donación: el encuentro se habilita al reservar. Venta: recién con la comisión pagada.
  const enEncuentro = op !== null && ((esVenta && estado === 'confirmado') || (op.tipo === 'donacion' && estado === 'pendiente'))
  const hayContacto = enEncuentro || estado === 'concretado' || estado === 'en_reclamo'

  useEffect(() => {
    if (!hayContacto) return
    api<Contacto>(`/api/transacciones/${id}/contacto`).then(setContacto).catch(() => setContacto(null))
  }, [hayContacto, id])

  // El aviso de Mercado Pago puede llegar unos segundos después de que el comprador vuelve
  const pagoEnCamino = volvioDePagar.get('status') === 'approved' && estado === 'pendiente'
  useEffect(() => {
    if (!pagoEnCamino) return
    let intentos = 0
    const reloj = setInterval(() => {
      if (++intentos > REINTENTOS_PAGO) clearInterval(reloj)
      else cargar().catch(() => undefined)
    }, ESPERA_PAGO_MS)
    return () => clearInterval(reloj)
  }, [pagoEnCamino, cargar])

  // Nadie avisa a la pantalla cuando se paga el QR o se escanea la entrega: consultamos mientras dura el encuentro
  useEffect(() => {
    if (!enEncuentro) return
    const reloj = setInterval(() => cargar().catch(() => undefined), ESPERA_CIERRE_MS)
    return () => clearInterval(reloj)
  }, [enEncuentro, cargar])

  if (!cargada) return <Cargando />
  if (!op) return <><Titulo>Operaciones</Titulo><Mensaje>{error || 'No encontramos esa operación.'}</Mensaje></>

  async function pagar() {
    setEnviando(true)
    setError('')
    try {
      const { url_pago } = await api<{ url_pago: string }>(`/api/transacciones/${id}/pago`, 'POST')
      window.location.href = url_pago
    } catch (e) {
      setError(mensajeDe(e))
      setEnviando(false)
    }
  }

  async function hacer(ruta: string, cuerpo?: unknown) {
    setEnviando(true)
    setError('')
    try {
      await api(`/api/transacciones/${id}/${ruta}`, 'POST', cuerpo)
      setTexto('')
      await cargar()
    } catch (e) {
      setError(mensajeDe(e))
    } finally {
      setEnviando(false)
      setReclamando(false)
    }
  }

  function cancelar() {
    const aviso = !esVenta || estado === 'pendiente'
      ? '¿Cancelar la operación?'
      : esComprador ? '¿Cancelar la operación? Perdés la comisión que pagaste.' : '¿Cancelar la operación? Al comprador se le devuelve la comisión.'
    if (window.confirm(aviso)) hacer('cancelar')
  }

  function enviarReclamo(e: FormEvent) {
    e.preventDefault()
    hacer('reclamo', { motivo, detalle: texto.trim() })
  }

  const cierre = textoCierre(op, esComprador)
  const { reclamo } = op

  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-3.5 md:max-w-2xl">
      <Titulo>Operaciones</Titulo>
      <TarjetaArticulo titulo={op.titulo ?? 'Artículo'} detalle={esComprador ? 'Estás comprando' : 'Estás vendiendo'} precio={precioTexto(op.tipo, op.monto)} foto={op.imagen} indice={0} />
      {(estado === 'pendiente' || estado === 'confirmado' || estado === 'concretado') && <Pasos op={op} />}
      {!reclamando && <Mensaje>{error}</Mensaje>}
      {cierre && <Mensaje tipo="info">{cierre}</Mensaje>}
      {pagoEnCamino && <Mensaje tipo="info">Estamos confirmando tu pago, puede tardar unos segundos.</Mensaje>}

      {esVenta && estado === 'pendiente' && !pagoEnCamino && (
        <section className={`${claseTarjeta} flex flex-col gap-2.5 p-4`}>
          <h2 className="font-mano text-[32px] leading-[1.1]">Falta pagar la comisión</h2>
          {esComprador ? (
            <>
              <p className="leading-normal">Tenés 24 horas. Si no, el artículo vuelve al catálogo.</p>
              <AvisoComision precio={op.monto} comision={op.comision_plataforma} />
              <button type="button" className={claseBoton} disabled={enviando} onClick={pagar}>Pagar {precioTexto('venta', op.comision_plataforma)} con Mercado Pago</button>
            </>
          ) : <p className="leading-normal">El comprador tiene 24 horas para pagar la comisión. Cuando lo haga te mostramos sus datos.</p>}
        </section>
      )}

      {esVenta && estado === 'confirmado' && (
        <section className={`${claseTarjeta} flex flex-col gap-2.5 p-4`}>
          <p className="leading-normal">Tienen hasta el <strong>{fecha(op.vence_el)}</strong> para encontrarse. Después, la reserva vence y la comisión no se devuelve.</p>
          {!op.extendida && <button type="button" className={claseSecundario} disabled={enviando} onClick={() => hacer('extender')}>Pedir 7 días más</button>}
        </section>
      )}

      {esVenta && estado === 'confirmado' && !esComprador && <Cobro op={op} alCobrar={() => cargar().catch(() => undefined)} />}
      {esVenta && estado === 'confirmado' && esComprador && (
        <section className={`${claseTarjeta} flex flex-col gap-1.5 p-4`}>
          <h2 className="font-mano text-[32px] leading-[1.1]">En el encuentro</h2>
          <p className="leading-normal">Revisá el artículo <strong>antes de pagar</strong>. Si está bien, escaneá el código del vendedor y pagale {precioTexto(op.tipo, op.monto)}.</p>
          <p className="text-sm text-suave italic">Si no es lo publicado, no pagues y reclamá la comisión acá abajo.</p>
        </section>
      )}

      {op.tipo === 'donacion' && enEncuentro && esComprador && op.qr_token && (
        <section className={`${claseTarjeta} flex flex-col items-center gap-3 p-4`}>
          <h2 className="font-mano text-[32px] leading-[1.1]">Tu código de entrega</h2>
          <QRCodeSVG value={op.qr_token} size={210} fgColor="#17233B" title="Código QR de entrega" />
          <p className="text-center text-sm text-suave italic">Mostráselo a quien te lo entrega solo cuando tengas el artículo en la mano. Al escanearlo ya no se puede cancelar.</p>
        </section>
      )}
      {op.tipo === 'donacion' && enEncuentro && !esComprador && <Link to="/escanear" className={claseBoton}>Escanear el código</Link>}

      {reclamo && (
        <section className={`${claseTarjeta} flex flex-col gap-2 p-4`}>
          <h2 className="font-mano text-[32px] leading-[1.1]">Reclamo</h2>
          <p className="font-semibold">{MOTIVOS_RECLAMO[reclamo.motivo]}</p>
          <p className="leading-normal whitespace-pre-line">{reclamo.detalle}</p>
          {reclamo.respuesta && <p className="leading-normal whitespace-pre-line"><strong>Respuesta del vendedor:</strong> {reclamo.respuesta}</p>}
          {estado === 'en_reclamo' && reclamo.respondido && <p className="text-sm text-suave italic">El administrador va a decidir si se devuelve la comisión.</p>}
          {estado === 'en_reclamo' && !reclamo.respondido && esComprador && <p className="text-sm text-suave italic">El vendedor tiene 48 horas para responder. Si lo niega o no responde, decide el administrador.</p>}
          {estado === 'en_reclamo' && !reclamo.respondido && !esComprador && (
            <>
              <p className="text-sm text-suave italic">Tenés 48 horas para responder. Si no, decide el administrador.</p>
              <button type="button" className={claseSecundario} disabled={enviando} onClick={() => window.confirm('¿Confirmás el reclamo? La comisión se le devuelve al comprador.') && hacer('reclamo/responder', { confirma: true })}>Es cierto, devolver la comisión</button>
              <form className="flex flex-col gap-2" onSubmit={(e) => { e.preventDefault(); hacer('reclamo/responder', { confirma: false, respuesta: texto.trim() }) }}>
                <label className={claseEtiqueta}>Si no es cierto, contá qué pasó<textarea className={claseTexto} required minLength={10} maxLength={1000} value={texto} onChange={(e) => setTexto(e.target.value)} /></label>
                <button className={claseSecundario} disabled={enviando}>No es cierto</button>
              </form>
            </>
          )}
        </section>
      )}

      {contacto && (
        <section className={`${claseTarjeta} flex flex-col gap-0.5 p-4`}>
          <h2 className="mb-1 font-mano text-[28px] leading-[1.1]">Coordiná con {esComprador ? 'el vendedor' : 'el comprador'}</h2>
          <div className="font-semibold">{contacto.nombre} {contacto.apellido}</div>
          {contacto.telefono && <a className="flex min-h-11 items-center underline" href={`tel:${contacto.telefono}`}>{contacto.telefono}</a>}
          <a className="flex min-h-11 items-center underline" href={`mailto:${contacto.email}`}>{contacto.email}</a>
        </section>
      )}

      {op.puede_reclamar && <button type="button" className={claseSecundario} disabled={enviando} onClick={() => { setError(''); setReclamando(true) }}>Reclamar la comisión</button>}
      {esVenta && estado === 'confirmado' && !esComprador && (
        <button type="button" className={claseSecundario} disabled={enviando} onClick={() => window.confirm('¿El comprador no fue al encuentro? El artículo vuelve al catálogo y la comisión no se le devuelve.') && hacer('no-vino')}>El comprador no vino</button>
      )}
      {(estado === 'pendiente' || estado === 'confirmado') && !pagoEnCamino && (
        <button type="button" className={claseSecundario} disabled={enviando} onClick={cancelar}>
          {estado === 'pendiente' ? 'Cancelar la reserva' : esComprador ? 'Cancelar (perdés la comisión)' : 'Cancelar y devolver la comisión'}
        </button>
      )}

      <Panel abierto={reclamando} cerrar={() => setReclamando(false)} titulo="Reclamar la comisión" textoCerrar="Volver">
        <form className="flex flex-col gap-3" onSubmit={enviarReclamo}>
          <p className="text-sm leading-normal">Es solo para cuando falló el vendedor, y se puede hacer una sola vez. La operación se cierra.</p>
          <label className={claseEtiqueta}>
            Qué pasó
            <select className={claseCampo} value={motivo} onChange={(e) => setMotivo(e.target.value as MotivoReclamo)}>
              {Object.entries(MOTIVOS_RECLAMO).map(([valor, nombre]) => <option key={valor} value={valor}>{nombre}</option>)}
            </select>
          </label>
          <label className={claseEtiqueta}>Contanos los detalles<textarea className={claseTexto} required minLength={10} maxLength={1000} value={texto} onChange={(e) => setTexto(e.target.value)} /></label>
          <button className={claseBoton} disabled={enviando}>Enviar reclamo</button>
        </form>
      </Panel>
    </div>
  )
}
