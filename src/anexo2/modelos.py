"""Tipos de datos comunes: horas por mes y fila de FALTASPR (los 16 campos, en el orden de la tabla)."""
from dataclasses import dataclass

CAMPOS_FALTASPR = ["Anno", "Mes", "Diac", "Diaf", "Profesor", "Sesioninicio", "Sesionfinal", "Motivo",
                   "Jlectivas", "Jreduccion", "Jcomplementarias", "Jmensuales",
                   "Ilectivas", "Ireduccion", "Icomplementarias", "Imensuales"]


@dataclass(frozen=True)
class Horas:
    lectivas: int = 0
    reduccion: int = 0
    complementarias: int = 0

    def __add__(self, o):
        return Horas(self.lectivas + o.lectivas, self.reduccion + o.reduccion,
                     self.complementarias + o.complementarias)

    def __sub__(self, o):
        return Horas(self.lectivas - o.lectivas, self.reduccion - o.reduccion,
                     self.complementarias - o.complementarias)


@dataclass(frozen=True)
class HorasMes:
    """Horas afectadas dentro de un mes natural. Diac/Diaf están dentro del mes."""
    anno: int
    mes: int
    diac: int
    diaf: int
    sesioninicio: str      # '#', '1'..'7', 'N1'..'N7'
    sesionfinal: str
    lectivas: int
    reduccion: int
    complementarias: int

    @property
    def horas(self):
        return Horas(self.lectivas, self.reduccion, self.complementarias)


@dataclass(frozen=True)
class FilaFaltas:
    """Una fila de FALTASPR (los 16 campos, en el orden de ESQUEMA_FALTASPR.txt)."""
    anno: int
    mes: int
    diac: int
    diaf: int
    profesor: str
    sesioninicio: str
    sesionfinal: str
    motivo: str
    jlectivas: int = 0
    jreduccion: int = 0
    jcomplementarias: int = 0
    jmensuales: int = 0
    ilectivas: int = 0
    ireduccion: int = 0
    icomplementarias: int = 0
    imensuales: int = 0

    def como_lista(self):
        return [getattr(self, c.lower()) for c in CAMPOS_FALTASPR]
