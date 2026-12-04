import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, mensajeDe } from '../api'
import { SelectorLugar, SIN_LUGAR } from '../ubicacion'
import { Cargando, claseBoton, Mensaje, Titulo, useCuentaVinculada } from '../ui'

/** El vendedor vincula su cuenta de Mercado Pago. Mercado Pago lo devuelve acá con ?code y ?state. */
export default function Cobros() {
  const [params] = useSearchParams()
  const navegar = useNavigate()
  const [vinculada, setVinculada] = useCuentaVinculada()
  const [lugar, setLugar] = useState(SIN_LUGAR)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const code = params.get('code')
  const state = params.get('state')
  const yaEnviado = useRef(false) // El código sirve una sola vez

  useEffect(() => {
    if (!code || !state || yaEnviado.current) return
    yaEnviado.current = true
    setEnviando(true)
    api('/api/cobros/autorizacion', 'POST', { code, state })
      .then(() => setVinculada(true))
      .catch((e) => setError(mensajeDe(e)))
      .finally(() => {
        setEnviando(false)
        navegar('/cobros', { replace: true })
      })
  }, [code, state, navegar, setVinculada])

  async function vincular(e: FormEvent) {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      const { url } = await api<{ url: string }>('/api/cobros/vincular', 'POST', { provincia: lugar.provincia, localidad: lugar.ciudad.trim() })
      window.location.href = url
    } catch (err) {
      setError(mensajeDe(err))
      setEnviando(false)
    }
  }

  if (code && enviando) return <Cargando />

  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-3.5">
      <Titulo>Cobros</Titulo>
      {vinculada && (
        <>
          <Mensaje tipo="info">Tu cuenta de Mercado Pago está vinculada. Ya podés cobrar con QR.</Mensaje>
          <Link to="/publicar" className={claseBoton}>Publicar un artículo</Link>
        </>
      )}
      <p className="leading-normal">Es opcional: sin vincularla, cobrás en efectivo. Si la vinculás, en el encuentro el comprador también te puede pagar con un código QR y la plata va directo a tu cuenta de Mercado Pago. CVD no la toca.</p>
      <form className="flex flex-col gap-3" onSubmit={vincular}>
        <p className="text-sm text-suave">Mercado Pago pide una ubicación y puede mostrarla en su mapa. Usamos el centro de tu localidad, nunca tu domicilio.</p>
        <SelectorLugar lugar={lugar} setLugar={setLugar} />
        <Mensaje>{error}</Mensaje>
        <button className={claseBoton} disabled={enviando}>{vinculada ? 'Vincular otra cuenta' : 'Vincular mi cuenta de Mercado Pago'}</button>
      </form>
    </div>
  )
}
