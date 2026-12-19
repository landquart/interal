set -eu
cd "$(dirname "$0")"
while ! flock -n runner.lock true; do
 python verify.py --partial
 sleep 120
done
python tests.py
python package.py
