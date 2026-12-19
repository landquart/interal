set -eu
cd "$(dirname "$0")"
python reproduce.py
python extract.py
python inventory.py
cp outputs.sha256 expected.sha256
python select_es.py
sha256sum -c expected.sha256
python verify.py
