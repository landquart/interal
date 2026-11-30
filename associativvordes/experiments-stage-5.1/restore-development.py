"""Restore only the allowed development projection and annotations from locked ZIPs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'evaluation-stage-3.4'))
from artifacts import atomic

FILES={
 '15334035661': ('projections/development/', 'development', (
   'projection.json','families.jsonl','elements.jsonl','effective_memberships.jsonl','lexemes.jsonl','senses.jsonl')),
 '15336788985': ('', 'stage32', (
   'reviewed.jsonl','probability-source-decisions.jsonl','probability-review-status.jsonl',
   'relations.jsonl','reviewed-frequency-observations.jsonl','probability-frequency-observations.jsonl',
   'reviewed-conditional-F.jsonl','probability-conditional-F.jsonl'))
}
def digest(b):return hashlib.sha256(b).hexdigest()

def restore(archive_dir,destination):
    lock=json.loads((HERE.parent/'evaluation-stage-3.4/input-lock.json').read_bytes())
    for artifact,(prefix,folder,files) in FILES.items():
        path=archive_dir/(artifact+'.zip')
        if digest(path.read_bytes())!=lock['artifacts'][artifact]:
            raise ValueError('artifact checksum mismatch: '+artifact)
        with zipfile.ZipFile(path) as z:
            ledger=z.read(prefix+'SHA256SUMS.json')
            pin=lock['projections']['development'] if folder=='development' else lock['annotations']
            if digest(ledger)!=pin:raise ValueError('ledger mismatch: '+artifact)
            hashes=json.loads(ledger)
            atomic(destination/folder/'SHA256SUMS.json',ledger)
            for name in files:
                data=z.read(prefix+name)
                if digest(data)!=hashes[name]:raise ValueError('locked file differs: '+name)
                atomic(destination/folder/name,data)
    if json.loads((destination/'development/projection.json').read_bytes())['split']!='development':
        raise ValueError('invalid development split')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archives',type=Path);p.add_argument('destination',type=Path)
    a=p.parse_args();restore(a.archives,a.destination)
