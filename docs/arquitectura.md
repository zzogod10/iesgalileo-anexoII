# Arquitectura y plan (Fase 0)

Documento vivo del "agente jefe". Fija el stack, el modelo de datos común y las interfaces entre piezas para que varios hilos trabajen en paralelo sin pisarse. Entrega final: **22/12/2026 23:59 (Europe/Madrid)**. Solo datos sintéticos.

## Stack (propuesto; pendiente de confirmar por el alumno)

| Capa | Elección | Por qué (alternativa descartada) |
|---|---|---|
| Lenguaje | Python 3.12+ | Ya lo usan `herramientas/`; sin dependencias para el cálculo y el exportador (Node descartado: nada previo) |
| Web | Flask + Jinja2 (HTML en servidor) | Mínimo y fácil de revisar; el panel debe ser rápido, no una SPA (FastAPI/React descartados: más piezas sin ganancia) |
| Datos | SQLite (`sqlite3`, SQL a mano) detrás de `DATABASE_PATH` | Cero infraestructura; en Cloud Run se pierde al reiniciar → documentado en el plan de despliegue (Postgres como salida) |
| PDF | `pypdf` rellenando los campos AcroForm del Anexo II oficial | El PDF oficial tiene campos de formulario (`solicitante.nombre`, …): respeta el diseño exacto (reportlab solo como plan B) |
| Paradox | Escritor propio en Python puro + lectura de vuelta con herramienta independiente (`pxlib`/`pypxlib` u otra verificada) | Nivel mínimo = leer de vuelta; ampliación = byte a byte con `docs/AnexoII/referencia/` |
| Pruebas | `unittest` (ya usado) ejecutable con `python -m unittest discover` | Un comando, sin dependencias |
| Despliegue | `Dockerfile` + `gunicorn`, config por variables de entorno | Exigido en Fase 4 |

## Estructura del repositorio

```
src/anexo2/
  horario.py       # HORA2026 -> Horario (hilo "Calcular horas")
  calculo.py       # horas afectadas por ausencia (hilo "Calcular horas")
  paradox.py       # escritor/lector .DB/.PX (hilo "Exportar FALTASPR")
  exportador.py    # filas -> fichero del mes (hilo "Exportar FALTASPR")
  motivos.py       # tabla de letras A-L como datos
  resolucion.py    # solicitud + resolución -> filas FALTASPR
  db.py            # esquema SQLite y acceso
  web/             # app Flask: formulario, panel, rutas, plantillas
  pdf.py           # rellena el Anexo II
tests/             # espejo de src/anexo2/
docs/ (especificacion.md, decisiones.md, diario.md, revision-critica.md)
Dockerfile, .env.example, README.md, CLAUDE.md (escrito/revisado por el alumno)
```

Regla: cada hilo toca solo sus ficheros. Cambios en una interfaz de abajo se negocian con el agente jefe.

## Modelo de datos (SQLite)

- `usuarios(id, usuario, rol[profesor|director|jefatura], codigo_profesor NULL, nif NULL)`
- `motivos(letra PK, nombre, documentacion)` — A–L, datos, no código
- `solicitudes(id, usuario_id, casilla 1..10, motivo_letra, observaciones, fecha_inicio, fecha_fin, sesion_inicio='#', sesion_fin='#', datos_personales JSON, estado[pendiente|resuelta], creada_en)`
- `justificantes(id, solicitud_id, nombre_fichero, mime, bytes, ruta, subido_en)` — puede subirse días después
- `resoluciones(id, solicitud_id UNIQUE, justificada, fecha_inicio, fecha_fin, sesion_inicio, sesion_fin, mensuales_j, mensuales_i, resuelta_por, resuelta_en)` — **ajuste aparte; la solicitud original no se modifica**
- `exportaciones(id, anno, mes, generada_por, generada_en, n_filas)`

## Interfaces entre piezas (contrato)

```python
# horario.py
cargar_horario(ruta: str) -> Horario          # detecta ',' o ';', Windows-1252

# calculo.py
@dataclass(frozen=True)
class HorasMes:
    anno: int; mes: int; diac: int; diaf: int
    sesioninicio: str; sesionfinal: str       # '#', '1'..'7', 'N1'..'N7'
    lectivas: int; reduccion: int; complementarias: int
calcular_horas(horario, nif: str, fecha_inicio: date, fecha_fin: date,
               sesion_inicio: str = '#', sesion_fin: str = '#') -> list[HorasMes]
# una entrada por mes natural cruzado; reducción = solo DD; sin R ni recreo; T# clase L no DD = lectivas

# exportador.py
@dataclass(frozen=True)
class FilaFaltaspr:  # los 16 campos, en el orden de ESQUEMA_FALTASPR.txt
    Anno:int; Mes:int; Diac:int; Diaf:int; Profesor:str; Sesioninicio:str; Sesionfinal:str; Motivo:str
    Jlectivas:int; Jreduccion:int; Jcomplementarias:int; Jmensuales:int
    Ilectivas:int; Ireduccion:int; Icomplementarias:int; Imensuales:int
exportar_mes(filas: list[FilaFaltaspr], ruta_db: str, ruta_px: str | None = None) -> None
leer_faltaspr(ruta_db: str) -> list[FilaFaltaspr]
# valida PK (6 primeros campos) única y longitudes; falla con mensaje claro sin escribir a medias

# resolucion.py (lo escribe el jefe/panel)
a_filas(solicitud, resolucion, horario, codigos) -> list[FilaFaltaspr]
# J* = calcular_horas(parte justificada); I* = horas(solicitada) - horas(justificada); mensuales de la resolución
```

## Plan por fases (hoy 10/12 → entrega 22/12)

| Hito | Fecha | Contenido |
|---|---|---|
| H0 | 11/12 | Esta arquitectura confirmada; esqueleto Flask + SQLite + roles + `unittest` en `main` |
| H1 | 14/12 | `calculo` y `exportador` (nivel mínimo) con pruebas; formulario + almacenamiento |
| H2 | 16/12 | PDF del Anexo II; panel del director; `resolucion.a_filas` |
| H3 | 18/12 | Flujo completo con un comando; revisión crítica (≥3 defectos reales); skill |
| H4 | 20/12 | Dockerfile, secretos, errores, roles, plan de despliegue; docs Fases 1–2 y cierre |
| Margen | 21–22/12 | Ampliación byte a byte solo si el nivel mínimo está redondo; congelar `main` el 22 a mediodía |

Prioridad rúbrica: nivel mínimo bien hecho y comprobado antes que la ampliación. Evidencia individual (50 %): commits pequeños, PR descritas, `docs/diario.md` coherente.

## Revisión (agente jefe)

Cada PR se contrasta con: `guia/` (criterios de la pieza), `guia/rubrica.md`, reglas de Jefatura de `docs/correos/2026-12-01-respuesta-jefatura.md`, esta interfaz y la ausencia de datos reales. Checklist: pruebas con caso a mano, límites (mes, año nuevo, día sin clase), PK sin repetir, sin datos personales en logs, sin secretos.
