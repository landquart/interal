"""Verify retained dlexDB rows against the complete original lemma member."""
import hashlib
import json
from pathlib import Path
import sys
import unicodedata

PIN='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2'
D146='47426c542746929b862c3703c8a1010e7d0ca918f8fcbf12d2c595e7e0bcb4f4'
DEN=122322977
LEX='dlexdb.lemma.cleaned_ipm6.json'

def replay(raw_path, d146_path):
    d=Path(d146_path).read_bytes()
    if hashlib.sha256(d).hexdigest()!=D146:raise ValueError('wrong source extract audit')
    records=json.loads(d)['scopes']
    norm=lambda s:unicodedata.normalize('NFC',s).casefold()
    query={norm(r['word']) for r in records}.union(map(norm,('Kontext','kontextuell','kontextualisieren')))
    result={k:[] for k in query}
    with open(raw_path,'rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=PIN:raise ValueError('wrong original lemma bytes')
        f.seek(0)
        if f.readline().split(b'\t')[:4]!=[b'lem_cit',b'lem_len',b'lem_freq_abs',b'lem_freq_nor']:
            raise ValueError('wrong schema')
        for i,b in enumerate(f,2):
            h,_,raw,normalized,_=b.split(b'\t',4)
            head=h.decode()
            k=norm(head)
            if k not in query:continue
            cnt=int(raw); ipm=float(normalized)
            if abs(ipm-cnt*1e6/DEN)>1e-8:raise ValueError('raw denominator mismatch')
            result[k].append(dict(head=head,source_line=i,count=cnt,observed_lemma_IPM=ipm,
                                  row_sha256=hashlib.sha256(b).hexdigest()))
    receipts=[]
    for r in records:
        raw_rows=result[norm(r['word'])]
        retained=r['per_source'][LEX]
        eq=[x for x in raw_rows if any(abs(x['observed_lemma_IPM']-a['aggregate_IPM'])<0.00000051 for a in retained)]
        if retained and len(eq)!=1:raise ValueError('retained positive row not uniquely recovered')
        receipts.append(dict(word=r['word'],scopes=r['scopes'],original_rows=raw_rows,retained_rows=retained,
            resolved_original_orthography=(eq[0]['head'] if eq else None),semantic_scope_ipm=None))
    return dict(schema='stage643-v181-dlexdb-raw-lemma/1',source='https://zenodo.org/records/15264903',
        denominator=DEN,source_sha256=PIN,joined_extract_receipt_sha256=D146,scopes=receipts,
        context_model_incumbent_raw_rows={k:result[k] for k in ['kontext','kontextuell','kontextualisieren']},
        no_rank_change=True,catalog_writes=0,absence_is_not_zero=True)

if __name__=='__main__':
    print(json.dumps(replay(*sys.argv[1:]),sort_keys=True,indent=2,ensure_ascii=False))
