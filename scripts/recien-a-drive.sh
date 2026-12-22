#!/bin/zsh
# Copia el post diario "Recién publicadas" de GitHub a Drive (Lily, 21/12/2026).
# GitHub deja el texto y la imagen (22/12/2026) en recien/AA-MM-DD.txt y .png de la rama boletin-estado (boletin/linkedin.mjs);
# esto los baja a Mi unidad/Empleos con Impacto LATAM/LinkedIn/AA-MM-DD/recien-publicadas/recien-publicadas.txt y .png, y Drive para escritorio los sube.
# Lo corre launchd en la Mac (~/Library/LaunchAgents/com.empleosconimpacto.recien-a-drive.plist) de lunes a viernes
# a las 11:30, 12:30, 14:00 y 17:00 de Chile; si la Mac dormía, corre al despertar. Lo que ya está en Drive no se toca.
# Al copiarlo avisa en la pantalla con un botón que abre el texto (Lily, 21/12/2026). El otro recordatorio es un
# evento en Google Calendar, de lunes a viernes a las 12:45 de Chile, que avisa también en el celular.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
dia=$(TZ=America/Santiago date +%y-%m-%d)
carpeta="$HOME/Library/CloudStorage/GoogleDrive-alylliam@gmail.com/Mi unidad/Empleos con Impacto LATAM/LinkedIn/$dia/recien-publicadas"  # carpeta propia dentro de la del día (Lily, 22/12/2026)
destino="$carpeta/recien-publicadas.txt"
imagen="$carpeta/recien-publicadas.png"
api="repos/alylliam/empleos-impacto/contents/recien/$dia"
bajar_imagen() {  # a un archivo temporal primero: si falla, no queda una imagen a medias
  [ -s "$imagen" ] && return
  tmp=$(mktemp) && gh api "$api.png?ref=boletin-estado" -H "Accept: application/vnd.github.raw" > "$tmp" 2>/dev/null \
    && [ "$(head -c 4 "$tmp" | tail -c 3)" = "PNG" ] && cp "$tmp" "$imagen" && echo "$(date) copiada a $imagen"
  rm -f "$tmp"
}
if [ -s "$destino" ]; then bajar_imagen; exit 0; fi
texto=$(gh api "$api.txt?ref=boletin-estado" -H "Accept: application/vnd.github.raw" 2>/dev/null) || { echo "$(date) todavía no está el texto de $dia"; exit 0; }
mkdir -p "$carpeta" && print -r -- "$texto" > "$destino" && echo "$(date) copiado a $destino" || exit 1
bajar_imagen
if [[ "$texto" == *"Hoy no hay vacantes"* ]]; then
  osascript -e 'display notification "Hoy no hay vacantes recién publicadas para LinkedIn." with title "Recién publicadas"'
else
  boton=$(osascript -e 'button returned of (display dialog "Tu post de LinkedIn de hoy está listo." with title "Recién publicadas" buttons {"Después", "Abrir el post"} default button "Abrir el post" giving up after 3600)' 2>/dev/null)
  if [ "$boton" = "Abrir el post" ]; then
    [ -s "$imagen" ] && open "$imagen"
    open -e "$destino"
  fi
fi
