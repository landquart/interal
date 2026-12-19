set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 SPEED=1
for n in spacy vit isdt stanza_nocharlm stanza_charlm; do python run.py "$n" > "out/$n.speed.log"; done
