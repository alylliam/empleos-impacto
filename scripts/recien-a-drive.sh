#!/bin/zsh
# Copia el post diario "Recién publicadas" de GitHub a Drive (Lily, 21/12/2026).
# GitHub lo deja en recien/AA-MM-DD.txt de la rama boletin-estado (boletin/linkedin.mjs); esto lo baja a
# Mi unidad/Empleos con Impacto LATAM/LinkedIn/AA-MM-DD/recien-publicadas.txt, y Drive para escritorio lo sube.
# Lo corre launchd en la Mac (~/Library/LaunchAgents/com.empleosconimpacto.recien-a-drive.plist) de lunes a viernes
# a las 11:30, 12:30, 14:00 y 17:00 de Chile; si la Mac dormía, corre al despertar. Si ya está en Drive, no hace nada.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
dia=$(TZ=America/Santiago date +%y-%m-%d)
carpeta="$HOME/Library/CloudStorage/GoogleDrive-alylliam@gmail.com/Mi unidad/Empleos con Impacto LATAM/LinkedIn/$dia"
destino="$carpeta/recien-publicadas.txt"
[ -s "$destino" ] && exit 0
texto=$(gh api "repos/alylliam/empleos-impacto/contents/recien/$dia.txt?ref=boletin-estado" -H "Accept: application/vnd.github.raw" 2>/dev/null) || { echo "$(date) todavía no está el texto de $dia"; exit 0; }
mkdir -p "$carpeta" && print -r -- "$texto" > "$destino" && echo "$(date) copiado a $destino"
