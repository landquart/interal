set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p inputs parts
sha256sum -c corpus.sha256
if ! test -s manifest.json || [ "$(find inputs -name "*.zst" | wc -l)" -ne 12216 ];then python split.py;fi
python process.py "${1:-8}"
