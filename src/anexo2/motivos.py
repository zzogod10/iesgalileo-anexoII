"""Letras de motivo A-L (tabla de Inspección) como datos, no como código.

Jefatura aconseja no automatizar casilla -> letra: el profesor elige la letra.
"""

MOTIVOS = [
    ("A", "Licencias por enfermedad de más de 3 días"),
    ("B", "Licencias por matrimonio"),
    ("C", "Licencias por riesgo en el embarazo"),
    ("D", "Licencias por estudios"),
    ("E", "Licencias por asuntos propios"),
    ("F", "Actividades de formación y perfeccionamiento"),
    ("G", "Maternidad-paternidad, adopción o acogida, lactancia, exámenes prenatales, "
          "preparación del parto, guarda legal y motivos familiares"),
    ("H", "Traslado de domicilio, funciones sindicales, exámenes finales y asistencia a "
          "tribunales de selección o comisiones de valoración"),
    ("I", "Deber inexcusable de carácter público o personal"),
    ("J", "Asistencia a consulta médica propia o de un familiar"),
    ("K", "Baja por enfermedad de uno a tres días"),
    ("L", "Otros motivos: huelga, dificultades meteorológicas insuperables, accidentes"),
]

# Casillas del Anexo II (2.1). Solo informativas: la letra la elige el profesor.
CASILLAS = [
    (1, "Fallecimiento, accidente o enfermedad grave de un familiar"),
    (2, "Traslado de domicilio"),
    (3, "Deber inexcusable de carácter público o personal (máx. 1 día)"),
    (4, "Deberes de conciliación de la vida familiar y laboral"),
    (5, "Elecciones sindicales"),
    (6, "Elecciones generales, autonómicas, locales o europeas"),
    (7, "Exámenes finales y pruebas definitivas de aptitud"),
    (8, "Exámenes prenatales y preparación al parto"),
    (9, "Lactancia de hijo menor de 12 meses (no acumulada)"),
    (10, "Otros (especificar)"),
]

LETRAS = {letra for letra, _ in MOTIVOS}
