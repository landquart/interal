"""Reconcile trusted handoff scopes against exact observed binding identities."""
import argparse, base64, collections, gzip, hashlib, json, sqlite3, zipfile
from pathlib import Path

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def gz_rows(data):
    return map(json.loads,gzip.decompress(data).splitlines())

def main(a):
    with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        binding={i:(lex,s,m,f,l) for i,lex,s,m,f,l in db.execute(
            'select b.membership_id,m.lexeme_id,m.sense_id,b.model_id,m.family,m.language from binding b join membership m on b.membership_id=m.id')}
    seen=set()
    counts=collections.Counter()
    misses=[]
    def record(scope,model,lexeme,senses,origin,family=None,language=None):
        k=scope,model
        if k in seen:counts['repeated_scope_models']+=1
        seen.add(k)
        actual=binding.get(scope)
        if not actual or actual[0]!=lexeme or actual[1] not in senses or actual[2]!=model or (family and actual[3]!=family) or (language and actual[4]!=language):
            misses.append(dict(scope=scope,model=model,lexeme=lexeme,senses=senses,origin=origin,actual=actual))
        counts[origin]+=1
    for name in ('history','consolidated','combined'):
        archive=getattr(a,name); h=sha(archive)
        if h!=dict(history='4e996d7f9da0a906850c2b175d6a478c7968a62035e0ede394032c3d96832ca1',
                   consolidated='fb5fa0cd92f7afe3c972f509a42b0929dde33796bb388c343bd9d8a5ada7aaf9',
                   combined='2ffd32e1fbc245e35be958837bd6ebd7a6c12c7dd9a5661d2db26fa7ce56ce13')[name]:
            raise ValueError(f'wrong handoff digest: {name}')
        with zipfile.ZipFile(archive) as z:
            if name=='combined':
                for batch in gz_rows(z.read('combined-competitors.jsonl.gz')):
                    for r in batch['candidates']:
                        for i in r['membership_ids']:
                            record(i,batch['model_id'],r['lexeme_id'],r['sense_ids'],'national_combined')
            elif name=='consolidated':
                for r in gz_rows(base64.b64decode(z.read('models.jsonl.gz.b64.txt'))):
                    record(r['scope'],r['documented_model'],r['lexeme_id'],[r['sense_id']],'national_consolidated',r['family'],r['language'])
            else:
                for n in ('17','18'):
                    for l in ('de','en','es','fr','it','ru'):
                        for r in gz_rows(z.read(f'round{n}/final-audit/handoff-{l}-integrated.jsonl.gz')):
                            record(r['scope'],r['documented_model'],r['lexeme'],[r['sense']],f'historical_{n}_{l}',r['family'],l)
    a.out.write_text(json.dumps(dict(index_sha256=sha(a.index),counts=dict(counts),unique_scope_models=len(seen),mismatches=misses),ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    if misses: raise ValueError(f'{len(misses)} handoff identity mismatches')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('index','history','consolidated','combined','out'):
        p.add_argument('--'+name,required=True,type=Path)
    main(p.parse_args())
