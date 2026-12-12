# Actualizaciones

## Versión 2.3.0 — 12/12/2026

- El panel ya no usa contraseña: se entra con un código de 6 cifras enviado por
  correo al único correo autorizado (`TECHDEV_ALLOWED_EMAIL`).
- El código caduca en 10 minutos, se usa una sola vez y admite 5 intentos.
  Máximo 3 envíos por minuto por correo e IP.
- La sesión dura un año y se cierra con el botón «Salir».
- El envío usa SMTP con variables de entorno. Sin clave de correo, el código sale
  en el registro del servidor (solo para desarrollo).

## Versión 2.2.0 — 28/11/2026

- Las descripciones de las aplicaciones ahora se escriben en Markdown y se ven
  con formato (negritas, listas, enlaces y bloques de código) al abrir «Ver más».
- En las tarjetas se sigue mostrando un resumen limpio, sin los símbolos del
  Markdown.
