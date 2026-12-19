set -eu
mkdir -p out data
python fetch.py
python -m pip install ./it_core_news_lg-3.8.0-py3-none-any.whl
python sample.py >out/contexts.txt
sha256sum -c sample.sha256
unset SPEED
for n in isdt vit spacy stanza_nocharlm stanza_charlm; do python run.py "$n"; done
python score.py
python check.py
sha256sum -c quality.sha256
bash speed.sh
python speed.py
