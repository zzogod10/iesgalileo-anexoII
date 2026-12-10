"""Horas lectivas, de reducción y complementarias afectadas por una ausencia.

Reglas confirmadas por Jefatura (1/12/2026):
- reducción = solo las horas con tipo `DD`;
- las horas de clase `R` (permisos) y el recreo no cuentan;
- los módulos y las `T#` de clase `L` que no son `DD` son lectivas; las de clase `C`, complementarias;
- las horas mensuales no se calculan: las introduce una persona (por defecto 0);
- una ausencia que cruza de mes se parte en una fila por mes;
- sesión `#` = jornada completa; 1–7 o N1–N7 = periodo de IES2000.

Hipótesis (sin confirmar): en una ausencia de varios días con sesiones concretas, `sesion_inicio` rige el
primer día (desde ese periodo) y `sesion_fin` el último (hasta ese periodo); los días intermedios son completos.
Cómo se traducen las sesiones a horas: cada código de sesión de IES2000 se convierte en su periodo de HORA2026
(tabla `SESION_A_PERIODO`, de guia/03); se cuentan las filas `H#` del profesor cuyo día de la semana coincide con la
fecha y cuyo periodo cae en el tramo [inicio, fin] de ese día. Fines de semana: no cuentan. Festivos: no hay calendario
en los datos; se pasan en `festivos` (conjunto de fechas) y quien llama decide cuáles son. Una fecha sin clase (festivo
o fin de semana) aporta 0 horas.
"""
import calendar
import datetime

from .horario import SESION_A_PERIODO
from .modelos import FilaFaltas, Horas, HorasMes


def _periodo(codigo):
    try:
        return SESION_A_PERIODO[str(codigo).strip().upper()]
    except KeyError:
        raise ValueError(f"código de sesión desconocido: {codigo!r}") from None


def _clasificar(horario, hora):
    """'reduccion' | 'lectivas' | 'complementarias' | None (no cuenta)."""
    if hora.periodo in horario.recreos:
        return None
    if hora.tipo == "DD":
        return "reduccion"
    clase = horario.tipos.get(hora.tipo, "")
    if clase == "R":
        return None
    if hora.modulo or clase == "L":
        return "lectivas"
    if clase == "C":
        return "complementarias"
    return None



def _horas_tramo(horario, nif, a, b, s_ini, s_fin, festivos):
    """Horas entre las fechas a y b (ambas incluidas) del mismo mes."""
    p_ini = 1 if s_ini == "#" else _periodo(s_ini)
    p_fin = 99 if s_fin == "#" else _periodo(s_fin)
    if a == b and p_ini > p_fin:
        raise ValueError("la sesión inicial es posterior a la final")
    cuenta = {"lectivas": 0, "reduccion": 0, "complementarias": 0}
    propias = horario.horas.get(nif, [])
    dia = a
    while dia <= b:
        if dia.weekday() < 5 and dia not in festivos:
            lo = p_ini if dia == a else 1
            hi = p_fin if dia == b else 99
            for h in propias:
                if h.dia == dia.weekday() and lo <= h.periodo <= hi:
                    k = _clasificar(horario, h)
                    if k:
                        cuenta[k] += 1
        dia += datetime.timedelta(days=1)
    return Horas(**cuenta)


def _trozos_por_mes(inicio, fin):
    a = inicio
    while a <= fin:
        b = min(fin, datetime.date(a.year, a.month, calendar.monthrange(a.year, a.month)[1]))
        yield a, b
        a = b + datetime.timedelta(days=1)


def calcular_horas(horario, nif, fecha_inicio, fecha_fin, sesion_inicio="#", sesion_fin="#", festivos=()):
    """Horas del horario de `nif` afectadas entre dos fechas (ambas incluidas), una entrada por mes natural.

    `sesion_inicio` rige el primer día y `sesion_fin` el último; `#` es la jornada completa.
    Sirve igual para la parte solicitada y para la justificada por el director (otras fechas y franjas).
    """
    if fecha_fin < fecha_inicio:
        raise ValueError("la fecha final es anterior a la inicial")
    festivos = set(festivos)
    trozos = list(_trozos_por_mes(fecha_inicio, fecha_fin))
    salida = []
    for i, (a, b) in enumerate(trozos):
        s_ini = sesion_inicio if i == 0 else "#"
        s_fin = sesion_fin if i == len(trozos) - 1 else "#"
        h = _horas_tramo(horario, nif, a, b, s_ini, s_fin, festivos)
        salida.append(HorasMes(a.year, a.month, a.day, b.day, s_ini, s_fin,
                               h.lectivas, h.reduccion, h.complementarias))
    return salida


def calcular_ausencia(horario, nif, inicio, fin, motivo, sesion_inicio="#", sesion_fin="#",
                      justificada=True, mensuales=0, profesor=None, festivos=()):
    """Una FilaFaltas por mes de la ausencia.

    `justificada`: True -> las horas van a los campos J*; False -> a los I*.
    `mensuales`: entero, o dict {(año, mes): horas}; va a Jmensuales/Imensuales (por defecto 0).
    `profesor`: código de FALTASPR (por defecto el NIF; quien exporta lo sustituye por el código).
    """
    if nif not in horario.horas and nif not in horario.profesores:
        raise ValueError(f"profesor sin horario: {nif}")
    filas = []
    for t in calcular_horas(horario, nif, inicio, fin, sesion_inicio, sesion_fin, festivos):
        m = mensuales.get((t.anno, t.mes), 0) if isinstance(mensuales, dict) else mensuales
        tres = (t.lectivas, t.reduccion, t.complementarias, m)
        j, i = (tres, (0, 0, 0, 0)) if justificada else ((0, 0, 0, 0), tres)
        filas.append(FilaFaltas(t.anno, t.mes, t.diac, t.diaf, profesor or nif,
                                t.sesioninicio, t.sesionfinal, motivo, *j, *i))
    return filas
