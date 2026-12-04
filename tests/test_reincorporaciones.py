"""Reincorporaciones y causas del retiro (PLAN §75, etapa 5)."""
from datetime import date

from app.calidad import indicadores
from app.comun.db import get_db
from app.estudiantil import importar, reincorporaciones

ENCABEZADO = ("ru,nombres,apellidos,email,sexo,fecha_nacimiento,cohorte,via,otra_ciudad,extranjero,colegio,plan,estado,"
              "ultimo_ciclo,fecha_egreso,fecha_titulacion,modalidad,motivo,causa,reincorporacion\n")


def _cargar(*filas):
    leidas, errores = importar.leer((ENCABEZADO + "".join(f + "\n" for f in filas)).encode())
    assert errores == []
    return leidas, importar.aplicar(leidas, None)


def _fila(ru, estado, ultimo="", motivo="", causa="", reinc=""):
    return f"{ru},Ana,Uno {ru},,mujer,,2021-I,,,,,,{estado},{ultimo},,,,{motivo},{causa},{reinc}"


def test_la_causa_define_el_motivo_y_se_guarda(app):
    _cargar(_fila("7000001", "retirado", "2022-II", causa="económica"), _fila("7000002", "retirado", "2022-II", causa="académica"))
    f = {e["registro_universitario"]: e for e in get_db().q("SELECT * FROM estudiante")}
    assert (f["7000001"]["motivo_detalle"], f["7000001"]["motivo_retiro"]) == ("economico", "no_academico")
    assert (f["7000002"]["motivo_detalle"], f["7000002"]["motivo_retiro"]) == ("academico", "academico")
    assert reincorporaciones.causas() == {"economico": 1, "academico": 1}


def test_causa_y_motivo_deben_concordar(app):
    filas, _ = importar.leer((ENCABEZADO + _fila("7000003", "retirado", "2022-II", "académico", "laboral") + "\n").encode())
    assert any("no concuerda" in e for e in filas[0]["errores"])
    filas, _ = importar.leer((ENCABEZADO + _fila("7000004", "retirado", "2022-II", causa="inventada") + "\n").encode())
    assert any("causa no válida" in e for e in filas[0]["errores"])


def test_volver_a_cursando_registra_la_reincorporacion(app):
    _cargar(_fila("7000005", "retirado", "2022-II", causa="laboral"), _fila("7000006", "congelado", "2023-I"))
    hoy = date.today().isoformat()
    _cargar(_fila("7000005", "cursando", reinc="02/02/2026"), _fila("7000006", "cursando"))
    e = get_db().q("SELECT * FROM estudiante WHERE registro_universitario = '7000005'")[0]
    assert (e["estado"], e["motivo_retiro"], e["motivo_detalle"], e["ultimo_anio"]) == ("cursando", None, None, None)
    r = reincorporaciones.del_estudiante(e["id"])
    assert [(x["fecha"], x["estado_previo"], x["motivo_detalle_previo"], x["ultimo_anio_previo"]) for x in r] == [
        ("2026-02-02", "retirado", "laboral", 2022)]
    otro = get_db().q("SELECT id FROM estudiante WHERE registro_universitario = '7000006'")[0]["id"]
    assert reincorporaciones.del_estudiante(otro)[0]["fecha"] == hoy                      # sin fecha: la de hoy
    # Recargar el mismo CSV no vuelve a registrar nada: ya estaba cursando.
    _cargar(_fila("7000005", "cursando"))
    assert len(reincorporaciones.del_estudiante(e["id"])) == 1


def test_fecha_de_reincorporacion_futura_es_error(app):
    filas, _ = importar.leer((ENCABEZADO + _fila("7000007", "cursando", reinc="01/01/2999") + "\n").encode())
    assert any("reincorporación" in e for e in filas[0]["errores"])


def test_indicador_de_reincorporaciones(app):
    _cargar(_fila("7000008", "retirado", "2022-II", causa="salud"), _fila("7000009", "retirado", "2022-II", causa="salud"),
            _fila("7000010", "congelado", "2023-I"))
    anio = date.today().year
    _cargar(_fila("7000008", "cursando"))
    r = indicadores.CALCULOS["reincorporaciones"].fn(indicadores.Calculadora(), anio)
    assert r.n == 3 and round(r.valor) == 33        # 1 de 3 (un retirado ya volvió, otro y el congelado siguen fuera)
