#!/usr/bin/env python3
"""Restore exact source identities for every legacy ET11 queue reference once."""
import argparse, collections, gzip, hashlib, json, zipfile
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require
from prune_exact_wrong_archive_model_links import ARCHIVE_SHA

def recover(z,lock,name,ids):
    fn=name+'.jsonl'
    raw=z.read('database/'+fn)
    require(hashlib.sha256(raw).hexdigest()==lock[fn],'archive checksum differs '+fn)
    out={}
    for i,b in enumerate(raw.splitlines(keepends=True),1):
        p=json.loads(b); k=p['id']
        if k not in ids:continue
        require(k not in out,'duplicate exact archival identity')
        out[k]=dict(line=i,sha256=hashlib.sha256(b).hexdigest(),record=p)
    return out,lock[fn]

def run(root,archive,out,receipt):
    require(digest(archive)==ARCHIVE_SHA,'exact ET11 source version')
    wanted=collections.defaultdict(list)
    null=[];other=[]
    for l in ['less','cond']:
        for q in load(root/'pos'/f'queue-{l}'/'remaining-recorded-competitors.jsonl.gz'):
            if q['language'] not in ('en','de','ru') or q['kind']=='external':continue
            ref=q['reference']
            row=dict(lane=l,queue=q)
            if ref is None:
                null.append(row);continue
            if not ref.startswith('et11:membership:'):
                other.append(row);continue
            wanted[ref].append(row)
    emitted=[]; states=collections.Counter()
    with zipfile.ZipFile(archive) as z:
        lock=json.loads(z.read('database/SHA256SUMS.json'))
        ms,msha=recover(z,lock,'memberships',set(wanted))
        ls,lsha=recover(z,lock,'lexemes',{x['record']['lexeme_id'] for x in ms.values()})
        ss,ssha=recover(z,lock,'senses',{x['record']['sense_id'] for x in ms.values()})
        for ref,links in sorted(wanted.items()):
            m=ms.get(ref)
            if not m:
                states['ref_absent_from_exact_ET11_archive']+=1
                emitted.append(dict(scope=ref,links=links,status='ref_absent_from_exact_ET11_archive'))
                continue
            l=ls[m['record']['lexeme_id']];s=ss[m['record']['sense_id']]
            require(l['record']['id']==s['record']['lexeme_id'],'not same archive lexeme/sense')
            for q in links:
                p=q['queue']
                q['family_exact']=p['family']==m['record']['family_id']
                q['language_exact']=p['language']==l['record']['language']
                if not q['family_exact'] or not q['language_exact']:
                    states['candidate_link_family_or_language_differs']+=1
            fully_scoped=all(q['family_exact'] and q['language_exact'] for q in links)
            state='exact_archive_scope_located' if fully_scoped else 'identity_located_but_target_family_or_language_requires_exact_alias'
            states[state]+=1
            emitted.append(dict(status=state,scope=ref,
                language=l['record']['language'],word=l['record']['original_spelling'],pos=l['record']['pos'],
                family=m['record']['family_id'],sense=s['record']['gloss'],exact_archive={'membership':m,'lexeme':l,'sense':s},
                links=links,no_automatic_pruning=True))
    for label,seq in [('null_scope_preserved',null),('non_ET11_scope_preserved',other)]:
        states[label]+=len(seq)
        for q in seq:emitted.append(dict(status=label,links=[q],no_automatic_pruning=True))
    out.write_bytes(gzip.compress(''.join(canon(v)+'\n' for v in emitted).encode(),mtime=0))
    ret=dict(archive_sha256=ARCHIVE_SHA,source_files_sha256={'memberships':msha,'lexemes':lsha,'senses':ssha},
             recovered_unique_exact_ET11_ids=len(ms),status_counts=dict(sorted(states.items())),source_links=sum(len(v['links']) for v in emitted),
             output_sha256=digest(out),mutated_ranks=False,mutated_memberships=False)
    receipt.write_text(canon(ret)+'\n')
    print(canon(ret))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True)
    a=p.parse_args();run(a.root,a.archive,a.out,a.receipt)
