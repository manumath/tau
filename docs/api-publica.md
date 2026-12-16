# API pública de TAU

TAU entrega por `/api/v1/*` la información que la Carrera y el Instituto publican. La consume la web en Astro (PLAN §76).

- **Solo lectura y sin sesión.** No hay claves ni cuentas. Todo lo que sale aquí es público por decisión de la Dirección.
- **Formato:** JSON en UTF-8. Las claves van sin tildes y los textos, tal como se ven en TAU.
- **Cabeceras:** `Access-Control-Allow-Origin: *` y `Cache-Control: public, max-age=300` (cinco minutos).
- **Errores:** `404` con `{"error": "no encontrado"}` cuando lo pedido no existe o no se publica. Lo mismo ocurre con
  toda una sección si la Administración apaga el módulo del que sale.
- **Campos vacíos:** un dato que TAU no tiene llega como `null` (texto o número) o `[]` (lista). La web debe omitirlo, nunca
  mostrar «null».
- **Direcciones:** los campos `url` dan la dirección completa de otra respuesta, según `TAU_URL` del servidor.
- **Estabilidad:** dentro de `v1` solo se **agregan** campos; nunca se quitan ni cambian de sentido. Un cambio incompatible
  sería `v2`.

## Rutas

| Sección | Rutas | Qué sale |
|---|---|---|
| [Plan de estudios](#plan-de-estudios) | `/planes`, `/planes/{id}`, `/asignaturas/{sigla}` | Planes vigentes y en proceso de cierre |
| [Docentes](#docentes) | `/docentes`, `/docentes/{id}` | Docentes con vínculo vigente con la Carrera |
| [Investigación](#investigación) | `/investigadores`, `/investigadores/{id}`, `/productos` | Quienes activaron su perfil público |
| [Instituto](#instituto) | `/proyectos`, `/lineas`, `/comunicados` (y `/{id}`) | Proyectos institucionales, líneas vigentes, comunicados marcados |
| [Auxiliaturas](#auxiliaturas) | `/auxiliaturas`, `/auxiliaturas/{id}` | Convocatorias publicadas y concluidas |
| [Indicadores de calidad](#indicadores-de-calidad) | `/indicadores` | Los públicos, de los años cerrados |
| [Trabajos de grado](#trabajos-de-grado) | `/trabajos-grado` | Los defendidos |
| [Calendario académico](#calendario-académico) | `/calendario` | Gestiones con sus fechas |
| [Normativa](#normativa) | `/normativa`, `/normativa/{id}/documento` | Lo marcado «Publicar en la web» |
| [Egresados](#egresados) | `/egresados`, `/egresados/testimonios` | Cifras sin nombres; testimonios con permiso y elegidos |
| [Oportunidades](#oportunidades) | `/oportunidades`, `/oportunidades/{id}` | Lo marcado, publicado y abierto |

Todas las rutas empiezan con `/api/v1`. Lo que no es institucional por naturaleza (comunicados, normativa, oportunidades)
sale solo si quien lo registra marcó **«Publicar en la web»**; nada sale por defecto. Los horarios y aulas de las materias
no están: TAU no los registra.

## Cómo la usa Astro

La web pide los datos **al construirse**, no en cada visita, y genera páginas estáticas. Si TAU no responde, la web sigue
funcionando con la última construcción. Para que un cambio en TAU llegue a la web, se reconstruye el sitio (por ejemplo,
cada hora).

```astro
---
// src/pages/plan/[id].astro
const TAU = import.meta.env.TAU_URL;          // p. ej., https://tau.ejemplo.edu.bo

export async function getStaticPaths() {
  const planes = await fetch(`${TAU}/api/v1/planes`).then(r => r.json());
  return planes.map(p => ({ params: { id: String(p.id) } }));
}

const plan = await fetch(`${TAU}/api/v1/planes/${Astro.params.id}`).then(r => r.json());
---
<h1>{plan.programa} · {plan.plan}</h1>
{plan.perfil_de_egreso && <p>{plan.perfil_de_egreso}</p>}
{plan.semestres.map(s => (
  <section>
    <h2>{s.nombre}</h2>
    <ul>{s.asignaturas.map(a => <li>{a.sigla ?? ""} {a.nombre} · {a.horas_semestre ?? a.creditos}</li>)}</ul>
  </section>
))}
```

## Plan de estudios

Salen solo los planes **vigentes** y **en proceso de cierre**. Un plan en elaboración o cerrado responde 404, igual que una
asignatura que no está en ninguno de ellos.

### `GET /api/v1/planes`

Lista de planes, del más reciente al más antiguo. Cada elemento:

| Campo | Significado |
|---|---|
| `id` | Número del plan en TAU |
| `programa`, `nivel`, `nivel_texto` | «Licenciatura en Matemática», `licenciatura`, «Licenciatura» (`maestria`, `doctorado`, `especialidad`, `diplomado`) |
| `titulo` | Título que otorga, si está cargado |
| `plan`, `resolucion` | «Plan 2017», «HCU 041/2017» |
| `vigente_desde`, `ultimo_ingreso` | Año en que rige y año del último ingreso (`null` mientras admite ingresos) |
| `estado`, `estado_texto` | `vigente` o `cierre`; «Vigente» o «En proceso de cierre» |
| `asignaturas` | Cuántas asignaturas tiene |
| `url` | Dirección de su ficha completa |

### `GET /api/v1/planes/{id}`

Los mismos campos de la lista (sin `asignaturas`) y además:

| Campo | Significado |
|---|---|
| `sistema` | `horas` (horas semanales × semanas del semestre) o `creditos` |
| `semanas_por_semestre`, `horas_por_credito`, `duracion_semestres`, `nota_minima` | Datos del documento del plan |
| `perfil_de_egreso` | Texto del perfil de egreso |
| `ciclos` | `[{nombre, desde, hasta}]`: semestres de cada ciclo (básico, intermedio…) |
| `competencias` | `[{codigo, tipo, tipo_texto, enunciado}]`; `tipo` es `general` o `especifica` |
| `menciones` | `[{nombre, descripcion, semestre_eleccion, minimo_asignaturas, minimo, unidad_minimo, asignaturas: [{sigla, nombre, obligatoria}]}]` |
| `semestres` | `[{semestre, nombre, ciclo, asignaturas: [asignatura]}]`, en orden; `nombre` es «Primer semestre», etc. |
| `electivas` | `[{grupo, nombre, asignaturas: [asignatura]}]`: las listas entre las que se elige (`electiva_a` → «Electivas A») |
| `otras_asignaturas` | Las que no tienen semestre ni son de una lista de electivas (de ordinario, vacía) |
| `totales` | Por horas: `{horas_teoria, horas_practica, horas_laboratorio, horas_total}`; por créditos: `{creditos}` |

Cada **asignatura** de `semestres` y `electivas`:

| Campo | Significado |
|---|---|
| `sigla`, `nombre` | «MAT-111», «Álgebra I» |
| `tipo`, `tipo_texto` | `obligatoria`, `trabajo_final`, `electiva`, `electiva_a`, `electiva_b`… y su texto |
| `casilla_electiva` | `true` si es un lugar de la malla donde va «una electiva A» (sin sigla ni `url`) |
| `semestre`, `ciclo` | Dónde está en la malla (`null` en las listas de electivas) |
| `horas_semanales` | `{teoria, practica, laboratorio, total}` |
| `horas_semestre` | Total del semestre (horas semanales × semanas); `null` en un plan por créditos |
| `creditos` | Créditos, en un plan por créditos |
| `requisitos` | Siglas que exige, o «Egresado» |
| `linea_formativa` | «Álgebra», «Análisis»… |
| `competencias` | `[{codigo, nivel}]`; `nivel` es `inicial`, `intermedio` o `logrado` |
| `programa_publicado` | Si tiene programa analítico publicado |
| `url` | Dirección de su ficha (`/api/v1/asignaturas/{sigla}`) |

### `GET /api/v1/asignaturas/{sigla}`

La sigla se acepta en mayúsculas o minúsculas.

| Campo | Significado |
|---|---|
| `sigla`, `nombre`, `departamento`, `linea_formativa` | Datos del catálogo |
| `de_la_carrera` | `false` si la dicta otra unidad (Física, Informática…) |
| `planes` | En qué planes publicados está y cómo: `[{plan: {id, programa, plan, estado, url}, tipo, tipo_texto, semestre, ciclo, horas_semanales, horas_semestre, creditos, requisitos, competencias: [{codigo, nivel, enunciado}]}]` |
| `programa` | El programa analítico publicado más reciente, o `null`: `{gestion, version, publicado_en, objetivos, contenido: [unidades], metodologia, evaluacion, bibliografia: [referencias]}` |
| `gestion` | La gestión en curso, `{codigo, nombre}` (p. ej., «I-2027», «Primer semestre 2027»), o `null` si no hay ninguna en curso |
| `docentes` | Quién la dicta en esa gestión: `[{paralelo, rol, id, nombres, apellidos, grado, url}]`, por paralelo y con el titular primero; `rol` es `titular` o `auxiliar` y `url`, la ficha del docente. Sin historial |

El programa no lleva el nombre de quien lo escribió (decisión del 14-dic-2026). En `docentes` salen solo quienes tienen
vínculo vigente con la Carrera (los mismos de `/api/v1/docentes`): un auxiliar que es estudiante no sale. Una gestión en
planificación no cuenta como en curso: su asignación todavía puede cambiar. No salen los borradores, los apuntes ni los
exámenes pasados.

## Docentes

Salen todos los que tienen **vínculo vigente con la Carrera** (titulares, contratados, interinos e invitados) y la cuenta
activa, por apellido. Sale lo institucional; lo personal (foto, resumen, identificadores, publicaciones) solo si la persona
activó «Perfil público», y entonces está en `perfil_investigador` (decisiones del 15-dic-2026). Nunca salen el correo, la
categoría, la carga horaria, la fecha de nacimiento ni el vínculo. Es parte del módulo de planes de estudio.

### `GET /api/v1/docentes`

`[{id, nombres, apellidos, grado, cargo, perfil_investigador}]`

| Campo | Significado |
|---|---|
| `grado` | El grado académico de mayor nivel («Doctorado», «Maestría»…) o `null` |
| `cargo` | «Docente Investigador» si tiene carga de investigación, si no «Docente» |
| `perfil_investigador` | Dirección de `/api/v1/investigadores/{id}` si publica su perfil; si no, `null` |

### `GET /api/v1/docentes/{id}`

Lo anterior más:

| Campo | Significado |
|---|---|
| `foto` | Dirección de la foto, solo con perfil público; si no, `null` |
| `grados` | `[{nivel, titulo, institucion, pais, anio}]`, del de mayor nivel al menor |
| `gestion` | La gestión que se dicta hoy, `{codigo, nombre}` (p. ej. `I-2027`, «Primer semestre 2027»), o `null` si no hay ninguna en curso o el módulo de oferta está apagado. Una gestión en planificación no sale |
| `materias` | Lo que dicta en esa gestión: `[{sigla, nombre, paralelo, rol}]`, con `rol` `titular` o `auxiliar`. Sin historial |
| `tesis_dirigidas` | Trabajos **defendidos** que dirigió, del más reciente al más antiguo: `[{titulo, tesista, anio, nivel, programa}]`. `nivel` es «Licenciatura» o «Maestría»; `programa`, el que registró el docente (p. ej. «Licenciatura en Matemática») |

Los trabajos salen de los productos «Trabajo de Grado dirigido» y «Tesis de Maestría dirigida» publicados en Investigación
(el docente figura después del tesista); el tipo da el nivel. Los que se tramitan en Servicios llegan ahí porque el sistema
avisa al tutor para que los registre y los actualice (PLAN §76, etapa 3). Un trabajo en curso no sale nunca.

## Investigación

Salen solo los investigadores que activaron «Perfil público».

| Ruta | Contenido |
|---|---|
| `GET /api/v1/investigadores?q=` | `[{id, nombres, apellidos, grado, cargo, unidad, url}]` |
| `GET /api/v1/investigadores/{id}` | Lo anterior más `resumen`, `identificadores`, `areas_msc`, `lineas_investigacion`, `foto` y `productos` |
| `GET /api/v1/productos?anio=` | Productos aceptados o publicados con algún autor de perfil público |

## Instituto

### `GET /api/v1/proyectos?estado=`

Proyectos **institucionales** (de investigación o de interacción social) vigentes y finalizados; nunca los que están en
formulación ni los individuales. `estado` filtra por `vigente` o `finalizado`. Vigentes primero, luego por fecha de inicio.

| Campo | Contenido |
|---|---|
| `id`, `codigo`, `nombre` | Identificador en TAU, código del proyecto (p. ej. «IIMAT-IDH-2025-01») y nombre |
| `clase` | «Investigación» o «Interacción social» |
| `estado` | «Vigente» o «Finalizado» |
| `fecha_inicio`, `fecha_fin` | `AAAA-MM-DD` |
| `lineas_investigacion` | Nombres de sus líneas de investigación |

### `GET /api/v1/proyectos/{id}`

Lo anterior más:

| Campo | Contenido |
|---|---|
| `ambito` | «Nacional» o «Internacional» |
| `descripcion`, `objetivo_general` | Texto |
| `objetivos_especificos` | Lista de textos |
| `fuente_financiamiento` | Quién lo financia (p. ej. «IDH»). **El monto no sale** |
| `contrapartes` | `[{institucion, pais}]` |
| `participantes` | `[{nombres, apellidos, rol, interno, institucion, vigente, perfil_investigador}]`: `interno` es `true` para quien es de la Carrera o del Instituto (entonces `institucion` es `null`); para un colaborador, `institucion` es la suya. Salen docentes, investigadores y colaboradores de otras instituciones, y los **asistentes de investigación designados** (rol «Asistente de investigación»). Un estudiante que figura de otro modo (tesista, colaborador) no sale. `perfil_investigador` es la dirección de `/api/v1/investigadores/{id}` si la persona activó su perfil público; si no, `null` |

### `GET /api/v1/lineas`

Las líneas de investigación **vigentes**, por área y orden: `[{id, nombre, area, descripcion, vigente_desde, n_integrantes}]`.
`area` es el área de investigación que las agrupa (o `null`).

### `GET /api/v1/lineas/{id}`

Lo anterior (salvo `n_integrantes`) más:

| Campo | Contenido |
|---|---|
| `integrantes` | `[{nombres, apellidos, perfil_investigador}]`: los investigadores con la cuenta activa que se adscribieron a la línea en su perfil, por apellido. `perfil_investigador` como en los proyectos |
| `proyectos` | `[{id, codigo, nombre, estado, url}]`: los proyectos institucionales de la línea que publica `/api/v1/proyectos` |

Una línea que ya no rige o que todavía no rige da `404`.

### `GET /api/v1/comunicados?tipo=`

Comunicados, convocatorias y eventos que quien publica marcó **«Publicar en la web»** (ninguno sale por defecto), ya
publicados, del más reciente al más antiguo (los 50 últimos). `tipo` filtra por `comunicado`, `convocatoria` o `evento`.
`GET /api/v1/comunicados/{id}` da uno.

| Campo | Contenido |
|---|---|
| `id`, `tipo`, `titulo`, `texto` | `tipo` es «Comunicado», «Convocatoria» o «Evento»; en `texto` los párrafos van separados por una línea en blanco |
| `publica` | En nombre de quién: «Dirección de Carrera», «Dirección del Instituto», «Coordinación académica» o «Proyecto «…»» |
| `publicado_en` | `AAAA-MM-DD` |
| `cancelado` | `true` si se canceló después de publicarse: la web debe mostrarlo como cancelado |
| `inicio`, `lugar` | Solo en un evento: fecha y hora local (`AAAA-MM-DDTHH:MM`) y lugar o enlace de la reunión |

Nunca salen los convocados, las respuestas, las inscripciones, la asistencia ni el enlace interno del sistema.

## Auxiliaturas

### `GET /api/v1/auxiliaturas`

Convocatorias a auxiliaturas **publicadas** y **concluidas** (nunca un borrador): las en curso primero, luego por gestión.
`[{id, titulo, gestion, modalidad, numero, estado, publicacion, cierre}]`:

| Campo | Contenido |
|---|---|
| `gestion` | «I-2027» o «II-2027» |
| `modalidad` | «Docencia», «Investigación», «Interacción social» o «Beca Tesis (investigación)» |
| `numero` | `1` (primera convocatoria) o `2` (segunda) |
| `estado` | «Recepción abierta» (antes del cierre), «En calificación» o «Concluida» |
| `publicacion`, `cierre` | Fecha de publicación y fecha y hora local del cierre de la recepción |

### `GET /api/v1/auxiliaturas/{id}`

Lo anterior más:

| Campo | Contenido |
|---|---|
| `reglamento` | El reglamento con que se hizo |
| `resolucion`, `resolucion_hcf` | Resoluciones del Consejo de Carrera y del Consejo Facultativo |
| `examen`, `lugar` | Fecha y hora y lugar del examen escrito |
| `recepcion_lugar`, `recepcion_horario` | Dónde y cuándo se reciben los documentos |
| `requisitos` | `[{texto, acredita, opcional}]`; `acredita` es «Documento», «Declaración jurada» o «Lo verifica el sistema» |
| `items` | `[{titulo, plazas, horas, fase}]`: la materia o el proyecto, plazas, horas al mes (20 o 40) y fase en que está |
| `postular` | Dirección de TAU donde el estudiante postula (con su cuenta) |

Nunca salen los postulantes, las calificaciones, la comisión ni los designados.

## Indicadores de calidad

### `GET /api/v1/indicadores`

Lo mismo que muestra la página pública `/publico/indicadores`: los indicadores del marco de calidad de la Carrera que la
Dirección de Carrera marcó como públicos, con sus cifras en los años que ya **cerró** (no cambian después).

| Campo | Contenido |
|---|---|
| `unidad`, `marco` | Nombre de la Carrera y del marco de calidad (`null` si aún no hay nada publicado) |
| `anios` | Años cerrados que se publican, del más antiguo al más reciente |
| `min_base` | Base mínima para publicar una cifra (hoy 5) |
| `dimensiones` | `[{codigo, nombre, indicadores}]` |
| `indicadores` | `[{codigo, nombre, formula, unidad_medida, cifras}]`; `unidad_medida` es p. ej. «%» o «número» |
| `cifras` | `[{anio, valor, n, meta, estado, oculta}]`, una por año de `anios`. `n` es la base (cuántos estudiantes, respuestas…). `estado` es «Cumple la meta», «No cumple la meta», «Sin meta», «Informativo» o «Sin dato». Con `oculta: true` la cifra se calculó sobre menos de `min_base` personas o casos y no se publica (`valor` y `n` son `null`): la web debe decir «n < 5», no «sin dato» |

Nunca sale el detalle de una cifra, su fuente ni sus notas.

## Trabajos de grado

### `GET /api/v1/trabajos-grado?anio=&nivel=`

Repositorio de los trabajos **defendidos**: los productos «Trabajo de Grado dirigido» y «Tesis de Maestría dirigida»
publicados en TAU, del más reciente al más antiguo. `anio` filtra por año de defensa y `nivel` por `licenciatura` o
`maestria`. Un trabajo en curso no sale nunca.

| Campo | Contenido |
|---|---|
| `id`, `titulo`, `anio` | Identificador en TAU, título y año de defensa |
| `nivel`, `programa` | «Licenciatura» o «Maestría», y el programa que registró quien lo dirigió |
| `tesista` | Nombre de quien lo defendió |
| `directores` | `[{nombres, apellidos, perfil_investigador}]`: tutor y cotutores, en el orden registrado |
| `resumen`, `url` | Resumen y enlace al documento (p. ej. en el repositorio de la universidad), si se registraron |

## Calendario académico

### `GET /api/v1/calendario?anio=`

Las gestiones con sus fechas, por fecha de inicio. Por omisión, las del año en curso y del siguiente; `anio` da las de un
año. `[{codigo, nombre, anio, tipo, fecha_inicio, fecha_fin, estado, provisional}]`:

| Campo | Contenido |
|---|---|
| `codigo`, `nombre` | «II-2026» y «Segundo semestre 2026»; el verano dice «Curso de verano 2026 (enero de 2027)» |
| `tipo` | `I`, `INV`, `II` o `VER` |
| `fecha_inicio`, `fecha_fin` | `AAAA-MM-DD` |
| `estado` | «En planificación», «En curso» o «Concluida» |
| `provisional` | `true` mientras la gestión está en planificación: sus fechas pueden cambiar y la web debe decirlo |

## Normativa

### `GET /api/v1/normativa`

Resoluciones, reglamentos y políticas que la Dirección de Carrera o la Comisión de calidad marcó **«Publicar en la web»**
(ninguno sale por defecto): los vigentes primero, luego por fecha. `[{id, tipo, numero, titulo, organo, fecha, estado,
documento}]`:

| Campo | Contenido |
|---|---|
| `tipo` | «Resolución», «Reglamento», «Política» u «Otra» |
| `numero` | P. ej. «443/2025» (o `null`) |
| `organo` | «Consejo Universitario (HCU)», «Consejo Facultativo (HCF)», «Consejo de Carrera (HCC)», «Dirección de Carrera» u «Otro» |
| `fecha` | `AAAA-MM-DD` |
| `estado` | «Vigente» o «Derogada» |
| `documento` | Enlace al documento: el archivo, que se descarga de `GET /api/v1/normativa/{id}/documento`, o el enlace registrado; `null` si no tiene |

Nunca sale la nota interna ni quién lo registró.

## Oportunidades

### `GET /api/v1/oportunidades?tipo=`

Becas, movilidad, pasantías, ayudantías de investigación y empleo que quien publica marcó **«Publicar en la web»**
(ninguna por defecto), mientras estén publicadas y **abiertas** (sin cierre o con el cierre por delante), por fecha de cierre.
`tipo` filtra por `beca`, `movilidad`, `pasantia`, `ayudantia` o `empleo`. `GET /api/v1/oportunidades/{id}` da una.

| Campo | Contenido |
|---|---|
| `tipo`, `titulo`, `descripcion`, `requisitos` | `tipo` es «Beca», «Movilidad», «Pasantía», «Ayudantía de investigación» o «Empleo» |
| `organizacion`, `proyecto` | Quién la ofrece y, en una ayudantía, el proyecto |
| `plazas`, `cierre` | Número (o `null`) y fecha de cierre `AAAA-MM-DD` (o `null`: abierta hasta que se cierre) |
| `para` | «Estudiantes», «Egresados» o «Estudiantes y egresados» |
| `enlace` | Enlace externo con más información (o `null`) |
| `publicada_en` | `AAAA-MM-DD` |
| `postular` | Dirección de TAU donde se postula, con la cuenta |

Nunca sale el contacto ni las postulaciones.

## Egresados

### `GET /api/v1/egresados`

Solo **cifras** de los titulados de la licenciatura del programa propio: nunca el nombre ni otro dato de una persona.

| Campo | Contenido |
|---|---|
| `titulados` | Total de titulados registrados |
| `por_anio` | `[{anio, titulados}]`, del más antiguo al más reciente |
| `anios_hasta_titularse` | Promedio de años desde el ingreso hasta la titulación (o `null`) |
| `modalidades` | `[{modalidad, titulados}]`: «Tesis de grado», «Proyecto de grado», «Trabajo dirigido»… |
| `seguimiento.respondieron` | Egresados que respondieron la encuesta de seguimiento (cuenta su respuesta más reciente) |
| `seguimiento.trabajan`, `en_su_area`, `con_posgrado` | Porcentajes enteros (0 a 100) |
| `seguimiento.satisfaccion`, `utilidad` | Promedio de 1 a 5 («Estoy satisfecho con la formación», «Lo aprendido me sirve») |
| `seguimiento.situacion`, `sector`, `primer_empleo` | `[{respuesta, porcentaje}]`, de la más frecuente a la menos |

Toda cifra del `seguimiento` llega como `null` mientras respondan **menos de 5** egresados a esa pregunta: la web debe
mostrar «Aún no hay datos suficientes», nunca un cero. La ciudad y el país de la encuesta no salen (son texto libre).

### `GET /api/v1/egresados/testimonios`

Testimonios de egresados que **aceptaron aparecer en la web** (un permiso aparte del directorio, que es solo dentro de TAU)
y que la Dirección de Carrera **destacó**. Del más reciente en titularse al más antiguo. `[{id, nombre, titulacion,
ocupacion, institucion, testimonio, foto}]`:

| Campo | Contenido |
|---|---|
| `nombre` | Nombres y apellidos |
| `titulacion` | Año en que se tituló |
| `ocupacion`, `institucion` | A qué se dedica y dónde, como lo escribió en su perfil (`institucion` puede ser `null`) |
| `testimonio` | Su texto, hasta 600 caracteres |
| `foto` | `GET /api/v1/egresados/testimonios/{id}/foto` (JPEG cuadrado de 400 px), o `null` |

Si la persona retira su permiso, desaparece de la respuesta y su foto deja de servirse (404): la web, al reconstruirse, la
quita. Nunca salen el correo, la ciudad ni lo demás del directorio.
