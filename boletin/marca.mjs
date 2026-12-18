// Diseño de la marca para todo lo que ve un suscriptor: la única copia.
// Lo usan los correos (bienvenida, diario, semanal, confirmación), la página de la suscripción (suscripcion/pagina.js)
// y la publicación del sitio, que con FUENTES arma /fuentes/fuentes.css para el sitio y la política de privacidad.
// Las letras están guardadas en nuestro sitio (site/fuentes/, licencia OFL): no se piden a Google.

export const COLOR = { navy: '#1B2A41', verde: '#0E6655', suave: '#4A5263', fina: '#CDBFA3', papel: '#F3ECDD', blanco: '#FFFDF8', rojo: '#9B1C10' };
// Si la letra no carga (Gmail no carga letras de afuera), quedan Georgia y Helvetica/Arial.
export const SERIF = "'IBM Plex Serif',Georgia,'Times New Roman',serif";
export const SANS = "'Familjen Grotesk','Helvetica Neue',Arial,sans-serif";

const DONDE = 'https://empleosconimpacto.com/fuentes/';
const RANGO = 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD';
// [familia, estilo, peso, archivo en site/fuentes/]
export const ARCHIVOS = [
  ['IBM Plex Serif', 'normal', '400', 'plex-serif-400'], ['IBM Plex Serif', 'normal', '500', 'plex-serif-500'],
  ['IBM Plex Serif', 'normal', '600', 'plex-serif-600'], ['IBM Plex Serif', 'normal', '700', 'plex-serif-700'],
  ['IBM Plex Serif', 'italic', '400', 'plex-serif-400-italic'], ['IBM Plex Serif', 'italic', '500', 'plex-serif-500-italic'],
  ['Familjen Grotesk', 'normal', '400 700', 'familjen-grotesk'],
];
// Las reglas @font-face: van dentro de <style> en los correos y la página de la suscripción, y como archivo en el sitio.
export const FUENTES = ARCHIVOS.map(([f, s, w, a]) =>
  `@font-face{font-family:'${f}';font-style:${s};font-weight:${w};font-display:swap;src:url(${DONDE}${a}.woff2) format('woff2');unicode-range:${RANGO}}`).join('\n');

// Logo de los correos: "Empleos con Impacto" con "LATAM" debajo y la línea doble.
export const LOGO_CORREO = `<tr><td align="center" style="font-family:${SERIF};font-size:33px;line-height:1.05;font-weight:600;color:${COLOR.navy};letter-spacing:-.5px;padding:6px 0 14px">Empleos <em style="font-weight:400">con</em> Impacto<div style="font-family:${SANS};font-size:12px;letter-spacing:3px;color:${COLOR.verde};padding-top:7px">LATAM</div></td></tr>
<tr><td style="border-top:3px solid ${COLOR.navy};border-bottom:1px solid ${COLOR.navy};height:4px;line-height:4px;font-size:0">&nbsp;</td></tr>`;
// Botón principal de los correos.
export const botonCorreo = (url, texto) => `<a href="${url}" target="_blank" style="display:inline-block;background:${COLOR.navy};color:${COLOR.blanco};font-family:${SANS};font-size:16px;font-weight:600;text-decoration:none;padding:13px 20px;border-radius:3px">${texto}</a>`;
// Lo de afuera de todos los correos: papel, ancho de 560 px, logo y letras. cuerpo = filas <tr> de la tabla.
export const marcoCorreo = ({ titulo, previa = '', cuerpo }) => `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><title>${titulo}</title>
<style>${FUENTES}</style></head>
<body style="margin:0;padding:0;background:${COLOR.papel}">${previa ? `<div style="display:none;max-height:0;overflow:hidden">${previa}</div>` : ''}
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${COLOR.papel}"><tr><td align="center" style="padding:20px 16px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;text-align:left">
${LOGO_CORREO}
${cuerpo}</table></td></tr></table></body></html>`;
