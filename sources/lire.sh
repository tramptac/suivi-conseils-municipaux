#!/usr/bin/env bash
# Télécharge des PDF publiés par les mairies suivies et produit, pour chacun,
# une image par page et le texte reconnu (OCR). Rien n'est conservé du PDF.
#
# Adresses lues dans la variable URLS (séparées par des espaces) ou, à défaut,
# dans sources/demande.txt (une par ligne, les lignes commençant par # sont ignorées).
# Seuls les quatre sites de mairie suivis sont acceptés.
set -u

SITES='^https://(www\.)?(ville-gieres\.fr|saintmartindheres\.fr|latronche\.fr|grenoble\.fr)/'
AGENT='suivi-conseils-municipaux (veille citoyenne ; https://github.com/wabieth/suivi-conseils-municipaux)'
MAX_DOCS=12

mkdir -p out
urls=()
if [ -n "${URLS:-}" ]; then
  read -r -a urls <<< "$URLS"
elif [ -f sources/demande.txt ]; then
  while IFS= read -r ligne; do
    ligne="${ligne%%[[:space:]]*}"
    [ -z "$ligne" ] && continue
    [ "${ligne:0:1}" = "#" ] && continue
    urls+=("$ligne")
  done < sources/demande.txt
fi

if [ "${#urls[@]}" -eq 0 ]; then
  echo "Aucune adresse demandée." | tee out/vide.txt
  exit 0
fi

i=0
for url in "${urls[@]}"; do
  i=$((i + 1))
  [ "$i" -gt "$MAX_DOCS" ] && { echo "Limite de $MAX_DOCS documents atteinte." | tee out/limite.txt; break; }
  d="out/$(printf 'doc%02d' "$i")"
  mkdir -p "$d"
  printf '%s\n' "$url" > "$d/url.txt"
  echo "== $d : $url"

  if ! [[ "$url" =~ $SITES ]]; then
    echo "refusé : adresse hors des sites de mairie suivis" | tee "$d/erreur.txt"
    continue
  fi

  code=$(curl -sS -L --proto '=https' --proto-redir '=https' --max-time 240 \
              --max-filesize 150000000 -A "$AGENT" \
              -o "$d/doc.pdf" -w '%{http_code}' "$url" 2> "$d/curl.txt" || true)
  if ! head -c 5 "$d/doc.pdf" 2>/dev/null | grep -q '%PDF'; then
    echo "téléchargement impossible ou réponse qui n'est pas un PDF (HTTP ${code:-?})" | tee "$d/erreur.txt"
    rm -f "$d/doc.pdf"
    continue
  fi
  rm -f "$d/curl.txt"

  pdfinfo "$d/doc.pdf" > "$d/info.txt" 2>&1 || true
  # Texte incrusté dans le PDF (vide pour un scan pur).
  pdftotext -layout "$d/doc.pdf" "$d/texte_incruste.txt" 2>/dev/null || true

  # Images pour la reconnaissance de texte, puis images plus légères pour la relecture.
  mkdir -p "$d/ocr" "$d/pages"
  pdftoppm -r 170 -gray -png "$d/doc.pdf" "$d/ocr/p"
  pdftoppm -r 110 -gray -jpeg -jpegopt quality=72 "$d/doc.pdf" "$d/pages/p"

  ls "$d"/ocr/p-*.png 2>/dev/null | xargs -P 4 -I{} sh -c 'tesseract "$1" "${1%.png}" -l fra >/dev/null 2>&1 || true' _ {}

  : > "$d/ocr.txt"
  for t in "$d"/ocr/p-*.txt; do
    [ -f "$t" ] || continue
    n="$(basename "$t" .txt)"
    printf '\n===== %s =====\n' "$n" >> "$d/ocr.txt"
    cat "$t" >> "$d/ocr.txt"
  done

  rm -rf "$d/ocr" "$d/doc.pdf"
  echo "   $(ls "$d/pages" | wc -l) pages, $(wc -c < "$d/ocr.txt") caractères reconnus"
done
