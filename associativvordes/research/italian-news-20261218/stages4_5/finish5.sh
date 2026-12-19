set -eu
cd "$(dirname "$0")"
mkdir -p finish
if [ "${1:-}" = full ]; then
 python gather.py
 python gender.py
 python retag.py
 python recover.py
 python hom.py
fi
python settle.py
python validate5.py
sha256sum -c stage5.sha256
