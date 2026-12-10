"""Biblioteca del Anexo II: cálculo de horas afectadas por una ausencia (sin interfaz)."""
from .modelos import CAMPOS_FALTASPR, FilaFaltas, Horas, HorasMes  # noqa: F401
from .horario import Horario, HorarioError, cargar_horario, cargar_profesores, parsear_horario  # noqa: F401
from .calculo import calcular_ausencia, calcular_horas  # noqa: F401
