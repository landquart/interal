set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
while IFS=$'\t' read -r h file url; do
 mkdir -p "$(dirname "$file")"
 if ! test -f "$file"; then
  curl -fsSL --retry 3 "$url" -o "$file.part"
  echo "$h  $file.part" | sha256sum -c -
  mv "$file.part" "$file"
 fi
 echo "$h  $file" | sha256sum -c -
done <source.tsv
if [ "${1:-}" = full ]; then
 python count.py
 python fix.py
 python plurals.py
 python contexts.py
fi
sha256sum -c evidence.sha256
python lex.py
python native.py
python build.py
if [ "${1:-}" = full ]; then python locate.py; fi
python check.py
sha256sum -c results.sha256
