"""Rebase the exact provenance graph on the current ordinary residual only."""
import argparse, gzip, hashlib, json
from pathlib import Path
from zipfile import ZipFile
from batch_documentary_graph import article, locus, run
from propagate_confirmed_suffix_models import check, digest, gzrows, write
from restore_stage643_locked_projection import ro
from stage643_historical_replay_locks import EDITIONS

def prepare_cache(paths, cache):
    edition_set=set()
    out={}
    for path in paths:
        with ZipFile(path) as z:
            r=json.loads(z.read('receipt.json')); edition=r['edition']
            pin, expected=EDITIONS[edition]
            if edition in edition_set or not r['original_pin_match'] or r['source_sha256']!=pin:
                raise ValueError('edition lock')
            edition_set.add(edition)
            checksum=hashlib.sha256(); n=0
            with gzip.GzipFile(fileobj=z.open('records.jsonl.gz')) as stream:
                for line in stream:
                    checksum.update(line);n+=1
                    a=article(json.loads(line)); k=locus(a)
                    if k in out and out[k]!=a: raise ValueError('inconsistent source locus')
                    out[k]=a
            if (checksum.hexdigest(),n)!=(expected,r['counts']['records']):
                raise ValueError('source record stream lock')
    if edition_set!=set(EDITIONS): raise ValueError('six editions required')
    write(cache,[out[k] for k in sorted(out)])
    return len(out)

def main(a):
    receipt=json.loads(a.projection_receipt.read_text())
    if receipt['kind']!='locked_scope_to_model_projection':raise ValueError('wrong projection receipt')
    check(a.index,receipt['sha256'])
    db=ro(a.index)
    blocked={i for i, in db.execute('select id from residual')}
    for i,p in db.execute("select scope,payload from owner_model_resolution where status='reviewed_source_disagreement'"):
        r=json.loads(p);blocked.add(i);blocked.add(r['archive_membership_id'])
    blocked.update(i for i, in db.execute('select membership_id from binding'))
    queue=[r for r in gzrows(a.queue) if r['id'] not in blocked and not r['protected'] and r['authority'] in ('fixed_642_intake','previous_admitted_archive_scope')]
    a.staging.mkdir(parents=True,exist_ok=False)
    a.queue=a.staging/'ordinary-residual.jsonl.gz';write(a.queue,queue)
    a.cache=a.staging/'article-cache.jsonl.gz';print('source records',prepare_cache(a.editions,a.cache),flush=True)
    check(a.latin,'933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32')
    a.verified_snapshot={'index':receipt['sha256'],'queue':digest(a.queue),'cache':digest(a.cache)}
    a.review=None;a.review_parents=True
    run(a)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('index','projection_receipt','queue','base','archive','work','latin','staging','out'):
        p.add_argument('--'+k.replace('_','-'),type=Path,required=True)
    for k in ('supplement','source'):p.add_argument('--'+k,type=Path)
    p.add_argument('--evidence',type=Path,nargs='*')
    p.add_argument('--editions',type=Path,nargs=6,required=True)
    main(p.parse_args())
