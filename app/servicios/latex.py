"""Documentos LaTeX del perfil de proyecto de grado (PLAN §58): la nota de presentación al Director de Carrera y el
perfil con la plantilla de la Carrera (clase `perfil-grado`). Se entregan en un ZIP con la clase, para compilarlos con
pdfLaTeX o seguir en Overleaf.

Los datos de la persona (nombres, tutor, RU) se escapan. El título y las secciones van tal cual: el estudiante escribe en
LaTeX (fórmulas entre $…$). Una bibliografía con entradas BibTeX (@article{…}) va a `referencias.bib`; si no, cada línea
es un \\bibitem.
"""
import io
import re
import zipfile
from datetime import date

from app.comun import config, marca
from app.servicios import grado

_ESPECIALES = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
               "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre")

# La portada y los encabezados llevan la marca de la instancia: sus colores y, si los trae, sus logos (viajan en el ZIP).
_CLASE = r"""\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{@CLASE@}[2026/12/28 Trabajo de grado]
@CARGA@
\RequirePackage[utf8]{inputenc}
\RequirePackage[T1]{fontenc}
\RequirePackage[spanish,es-noindentfirst,es-tabla]{babel}
\RequirePackage{lmodern}
\RequirePackage{amsmath,amssymb,amsthm}
\RequirePackage[margin=2.5cm,headheight=30pt]{geometry}
\RequirePackage{enumitem,graphicx,xcolor,titlesec,fancyhdr,tikz}
\definecolor{principal}{HTML}{@PRINCIPAL@}
\definecolor{acento}{HTML}{@ACENTO@}
\IfFileExists{montserrat.sty}{\RequirePackage{montserrat}\newcommand{\titulos}{\fontfamily{Montserrat-LF}\selectfont}}%
  {\newcommand{\titulos}{\sffamily}}
\RequirePackage[colorlinks,allcolors=principal]{hyperref}
\newcommand{\@universidad}{}\newcommand{\universidad}[1]{\renewcommand{\@universidad}{#1}}
\newcommand{\@facultad}{}\newcommand{\facultad}[1]{\renewcommand{\@facultad}{#1}}
\newcommand{\@carrera}{}\newcommand{\carrera}[1]{\renewcommand{\@carrera}{#1}}
\newcommand{\@modalidad}{}\newcommand{\modalidad}[1]{\renewcommand{\@modalidad}{#1}}
\newcommand{\@postulante}{}\newcommand{\@ru}{}
\newcommand{\postulante}[2]{\renewcommand{\@postulante}{#1}\renewcommand{\@ru}{#2}}
\newcommand{\@tutor}{}\newcommand{\tutor}[1]{\renewcommand{\@tutor}{#1}}
\newcommand{\@rotulo}{Perfil de \@modalidad}
\newcommand{\logo}[2]{\IfFileExists{#2}{\includegraphics[height=#1]{#2}}{}}
\titleformat{\section}{\titulos\Large\bfseries\color{principal}}{\textcolor{acento}{\thesection}}{0.8em}{}
  [\vspace{2pt}{\color{acento}\titlerule[0.8pt]}]
\titleformat{\subsection}{\titulos\large\bfseries\color{principal}}{\textcolor{acento}{\thesubsection}}{0.8em}{}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\logo{22pt}{logo-carrera.png}}
\fancyhead[R]{\titulos\footnotesize\color{principal}\@rotulo}
\fancyfoot[C]{\titulos\footnotesize\color{principal}\thepage}
\renewcommand{\headrule}{\color{principal}\hrule height 0.8pt}
\renewcommand{\maketitle}{%
  \thispagestyle{empty}%
  \begin{tikzpicture}[remember picture,overlay]
    \fill[principal] (current page.north west) rectangle ([yshift=-9mm]current page.north east);
    \fill[acento] ([yshift=-9mm]current page.north west) rectangle ([yshift=-11mm]current page.north east);
    \fill[principal] (current page.south west) rectangle ([yshift=14mm]current page.south east);
    \fill[acento] ([yshift=14mm]current page.south west) rectangle ([yshift=16mm]current page.south east);
  \end{tikzpicture}%
  \begin{center}
    \IfFileExists{logo-universidad.png}{\logo{3.6cm}{logo-universidad.png}\\[5mm]}{}
    {\titulos\large\bfseries\color{principal}\MakeUppercase{\@universidad}}\\[2pt]
    {\titulos\color{principal}\@facultad}\\[8mm]
    \IfFileExists{logo-carrera.png}{\logo{2.2cm}{logo-carrera.png}}{{\titulos\Large\color{principal}\@carrera}}\\
    \vfill
    {\titulos\bfseries\color{acento}\MakeUppercase{\@rotulo}}\\[6mm]
    {\titulos\LARGE\bfseries\color{principal}\@title\par}
    \vspace{5mm}{\color{acento}\rule{3cm}{1.5pt}}\\
    \vfill
    \begin{tabular}{@{}r@{\hspace{1em}}l@{}}
      \titulos\bfseries\color{principal}Postulante & \@postulante\\[4pt]
      \titulos\bfseries\color{principal}R.\,U. & \@ru\\[4pt]
      \titulos\bfseries\color{principal}Tutor & \@tutor\\
    \end{tabular}\\[12mm]
    \@date
  \end{center}
  \clearpage}
"""


# Lo que el documento final agrega a la misma portada: capítulos y entornos para teoremas.
_FINAL = r"""
\renewcommand{\@rotulo}{\@modalidad}
\titleformat{\chapter}[display]{\titulos\bfseries\color{principal}}
  {\large\color{acento}\MakeUppercase{\chaptertitlename}\ \thechapter}{6pt}{\Huge}
  [\vspace{6pt}{\color{acento}\titlerule[1.5pt]}]
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\titulos\footnotesize\color{principal}\thepage}\renewcommand{\headrule}{}}
\theoremstyle{plain}
\newtheorem{teorema}{Teorema}[chapter]
\newtheorem{proposicion}[teorema]{Proposición}
\newtheorem{lema}[teorema]{Lema}
\newtheorem{corolario}[teorema]{Corolario}
\theoremstyle{definition}
\newtheorem{definicion}[teorema]{Definición}
\newtheorem{ejemplo}[teorema]{Ejemplo}
\theoremstyle{remark}
\newtheorem{observacion}[teorema]{Observación}
"""


def clase(final: bool = False) -> str:
    nombre, carga = (("documento-grado", r"\LoadClass[12pt,a4paper,oneside]{report}") if final
                     else ("perfil-grado", r"\LoadClass[11pt,a4paper]{article}"))
    return (_CLASE.replace("@CLASE@", nombre).replace("@CARGA@", carga)
            .replace("@PRINCIPAL@", marca.PRINCIPAL.lstrip("#").upper())
            .replace("@ACENTO@", marca.ACENTO.lstrip("#").upper())) + (_FINAL if final else "")


def logos() -> dict[str, bytes]:
    """Los logos de la portada: el de la carrera (el de la instancia o el genérico) y, si la instancia lo trae,
    el de la universidad (`marca/universidad.png`)."""
    propia = config.INSTANCIA / "marca"
    carrera = next((f for f in (propia / "logotipo.png", config.RAIZ / "static/img/marca/logotipo.png") if f.exists()), None)
    archivos = {"logo-carrera.png": carrera, "logo-universidad.png": propia / "universidad.png"}
    return {nombre: f.read_bytes() for nombre, f in archivos.items() if f and f.exists()}


def escapar(texto: str | None) -> str:
    return "".join(_ESPECIALES.get(c, c) for c in (texto or ""))


def _fecha(d: date | None = None) -> str:
    d = d or date.today()
    return f"La Paz, {d.day} de {MESES[d.month - 1]} de {d.year}"


def _lista(texto: str, entorno: str = "itemize") -> str:
    lineas = [x.strip(" -•\t") for x in (texto or "").splitlines() if x.strip()]
    if not lineas:
        return ""
    return f"\\begin{{{entorno}}}\n" + "\n".join(f"  \\item {x}" for x in lineas) + f"\n\\end{{{entorno}}}\n"


def es_bibtex(texto: str) -> bool:
    return bool(re.search(r"^\s*@\w+\s*\{", texto or "", re.M))


def _bibliografia(texto: str) -> str:
    if es_bibtex(texto):
        return "\\nocite{*}\n\\bibliographystyle{plain}\n\\bibliography{referencias}\n"
    lineas = [x.strip() for x in (texto or "").splitlines() if x.strip()]
    if not lineas:
        return ""
    items = "\n".join(f"\\bibitem{{r{i}}} {x}" for i, x in enumerate(lineas, 1))
    return f"\\begin{{thebibliography}}{{{len(lineas)}}}\n{items}\n\\end{{thebibliography}}\n"


def _tutor(t: dict) -> str:
    return escapar(f"{t['tutor_nombres']} {t['tutor_apellidos']}") if t.get("tutor_id") else "(por definir)"


def _portada(t: dict, clase_: str) -> list[str]:
    return [
        f"\\documentclass{{{clase_}}}",
        f"\\universidad{{{escapar(config.UNIVERSIDAD)}}}",
        f"\\facultad{{{escapar(config.FACULTAD)}}}",
        f"\\carrera{{{escapar(config.NOMBRE_CARRERA)}}}",
        f"\\modalidad{{{escapar(grado.nombre_trabajo(t))}}}",
        f"\\title{{{t['titulo']}}}",
        f"\\postulante{{{escapar(t['nombres'] + ' ' + t['apellidos'])}}}{{{escapar(t.get('ru') or '')}}}",
        f"\\tutor{{{_tutor(t)}}}",
        f"\\date{{{_fecha()}}}",
        ""]


def perfil_tex(t: dict) -> str:
    s = t["secciones"]
    partes = [*_portada(t, "perfil-grado"), "\\begin{document}", "\\maketitle", ""]
    for k in grado.seleccion(t):
        texto = s.get(k) or ""
        if k == "objetivo_general":
            partes += ["\\section{Objetivos}", "\\subsection{Objetivo general}", texto, ""]
        elif k == "objetivos_especificos":
            partes += ["\\subsection{Objetivos específicos}", _lista(texto, "enumerate")]
        elif k == "calendario":
            partes += ["\\section{Calendario}", _lista(texto)]
        elif k == "bibliografia":
            partes += [_bibliografia(texto)]
        else:
            partes += [f"\\section{{{grado.SECCIONES[k][0]}}}", texto, ""]
    partes += ["\\end{document}", ""]
    return "\n".join(partes)


def nota_tex(t: dict) -> str:
    color = marca.PRINCIPAL.lstrip("#").upper()
    nombre = escapar(f"{t['nombres']} {t['apellidos']}")
    del_que, que = (("del perfil", "el perfil") if t["tipo"] == "perfil" else ("del documento final", "el documento final"))
    return "\n".join([
        "\\documentclass[11pt,a4paper]{letter}",
        "\\usepackage[utf8]{inputenc}", "\\usepackage[T1]{fontenc}", "\\usepackage[spanish]{babel}",
        "\\usepackage[margin=2.5cm]{geometry}",
        "\\usepackage{xcolor}", f"\\definecolor{{principal}}{{HTML}}{{{color}}}",
        "\\IfFileExists{ebgaramond.sty}{\\usepackage{ebgaramond}}{}", "\\pagestyle{empty}",
        f"\\signature{{{nombre}\\\\ R.\\,U. {escapar(t.get('ru') or '')}}}",
        f"\\date{{{_fecha()}}}",
        "\\begin{document}",
        f"\\begin{{letter}}{{Señor(a)\\\\ Director(a) de la {escapar(config.NOMBRE_CARRERA)}\\\\ "
        f"{escapar(config.FACULTAD)}\\\\ {escapar(config.UNIVERSIDAD)}\\\\ Presente}}",
        "\\opening{\\textbf{\\color{principal}Ref.: Presentación " + del_que + " de " + escapar(grado.nombre_trabajo(t)) + "}}",
        f"De mi mayor consideración:\n\nMediante la presente, me permito presentar a su autoridad {que} de "
        f"{escapar(grado.nombre_trabajo(t))} titulado «{t['titulo']}», bajo la tutoría de {_tutor(t)}, "
        "para su consideración y la designación del tribunal correspondiente.",
        "\\closing{Atentamente,}",
        "\\end{letter}", "\\end{document}", ""])


PENDIENTE = "% Escriba aquí."


def capitulos(perfil: dict) -> dict[str, str]:
    """Los capítulos del documento final, que parten de lo que el estudiante escribió en su perfil aprobado."""
    s = perfil.get("secciones") or {}
    intro = ["\\chapter{Introducción}", s.get("introduccion") or PENDIENTE, ""]
    for k in grado.seleccion(perfil) if perfil else []:
        texto = s.get(k) or ""
        if k in ("introduccion", "marco_teorico", "resultados", "resultados_esperados", "calendario", "bibliografia") or not texto.strip():
            continue
        if k == "objetivo_general":
            intro += ["\\section{Objetivo general}", texto, ""]
        elif k == "objetivos_especificos":
            intro += ["\\section{Objetivos específicos}", _lista(texto, "enumerate")]
        else:
            intro += [f"\\section{{{grado.SECCIONES[k][0]}}}", texto, ""]
    return {
        "1-introduccion": "\n".join(intro),
        "2-preliminares": "\n".join([
            "\\chapter{Preliminares}", "% Definiciones, notación y resultados conocidos en los que se apoya el trabajo.",
            s.get("marco_teorico") or PENDIENTE, ""]),
        "3-desarrollo": "\n".join(["\\chapter{Desarrollo del tema}", PENDIENTE, ""]),
        "4-resultados": "\n".join([
            "\\chapter{Resultados principales}", PENDIENTE, "",
            "% Entornos disponibles: definicion, teorema, proposicion, lema, corolario, ejemplo, observacion y proof.",
            "% \\begin{teorema}", "%   Enunciado.", "% \\end{teorema}", "% \\begin{proof}", "%   Demostración.", "% \\end{proof}", ""]),
        "5-conclusiones": "\n".join(["\\chapter{Conclusiones y trabajo futuro}", PENDIENTE, ""]),
    }


APENDICE = "\n".join(["\\chapter{Material complementario}", PENDIENTE, ""])


def documento_tex(t: dict, bibliografia: str = "") -> str:
    partes = [*_portada(t, "documento-grado"), "\\begin{document}", "\\maketitle", "\\pagenumbering{roman}", ""]
    for titulo in ("Dedicatoria", "Agradecimientos", "Resumen"):
        partes += [f"\\chapter*{{{titulo}}}", PENDIENTE, ""]
    partes += ["\\tableofcontents", "\\clearpage", "\\pagenumbering{arabic}", ""]
    partes += [f"\\input{{capitulos/{n}}}" for n in capitulos({})]
    partes += ["\\appendix", "\\input{capitulos/apendice}", "", _bibliografia(bibliografia), "\\end{document}", ""]
    return "\n".join(partes)


def zip_trabajo(t: dict) -> bytes:
    """El ZIP que corresponde al trámite: el del perfil o la plantilla del documento final."""
    return zip_final(t) if t["tipo"] == "final" else zip_perfil(t)


def zip_final(t: dict) -> bytes:
    perfil = grado.obtener(t["perfil_id"]) if t.get("perfil_id") else None
    bibliografia = ((perfil or {}).get("secciones") or {}).get("bibliografia") or ""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("documento.tex", documento_tex(t, bibliografia))
        for nombre, texto in capitulos(perfil or {}).items():
            z.writestr(f"capitulos/{nombre}.tex", texto)
        z.writestr("capitulos/apendice.tex", APENDICE)
        z.writestr("documento-grado.cls", clase(final=True))
        for nombre, contenido in logos().items():
            z.writestr(nombre, contenido)
        if es_bibtex(bibliografia):
            z.writestr("referencias.bib", bibliografia)
        z.writestr("LEAME.txt", "Compile con pdflatex, dos veces para el índice: pdflatex documento.tex "
                   "(y bibtex documento si hay referencias.bib).\nEscriba cada capítulo en la carpeta capitulos.\n")
    return buf.getvalue()


def zip_perfil(t: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("perfil.tex", perfil_tex(t))
        z.writestr("nota.tex", nota_tex(t))
        z.writestr("perfil-grado.cls", clase())
        for nombre, contenido in logos().items():
            z.writestr(nombre, contenido)
        if es_bibtex(t["secciones"].get("bibliografia") or ""):
            z.writestr("referencias.bib", t["secciones"]["bibliografia"])
        z.writestr("LEAME.txt", "Compile con pdflatex: pdflatex perfil.tex (y bibtex perfil si hay referencias.bib).\n"
                   "La nota de presentación: pdflatex nota.tex\n")
    return buf.getvalue()
