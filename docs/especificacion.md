# Especificación: hipótesis del panel del director

- **Resolución todo-o-nada con ajuste parcial.** El director decide si la ausencia queda justificada o no y,
  si lo ajusta, indica la parte justificada (fechas y franjas) dentro de lo solicitado.
- **Filas FALTASPR:** una por mes del periodo *solicitado* (mismos `Diac`/`Diaf`/sesiones que pidió el profesor, para
  no repetir la clave primaria). `J*` = horas de la parte justificada; `I*` = horas solicitadas − horas justificadas.
  Sin justificar nada: `J* = 0` e `I* = horas solicitadas`. La parte justificada no puede salirse de lo solicitado.
- **Horas mensuales** (las introduce el director, Jefatura no las calcula): van en la primera fila (`Jmensuales`/`Imensuales`).
- Los justificantes solo los ve la persona; no se analizan con IA.
