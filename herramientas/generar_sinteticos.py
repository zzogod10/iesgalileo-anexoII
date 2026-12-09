#!/usr/bin/env python3
"""Genera datos sintéticos con el mismo formato que los ficheros reales del Anexo II.

No lee ningún dato real: todo se inventa a partir de una semilla (misma semilla,
mismos ficheros). Sirve para que el alumnado trabaje sin tocar datos personales.

Salida (carpeta --salida, por defecto ../datos-sinteticos):
  HORA2026_SINTETICO.txt     Horario con prefijos J# A# M# T# P# G# H#, separado por comas
                             y en Windows-1252, como el TXT original de Stilus.
  PROFESORES_SINTETICO.csv   Codigo;DNI;Apellidos;Nombre  (puente código <-> NIF).
  FALTASPR_SINTETICO.csv     Los 16 campos de FALTASPR, con las horas calculadas del horario.
  LEEME.txt                  Qué es cada fichero y qué se ha supuesto.

Uso:
  python generar_sinteticos.py [--salida DIR] [--semilla N] [--profesores N]
"""
import argparse
import csv
import datetime
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anonimizar import LETRAS_NIF  # noqa: E402

CENTRO = "M99999"
NOMBRE_CENTRO = "IES FICTICIO"

# periodo HORA2026 -> (inicio, fin, tipo, turno). Los periodos 8 y 14 son recreos y el 10 es no lectivo.
PERIODOS = {
    1: ("08:15", "09:05", "lectivo", "D"), 2: ("09:10", "10:00", "lectivo", "D"),
    3: ("10:05", "10:55", "lectivo", "D"), 4: ("10:55", "11:20", "recreo", "D"),
    5: ("11:20", "12:10", "lectivo", "D"), 6: ("12:15", "13:05", "lectivo", "D"),
    7: ("13:10", "14:00", "lectivo", "D"), 8: ("14:00", "14:10", "recreo", "D"),
    9: ("14:10", "15:00", "lectivo", "D"), 10: ("15:00", "15:45", "no lectivo", "V"),
    11: ("15:45", "16:35", "lectivo", "V"), 12: ("16:35", "17:25", "lectivo", "V"),
    13: ("17:25", "18:15", "lectivo", "V"), 14: ("18:15", "18:35", "recreo", "V"),
    15: ("18:35", "19:25", "lectivo", "V"), 16: ("19:25", "20:15", "lectivo", "V"),
    17: ("20:15", "21:05", "lectivo", "V"),
}
MANANA = [1, 2, 3, 5, 6, 7]
TARDE = [11, 12, 13, 15, 16, 17]
# Código de sesión de IES2000 -> periodo HORA2026 (solo los que Jefatura ha confirmado; 3R es el recreo)
SESION_A_PERIODO = {"1": 1, "2": 2, "3": 3, "4": 5, "5": 6}

# código, nombre, clase (L lectiva, C complementaria, R permiso), número
TIPOS = [
    ("TUT", "Tutoría Grupo con alumnos", "L", 2), ("G", "Guardia", "C", 3),
    ("GREC", "Guardia Recreo", "C", 3), ("RDP", "Reunión Departamento", "C", 1),
    ("AMP", "Atención a madres padres y alumnos", "C", 1), ("B", "Biblioteca", "C", 3),
    ("DD", "Despacho de Dirección", "L", 10), ("JDEP", "Jefatura de Departamento", "L", 4),
    ("RJE", "Reducción de jornada por edad", "L", 1), ("PLAC", "Permiso por Lactancia", "R", 5),
]
# solo se reparten como horas del horario estos tipos (los de cargo y permiso, a unos pocos)
TIPOS_COMPLEMENTARIOS = ["G", "GREC", "RDP", "AMP", "B"]
TIPOS_CARGO = ["DD", "JDEP", "RJE"]

MODULOS = [  # abreviatura, nombre
    ("PROG", "Programación"), ("BBDD", "Bases de datos"), ("SSII", "Sistemas informáticos"),
    ("ENDE", "Entornos de desarrollo"), ("LMSG", "Lenguajes de marcas"), ("REDE", "Redes locales"),
    ("INGL", "Inglés"), ("MATE", "Matemáticas"), ("LENG", "Lengua castellana"),
    ("FOL", "Formación y orientación laboral"), ("EMPR", "Empresa e iniciativa emprendedora"),
    ("EFIS", "Educación física"), ("CNAT", "Ciencias naturales"), ("HIST", "Historia"),
    ("DIGI", "Digitalización aplicada"), ("CONT", "Contabilidad"),
]
ENSENANZAS = [("ESO", "1234"), ("DAW", "12"), ("ASR", "12"), ("SMR", "12"), ("ADF", "12"), ("BCH", "12")]


def lista_grupos(n):
    """n grupos con nombres únicos como 1ESOA, 2DAWA... (nivel + enseñanza + letra)."""
    L = []
    for letra in "ABCDEFGH":
        for ens, niveles in ENSENANZAS:
            for niv in niveles:
                L.append(f"{niv}{ens}{letra}")
    return L[:n]


def lista_aulas(n):
    return [(f"A{i:02d}", f"AULA {i}") for i in range(1, n + 1)]


NOMBRES = ["Ana", "Luis", "Marta", "Pablo", "Lucía", "Jorge", "Elena", "Raúl", "Nuria", "Íñigo",
           "Carmen", "Álvaro", "Sofía", "Hugo", "Inés", "Óscar", "Paula", "Adrián", "Rocío", "Mateo"]
APELLIDOS = ["Almendral", "Bermúdez", "Cantalejo", "Dueñas", "Escribano", "Fontanal", "Garrido",
             "Hontanar", "Iglesuela", "Jaramillo", "Ladrón", "Mansilla", "Nogueira", "Ordóñez",
             "Peñalver", "Quintanar", "Rebollo", "Salvatierra", "Torrijos", "Valdivia"]


def nif_sintetico(n):
    """NIF con letra correcta en el rango 9100xxxx: no se asigna a personas reales y no coincide con el
    rango 9000xxxx que usa el anonimizador, así que nunca se confunden datos sintéticos y seudonimizados."""
    num = 91000000 + n
    return f"{num}{LETRAS_NIF[num % 23]}"


def codigo_modulo(i):
    """Código largo de 12 caracteres con la forma de los reales, pero en un rango inventado."""
    return f"9990{i:04d}{(i % 9) + 1:04d}"


def construir(semilla=2026, n_profes=60, desde=datetime.date(2025, 9, 15), hasta=datetime.date(2026, 6, 19)):
    rng = random.Random(semilla)
    profes = []
    for n in range(1, n_profes + 1):
        ap = f"{rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}"
        profes.append({"codigo": n, "nif": nif_sintetico(n), "nombre": rng.choice(NOMBRES), "apellidos": ap,
                       "turno": "V" if rng.random() < 0.25 else "D"})
    modulos = [(codigo_modulo(i), a, nom, "S" if i % 5 == 0 else "") for i, (a, nom) in enumerate(MODULOS, 1)]
    # un tutor distinto por grupo; el cotutor es raro y solo en algún grupo
    n_grupos = min(max(12, n_profes), 112)
    grupos, aulas = lista_grupos(n_grupos), lista_aulas(n_grupos)
    tutores = rng.sample(profes, len(grupos))
    cotutor = {grupos[0]: rng.choice([p for p in profes if p not in tutores] or profes)}

    ocupado = {"profe": set(), "grupo": set(), "aula": set()}
    horas = []  # [dia, periodo, aula, modulo, tipo, grupo, nif, marca]
    for p in profes:
        franjas = TARDE if p["turno"] == "V" else MANANA
        libres = [(d, per) for d in range(5) for per in franjas]
        rng.shuffle(libres)
        objetivo_lect = rng.randint(14, 18)
        extra = [rng.choice(TIPOS_COMPLEMENTARIOS) for _ in range(rng.randint(3, 6))]
        if rng.random() < 0.15:
            extra += [rng.choice(TIPOS_CARGO)] * rng.randint(2, 4)
        if p in tutores:
            extra.append("TUT")
        modulos_p = rng.sample(modulos, 3)
        for d, per in libres:
            if (p["nif"], d, per) in ocupado["profe"]:
                continue
            if objetivo_lect > 0:
                m = rng.choice(modulos_p)
                for _ in range(8):  # reintenta con otro grupo y aula antes de dejar la franja libre
                    g, a = rng.choice(grupos), rng.choice(aulas)[0]
                    if (g, d, per) not in ocupado["grupo"] and (a, d, per) not in ocupado["aula"]:
                        break
                else:
                    continue
                ocupado["grupo"].add((g, d, per)); ocupado["aula"].add((a, d, per))
                horas.append([d, per, a, m[0], "", g, p["nif"], "S" if rng.random() < 0.03 else ""])
                objetivo_lect -= 1
            elif extra:
                t = extra.pop()
                tutoria = next((g for g, tu in zip(grupos, tutores) if tu is p), "") if t == "TUT" else ""
                horas.append([d, per, "", "", t, tutoria, p["nif"], ""])
            else:
                break
            ocupado["profe"].add((p["nif"], d, per))
    horas.sort(key=lambda h: (h[6], h[0], h[1]))
    return {"rng": rng, "profes": profes, "modulos": modulos, "tutores": tutores, "cotutor": cotutor,
            "grupos": grupos, "aulas": aulas,
            "horas": horas, "desde": desde, "hasta": hasta}


def clase_de(tipo):
    return {t[0]: t[2] for t in TIPOS}.get(tipo, "")


def texto_horario(d):
    L = []
    for dia in range(5):
        for per, (ini, fin, tipo, turno) in PERIODOS.items():
            L.append(f"J#{CENTRO},{NOMBRE_CENTRO},Marco {NOMBRE_CENTRO},{dia},{per},{ini},{fin},{tipo},{turno}")
    L += [f"A#{c},{n}" for c, n in d["aulas"]]
    L += [f"M#{c},{a},{n},{s}" for c, a, n, s in d["modulos"]]
    L += [f"T#{c},{n},{k},{num}" for c, n, k, num in TIPOS]
    for p in d["profes"]:
        L.append(f"P#{p['nif']},{p['nombre']},{p['apellidos']},N,01/01/1980,"
                 f"{p['apellidos'].split()[0]},{p['apellidos'].split()[1]}")
        for g, tu in zip(d["grupos"], d["tutores"]):
            if tu is p:
                co = d["cotutor"].get(g)
                L.append(f"G#{g},{CENTRO},{p['nif']},{co['nif'] if co else ''},")
        for dia, per, aula, mod, tipo, grupo, nif, marca in d["horas"]:
            if nif == p["nif"]:
                ini, fin = PERIODOS[per][:2]
                L.append(f"H#{CENTRO},{dia},{per},{aula},{mod},{tipo},{grupo},{nif},{ini},{fin},{marca},,")
    return "\r\n".join(L) + "\r\n"


def dias_laborables(a, b):
    d = a
    while d <= b:
        if d.weekday() < 5:
            yield d
        d += datetime.timedelta(days=1)


def construir_faltas(d, n_por_profe=(0, 5)):
    """Ausencias inventadas con las horas calculadas del horario (lectivas, de reducción y complementarias)."""
    rng = d["rng"]
    por_profe = {}
    for h in d["horas"]:
        por_profe.setdefault(h[6], []).append(h)
    filas = []
    claves = set()
    todos = list(dias_laborables(d["desde"], d["hasta"]))
    for p in d["profes"]:
        for _ in range(rng.randint(*n_por_profe)):
            ini = rng.choice(todos)
            parcial = rng.random() < 0.3
            largo = 0 if parcial else rng.choice([0, 0, 1, 2, 4])
            fin = ini
            while largo and fin.month == ini.month:
                sig = fin + datetime.timedelta(days=1)
                if sig.month != ini.month or sig > d["hasta"]:
                    break
                fin = sig
                largo -= 1
            s_ini = s_fin = "#"
            if parcial:
                s_ini = rng.choice("123"); s_fin = str(rng.randint(int(s_ini), 5))
            motivo = rng.choice("AEFGIJKL" + "JKJK")
            cuenta = {"L": 0, "R": 0, "C": 0}
            for dia in dias_laborables(ini, fin):
                for dd, per, aula, mod, tipo, *_ in por_profe.get(p["nif"], []):
                    if dd != dia.weekday():
                        continue
                    if parcial and not (SESION_A_PERIODO[s_ini] <= per <= SESION_A_PERIODO[s_fin]):
                        continue
                    # Jefatura (1/12/2026): reducción = solo «DD»; los permisos R y el recreo no se cuentan;
                    # las demás T# de clase L (TUT, JDEP, RJE…) cuentan como lectivas
                    if PERIODOS[per][2] == "recreo":
                        continue
                    if tipo == "DD":
                        cuenta["R"] += 1
                    elif mod or clase_de(tipo) == "L":
                        cuenta["L"] += 1
                    elif clase_de(tipo) == "C":
                        cuenta["C"] += 1
            if not any(cuenta.values()):
                continue
            just = rng.random() < 0.85
            hl, hr, hc = cuenta["L"], cuenta["R"], cuenta["C"]
            horas_f = (hl, hr, hc, 0, 0, 0, 0, 0) if just else (0, hr, 0, 0, hl, 0, hc, 0)
            # la clave primaria de FALTASPR son los 6 primeros campos: no puede haber dos filas iguales en ellos
            clave = (ini.year, ini.month, ini.day, fin.day, p["codigo"], s_ini)
            if clave in claves:
                continue
            claves.add(clave)
            filas.append([ini.year, ini.month, ini.day, fin.day, p["codigo"], s_ini, s_fin, motivo, *horas_f])
    filas.sort(key=lambda f: (f[0], f[1], f[2], f[4]))
    return filas


CAB_FALTAS = ["Anno", "Mes", "Diac", "Diaf", "Profesor", "Sesioninicio", "Sesionfinal", "Motivo",
              "Jlectivas", "Jreduccion", "Jcomplementarias", "Jmensuales",
              "Ilectivas", "Ireduccion", "Icomplementarias", "Imensuales"]

LEEME = """Datos sintéticos del Anexo II (inventados; no hay ninguna persona real).
Se generan con herramientas/generar_sinteticos.py. Misma semilla, mismos ficheros.

HORA2026_SINTETICO.txt   Horario con el formato real: separado por comas, Windows-1252, sin cabecera.
                         Prefijos J# A# M# T# P# G# H#. Tu código debe detectar también el separador ';'.
PROFESORES_SINTETICO.csv Codigo;DNI;Apellidos;Nombre. Une el código de FALTASPR con el NIF del horario.
FALTASPR_SINTETICO.csv   Los 16 campos de FALTASPR (separador ';', UTF-8).

Qué es real y qué se ha supuesto:
- Real: el formato de cada línea, los periodos y sus horas, las clases de tipo de hora (L, C y R) y que
  una hora de H# lleva un módulo o un tipo de hora T#.
- Confirmado por Jefatura (1/12/2026): solo las horas DD (despacho de dirección) cuentan como reducción; las T# de
  clase R (permisos) y el recreo no se contabilizan; las horas mensuales son las 5 semanales de reuniones y se
  introducen a mano y varían de un mes a otro (aquí valen 0); la marca S de H# es módulo de sección bilingüe; la N de P# no aporta información.
- Supuesto: horas con módulo y tipos T# de clase L distintos de DD = lectivas; tipos T# de clase C = complementarias;
  las no justificadas van a Ilectivas e Icomplementarias (la reducción nunca es injustificada,
  como en el historial real).
- La marca S de H# se pone en un 3 % de las horas con módulo.
- Los NIF van en el rango 9100xxxx, que no se asigna a personas reales.
- Las ausencias parciales solo usan los códigos de sesión 1 a 5, cuya correspondencia con HORA2026 está confirmada.
"""


def escribir(d, salida):
    os.makedirs(salida, exist_ok=True)
    with open(os.path.join(salida, "HORA2026_SINTETICO.txt"), "wb") as f:
        f.write(texto_horario(d).encode("cp1252"))
    with open(os.path.join(salida, "PROFESORES_SINTETICO.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Codigo", "DNI", "Apellidos", "Nombre"])
        for p in d["profes"]:
            w.writerow([p["codigo"], p["nif"], p["apellidos"], p["nombre"]])
    faltas = construir_faltas(d)
    with open(os.path.join(salida, "FALTASPR_SINTETICO.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(CAB_FALTAS)
        w.writerows(faltas)
    with open(os.path.join(salida, "LEEME.txt"), "w", encoding="utf-8") as f:
        f.write(LEEME)
    return len(d["profes"]), len(d["horas"]), len(faltas)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Genera datos sintéticos del Anexo II.")
    ap.add_argument("--salida", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos-sinteticos"))
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--profesores", type=int, default=60)
    a = ap.parse_args(argv)
    n, h, f = escribir(construir(a.semilla, a.profesores), a.salida)
    print(f"{n} profesores, {h} horas de horario, {f} faltas en {os.path.abspath(a.salida)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
