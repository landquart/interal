export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=2
mkdir -p out
for m in spacy stanza_charlm stanza_nocharlm;do python run.py "$m" >"$m.log" 2>&1 & done
wait
