"""Qué datos personales guarda el sistema, para qué, quién los ve y cuánto se conservan (PLAN §72, etapa 8; acción A15.2).

Una sola tabla, `TRATAMIENTOS`, alimenta la página pública `/publico/privacidad` y el aviso breve (`layout.aviso_privacidad`) que va
sobre el botón de enviar de cada formulario que pide datos personales: así el aviso y la página no se contradicen. Si cambia
una regla de privacidad (CLAUDE.md, PLAN §49, §50, §58, §67 a §69), cambie aquí el texto en el mismo commit.

`FORMULARIOS` lista los formularios que deben llevar el aviso; `tests/test_privacidad.py` lo exige.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Tratamiento:
    titulo: str
    datos: str
    finalidad: str
    quien_ve: str
    conservacion: str
    aviso: str          # una frase para el formulario: lo esencial de lo anterior


TRATAMIENTOS: dict[str, Tratamiento] = {
    "estudiantes": Tratamiento(
        "Seguimiento de estudiantes",
        "Registro universitario, nombres, correo, sexo, edad al ingresar, cohorte, estado y fechas de egreso y titulación, "
        "que llegan del sistema de Seguimiento Académico, y la actividad que usted declara (ayudantías, olimpiadas, becas, "
        "movilidad y otras) con su evidencia. No se guardan sus materias, sus notas, su fecha de nacimiento ni su carnet.",
        "El seguimiento interno de la Carrera y, sin nombres, las cifras de la evaluación de la calidad.",
        "Usted. La Dirección de Carrera, la Coordinación académica y Gestión de datos ven sus datos individuales; la Comisión "
        "de calidad ve cifras.",
        "Mientras la Carrera hace el seguimiento de su cohorte. Su actividad declarada la corrige o la elimina usted cuando "
        "quiera.",
        "Sus datos se usan para el seguimiento interno de la Carrera y, sin su nombre, en las cifras de calidad; los ven la "
        "Dirección de Carrera, la Coordinación académica y Gestión de datos."),
    "encuestas": Tratamiento(
        "Encuestas",
        "Sus respuestas. En una encuesta anónima no se guarda quién respondió ni la hora; en las demás, la respuesta queda "
        "con su nombre.",
        "Conocer la opinión de estudiantes, egresados, académicos y empleadores para mejorar la Carrera.",
        "La Dirección de Carrera y la Coordinación académica ven los resultados. De una encuesta anónima solo se muestran "
        "resultados con 5 respuestas o más, y las respuestas abiertas nunca se devuelven a quienes respondieron. Del "
        "seguimiento de egresados, la web de la Carrera publica solo porcentajes y promedios con 5 respuestas o más, sin "
        "nombres ni respuestas abiertas.",
        "El enlace personal se borra al responder o al cerrarse la encuesta; las respuestas se conservan con la encuesta.",
        "Sus respuestas las ven la Dirección de Carrera y la Coordinación académica; si la encuesta es anónima, no se guarda "
        "quién respondió y solo se muestran resultados con 5 respuestas o más."),
    "evaluacion_docente": Tratamiento(
        "Evaluación docente",
        "Sus respuestas sobre cada docente y asignatura, sin su nombre ni la hora. El sistema solo anota que usted ya "
        "participó, sin enlazarlo con la respuesta.",
        "Que cada docente y la Dirección conozcan la opinión de los estudiantes para mejorar la enseñanza.",
        "El docente y la Dirección de Carrera ven resultados solo con 5 respuestas o más; toda consulta de resultados "
        "ajenos queda registrada.",
        "Las respuestas se conservan con la evaluación de cada gestión.",
        "Es anónima: su respuesta no se enlaza con su nombre ni guarda la hora, y los resultados solo se muestran con 5 "
        "respuestas o más."),
    "capacitacion": Tratamiento(
        "Capacitación del personal académico",
        "De cada capacitación que usted registra: nombre, institución, área, horas y fechas, con su nombre, y el certificado "
        "si lo adjunta.",
        "Las cifras de capacitación de la evaluación de la calidad y su currículum dentro del sistema.",
        "Usted; la Dirección de Carrera y Gestión de datos, que la revisan; quienes ven el marco de calidad ven las aprobadas. "
        "El certificado queda en el repositorio de evidencias, que ven las direcciones, la Coordinación académica y la "
        "Comisión de calidad.",
        "Mientras se conserve el historial académico de la Carrera. Usted puede corregirla o quitarla mientras no esté aprobada.",
        "La Dirección de Carrera y Gestión de datos revisan lo que registra; una vez aprobada, la ven quienes ven el marco "
        "de calidad."),
    "buzon": Tratamiento(
        "Buzón de consultas, reclamos y sugerencias",
        "El tipo, el asunto y el mensaje, con su nombre. Si lo envía como anónimo, no se guarda su cuenta ni la hora, solo "
        "el día.",
        "Atender su consulta, reclamo o sugerencia.",
        "La Dirección de Carrera y la Coordinación académica.",
        "Se conserva con su respuesta.",
        "Su mensaje lo leen la Dirección de Carrera y la Coordinación académica; si lo envía como anónimo, no se guarda su "
        "cuenta ni la hora."),
    "reclamos": Tratamiento(
        "Reclamos y sugerencias del personal",
        "El tipo, el asunto y el mensaje, con su nombre y la fecha, y el historial del caso (asignación, notas y respuesta).",
        "Atender su reclamo o sugerencia y dejar constancia de cómo se resolvió.",
        "La Dirección de Carrera y la Coordinación académica. Las notas internas del caso solo las ven quienes lo atienden.",
        "Se conserva con su respuesta y su historial.",
        "Su mensaje y su nombre los leen la Dirección de Carrera y la Coordinación académica; este envío no es anónimo. "
        "Usted ve la respuesta y el historial, sin las notas internas."),
    "apoyo": Tratamiento(
        "Apoyo estudiantil y tutoría",
        "Las señales de apoyo se calculan al momento y no se guardan. Un caso de apoyo guarda el motivo y su seguimiento; "
        "las notas de las reuniones de tutoría guardan lo que escribe su tutor; las atenciones de un caso guardan la fecha, quién "
        "atendió y un resumen.",
        "Acompañarle a tiempo durante la carrera.",
        "Las señales, solo usted. Los casos, la Dirección de Carrera. Las notas de tutoría y el resumen de cada atención, su "
        "tutor y la Dirección de Carrera (cada consulta queda registrada); nunca van a informes ni a exportaciones. De las "
        "atenciones, usted ve la fecha, el tipo y quién atendió.",
        "Un caso vence a los seis meses si no se renueva.",
        "Las señales solo las ve usted; las notas de tutoría, su tutor y la Dirección de Carrera."),
    "auxiliaturas": Tratamiento(
        "Concursos de auxiliatura",
        "Su postulación, los documentos que adjunta y las calificaciones de la comisión y del tribunal.",
        "El concurso de méritos y examen que establece el reglamento de auxiliares académicos.",
        "La Dirección de Carrera, la Coordinación académica y los miembros de la comisión y del tribunal de esa "
        "convocatoria.",
        "Se conservan con la convocatoria, como respaldo del concurso.",
        "Su postulación y sus documentos los ven la Dirección de Carrera, la Coordinación académica y la comisión y el "
        "tribunal de la convocatoria."),
    "oportunidades": Tratamiento(
        "Becas, movilidad, pasantías y empleo",
        "Su postulación y el mensaje que escriba.",
        "Seleccionar a quienes postulan a la oportunidad.",
        "La Dirección de Carrera y la Coordinación académica. Si le seleccionan como asistente de investigación de un proyecto "
        "institucional, su nombre sale en la web junto al proyecto (ver «Proyectos institucionales y líneas de investigación en la web»).",
        "Se conservan con la convocatoria; puede retirar su postulación mientras está en curso.",
        "Su postulación y su mensaje los ven la Dirección de Carrera y la Coordinación académica; si le seleccionan como "
        "asistente de investigación, su nombre sale en la web del proyecto."),
    "directorio": Tratamiento(
        "Directorio de egresados",
        "Ocupación, institución, ciudad y país, áreas de trabajo y lo que puede ofrecer a los estudiantes.",
        "Que los estudiantes encuentren egresados que les orienten.",
        "Solo dentro del sistema: estudiantes y personal de la Carrera, y solo si usted marca «Quiero figurar». Su correo se "
        "comparte únicamente con quien usted acepte ayudar.",
        "Mientras figure en el directorio; al desmarcar «Quiero figurar», deja de verse.",
        "Figurar es opcional: su perfil lo ven solo estudiantes y personal dentro del sistema, y su correo solo quien usted "
        "acepte ayudar."),
    "egresados_web": Tratamiento(
        "Testimonios de egresados en la web",
        "Su nombre, el año en que se tituló, a qué se dedica y dónde (de su perfil de egresado), el testimonio que usted "
        "escribe y, si la sube, su foto.",
        "Mostrar a postulantes y al público qué hacen los egresados de la Carrera.",
        "Cualquier persona, en la página web pública de la Carrera, solo si usted lo acepta y la Dirección de Carrera elige "
        "su testimonio. Antes de eso, la Dirección de Carrera y la Coordinación académica lo ven para elegir. Nunca salen su "
        "correo, su ciudad ni lo demás del directorio.",
        "Mientras mantenga su permiso. Al retirarlo deja de salir en la web y se borra la foto.",
        "Es opcional y aparte del directorio: si lo acepta y la Dirección lo elige, su nombre, ocupación, testimonio y foto "
        "salen en la página web pública; puede retirarlo cuando quiera."),
    "empleadores": Tratamiento(
        "Empleadores",
        "Organización, sector y nombres, correo y cargo de la persona de contacto.",
        "Invitar a los empleadores a las encuestas de seguimiento de egresados.",
        "La Dirección de Carrera, la Coordinación académica, Gestión de datos y la Comisión de calidad.",
        "Mientras el empleador esté activo; se puede desactivar.",
        "Los datos del contacto se usan solo para invitarle a las encuestas de empleadores; regístrelos con su acuerdo."),
    "administrativos": Tratamiento(
        "Personal administrativo",
        "Nombres, apellidos, correo y cargo de los funcionarios de la Carrera.",
        "Invitar al personal administrativo a las encuestas de la Carrera por enlace a su correo, sin cuenta.",
        "La Dirección de Carrera y Gestión de datos.",
        "Mientras la persona esté activa; se puede desactivar.",
        "Sus datos se usan solo para invitarle a las encuestas; las respuestas anónimas no se ligan a usted."),
    "perfil": Tratamiento(
        "Perfil de docentes e investigadores",
        "Nombres, grados, categoría, producción, proyectos, identificadores (ORCID y otros), fecha de nacimiento y sexo.",
        "La gestión académica y científica de la Carrera y su difusión.",
        "El personal de la Carrera, dentro del sistema. Fuera de él, si tiene vínculo vigente con la Carrera, su nombre, "
        "cargo y grados salen en la web de la Carrera (ver «Docentes y trabajos de grado en la web»), y su nombre y rol en los "
        "proyectos institucionales (ver «Proyectos institucionales y líneas de investigación en la web»); lo demás, solo si "
        "usted activa «Perfil público»: producción y proyectos (también en los datos abiertos). La fecha de nacimiento y el "
        "sexo los ven solo usted y la "
        "Administración del sistema; los informes usan tramos de edad y cifras agregadas.",
        "Mientras la persona tenga relación con la Carrera, y después como registro histórico de su producción.",
        "Su perfil lo ve el personal de la Carrera y, si usted lo publica, cualquier persona; la fecha de nacimiento y el sexo solo "
        "los ven usted y la Administración del sistema."),
    "web": Tratamiento(
        "Docentes y trabajos de grado en la web",
        "De cada docente con vínculo vigente con la Carrera: nombres, cargo, grados académicos, las materias que dicta en la "
        "gestión en curso y las tesis y proyectos de grado defendidos que dirigió. De cada uno de esos trabajos (también en "
        "el repositorio de trabajos de grado de la web): título, año, nivel, programa, nombre de quien lo defendió y de "
        "quienes lo dirigieron, y el resumen y el enlace al documento si quien lo dirigió los registró.",
        "Informar a estudiantes, postulantes y público sobre el cuerpo docente y los trabajos de grado de la Carrera.",
        "Cualquier persona, en la web de la Carrera y del Instituto y en los datos abiertos. Nunca salen el correo, la "
        "categoría ni la carga del docente, la fecha de nacimiento ni un trabajo que no se haya defendido.",
        "Los datos del docente, mientras tenga vínculo vigente; sus materias, solo durante la gestión en curso; los trabajos "
        "defendidos, como registro histórico.",
        "Si usted es docente de la Carrera, su nombre, cargo, grados y materias salen en la web; si defendió un trabajo de "
        "grado, su nombre y el título salen junto a quien lo dirigió."),
    "proyectos_web": Tratamiento(
        "Proyectos institucionales y líneas de investigación en la web",
        "De cada proyecto institucional vigente o finalizado: código, nombre, descripción, objetivos, fechas, líneas, "
        "instituciones contraparte y fuente de financiamiento; de quienes participan (docentes, investigadores, colaboradores "
        "de otras instituciones y asistentes de investigación designados): nombres, rol e institución. De las líneas de "
        "investigación vigentes: los nombres de los investigadores que se adscribieron a ellas en su perfil.",
        "Dar a conocer la investigación y la interacción social del Instituto y de la Carrera.",
        "Cualquier persona, en la web de la Carrera y del Instituto. Nunca salen el monto, el correo ni la carga horaria, ni "
        "los estudiantes que no fueron designados asistentes de investigación.",
        "Mientras el proyecto esté vigente y después como registro histórico.",
        "Si participa en un proyecto institucional, su nombre, rol e institución salen en la web; si es estudiante, solo "
        "cuando le designan asistente de investigación. Si se adscribe a una línea de investigación, su nombre sale en ella."),
}

# Formularios que piden datos personales: (módulo de rutas, clave de TRATAMIENTOS). La prueba exige que el módulo llame a
# `aviso_privacidad("<clave>")`.
FORMULARIOS = (
    ("app.estudiantil.rutas.estudiante", "estudiantes"),        # consentimiento del estudiante
    ("app.estudiantil.rutas.responder", "encuestas"),           # /encuesta/<enlace>
    ("app.estudiantil.rutas.evaluacion", "evaluacion_docente"),
    ("app.estudiantil.rutas.orientacion", "buzon"),
    ("app.servicios.rutas.reclamos", "reclamos"),
    ("app.servicios.rutas.auxiliaturas", "auxiliaturas"),       # postulación
    ("app.servicios.rutas.oportunidades", "oportunidades"),     # postulación
    ("app.egresados.rutas.directorio", "directorio"),           # perfil de egresado
    ("app.egresados.rutas.directorio", "egresados_web"),        # testimonio para la web
    ("app.egresados.rutas.empleadores", "empleadores"),
    ("app.calidad.rutas.administrativos", "administrativos"),
    ("app.calidad.rutas.capacitacion", "capacitacion"),
    ("app.investigacion.rutas.perfil", "perfil"),
)

CONTACTO = ("Para ver, corregir o pedir que se eliminen sus datos, diríjase a la Dirección de Carrera. Las dudas sobre el "
            "sistema las atiende la Administración del sistema.")
