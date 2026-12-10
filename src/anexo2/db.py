"""Acceso a SQLite y esquema (ver docs/arquitectura.md)."""
import sqlite3
from pathlib import Path

from .motivos import MOTIVOS

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
  id INTEGER PRIMARY KEY,
  usuario TEXT NOT NULL UNIQUE,
  clave_hash TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ('profesor','director','jefatura')),
  nombre TEXT NOT NULL DEFAULT '',
  codigo_profesor TEXT,
  nif TEXT
);
CREATE TABLE IF NOT EXISTS motivos (
  letra TEXT PRIMARY KEY,
  nombre TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS solicitudes (
  id INTEGER PRIMARY KEY,
  usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
  casilla INTEGER NOT NULL CHECK (casilla BETWEEN 1 AND 10),
  motivo_letra TEXT NOT NULL REFERENCES motivos(letra),
  observaciones TEXT NOT NULL DEFAULT '',
  fecha_inicio TEXT NOT NULL,
  fecha_fin TEXT NOT NULL,
  sesion_inicio TEXT NOT NULL DEFAULT '#',
  sesion_fin TEXT NOT NULL DEFAULT '#',
  datos_personales TEXT NOT NULL DEFAULT '{}',
  estado TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente','resuelta')),
  creada_en TEXT NOT NULL DEFAULT (datetime('now')),
  CHECK (fecha_fin >= fecha_inicio)
);
CREATE TABLE IF NOT EXISTS justificantes (
  id INTEGER PRIMARY KEY,
  solicitud_id INTEGER NOT NULL REFERENCES solicitudes(id),
  nombre_fichero TEXT NOT NULL,
  mime TEXT NOT NULL,
  bytes INTEGER NOT NULL,
  ruta TEXT NOT NULL,
  subido_en TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS resoluciones (
  id INTEGER PRIMARY KEY,
  solicitud_id INTEGER NOT NULL UNIQUE REFERENCES solicitudes(id),
  justificada INTEGER NOT NULL,
  fecha_inicio TEXT, fecha_fin TEXT, sesion_inicio TEXT, sesion_fin TEXT,
  mensuales_j INTEGER NOT NULL DEFAULT 0,
  mensuales_i INTEGER NOT NULL DEFAULT 0,
  resuelta_por INTEGER NOT NULL REFERENCES usuarios(id),
  resuelta_en TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS exportaciones (
  id INTEGER PRIMARY KEY,
  anno INTEGER NOT NULL, mes INTEGER NOT NULL,
  generada_por INTEGER NOT NULL REFERENCES usuarios(id),
  generada_en TEXT NOT NULL DEFAULT (datetime('now')),
  n_filas INTEGER NOT NULL
);
"""


def conectar(ruta):
    if ruta != ":memory:":
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def iniciar(con):
    con.executescript(ESQUEMA)
    con.executemany("INSERT OR IGNORE INTO motivos(letra, nombre) VALUES (?, ?)", MOTIVOS)
    con.commit()
