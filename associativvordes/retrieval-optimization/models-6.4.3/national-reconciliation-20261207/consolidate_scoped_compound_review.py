#!/usr/bin/env python3
"""Replay independent semantic reviews without sharing a claimed ranking lane."""
import argparse,collections,hashlib,json,gzip
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
ORIGIN='fa20ebe239e3580f13c864fb9ac2ddae323079cac57a699643dbd66f24633d56'
REV={
 'a':(508,706,'408033d8749a76792983ec1971c2b6d71d80fe2026cd6f8d964d523745002655'),
 'b':(707,897,'1e885e2e2ac18849a1c30e645c258900fd6b3ca72ffe46feffccbb28f54524ad'),
 'c':(898,1030,'4331a57db36323baa9cff6010dbaa469ed6eb34726ac560c28ed08724f18308d'),
 'root':(1031,1153,'af0eb53f8f8783663a21c83af9f3b39ba41529fa0db953124c749167b93f5706')}
def merge(p,review,out):
    require(digest(p)==ORIGIN,'semantic input packet changed')
    n=list(load(p));selected={}; seen=[]
    def k(q):return q['model'],q['word'],q['pos'],q['source_line'],q['source_slot'],q['source_sense']
    for tag,(a,b,pin) in REV.items():
        f=review/f'interal-native-reviewed-{tag}.jsonl'
        require(digest(f)==pin,'independently reviewed packet drift')
        for q in load(f):
            i=q['ordinal'];require(a<=i<=b and n[i]['lane']=='less','semantic reviewer scope overlap')
            v=n[i]; window={x['scope'] for x in v['base_candidate_scopes']}
            require(q['reason'] and q['witness_scope'] in window and
                    (q['model'],q['word'],q['pos'],q['source_line'],q['source_slot'])==k(v)[:5] and
                    (q.get('source_sense',v['source_sense'])==v['source_sense']) and k(v) not in selected,
                    'review identity or exact sense is not pinned')
            selected[k(v)]=q
    counts=collections.Counter();held=[]
    for q in n:
        proof=selected.get(k(q))
        if proof is None:continue
        ww=[x for x in q['base_candidate_scopes'] if x['scope']==proof['witness_scope']]
        if len(ww)!=1:
            held.append(dict(language=q['language'],lane=q['lane'],source_line=q['source_line'],source_slot=q['source_slot'],
                  model=q['model'],word=q['word'],reason='separate projection does not carry reviewed exact same-base witness'))
            continue
        seen.append(q|dict(reviewed_exact_scope_reason=proof['reason'],semantic_review_ordinal=proof['ordinal'],
                           confirmed_same_scope_parent=ww[0],local_permission_only=True))
        counts[q['lane']]+=1
    require(counts['less']==206,'explicit original semantic review incomplete')
    data=''.join(canon(x)+'\n' for x in seen).encode()
    out.write_bytes(gzip.compress(data,mtime=0))
    res=dict(resolved_exact_reading_links=dict(counts),current_base_scope_holds=held,
             unchanged_census=ORIGIN,review_input_count=len(selected),stream_sha256=hashlib.sha256(data).hexdigest(),
             gzip_sha256=digest(out),numeric_or_normative_mutation_not_inferred=True)
    out.with_suffix('.json').write_text(canon(res)+'\n');print(canon(res))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for x in ('census','review','out'):a.add_argument('--'+x,type=Path,required=True)
    p=a.parse_args();merge(p.census,p.review,p.out)
