import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { api, mensajeDe, type PublicacionDetalle, type Transaccion } from '../api'
import { useSesion } from '../sesion'
import { AvisoComision, Cargando, claseBoton, claseTarjeta, detalleDe, Foto, Icono, Mensaje, precioTexto, useInstituciones } from '../ui'

const claseFlecha = 'absolute top-1/2 flex size-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 text-tinta shadow-md'

/** Fotos que se pasan deslizando; con más de una, flechas y puntos indican que hay más. */
function Carrusel({ urls, titulo }: { urls: string[]; titulo: string }) {
  const lista = useRef<HTMLDivElement>(null)
  const [actual, setActual] = useState(0)
  const fotos = urls.length ? urls : [null]
  // Distancia entre una foto y la siguiente (ancho más el espacio entre fotos)
  const paso = (el: HTMLElement) => (el.children[1] as HTMLElement).offsetLeft - (el.children[0] as HTMLElement).offsetLeft
  const irA = (i: number) => lista.current!.scrollTo({ left: i * paso(lista.current!), behavior: 'smooth' })

  return (
    <div className="relative min-w-0">
      <div
        ref={lista}
        onScroll={fotos.length > 1 ? (e) => setActual(Math.round(e.currentTarget.scrollLeft / paso(e.currentTarget))) : undefined}
        className="flex snap-x snap-mandatory gap-2 overflow-x-auto [scrollbar-width:none]"
      >
        {fotos.map((url, i) => (
          <Foto key={url ?? i} url={url} indice={i} alt={`Foto ${i + 1} de ${titulo}`} className="h-72 w-full shrink-0 snap-center rounded-[20px] md:h-[28rem] lg:h-[32rem]" />
        ))}
      </div>
      {fotos.length > 1 && (
        <>
          {actual > 0 && (
            <button type="button" aria-label="Foto anterior" onClick={() => irA(actual - 1)} className={`${claseFlecha} left-2`}>
              <Icono d="M15 18l-6-6 6-6" />
            </button>
          )}
          {actual < fotos.length - 1 && (
            <button type="button" aria-label="Foto siguiente" onClick={() => irA(actual + 1)} className={`${claseFlecha} right-2`}>
              <Icono d="M9 18l6-6-6-6" />
            </button>
          )}
          <div className="absolute bottom-3 left-1/2 flex -translate-x-1/2 gap-1.5 rounded-full bg-black/40 px-2.5 py-1.5" aria-hidden="true">
            {fotos.map((_, i) => <span key={i} className={`size-2 rounded-full ${i === actual ? 'bg-white' : 'bg-white/45'}`} />)}
          </div>
          <span className="sr-only" aria-live="polite">Foto {actual + 1} de {fotos.length}</span>
        </>
      )}
    </div>
  )
}

function reputacion({ ventas_concretadas: ok, ventas_fallidas: mal }: PublicacionDetalle) {
  if (!ok && !mal) return 'todavía no tiene ventas'
  return `${ok} ${ok === 1 ? 'venta concretada' : 'ventas concretadas'} · ${mal} ${mal === 1 ? 'fallida' : 'fallidas'} por el vendedor`
}

export default function Detalle() {
  const { id } = useParams()
  const { usuario } = useSesion()
  const instituciones = useInstituciones()
  const navegar = useNavigate()
  const ubicacion = useLocation()
  const [pub, setPub] = useState<PublicacionDetalle | null>(null)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    api<PublicacionDetalle>(`/api/publicaciones/${id}`).then(setPub).catch((e) => setError(mensajeDe(e)))
  }, [id])

  if (error && !pub) return <Mensaje>{error}</Mensaje>
  if (!pub) return <Cargando />

  async function reservar() {
    if (!usuario) {
      navegar('/ingresar', { state: { desde: ubicacion.pathname, motivo: 'Para reservar un artículo necesitás una cuenta.' } })
      return
    }
    setEnviando(true)
    setError('')
    try {
      const t = await api<Transaccion>('/api/transacciones/', 'POST', { publicacion_id: pub!.id })
      navegar(`/transacciones/${t.id}`)
    } catch (e) {
      setError(mensajeDe(e))
      setEnviando(false)
    }
  }

  const esMia = usuario?.id === pub.vendedor_id

  return (
    <div className="mx-auto grid w-full max-w-xl gap-3.5 md:max-w-6xl md:grid-cols-2 md:items-start md:gap-8">
      <Carrusel urls={pub.imagenes_urls} titulo={pub.titulo} />
      <div className="flex flex-col gap-3.5 md:sticky md:top-24">
        <section className={`${claseTarjeta} flex flex-col gap-2 p-4 lg:p-6`}>
          <h1 className="font-mano text-[40px] leading-[1.05] lg:text-[52px]">{pub.titulo}</h1>
          <div className="text-[13px] text-suave">{detalleDe(pub, instituciones)}</div>
          <div className="font-mano text-[34px] leading-none lg:text-[44px]">{precioTexto(pub.tipo, pub.precio)}</div>
          {pub.descripcion && <p className="leading-relaxed whitespace-pre-line">{pub.descripcion}</p>}
          {pub.tipo === 'venta' && <p className="text-sm"><strong>Vendedor:</strong> {reputacion(pub)}</p>}
        </section>
        {pub.tipo === 'venta' && pub.estado === 'disponible' && !esMia && (
          <AvisoComision precio={pub.precio} comision={(Number(pub.precio) * 0.05).toFixed(2)} />
        )}
        <Mensaje>{error}</Mensaje>
        {pub.estado !== 'disponible'
          ? <Mensaje tipo="info">Este artículo ya no está disponible.</Mensaje>
          : esMia
            ? <Mensaje tipo="info">Esta publicación es tuya.</Mensaje>
            : <button type="button" className={claseBoton} disabled={enviando} onClick={reservar}>{pub.tipo === 'venta' ? 'Reservar' : 'Pedir esta donación'}</button>}
      </div>
    </div>
  )
}
