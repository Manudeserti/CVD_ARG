import { Fragment, useEffect, useLayoutEffect, useRef, useState, type KeyboardEvent } from 'react'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { guardarUbicacion, SelectorUbicacion, SIN_UBICACION } from '../ubicacion'
import { claseBoton, Logo, PiePagina, useInstituciones } from '../ui'
import { FormIngresar, FormRegistro } from './Cuenta'

const CLAVE = 'cvd_vio_bienvenida'

export const yaVioBienvenida = () => localStorage.getItem(CLAVE) === 'si'
const marcarVista = () => localStorage.setItem(CLAVE, 'si')

const PASOS = [
  ['Elegí', 'Buscá por colegio, ciudad o talle el uniforme o útil que necesitás.'],
  ['Reservá', 'Pagás solo una comisión chica y ves los datos del vendedor. Las donaciones no se pagan.'],
  ['Encontrate', 'Revisás el artículo y recién ahí se lo pagás al vendedor: en efectivo o, si lo ofrece, con Mercado Pago.'],
]

/** En PC van dentro del cartel azul, para que la otra mitad quede solo con los desplegables. */
function Pasos({ className, claseTexto }: { className: string; claseTexto: string }) {
  return (
    <ol className={className}>
      {PASOS.map(([titulo, texto], i) => (
        <li key={titulo} data-pieza className="flex items-start gap-3">
          <span className={`flex size-9 shrink-0 items-center justify-center rounded-full font-bold text-tinta ${['bg-cielo', 'bg-amarillo', 'bg-menta'][i]}`}>{i + 1}</span>
          <div>
            <div className="font-mano text-[26px] leading-[1.1]">{titulo}</div>
            <p className={`text-sm ${claseTexto}`}>{texto}</p>
          </div>
        </li>
      ))}
    </ol>
  )
}

// La parte de la derecha (abajo en el celular) muestra el buscador o la cuenta. Va en la URL (?cuenta=...)
// para que el botón "atrás" vuelva al buscador en lugar de salir de la página.
type Pestana = 'ingresar' | 'crear'
type Panel = Pestana | null
const PESTANAS: [Pestana, string][] = [['ingresar', 'Ingresar'], ['crear', 'Crear cuenta']]
const ORDEN: Panel[] = [null, 'ingresar', 'crear']

const leerPanel = (q: URLSearchParams): Panel => (q.get('cuenta') === 'crear' ? 'crear' : q.get('cuenta') === 'ingresar' ? 'ingresar' : null)

/** Al cambiar de panel cada pieza sale una tras otra y después entran las del otro; entre pestañas, solo los campos. */
const PIEZAS_PANEL = '[data-pieza], [data-piezas] > *'
const PIEZAS_FORMULARIO = '[data-piezas] > *'
const piezas = (raiz: HTMLElement, selector: string) => [...raiz.querySelectorAll<HTMLElement>(selector)].filter((el) => el.offsetParent !== null)

// Duraciones de las animaciones de index.css
const DURACION = { 'pieza-sale': 160, 'pieza-entra': 240 }

function animar(lista: HTMLElement[], clase: keyof typeof DURACION, separacion: number): Promise<void> {
  if (!lista.length || matchMedia('(prefers-reduced-motion: reduce)').matches) return Promise.resolve()
  const paso = Math.min(separacion, 220 / Math.max(lista.length - 1, 1)) // el escalonado total no pasa de 220 ms
  lista.forEach((el, i) => {
    el.style.animationDelay = `${i * paso}ms`
    el.classList.add(clase)
  })
  // Con un temporizador y no con animationend: si el panel cambia a mitad de camino, el evento puede no llegar
  return new Promise((listo) => setTimeout(listo, (lista.length - 1) * paso + DURACION[clase]))
}

const claseRegistrarse = 'mt-2 flex min-h-13 w-full items-center justify-center rounded-full border border-linea bg-white px-5 font-bold text-tinta'
const claseEnlace = 'flex min-h-11 items-center text-sm underline'

export default function Bienvenida() {
  const instituciones = useInstituciones()
  const [ubicacion, setUbicacion] = useState(SIN_UBICACION)
  const navegar = useNavigate()
  const { state } = useLocation()
  const [consulta, setConsulta] = useSearchParams()
  const pedido = leerPanel(consulta)
  const [mostrado, setMostrado] = useState<Panel>(pedido)
  const contenedor = useRef<HTMLDivElement>(null)
  const entrada = useRef<'panel' | 'formulario' | null>(null)

  // Sale lo que se ve y, recién cuando terminó, se cambia lo que se muestra
  useEffect(() => {
    if (pedido === mostrado) return
    let vigente = true
    const soloFormulario = pedido !== null && mostrado !== null
    document.documentElement.style.setProperty('--dir', ORDEN.indexOf(pedido) > ORDEN.indexOf(mostrado) ? '1' : '-1')
    animar(piezas(contenedor.current!, soloFormulario ? PIEZAS_FORMULARIO : PIEZAS_PANEL), 'pieza-sale', soloFormulario ? 25 : 45).then(() => {
      if (!vigente) return
      entrada.current = soloFormulario ? 'formulario' : 'panel'
      setMostrado(pedido)
    })
    return () => { vigente = false }
  }, [pedido, mostrado])

  // Entra lo nuevo antes de que se pinte, para que no aparezca de golpe
  useLayoutEffect(() => {
    const tipo = entrada.current
    if (!tipo) return
    entrada.current = null
    const raiz = contenedor.current!
    if (tipo === 'panel') scrollTo({ top: 0, behavior: 'smooth' })
    raiz.querySelector<HTMLElement>('form input, select')?.focus({ preventScroll: true })
    const entran = piezas(raiz, tipo === 'formulario' ? PIEZAS_FORMULARIO : PIEZAS_PANEL)
    animar(entran, 'pieza-entra', tipo === 'formulario' ? 35 : 55).then(() =>
      entran.forEach((el) => { el.classList.remove('pieza-entra'); el.style.animationDelay = '' }))
  }, [mostrado])

  function irAlCatalogo() {
    marcarVista()
    guardarUbicacion(ubicacion)
    navegar('/', { replace: true })
  }

  const abrirCuenta = (p: Pestana) => setConsulta({ cuenta: p }, { state: { desdeInicio: true } })
  const cambiarPestana = (p: Pestana) => setConsulta({ cuenta: p }, { replace: true, state })
  // Si llegó desde el buscador, "volver" es ir atrás; si entró directo a la cuenta, se reemplaza
  const volverAlInicio = () => (state?.desdeInicio ? navegar(-1) : setConsulta({}, { replace: true }))

  function moverPestana(e: KeyboardEvent) {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return
    const otra = mostrado === 'ingresar' ? 'crear' : 'ingresar'
    cambiarPestana(otra)
    document.getElementById(`pestana-${otra}`)?.focus()
  }

  return (
    <div className="flex min-h-dvh flex-col lg:grid lg:grid-cols-2">
      <header className="flex flex-col gap-2.5 rounded-b-[36px] bg-tinta px-5 pt-5 pb-6 text-white md:px-10 md:py-10 lg:justify-center lg:gap-6 lg:rounded-none lg:px-16 xl:px-24">
        <Logo className="h-11 w-fit lg:h-16" />
        <h1 className="font-mano text-[62px] leading-[0.98] md:text-[88px] lg:text-[112px] xl:text-[136px]">
          <span className="block text-naranja">Comprá.</span>
          <span className="block text-amarillo">Vendé.</span>
          <span className="block text-menta">Doná.</span>
        </h1>
        <p className="text-sm text-[#c9d2e0] italic md:text-base lg:text-lg">Lo que a tu hijo ya no le queda, a otro le queda justo.</p>
        <Pasos className="mt-4 hidden flex-col gap-4 lg:flex" claseTexto="text-[#c9d2e0]" />
      </header>

      <main className="mx-auto flex w-full max-w-md flex-col px-4 pt-5 pb-6 md:max-w-2xl md:px-6 md:pt-10 lg:max-w-lg lg:justify-center lg:py-12">
        <div ref={contenedor} className="flex flex-col gap-5 md:gap-8">
          {/* Con key cada panel se arma de cero: no reutiliza nodos que quedaron con la clase de salida */}
          {mostrado === null ? (
            <Fragment key="buscar">
              <Pasos className="flex flex-col gap-2.5 md:grid md:grid-cols-3 md:gap-5 lg:hidden" claseTexto="text-suave" />

              <section className="flex flex-col gap-3 lg:gap-4">
                <h2 data-pieza className="resaltado self-start px-2 font-mano text-[32px] leading-[1.1] lg:text-[48px]">¿Dónde buscás?</h2>
                <div data-piezas className="grid gap-3 md:grid-cols-3 lg:grid-cols-1 lg:gap-4">
                  <SelectorUbicacion instituciones={instituciones} valor={ubicacion} cambiar={setUbicacion} />
                </div>
              </section>

              <div className="flex flex-col items-center gap-1">
                <button type="button" data-pieza className={claseBoton} onClick={irAlCatalogo}>Ver artículos</button>
                <button type="button" data-pieza className={claseRegistrarse} onClick={() => abrirCuenta('crear')}>Registrarse</button>
                <button type="button" data-pieza className={`${claseEnlace} mt-2`} onClick={() => abrirCuenta('ingresar')}>Ya tengo cuenta</button>
              </div>
            </Fragment>
          ) : (
            <Fragment key="cuenta">
              <section className="flex flex-col gap-3 lg:gap-4">
                <h2 data-pieza className="resaltado self-start px-2 font-mano text-[32px] leading-[1.1] lg:text-[48px]">Tu cuenta</h2>
                <p data-pieza className="text-sm text-suave">Con tu cuenta reservás lo que necesitás y publicás lo que ya no usás.</p>
                <div data-pieza role="tablist" aria-label="Cuenta" onKeyDown={moverPestana} className="flex gap-1 rounded-full border border-linea bg-white p-1">
                  {PESTANAS.map(([p, nombre]) => (
                    <button
                      key={p}
                      type="button"
                      role="tab"
                      id={`pestana-${p}`}
                      aria-selected={mostrado === p}
                      aria-controls="formulario-cuenta"
                      tabIndex={mostrado === p ? 0 : -1}
                      onClick={() => cambiarPestana(p)}
                      className={`min-h-11 flex-1 rounded-full font-semibold transition-colors ${mostrado === p ? 'bg-tinta text-white' : 'text-tinta'}`}
                    >
                      {nombre}
                    </button>
                  ))}
                </div>
                <div role="tabpanel" id="formulario-cuenta" aria-labelledby={`pestana-${mostrado}`}>
                  {mostrado === 'ingresar' ? <FormIngresar alTerminar={irAlCatalogo} /> : <FormRegistro alTerminar={irAlCatalogo} />}
                </div>
              </section>

              <div className="flex flex-col items-center gap-1">
                <button type="button" data-pieza className={claseEnlace} onClick={volverAlInicio}>← Volver al inicio</button>
              </div>
            </Fragment>
          )}
        </div>
        <PiePagina className="mt-8" />
      </main>
    </div>
  )
}
