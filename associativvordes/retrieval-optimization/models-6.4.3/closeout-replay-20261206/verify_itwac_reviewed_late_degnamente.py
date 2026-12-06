"""Reopen the original Italian unigram member and corpus evidence for a controlled lexical lower bound."""
import gzip
import json
import hashlib
from pathlib import Path
import sys
from restore_stage643_locked_projection import canon, require, sha
from read_public_7z import member_bytes


def run(raw, packet):
    row,=map(json.loads,gzip.decompress(packet.read_bytes()).splitlines())
    source=row['approved_original_source']
    require(sha(raw/'unigram.7z')==source['raw_archive_sha256'],'original unigram archive checksum changed')
    h=hashlib.sha256()
    observed=[]
    total=0; count=0; partial=b''
    for chunk in member_bytes(raw/'unigram.7z'):
        h.update(chunk)
        lines=(partial+chunk).split(b'\n')
        partial=lines.pop()
        for rawline in lines:
            if not rawline: continue
            n,w=rawline.rstrip(b'\r').split(b'\t')
            count+=1; total+=int(n)
            if w.lower()==row['lemma'].encode():
                observed.append([count,w.decode(),int(n)])
    if partial.strip():
        n,w=partial.rstrip(b'\r').split(b'\t'); count+=1; total+=int(n)
        if w.lower()==row['lemma'].encode():
            observed.append([count,w.decode(),int(n)])
    require((h.hexdigest(),count,total,observed)==(source['raw_member_sha256'],source['rows'],source['tokens'],row['original_raw_loci']),
            'original corpus, token total or exact word strata changed')
    require(sha(raw/'corpus.json')==row['official_corpus_info_sha256'],'official corpus info changed')
    meta=json.loads((raw/'corpus.json').read_text())
    require(int(meta['sizes']['tokencount'])==row['official_corpus_token_count'] and
            int(next(x['id_range'] for x in meta['attributes'] if x['name']=='lemma'))==count,
            'tagged corpus edition does not match the approved rows')
    require(sha(raw/'probes.json')=='47ea44c5045f39c3e09d6632c5a61289ea33058a1b252fb156e8934c270ff909',
            'official decoded probe capture checksum changed')
    captures=json.loads((raw/'probes.json').read_text())
    for name,key in [('context','corpus_context'),('lower','case_exact_lowercase_control'),
                     ('aggregate','completed_corresponding_original_aggregate')]:
        u=captures[row['lemma']+'::'+name]
        optional={k:row[key][k] for k in ('q','url','response_sha256')}
        require({k:u[k] for k in optional}==optional,'official exact query or response pin changed')
        result=u['j']; ls=result['Lines']
        require((result['finished'],result['concsize'],len(ls),hashlib.sha256(canon(ls).encode()).hexdigest(),
                 [l['toknum'] for l in ls])==tuple(row[key][i] for i in
                   ('finished','count','kwic_count','text_capture_sha256','sample_token_positions')),
                'context sample capture shape or corpus count changed')
        if name=='context':
            require(all(any(z['str']=='/degnamente/ADV:mente' for z in l['Kwic']) for l in ls),
                    'sample was not of the same original lexical POS')
    print(json.dumps({'raw_member_and_original_counts_reopened':True,
        'decoded_official_results_verified':3,'reviewed_occurrence_lower_bound':row['corpus_context']['count'],
        'scope':'lexical not sense'},sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
