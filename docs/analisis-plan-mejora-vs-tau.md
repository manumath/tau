# Plan de mejora 2026–2030 frente a TAU: qué atiende hoy y qué falta

Fecha del análisis: 3-dic-2026. Fuente del plan: Informe de Autoevaluación de la Carrera de Matemática, **versión 2
(diciembre de 2026)**, capítulo «Plan de mejora» y Apéndice A (15 acciones, **62 actividades**). Fuente de TAU: código,
`docs/guia-de-uso.md`, PLAN.md (§49–§74) e instancia `instancias/cmat`.

## 1. Resumen

| Cobertura de TAU | Actividades | Significado |
|---|---|---|
| **Total** | 12 (19 %) | TAU es el instrumento con que se ejecuta y se mide la actividad. |
| **Parcial alta** | 20 (32 %) | TAU resuelve el registro o el cálculo; falta una pieza menor o la decisión es institucional. |
| **Parcial baja** | 18 (29 %) | TAU solo sirve para guardar evidencia, avisar o difundir. |
| **Sin cobertura** | 12 (19 %) | Es una gestión externa al sistema (resoluciones, elecciones, adquisiciones, infraestructura). |

Lectura: **TAU atiende bien las acciones académicas y de datos (A1, A4, A5, A7, A8, A10 a A12 y A15) y casi nada de las
institucionales (A3, A9, A13, A14).** Esto es sano: un sistema de información no restituye un Consejo ni compra
MathSciNet. Lo importante es que **el plan 2026–2030 ya está cargado en TAU** (15 acciones y 57 actividades, PLAN §72);
con las 62 de la versión 2 falta sumar 5 actividades (ver §5). La mayor ganancia posible no está en más módulos, sino en
**tres cosas**: cerrar brechas de datos que el plan mismo declara (reincorporaciones, administrativos, discapacidad),
convertir actividades «de texto» en actividades medidas por un indicador, y registrar **normativa y sesiones** (resoluciones,
actas), que hoy no tienen lugar en el sistema.

## 2. Análisis por acción

Leyenda: **T** total, **PA** parcial alta, **PB** parcial baja, **N** sin cobertura.

### A1 · Operar el sistema permanente de calidad (P1)
| Act. | Nivel | Qué hace TAU hoy | Qué falta |
|---|---|---|---|
| 1.1 Ampliar y dar permanencia a la Comisión | PB | Rol «Comisión de calidad»; la resolución se guarda como evidencia; cada acción tiene responsable por cuenta. | Registro de integrantes por estamento (titulados, administrativos) y de sesiones/actas. |
| 1.2 Tablero de indicadores e informe anual | **T** | Marco con 65 indicadores, ficha estadística, cortes, página pública de indicadores. | Informe anual automático (hoy se arma el corte, no el informe). |
| 1.3 Repositorio de evidencias | **T** | Módulo Evidencias con adjuntos y criterios; informes de auditoría cabrían como evidencia. | Indicador «% de evidencias del catálogo con archivo» ligado al catálogo del informe. |
| 1.4 Encuesta a administrativos | PA | Motor de encuestas (anónimas, mínimo 5) y plantilla de opinión de académicos. | Falta el público «administrativo» (los públicos son estudiantes, egresados, docentes y empleadores) y el registro de buenas prácticas. |
| 1.5 Encuesta de satisfacción por gestión | **T** | Plantilla «Satisfacción estudiantil»; indicadores D2.3.b y D1.4.b. | Pasar D2.3.b y D1.4.b de `manual` a `auto:` desde las claves de la encuesta. |

### A2 · Ruta institucional de la autoevaluación (P1)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 2.1 Documentar proceso (actas, cronograma, ficha técnica) | PB | Autoevaluación, evidencias; ficha técnica de encuestas (n, tasa de respuesta). | Actas y cronograma del proceso. |
| 2.2 Evaluación interna y recomendaciones | PA | «Evaluaciones externas»: cada recomendación crea una acción. | Que el informe de salida del Comité de Evaluadores se cargue como evaluación y sus recomendaciones se ligue a las 5 actividades nuevas (§5). |
| 2.3 Informe de cumplimiento de las 21 recomendaciones de 2019 | PA | Se puede registrar la acreditación anterior con sus recomendaciones y llevarlas a acciones. | Vista «cumplimiento por recomendación» (51 % en 2023, ≈ 67 % en 2025) y el estado «sin seguimiento». |
| 2.4 Socializar el informe | PB | Comunicados y eventos con convocados, inscripción y certificado. | Convocar a titulados y administrativos (no tienen cuenta) y registrar asistencia por estamento. |
| 2.5 Calendario de próximas autoevaluaciones | PB | Indicador D9.1.a «Autoevaluación vigente». | Programar la siguiente autoevaluación (4 años, art. 15) con aviso. |

### A3 · Cogobierno y base normativa (P1)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 3.1 Elecciones y restitución del HCC | N | Solo guarda la resolución como evidencia. | — (gestión política). |
| 3.2 Difundir misión y medir conocimiento | PA | Encuestas a medida y comunicados. | Plantilla «Conocimiento de la misión y la normativa» con medición antes/después. |
| 3.3 Verificar tablas normativas | PB | Evidencias. | Registro de normativa (resolución, fecha, vigencia, archivo). |
| 3.4 Evaluar desempeño de autoridades y unidades | PB | Plantilla «Opinión de los académicos». | Encuesta de desempeño de autoridades y de funciones de las unidades. |
| 3.5 Protocolo de conflictos de interés | N | — | — (se podría registrar el protocolo y su aceptación; es documento, no función). |

### A4 · Deserción y titulación oportuna (P1) — la acción mejor atendida
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 4.1 Seguimiento anual por cohorte, motivo, reincorporaciones, admisión por vía | PA | Cohortes desde el CSV del SSA, `motivo_retiro` (académico/no académico), `via_ingreso`, deserción y brecha por sexo. | **Reincorporaciones** (no se registran), motivo más fino que 2 categorías, evaluación de la efectividad de la admisión por vía (hay datos, falta el informe). |
| 4.2 Acompañamiento focalizado en 2 años | PA | Tutoría, casos de apoyo, auxiliaturas, calendario. | Registro de atenciones de auxiliares y del Curso de Temporada. |
| 4.3 Publicar tiempo de graduación y titulación oportuna | **T** | D8.1.a y D8.1.b y la página pública. | — |
| 4.4 Vacantes de admisión | **T** | `vacante_admision` y los indicadores D3.1.c y D3.1.d (PLAN §72, etapa 7). | — |
| 4.5 Depurar la serie de rendimiento | **T** | `rendimiento_asignatura` desde el CSV agregado del SSA, con mínimo de 5. | La depuración en sí es de Kardex; TAU solo muestra la inconsistencia. |
| 4.6 Tutoría institucionalizada | **T** | Módulo de tutoría con notas confidenciales; indicador D3.3.a «Cobertura de la tutoría». | — |
| 4.7 Tutoría en el ciclo básico y regularizar el Plan 2002 | PA | Tutoría; planes en proceso de cierre y equivalencias (PLAN §65). | Lista de estudiantes del Plan 2002 con su situación y fecha límite. |

### A5 · Seguimiento de titulados y empleadores (P1)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 5.1 Sistema de información de seguimiento interno | **T** | **TAU mismo es esta actividad**: estudiantes, cohortes, cuerpo académico, egresados con hitos, directorio y mentoría. | Indicador «% de titulados 2022–2026 localizados» (meta 60 %); hoy hay tasa de respuesta, no cobertura de ubicación. |
| 5.2 Consulta a titulados y empleadores | **T** | Plantillas de egresados, logro del perfil y empleadores; registro de empleadores; D2.4, D8.2, D8.3. | — |

### A6 · Perfil de egreso y revisión curricular (P1)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 6.1 Perfil de egreso por competencias | PB | Planes y mallas; D2.1.a (manual); encuesta de logro. | **Perfil, competencias y resultados de aprendizaje como datos**, ligados a asignaturas. Es la brecha curricular central. |
| 6.2 Revisión curricular periódica | PA | Reformas curriculares con ciclo de vida, vigencia, equivalencias, observaciones de la malla (D2.2.b). | Calendario de revisión, jornadas y actas; las erratas de prerrequisitos quedan como observaciones. |
| 6.3 Competencias generales, IA, integridad | PB | La malla puede mostrar qué falta. | Matriz competencia × asignatura. |
| 6.4 Avance de contenidos y calendario académico | PB | Programas analíticos y gestiones. | Informe semestral de avance por asignatura (no existe). |

### A7 · Cuerpo académico (P1)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 7.1 Cifras del cuerpo académico, jornada completa | **T** | Vínculos, carga, JCE, grados, tramos de edad; ficha estadística y listados. | — |
| 7.2 Política y registro de perfeccionamiento | PA | Registro de capacitación y D4.3.a. | La política en sí es institucional. |
| 7.3 Inducción y mentoría de relevo | PB | Indicadores D4.4.a y D4.4.b (edad, retención de doctores). | Programa de inducción y mentoría de docentes nuevos. |
| 7.4 Docentes de tiempo horario en proyectos | PA | D5.1.b y proyectos con participantes. | Desglose por categoría de vínculo. |
| 7.5 Normas docentes y reglamento de evaluación | PB | Evaluación docente anónima; comunicados. | Registro de normativa (ver 3.3). |

### A8 · Integridad y trazabilidad de la investigación (P1)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 8.1 Protocolo de integridad científica | N | — | — (documento). |
| 8.2 Producción verificable y costo por proyecto | **T** | Productos con DOI, OpenAlex, enlace y cuartil; proyectos con monto, moneda y fuente; «Calidad de datos». | — |
| 8.3 Fondos concursables y participación estudiantil | PB | D3.5.a (estudiantes en proyectos), convocatorias de propuestas. | Registro de postulaciones a fondos externos. |
| 8.4 Ventanilla de fondos, banco de proyectos, Asistente de Investigación | PB | Oportunidades (ayudantías) y Temas de grado. | Fondos externos y figura de asistente con registro. |
| 8.5 Seminarios de línea y temas de grado | PA | Banco de temas ligado a líneas; eventos. | Convocatoria anual de temas con ciclo. |
| 8.6 Carga de investigación ligada a productos | PA | Carga por actividad, D4.3.b, líneas de investigación. | Revisión «horas de investigación sin producto» y de las líneas por año. |

### A9 · Planificación propia (P2)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 9.1 Objetivos con indicador, línea base y meta | PA | El marco ya es eso: indicadores con meta, semáforo y criterios. | Poner los objetivos 2026–2030 como objetivos del marco y vincular cada uno a indicadores. |
| 9.2 Lineamientos propios | N | — | — |
| 9.3 Evaluar objetivos en el POA, partida de acreditación | PB | D9.4.a «Cumplimiento de los objetivos». | POA no existe en TAU. |
| 9.4 Plan de Desarrollo de la Carrera | PB | D1.1.a y D1.1.b (manual). | — |

### A10 · Equidad, inclusión y bienestar (P2)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 10.1 Política de equidad de género con metas | PA | D3.1.b (mujeres entre los ingresantes), D3.4.a (brecha de deserción), atributo «equidad». | Equidad en cuerpo académico, proyectos y producción con meta (hoy solo estudiantes). |
| 10.2 Protocolo de inclusión de personas con discapacidad | N | — | Ningún campo ni registro (dato sensible: requiere diseño de privacidad). |
| 10.3 Registro de bienestar de tres estamentos | PB | Orientación y buzón, casos de apoyo, encuesta de bienestar (solo estudiantes). | Académicos y administrativos. |
| 10.4 Serie de uso de servicios del SSUE | PB | D3.3.b (encuesta). | Importación de la serie anual del SSUE. |

### A11 · Vinculación con el medio (P2)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 11.1 Convenios y partida de RP | PA | Convenios con contraparte, vigencia, texto firmado, actividades; D7.4.a. | Partida de Recursos Propios (fuera de TAU). |
| 11.2 Cobertura e impacto de la IS | PA | Impacto social por proyecto con evidencia, indicador D6.4.a. | Cobertura por colegio, tipo de unidad y territorio. |
| 11.3 Lineamientos ambientales | N | — | — |

### A12 · Internacionalización (P2)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 12.1 Convenios de movilidad | PA | Convenios con ámbito y actividades. | Reconocimiento académico de la movilidad. |
| 12.2 Registro de movilidad y redes | PA | `auto:estancias`, `auto:redes`, D7.2.b (manual), Oportunidades de movilidad. | Pasar D7.2.b de `manual` a `auto:`. |

### A13 · Bibliografía, biblioteca e infraestructura (P2) — fuera del alcance de TAU
13.1 (zbMATH, MathSciNet), 13.2 (proyecto de la Biblioteca), 13.3 (seguridad, accesibilidad, uso de biblioteca) y 13.4
(registro de préstamo de equipos): **N**. TAU solo conserva la evidencia. Lo único con sentido es un registro de uso de
la biblioteca y los equipos (13.3 y 13.4), simple y de bajo costo.

### A14 · Gestión de recursos y personal de apoyo (P2)
14.1 (ejecución de Recursos Propios) **N**; 14.2 (personal administrativo) **PB**: el registro de capacitación cubre
académicos, no administrativos; 14.3 (funciones de las unidades) **N**.

### A15 · Información pública y datos personales (P1)
| Act. | Nivel | TAU hoy | Falta |
|---|---|---|---|
| 15.1 Sitio web con estadísticas y normativa | PA | Página pública de indicadores, perfiles públicos, API `/api/v1/*`, ficha. | Normativa, malla y requisitos publicados; el sitio cmat.umsa.bo es aparte. |
| 15.2 Aviso de privacidad | **T** | `privacidad.py`, `/publico/privacidad` y aviso en cada formulario (PLAN §72, etapa 8). | — |
| 15.3 Reclamos y sugerencias trazables; Comité de Ética | PA | Buzón de consultas (solo estudiantes; el anónimo no deja rastro por diseño). | Reclamo **no anónimo con respuesta trazable** y apertura a otros estamentos; el aval ético es externo. |

## 3. Acciones para mejorar TAU

Ordenadas por **beneficio sobre el plan** frente al esfuerzo. Todas respetan las reglas del proyecto (privacidad por
diseño, módulos apagables, instancia sin datos en `app/`, un commit por etapa).

### Prioridad 1 — baratas y de gran efecto (actividades con plazo en 2027)

1. **Objetivos del plan ligados a indicadores, con la línea base de las fichas.** Cargar cada actividad con
   `indicador`, `linea_base` y `meta` numéricos (el CSV ya tiene las columnas) para que su avance se calcule solo.
   Hoy solo se ligan las que el sistema ya mide. Cubre 1.2, 4.3, 4.4, 7.1, 8.2, 9.1, 10.1, 15.1.
   - Convertir de `manual` a `auto:` los indicadores D1.4.b, D2.3.b, D3.3.b y D7.2.b, leyendo las claves de las encuestas
     de satisfacción, bienestar y movilidad. Cubre 1.5 y 12.2.
   - Agregar el indicador **«Titulados localizados»** (meta 60 %) que pide 5.1.
2. **Registro de normativa** (nuevo, pequeño): resolución, número, fecha, vigencia, archivo, referencias en el informe.
   Resuelve 3.3, 7.5, 2.5 y alimenta 15.1. Es lo que más le falta al informe: cita muchas resoluciones sin
   un lugar único donde verificarlas.
3. **Sesiones y actas de la Comisión, del HCC y de la Asamblea** (nuevo, pequeño): fecha, asistentes por estamento,
   acuerdos y archivo. Resuelve 1.1, 2.1, 2.4, 6.2 y el indicador D1.2.a (hoy manual) sin tocar datos personales de más.
4. **Encuestas para administrativos y titulados no registrados.** Agregar el público «administrativos» (con enlace al
   correo, como los estudiantes) y plantillas de misión/normativa (3.2), desempeño de autoridades (3.4) y bienestar de
   los tres estamentos (10.3). Resuelve 1.4, 3.2, 3.4, 10.3 y 14.2.
5. **Informe de cumplimiento de recomendaciones anteriores.** Vista de una evaluación externa con el estado de cada
   recomendación (cumplida, parcial, sin seguimiento) y su acción ligada. Resuelve 2.3 con los datos que el informe ya
   trae (21 recomendaciones, 11 sin seguimiento).
6. **Sumar las 5 actividades nuevas de la versión 2** (4.7, 8.6, 13.4, 14.3, 15.3) y corregir los textos de 2.2 y 4.6
   (ver §5).

### Prioridad 2 — brechas de datos que el plan mismo declara

7. **Reincorporaciones y motivo de deserción más fino** (4.1): estado «reincorporado» con fecha, y un catálogo de motivos
   (económico, laboral, vocacional, salud, traslado, académico). Sin RU nuevo ni notas: solo el campo del estudiante.
8. **Registro de atenciones de apoyo** (4.2, 4.7): atenciones de los auxiliares y del Curso de Temporada, ligadas al
   caso de apoyo, con los mismos controles de privacidad que la tutoría.
9. **Perfil de egreso y competencias como datos** (6.1, 6.3): perfil por plan, competencias, y matriz
   competencia × asignatura con nivel de desarrollo. Alimenta D2.1.a (hoy manual) y la revisión curricular. Es la brecha
   académica más importante del plan.
10. **Informe semestral de avance de contenidos** (6.4): formulario breve del docente por paralelo, sobre los programas
    analíticos ya registrados; resumen para la Comisión Académica.
11. **Cobertura de la interacción social por colegio, tipo de unidad y territorio** (11.2): extender el registro de
    impacto con una tabla de beneficiarios agregados (sin nombres).
12. **Equidad en todo el sistema** (10.1): indicadores de mujeres en cuerpo académico, proyectos dirigidos y producción,
    con meta (35 % de mujeres entre los nuevos al 2030) y la brecha de deserción ya existente.
13. **Docentes a tiempo horario y desglose por vínculo** (7.4): D5.1.b por categoría.

### Prioridad 3 — registros nuevos con diseño de privacidad

14. **Reclamos y sugerencias con respuesta trazable** (15.3): una segunda vía del buzón, **no anónima**, con número de
    caso, responsable y respuesta; abierta a docentes y administrativos. El anónimo se conserva tal cual (regla PLAN §67).
15. **Inclusión de personas con discapacidad** (10.2): campo opcional y voluntario al ingreso, visible solo para quien
    gestiona ajustes razonables y nunca en informes con n < 5. Requiere decisión de la Dirección y su texto en
    `privacidad.py`. Es un dato sensible: no se debe implementar sin esa decisión.
16. **Importación de la serie del SSUE y del uso de servicios** (10.4), por archivo, como el rendimiento del SSA.
17. **Postulaciones a fondos externos y banco de proyectos** (8.3, 8.4): estado de cada postulación y la figura de
    Asistente de Investigación en Oportunidades, con el estudiante registrado.
18. **Registro de uso de la biblioteca y de préstamo de equipos** (13.3, 13.4): formulario mensual de conteo, sin datos
    de personas.

### Mejoras de la propia gestión del plan (transversales)

19. **Informe anual de seguimiento del plan para el HCC y el DEAGEC.** El corte ya congela las cifras; falta un documento
    anual con el avance por acción, las reprogramaciones y la ejecución de la bolsa de Bs 20.000.
20. **Ejecución de la bolsa por fuente (RP y TGN) y por año.** Las actividades ya tienen `presupuesto` y `fuente`;
    sumar un tablero de ejecución contra lo previsto (útil para 14.1 y 9.3).
21. **Compromisos de unidades externas.** El plan declara que DEAGEC, DIPGIS, DTIC, DAF, Bienestar e Infraestructura no
    han comprometido su apoyo. TAU puede registrar la nota enviada y su respuesta por actividad (campo «dependencia»),
    y el semáforo advertir si una actividad depende de una unidad sin compromiso.

## 4. Lo que no conviene que TAU intente

Las 12 actividades sin cobertura son decisiones o gestiones externas: elecciones del Centro de Estudiantes (3.1),
protocolos y lineamientos (3.5, 8.1, 9.2, 11.3), accesibilidad del edificio (13.3), bases bibliográficas (13.1),
proyecto de biblioteca (13.2), ejecución de Recursos Propios (14.1) y funciones de las unidades (14.3). Agregarles
pantallas sería registrar sin que cambie nada. Para ellas basta lo que ya existe: **actividad del plan, responsable,
plazo, semáforo y evidencia adjunta**.

## 5. Diferencias entre la versión 2 del informe y lo cargado en TAU

La instancia `instancias/cmat/calidad/plan-de-mejora.csv` tiene **57 actividades**; la versión 2 del informe, **62**. Faltan:

- **4.7** Instituir la tutoría académica en el ciclo básico y regularizar a los estudiantes del Plan 2002.
- **8.6** Vincular la carga horaria de investigación a productos verificables y revisar las líneas (Res. HCU N.º 531/2022).
- **13.4** Registro de préstamo y uso de equipos portátiles y didácticos.
- **14.3** Formalizar por resolución la organización y las funciones de Kardex, la Biblioteca, la Comisión Académica y el
  Laboratorio de Computación.
- **15.3** Registro de reclamos y sugerencias con respuesta trazable, y aval ético de los estudios con estudiantes.

Además, en el informe (versión 2) cambiaron los textos de **2.2** (ahora es la evaluación interna con dos evaluadores,
Res. HCF N.º 1665/2026, y su informe de salida del 28-oct-2026), de **2.3** (21 recomendaciones de la acreditación CEUB 2019
y sus seguimientos de 2023 y 2025) y de **4.6**; los indicadores y presupuestos de las fichas también se ajustaron
(total Bs 20.000). Conviene **regenerar el CSV desde el DOCX oficial** y recargarlo: la carga no duplica lo ya cargado y
omite las acciones con código existente, así que las actividades nuevas deben cargarse a mano o por una acción
nueva; los textos cambiados se editan antes de aprobar el plan, porque después solo cambian por reprogramación.

## 6. Decisiones que necesito del instituto

- ¿El registro de normativa y de sesiones es de TAU o seguirá en el repositorio de evidencias? (Prioridad 1, puntos 2 y 3).
- ¿Se admite un campo de discapacidad en TAU y con qué reglas de visibilidad? (Punto 15; no se hace sin esa decisión).
- ¿El público «administrativos» recibe cuenta o solo enlace por correo? (Punto 4).
- ¿Quién define y aprueba la matriz de competencias? (Punto 9: la Comisión Académica y el Comité Curricular).
