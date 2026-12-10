#!/usr/bin/env python3
"""Read only: strict ranks within two exact documented and recorded RU CED pools."""
import gzip,hashlib,importlib.util,json,sys
from pathlib import Path
src=Path(__file__).with_name('base_compile.py')
spec=importlib.util.spec_from_file_location('d204',src); b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
old='stage643:model:ced:ru:prefix:forward:pro'
rows=[['external','процедура',70.64166574185424,70.64166574185424],['prior:archive_open','et11:membership:2532',68.00430940412838,68.00430940412838],['prior:outside_open',None,70.64166574185424,70.64166574185424]]
def check_archive(c,old,cfg,ident,d):
    cohort={v[0] for v in ident.values()}
    pf=json.loads(d['original_model'])['prior_frontier']
    b.ck(pf['outside_compared']==1 and pf['outside_open']==[{'word':'процедура','upper_F':rows[0][2]}]
        and pf['archive_open']==[{'word':'цессия','scope':rows[1][1],'upper_F':rows[1][2],'previous_reason':'unbound_first_model_could_affect_result'}], 'original_named_alias_or_scope_unresolved')
    for rt in b.T:
        for t in b.A:
            raw=b.cell(c,t,'rank_table=? AND model=?',(rt,old));x=json.loads(raw)
            b.ck(b.h(raw)==cfg['archive_sha256'][rt][t] and x['rank_table']==rt and x['model']==old and not x['global_certified']
                 and x['recorded_competitors']==rows and not x.get('unresolved_documented_source_intervals'), 'archival_roster')
            if t==b.A[0]:b.ck({y['lexeme'] for y in x['documented_candidates']}==cohort and len(x['documented_candidates'])==2,'archival_binding_roster')
        r,p=map(json.loads,d['original_rank'][rt])
        b.ck(r['model']==p['model']==old and r['open_internal_competitors']==[]
             and r['open_external_competitors']==[['процедура',rows[0][2]]]
             and r['open_prior_competitors']==[['outside_open',None,rows[2][2]]]
             and {x['lexeme'] for x in r['documented_candidates']}==cohort, 'original_rank_full_roster')
b.validate_archive=check_archive
def raw_heads(paths):
    out=[]
    for f in paths:
        hs=hashlib.sha256();observed=[]
        class Reader:
            def __init__(self,f):self.f=f
            def read(self,s=-1):
                data=self.f.read(s);hs.update(data);return data
        with open(f,'rb') as raw,gzip.GzipFile(fileobj=Reader(raw)) as z:
            for i,data in enumerate(z,1):
                if not any(w.encode() in data for w in ('процедура','цессия')):continue
                j=json.loads(data)
                if j.get('word') in ('процедура','цессия') and j.get('lang_code')=='ru':
                    observed.append(dict(line=i,sha256=hashlib.sha256(data).hexdigest(),word=j['word'],pos=j.get('pos'), etymology_text=j.get('etymology_text'),etymology_texts=j.get('etymology_texts'), senses=[x.get('glosses') or x.get('raw_glosses') for x in j.get('senses',[])]))
        out.append(dict(line_count=i,sha256=hs.hexdigest(),heads=observed))
    return out
def compile(c,pins,raw):
    b.ck(raw==pins['raw'],'frozen exact census replay mismatch')
    b.ck([(i['word'],i['pos'],len(i['senses'])) for z in raw for i in z['heads']]==[('процедура','noun',1),('процедура','noun',4),('цессия','noun',2)],'census mismatch')
    b.ck('French procédure, from Latin procedere' in raw[0]['heads'][0]['etymology_text']
         and 'от гл. procéder' in raw[1]['heads'][0]['etymology_texts'][0]
         and 'лат. cessio' in raw[1]['heads'][1]['etymology_texts'][0],'donor mismatch')
    for t in b.HOLD:
        for i in ('процедура','цессия','et11:membership:2532'):
            b.ck(not b.q(c,f'SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1',('"'+i+'"',)),f'live_held_archive_candidate:{t}')
    b.ck(not b.q(c,"SELECT 1 FROM lexical_identity WHERE language='ru' AND word IN ('процедура','цессия')"),'recorded_head_now_live')
    b.ck(not b.q(c,"SELECT 1 FROM suspended_experimental_binding WHERE scope=?",('et11:membership:2532',)),'archived_cessio_scope_suspended')
    proof=b.compile(c,[pins['plan']]);b.ck(len(proof['models'])==4 and not proof['skipped'],str(proof['skipped']))
    for m in proof['models']:
        m['archive_outside_contrast']=[dict(edge=rows[0],route='French procédure < procéder + -ure, not processio or processus; all frozen senses covered',source='https://www.cnrtl.fr/definition/procedure'),
          dict(edge=rows[1],route='bare Latin cessio < cedere, not prefixed; both frozen senses covered'),
          dict(edge=rows[2],route='same named procédure edge in complete original prior_frontier.outside_open, not an anonymous second head')]
        m['raw_source_sha256']=[i['sha256'] for i in raw]
    return proof
if __name__=='__main__':
    pins=json.loads(Path(__file__).with_name('locks.json').read_text())
    with b.ro(sys.argv[1]) as c:
        c.execute('PRAGMA query_only=ON')
        j=compile(c,pins,raw_heads(sys.argv[2:4]))
    s=json.dumps(j,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n'
    if len(sys.argv)>4:
        with Path(sys.argv[4]).open('x') as out:out.write(s)
    else:print(s,end='')
