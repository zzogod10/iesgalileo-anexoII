# Borrador de correo a Jefatura de Estudios

**Asunto:** Anexo II — dudas pendientes sobre las horas de reducción y el cómputo de faltas

Hola, [nombre]:

Gracias por los ficheros. Con ellos ya tenemos lo necesario para preparar los datos de trabajo del alumnado: los anonimizaré yo en local con un script que no usa IA, y nada identificable saldrá de mi equipo. No hace falta que nos mandes nada más sobre los horarios, el profesorado ni la estructura de las tablas: lo sacamos de los propios ficheros.

Nos quedan unas dudas de criterio que solo vosotros podéis resolver. Las he ordenado de más a menos importante para el proyecto.

**1. Horas de reducción (`Jreduccion` e `Ireduccion`).** Nos dijiste que no tenías claro cuándo se aplican. Por lo que vemos en el historial, `Jreduccion` aparece en unas 830 faltas, muchas veces de un solo día con `Jlectivas` = 0 (por ejemplo, 0 lectivas y 2 de reducción). Nuestra hipótesis es que son las horas del horario de tipo «cargo» (reducción por edad, despacho de dirección, coordinaciones…), es decir, las que en HORA2026 aparecen como tipo `T#` con `L`. ¿Es correcto? Y si lo es:
- ¿Cuentan como reducción todas las horas `T#` con `L` o solo algunos códigos?
- ¿Cuentan también las `T#` con `C`?
- Hay también tipos `T#` con `R` (permisos como guarda legal o lactancia). ¿Cómo se tratan: como reducción, como complementarias o aparte?
- `Ireduccion` no es mayor que 0 en ninguno de los 10.272 registros: ¿una hora de cargo nunca se puede considerar injustificada, o simplemente no se ha dado el caso?

**2. Horas mensuales (`Jmensuales`, `Imensuales`).** Crecen con la duración de la falta (por ejemplo 4 para un mes entero y 1 para tres días), pero no sabemos de dónde salen. ¿Cuál es la fórmula, o a qué se refieren?

**3. Marca `S` del horario.** En 211 filas `H#` aparece una `S` en la última columna. ¿Significa que la hora la cubre un sustituto? Y en `P#`, ¿qué es el cuarto campo, que vale `N` para todo el profesorado?

**4. Casillas del Anexo II y letras de motivo.** El Anexo II tiene diez casillas y la tabla de Inspección tiene doce letras (A–L). Sabemos que depende de la explicación del profesor. ¿Nos puedes dar la correspondencia habitual? Por ejemplo, la casilla 1 (fallecimiento, accidente o enfermedad grave de un familiar) es G o A según los casos. ¿Cuándo es una y cuándo otra?

**5. Cómo se registra una ausencia parcial.** Cuando el profesor falta solo unas horas:
- ¿`Sesioninicio` y `Sesionfinal` son los códigos de periodo (1–7, N1–N6)?
- ¿Se usa `#` (que parece «todo el día») cuando es una jornada completa?
- ¿Qué se hace con las horas que caen en el recreo y en la franja de 15:00 a 15:45, que no tienen código en IES2000?
- Si una ausencia cruza de un mes a otro, ¿se registra en dos filas, una por mes?

**6. Datos antiguos con valores dudosos.** En el historial hay 48 filas sin letra de motivo (casi todas de 2001 y con 0 horas), una con la letra `Z` y 44 marcadas como fecha no válida (por ejemplo, el 29 de febrero de 2003). ¿Podemos ignorarlas al diseñar la exportación?

**7. Campos `bloque_origen` y `posicion_en_bloque`.** Entendemos que no forman parte de la tabla `FALTASPR` de IES2000, sino que son de la exportación a CSV. ¿Lo confirmas?

Si alguna de estas respuestas depende de cómo lo hacéis hoy en la práctica, un ejemplo real con un par de casos (sin nombres) nos sirve igual.

Un saludo,
[tu nombre]
