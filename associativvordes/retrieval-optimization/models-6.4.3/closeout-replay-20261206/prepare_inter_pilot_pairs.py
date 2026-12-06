"""Seal exact offline test rows for the methodology's explicitly named inter preposition."""
from pathlib import Path
import collections
import csv
import json
import sqlite3
import sys
import unicodedata

from association_offline_contract import canon, seal
from rank_closeout_frequency import digest, rows

L={
 "de":("zwischen","de", "strength.SWOW-DE.2025.R1.csv","strength.SWOW-DE.2025.R123.csv"),
 "es":("entre","es-rp","strength.SWOWRP.R1.20220426.csv","strength.SWOWRP.R123.20220426.csv"),
 "en":("between","en","strength.SWOW-EN.R1.20180827.csv","strength.SWOW-EN.R123.20180827.csv"),
}
def normalize(s):
    return unicodedata.normalize("NFC",s.strip()).lower()
def open_db(p):
    return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def run(checkpoint,base,src):
    idx=checkpoint/'index.sqlite'
    ranking=json.loads((checkpoint/'rank/receipt.json').read_text())
    assert ranking['inputs']['index']==digest(idx)
    c=open_db(idx); owner=open_db(base)
    work=[]
    cues=collections.defaultdict(dict)
    for r in rows(checkpoint/'rank/model-audit.jsonl.gz'):
        if r['family']!='et11:family:inter' or not r['admitted_finite_winner']:continue
        i=r['admitted_finite_winner']
        z=c.execute("select l.word,m.sense_id,m.id from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where l.id=? and b.model_id=? order by m.id",(i,r['model'])).fetchall()
        if len(z)!=1: continue
        w,s,scope=z[0]; a=owner.execute('select payload from archival_diagnostic where id=?',(scope,)).fetchone()
        if not a:continue
        a=json.loads(a[0])
        assert a['word']==w and a['sense_id']==s and a['lexeme_id']==i
        lang=r['language']
        case=dict(candidate_form='inter',target_meaning='между (предлог: пространственное или взаимное отношение между сущностями)',language=lang,
                  derivative=w,lexeme_id=i,sense_id=s,derivative_meaning=a['gloss'],SWOW={})
        if lang in L:
            word,target=normalize(w),normalize(L[lang][0])
            assert word!=target
            cues[lang][word,target]=None;cues[lang][target,word]=None
        work.append((r,scope,case))
    srcrefs={}
    for lang,pairs in cues.items():
        meta=L[lang]
        seen=collections.defaultdict(dict)
        for kind,name in zip(('R1','R123'),meta[2:]):
            p=src/meta[1]/name
            srcrefs[name]=digest(p)
            with p.open(encoding='utf-8-sig',newline='') as f:
                first=f.readline()
                delim='\t' if '\t' in first else ','
                f.seek(0)
                data=csv.DictReader(f,delimiter=delim)
                assert {'cue','response',kind}<=set(data.fieldnames)
                for n,line in enumerate(data,2):
                    q=normalize(line['cue']),normalize(line['response'])
                    if q not in pairs: continue
                    if kind in seen[q]:
                        raise ValueError(f'normalized SWOW duplicate for {q} in {name}')
                    seen[q][kind]=(int(line[kind]),f'{name}:{n}')
        for key in pairs:
            s=seen.get(key,{})
            if not s:
                pairs[key]=dict(state='pair_not_observed',source_version='; '.join(meta[2:]),loci=[],R1=None,R123=None)
            elif 'R123' not in s:
                raise ValueError(f'SWOW R1 without combined source row {key}')
            else:
                pairs[key]=dict(state='attested' if s['R123'][0] else 'observed_zero',source_version='; '.join(meta[2:]),
                                loci=[z[1] for z in s.values()],R1=s.get('R1',(0,''))[0],R123=s['R123'][0])
    out=[]
    for r,scope,case in work:
        l=case['language']
        if l in L:
            word,target=normalize(case['derivative']),normalize(L[l][0])
            case['SWOW']={'derivative_to_target':cues[l][word,target],'target_to_derivative':cues[l][target,word]}
        else:
            case['SWOW']={k:dict(state='source_unavailable',source_version='no approved same-language SWOW file',loci=[],R1=None,R123=None)
                          for k in ('derivative_to_target','target_to_derivative')}
        out.append(dict(model=r['model'],scope=scope,terms_fixed_by_methodology_example=True,
                        conditional_frequency=r['finite_F'],finite_admitted_pool_only=True,**seal(case)))
    return {'kind':'offline_sealed_example_pairs','checkpoint_index_sha256':ranking['inputs']['index'],
            'scope':'Explicit prepositional target example, not acceptance of model or target slots for unrelated families',
            'model_provider_requests':0,'global_certifications':0,'source_file_hashes':srcrefs,'cases':out}
if __name__=='__main__':
    checkpoint,base,src,output=map(Path,sys.argv[1:])
    output.write_text(canon(run(checkpoint,base,src))+'\n')
