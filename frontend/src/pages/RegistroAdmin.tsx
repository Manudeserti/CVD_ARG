import { useEffect, useState } from 'react'
import { api, mensajeDe, type AccionAdmin } from '../api'
import { Cargando, claseTarjeta, Mensaje, Titulo } from '../ui'

const cuando = (iso: string) => new Date(iso).toLocaleString('es-AR', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false })

export default function RegistroAdmin() {
  const [items, setItems] = useState<AccionAdmin[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api<AccionAdmin[]>('/api/admin/registro').then(setItems).catch((e) => setError(mensajeDe(e)))
  }, [])

  return (
    <>
      <Titulo>Registro</Titulo>
      <Mensaje>{error}</Mensaje>
      {items === null && !error && <Cargando />}
      {items?.length === 0 && <p className="py-8 text-center text-suave">Todavía no hay acciones registradas.</p>}
      <ol className="flex flex-col gap-2">
        {items?.map((a) => (
          <li key={a.id} className={`${claseTarjeta} flex flex-col gap-0.5 p-4`}>
            <p className="font-semibold">{a.accion}</p>
            <p className="leading-normal">{a.detalle}</p>
            <p className="text-sm text-suave"><time dateTime={a.fecha}>{cuando(a.fecha)}</time> · {a.autor}</p>
          </li>
        ))}
      </ol>
    </>
  )
}
