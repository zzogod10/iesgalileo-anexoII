# Generación del PDF del Anexo II

`src/anexo2/pdf.py` rellena los campos AcroForm del formulario oficial (`src/anexo2/recursos/anexo2.pdf`, copia del de `docs/AnexoII/`) con pypdf.

- API: `rellenar_anexo2(solicitud, nombres_justificantes) -> bytes`.
- Ruta web: `GET /solicitudes/<id>/pdf` (profesor: solo las suyas; dirección/jefatura: todas).
- Rellena: datos personales, tipo de funcionario, centro, casilla 2.1 (radio `Concepto`), observaciones (con la letra de motivo), periodo 2.2, documentos adjuntos y fecha de la solicitud. La resolución y la firma de la dirección quedan en blanco; el botón «Imprimir» se oculta.
- Datos personales: claves JSON admitidas en `solicitudes.datos_personales` (ver `CLAVES_PERSONALES`). Si faltan, la ruta usa el nombre y NIF del usuario. El formulario web aún no los recoge: pendiente para el hilo web.
- Los desplegables guardan el código (p. ej. provincia Valladolid = `47`); algunos visores sin regenerar apariencias lo muestran como código, Acrobat y los navegadores muestran el texto (`NeedAppearances`).
